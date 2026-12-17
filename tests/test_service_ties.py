"""Synthetic elections only. Cold slot-by-slot CPU scores are the fixture oracle."""

from contextlib import closing
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import bank_report
import bank_rules as rules
import bank_scores as scores
from bank_store import Store
import campaign
from checkpoint5_summary import read, save, sha
from dictionary_engine import Engine, ROOT
from paired_results import digest
from replacement_plan import material
import service_ties as runner
import tie_report as ties


def rejects(fn):
    try:
        fn()
    except (ValueError, FileNotFoundError):
        return
    raise AssertionError("invalid evidence accepted")


def hand():
    sample = [[1, 1, 1, e, s, 4, 5] for e, s in [(10, 8), (10, 9), (11, 8)]]
    priority = [2, 1, 0]
    wins, miss, mean = ties.diagnose(sample, priority, [0, 1, 0])
    assert wins == dict(full=0, expense=1, priority=2)
    assert mean == dict(full=0, expense=Fraction(1, 2), priority=Fraction(1, 3))
    assert miss == "size"
    for passed, step in (([1, 0, 0], None), ([0, 0, 1], "expense")):
        w, m, _ = ties.diagnose(sample, priority, passed)
        assert w == wins and m == step
    zero = [[0, *r[1:]] for r in sample]
    assert ties.diagnose(zero, priority, [0, 1, 0])[:2] == (
        dict.fromkeys(ties.RULES, 2),
        "priority",
    )
    assert ties.costs(zero[2]) == [4, 5, 11, 8]
    low = deepcopy(sample)
    low[1][0] = 0
    assert ties.diagnose(low, priority, [0, 1, 0])[1] == "service"
    clones = [sample[0], sample[0], sample[0]]
    assert ties.diagnose(clones, priority, [1, 1, 0])[2]["full"] == Fraction(2, 3)
    rejects(lambda: ties.choose(sample, [0, 0, 1]))
    # One rescue and one loss cancel only in net. The skipped bank contributes no costs.
    row = ties.cell(3)
    for passed in ([1, 0, 0], [0, 0, 1]):
        row["available"] += 1
        w, stage, _ = ties.diagnose(sample, priority, passed)
        if stage:
            row["misses"][stage] += 1
        for k, i in w.items():
            row["wins"][k] += passed[i]
        for a, b in ties.CONTRASTS:
            ties.observe(row["changes"][a + "_" + b], w[a], w[b], sample, passed)
    ties.finish(row, 3)
    c = row["changes"]["full_priority"]
    assert c["rescue"] == c["loss"] == c["neither"] == 1 and c["net"] == 0
    assert c["costs"]["rescue"]["delta"] == [0, 0, 1, 0] and c["costs"]["available"]["n"] == 2


