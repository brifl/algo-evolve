"""Synthetic lineage cases and the engineering-key paired archive. No measured inputs."""

from collections import Counter
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import bank_rules as rules
from checkpoint5_summary import read, save
from dictionary_engine import Engine, ROOT
import history_store as hs
import history_pipeline
import lineage
from opportunity import rows, rank
import repair_history as runner
import tournament_run as run


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("accepted invalid evidence")


def synthetic(passes, links=(), stage="service"):
    masks = [sum(1 << i for i in passes.get(g, [])) for g in range(16)]
    edges = bytearray()
    ranks = {}
    for g in range(15):
        # Default parents come from a failing background in slot 63.
        for i in range(64):
            edges.append(63 if masks[g + 1] >> i & 1 else 127)
        if masks[g]:
            scores = [[2, 2, 12, 12, 8, (i + 1) % 64, 8, 12] for i in range(64)]
            if stage == "service":
                scores[63][0] = 3
            elif stage == "expense":
                scores[63][3] = 11
            elif stage == "size":
                scores[63][4] = 7
            ranks[str(g)] = scores
    for g, child, parent, same in links:
        edges[g * 64 + child] = parent + 64 * same
    return dict(masks=masks, edges=edges.hex(), ranks=ranks)


def hand():
    assert runner.worker_count(None, 4) == runner.worker_count(4, 4) == 4
    rejects(lambda: runner.worker_count(2, 4))
    for mode in ("archive", "engineering", "restart"):
        assert runner.destination(mode).parent.name == "algo-evolve-runs"
    never = synthetic({})
    late = synthetic({15: [2]})
    lost = synthetic({14: [1]}, stage="expense")
    exact = synthetic({14: [2, 7], 15: [9, 12]}, [(14, 9, 7, True)])
    edited = synthetic({14: [2], 15: [9]}, [(14, 9, 2, False)])
    # Material A -> failing B -> A. Equal endpoint bytes cannot restore continuity.
    recovered = synthetic({13: [1], 15: [3]}, [(13, 2, 1, False), (14, 3, 2, False)], "size")
    replacement = synthetic({14: [1], 15: [2]})
    examples = [never, late, lost, exact, edited, recovered, replacement]
    results = list(map(lineage.follow, examples))
    for sample, result in zip(examples, results, strict=True):
        assert result == backtrack(sample)
    assert [r["terminal"] for r in results] == lineage.OUTCOMES
    assert results[3]["counts"][-2:] == [[2, 2, 2, 2, 0], [2, 1, 1, 1, 1]]
    assert results[5]["counts"][-1] == [1, 1, 0, 0, 0]
    assert results[6]["counts"][-1] == [1, 0, 0, 0, 1]
    assert results[2]["losses"] == [[14, "expense", "no_passing_parent"]]
    assert results[5]["losses"] == [[13, "size", "passing_children_failed"]]
    for stage in lineage.STEPS:
        sample = synthetic({1: [1]}, stage=stage)
        assert lineage.follow(sample)["losses"] == [[1, stage, "no_passing_parent"]]
    protected = synthetic({14: [1], 15: [0]}, [(14, 0, 1, True)])
    protected["ranks"]["14"][1][0:2] = [4, 4]
    assert lineage.follow(protected)["terminal"] == "unchanged_chain"
    protected["masks"][-1] = 0
    rejects(lambda: lineage.follow(protected))
    broken = deepcopy(exact)
    broken["edges"] = "ff" + broken["edges"][2:]
    rejects(lambda: lineage.follow(broken))
    bad = deepcopy(lost)
    bad["ranks"]["14"][1][0:2] = [4, 4]
    rejects(lambda: lineage.follow(bad))

    # A second complete loss in the same population counts as one exposed population.
    twice = synthetic({1: [4], 3: [8]})
    retained = synthetic({g: [2] for g in range(7, 16)}, [(g, 2, 2, True) for g in range(7, 15)])
    table = lineage.summarize([(0, [twice, retained]), (1, [never, late]), (2, [never, never])], 3)
    left, right = table["arms"].values()
    assert table["primary"]["both"] == table["primary"]["right_only"] == 1
    assert table["gap"]["ever"] == table["gap"]["lost_repeat_minus_spread"] == 1
    assert table["first_repeat_by_spread_zero_never"][1][7] == 1
    assert table["first_repeat_by_spread_zero_never"][0][15] == 1
    assert left["loss_context"]["by_stage"]["service"]["no_passing_parent"] == dict(
        events=2, populations=1
    )
    assert left["generation"][3]["returns"] == 1 and left["generation"][3]["new"] == 0
    assert right["generation"][15]["searching"] == 2 and right["generation"][15]["cumulative"] == 2
    assert right["follow_up"]["8"]["7"] == dict(
        n=1, any=1, family=1, continuous=1, unchanged=1, outside=0
    )
    assert "8" not in right["follow_up"]["8"] and "15" not in right["follow_up"]["1"]