def fixture(root, engine, n):
    """Build small CP17-shaped receipts. Synthetic verdicts never depend on panel success."""
    root.mkdir()
    recipe = campaign.configuration("panel-diversity")[1]
    settings = rules.configuration()["engineering"]
    bank = rules.founders()
    starts = [bank["14/" + k] for k in ("start", "consumer_only")]
    repair = bank["14/pair"]
    candidates = [*starts, repair]
    for i in range(124):
        p = deepcopy(repair)
        p["main"].append(["IMM", i % 8, i // 8])
        candidates.append(p)
    programs = {sha(material(p)): p for p in candidates}
    hs = list(programs)
    flags = {h: [int(i == 2), 0 if i < 2 else 160, 1, 1] for i, h in enumerate(hs)}
    pins = dict(settings=settings)
    store = Store(root / "banks.sqlite", pins)
    cold = []
    with closing(store.db), store.db:
        store.bind("seal", dict(pairs=n))
        for h, p in programs.items():
            store.register(h, material(p), p)
        store.db.executemany(
            "INSERT INTO verdicts VALUES(?,?,?,?,?)", ([h, *v] for h, v in flags.items())
        )
        for _, ids in rules.run.batches(n):
            batch = []
            for b in ids:
                panels = rules.elections(settings["panel_seed"], b, recipe)
                item = dict(pair=b, panels=list(map(rules.key, panels)), banks=[])
                keep, table = {}, {}
                for a, arm in enumerate(ties.ARMS):
                    slots = hs[:3] + hs[3 + 61 * a : 64 + 61 * a]
                    if b == 0 or (b == 1 and a == 0):
                        slots[2] = hs[0]
                    if b % 2:
                        slots[-1] = slots[-2]
                    priority = [(i + b + a) % 64 for i in range(64)]
                    wins = [0]
                    available = hs[2] in slots
                    for panel in panels:
                        rows = engine.evaluate(
                            [dict(id=0, programs=[programs[h] for h in slots], panel=panel)],
                            policy="D",
                            compact=True,
                        )["worlds"][0]
                        assert [r[0] for r in rows] == slots
                        winner = min(
                            range(64), key=lambda i: rules.rank([0, 0, *rows[i][1:6], priority[i]])
                        )
                        wins.append(winner)
                        if available:
                            for h, r in zip(slots, rows, strict=True):
                                table.setdefault(h, [flags[h][0]])
                                # shared slots and clones appear more than once
                                if len(table[h]) < len(wins):
                                    table[h].append(r[1:8])
                                assert table[h][len(wins) - 1] == r[1:8]
                    mapping = dict(
                        slots=slots,
                        priority=priority,
                        winners=wins,
                        winner_ids=[slots[i] for i in wins],
                    )
                    item["banks"].append(mapping)
                    if available:
                        keep[arm] = mapping
                if keep:
                    cold.append(dict(pair=b, panels=item["panels"], banks=keep, programs=table))
                batch.append(item)
            store.append("election", ids.start, ids.stop, batch, {})
        report = bank_report.reduce(store, root / "pairs.csv.gz", lambda *args: None, lambda: None)
    report.update(
        flags_sha256=digest(root / "pairs.csv.gz"),
        cases_sha256=digest(root / "cases.sha256"),
        store_sha256=digest(root / "banks.sqlite"),
        freeze=dict(pins=pins),
        reference_scores=rules.key(cold),
    )
    save(root / "fixture.json", report)
    return report, cold


def exercise(root, engine, report, cold):
    db = root / "banks.sqlite"
    table = root / runner.TABLE
    binding = dict(mode="engineering", config_sha256=scores.CONFIG_KEY)
    n = report["pairs"]
    costs = scores.collect(engine, db, root, report, table, binding, lambda *args: None, batch=2)
    rows = list(scores.records(table, binding, n))
    assert rows == cold and rows[0]["pair"] == 1 and list(rows[0]["banks"]) == ["Spread"]
    study = runner.reduce_table(table, binding, n)
    assert study["available_pairs"] == n - 1 and costs["traces"] < study["logical"]["traces"]
    assert study["logical"]["traces"] == (2 * n - 3) * 64 * 2 * 12
    assert (
        study["cells"]["Spread"]["Repeat"]["wins"]["full"]
        == report["rows"]["Spread"]["winners"]["Repeat"]
    )
    # Force a supplied winner despite a passing alternative. No promotion.
    case = deepcopy(rows[0])
    bank = case["banks"]["Spread"]
    supplied = bank["slots"][0]
    case["programs"][supplied][1][:3] = [25, 25, 12]
    bank["winners"][1], bank["winner_ids"][1] = 0, supplied
    assert ties.describe(case)["arms"]["Spread"]["Repeat"]["choices"]["full"]["passed"] == 0
    bank["winners"][1] = 1
    rejects(lambda: ties.describe(case))
    bank["winners"][1], bank["winner_ids"][1] = 0, "wrong"
    rejects(lambda: ties.describe(case))
    rejects(lambda: runner.reduce_table(table, dict(binding, mode="archive"), n))
    rejects(lambda: scores.available(root, dict(report, flags_sha256="wrong")))
    rejects(lambda: scores.archive(root))
    store = Store.readonly(db)
    with closing(store.db), (root / "cases.sha256").open("rb") as proofs:
        flags = scores.available(root, report)[1]

        def load(seed):
            scores.load_pair(
                store, proofs, 1, flags, seed, campaign.configuration("panel-diversity")[1]
            )

        rejects(lambda: load(123))
        flags[1][0] = 0
        rejects(lambda: load(170000))
    print(
        "service ties", n, report["reference_scores"], costs["traces"], study["logical"]["traces"]
    )


def main(exe, backend, output=None):
    hand()
    scores.configuration()
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        preset = read(ROOT / "configs/empty-laptop.json")
        preset["physical"]["batch_cap"] = 8
        save(folder / "preset.json", preset)
        root = Path(output) if output else folder / "fixture"
        with Engine(exe, folder / "preset.json", "reference") as engine:
            report, cold = fixture(root, engine, 18 if output else 4)
        with Engine(exe, folder / "preset.json", backend) as engine:
            exercise(root, engine, report, cold)


if __name__ == "__main__":
    main(*sys.argv[1:])