def backtrack(rec):
    """Independent oracle. Trace each individual pass backward to its earliest cohort."""
    edges = bytes.fromhex(rec["edges"])
    sets = [{s for s in range(64) if mask >> s & 1} for mask in rec["masks"]]
    first = next((i for i, v in enumerate(sets) if v), None)
    counts, events = [], []
    for g, slots in enumerate(sets):
        family = continuous = unchanged = 0
        for s in slots:
            path = exact = True
            for k in range(g - 1, first - 1, -1):
                edge = edges[64 * k + s]
                s = edge % 64
                path &= s in sets[k]
                exact &= edge >= 64
            family += s in sets[first]
            continuous += path
            unchanged += path and exact
        counts.append([len(slots), family, continuous, unchanged, len(slots) - family])
        if slots and g < 15 and not sets[g + 1]:
            keys = [rank([0, 0, *r]) for r in rec["ranks"][str(g)]]
            best, good = min(keys), min(keys[i] for i in slots)
            assert keys.index(best) == edges[g * 64] % 64
            stage = next(name for n, name in enumerate(lineage.STEPS, 3) if good[:n] != best[:n])
            picked = {x % 64 for x in edges[64 * g + 1 : 64 * g + 64]}
            events.append([g, stage, lineage.ROUTES[bool(picked & slots)]])
    no, family, continuous, unchanged, outside = counts[-1]
    index = next(
        i
        for i, flag in enumerate(
            [first is None, first == 15, not no, unchanged, continuous, family, outside]
        )
        if flag
    )
    return dict(first=first, terminal=lineage.OUTCOMES[index], counts=counts, losses=events)


def direct(cpu, source):
    spec = source.spec
    seed, recipe = spec["seed"], spec["recipe"]
    worlds = list(run.worlds(source.bank, seed, 0, run.panels(seed, 0, recipe), recipe))
    snaps = cpu.request(
        "contest",
        pricing=True,
        engineering_snapshots=True,
        seed=seed,
        begin=0,
        end=16,
        slice=64,
        worlds=worlds,
    )["worlds"]
    pair = run.load_block(source.root, "selection", 0)[0]
    programs = {}
    banks = []
    for snap, record in zip(snaps, pair, strict=True):
        expected = snap.pop("snapshots")
        assert snap == record
        history, log, rejected = hs.recover(cpu, source, record, programs)
        assert rejected > 0 and [[h.hex() for h in gen] for gen in history] == expected
        for g in range(15):
            for s, r in enumerate(rows(log, g)):
                if r[19] > 2:
                    assert history[g + 1][s] == history[g][r[10]]
        banks.append(history)
    candidates = [
        (h.hex(), hs.decode(raw)) for h, raw in programs.items() if h not in source.excluded
    ]
    exhaustive, _ = rules.classify(cpu, candidates, source.cases, exhaustive=True)
    verdict = {h: False if h in source.excluded else exhaustive[h.hex()][0] for h in programs}
    assert not hs.mask([*source.excluded], verdict)
    return [[hs.mask(gen, verdict) for gen in arm] for arm in banks]


def exercise(root, cpu, engine):
    source = hs.fixture(engine, root / "fixture", 11)
    expected = direct(cpu, source)
    pins = source.identity

    def noop(*args):
        pass

    path = root / "history.sqlite"
    h = hs.History(path, pins)
    with closing(source.old.db):
        with closing(h.db):
            # Both exact starts remain excluded even when they reappear alongside a pass.
            materials = [*source.starts, hs.material(source.bank["14/pair"])]
            programs = {hs.sha256(v).digest(): v for v in materials}
            verdicts, entries = h.verdicts(engine, source, programs, set(), Counter())
            assert sum(verdicts.values()) == 1 and not any(verdicts[k] for k in source.excluded)
            h.db.executemany(
                "INSERT INTO cache(hash,raw,ok,n,work,bill) VALUES(?,?,?,?,?,?)", entries
            )
            cached, _ = h.verdicts(None, source, programs, set(), Counter())
            assert cached == verdicts
            h.db.rollback()
            original = source.seals[0]
            source.seals[0] = "wrong"
            rejects(lambda: h.analyze(cpu, engine, source, noop, noop))
            source.seals[0] = original

            def pause(phase, done, n):
                if phase == "history":
                    raise InterruptedError

            try:
                h.analyze(cpu, engine, source, pause, noop)
            except InterruptedError:
                pass
            assert h.scan(11, noop, noop) == 10
            rejects(lambda: h.reduce(11, None, noop, noop))
        h = hs.History(path, pins)
        with closing(h.db):
            h.analyze(cpu, engine, source, noop, noop)
            result, index = h.reduce(11, None, noop, noop)
            assert h.scan(11, noop, noop) == 11 and len(index) == 64
            assert result["charges"]["rejected"] and result["charges"]["historical_hits"]
            data = next(h.batches("history"))[2][0][1]
            assert [r["masks"] for r in data] == expected
            for _, _, batch, _, _ in h.batches("history"):
                for _, arms in batch:
                    for arm in arms:
                        assert backtrack(arm) == lineage.follow(arm)
            other = hs.History(root / "uninterrupted.sqlite", pins)
            with closing(other.db):
                other.analyze(cpu, engine, source, noop, noop)
                cold, _ = other.reduce(11, None, noop, noop)
                assert (
                    cold["science_sha256"] == result["science_sha256"]
                    and cold["study"] == result["study"]
                )

            # Cross-batch duplicates must be claimed exactly once even with both batches in flight.
            def run_pipeline(fast, progress):
                history_pipeline.analyze(
                    fast,
                    source,
                    progress,
                    noop,
                    replay_exe=cpu.exe,
                    evaluator=engine.exe,
                    preset=engine.args[3],
                    backend=engine.backend,
                    workers=2,
                    device_log=noop,
                )

            fast = hs.History(root / "pipeline.sqlite", pins)
            with closing(fast.db):
                run_pipeline(fast, noop)
                parallel, _ = fast.reduce(11, None, noop, noop)
                assert parallel["science_sha256"] == result["science_sha256"]
                assert parallel["study"] == result["study"]
                assert all(
                    v == parallel["charges"][k]
                    for k, v in result["charges"].items()
                    if not k.endswith("_s")
                )
                assert parallel["charges"]["cache_hits"] > 0
            fast = hs.History(root / "paused.sqlite", pins)
            with closing(fast.db):
                try:
                    run_pipeline(fast, pause)
                except InterruptedError:
                    pass
                assert fast.scan(11, noop, noop) == 10
            fast = hs.History(root / "paused.sqlite", pins)
            with closing(fast.db):
                run_pipeline(fast, noop)
                resumed, _ = fast.reduce(11, None, noop, noop)
                assert resumed["science_sha256"] == result["science_sha256"]
                assert fast.scan(11, noop, noop) == 11
            pair = run.load_block(source.root, "selection", 0)[0]
            history, log, _ = hs.recover(cpu, source, pair[0], {})
            item = source.old.bank(0)
            bank = item["banks"][0]
            outcomes = source.old.outcomes(item)
            bank["priority"].reverse()
            rejects(
                lambda: hs.evidence(
                    history, log, dict.fromkeys(sum(history, []), False), bank, outcomes
                )
            )
            h.db.execute("UPDATE cache SET ok=1-ok WHERE id=1")
            rejects(lambda: h.scan(11, noop, noop))
            h.db.rollback()
            h.db.execute("UPDATE batches SET digest='bad' WHERE start=0")
            rejects(lambda: h.scan(11, noop, noop))
        rejects(lambda: hs.History(path, dict(pins, drift=True)))
    return result


def main(exe, backend, evaluator=None):
    hand()
    hs.configuration()
    with TemporaryDirectory() as temp:
        root = Path(temp)
        preset = read(ROOT / "configs/empty-laptop.json")
        preset["physical"]["batch_cap"] = 8
        save(root / "preset.json", preset)
        with (
            Engine(exe, root / "preset.json", "reference") as cpu,
            Engine(evaluator or exe, root / "preset.json", backend) as engine,
        ):
            r = exercise(root, cpu, engine)
        assert (
            r["science_sha256"]
            == "69e9be02ca113a58f8a2565c76c2c49a726d087b00f6c312bd13d94677180280"
        )
        print("repair history", backend, r["science_sha256"], r["charges"]["new"])


if __name__ == "__main__":
    main(*sys.argv[1:])
