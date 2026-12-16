"""Bounded Checkpoint 9 reference study. Omit the executable for offline verification."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from contextlib import nullcontext
from pathlib import Path

from checkpoint5_summary import canonical, check, publish, read, sha
from dictionary_cases import diagnostic
from dictionary_engine import Engine, ROOT, order
from repair_paths import apply, graph, layout, paths, success
from repair_plan import (
    FULL,
    LABELS,
    MAX_STATES,
    MAX_TRACES,
    STORE,
    challenges,
    controls,
    identities,
    origins,
    selection,
)


class Ledger:
    """Retain the exact calls locally. Rebuild all summaries without scheduling work."""

    def __init__(self, folder, engine):
        self.folder = folder
        self.engine = engine
        self.traces = self.states = self.calls = self.dispatched = 0
        self.digest = ""

    def evaluate(self, block, programs, panel):
        cost = len(programs) * len(panel)
        check(self.traces + cost <= MAX_TRACES, f"trace cap after {self.traces}")
        self.traces += cost
        world = dict(id=block, programs=programs, panel=panel)
        key = sha(canonical(world))
        file = self.folder / f"{self.calls:04}.json.gz"
        self.calls += 1
        if file.exists():
            data = gzip.decompress(file.read_bytes())
            recorded, rows = json.loads(data)
            check(recorded == key, f"changed request {file}")
        else:
            check(self.engine is not None, f"missing {file}")
            self.dispatched += cost
            rows = self.engine.evaluate([world], policy="P", slice=7, breed=False)["worlds"][0]
            data = canonical([key, rows])
            publish(file, gzip.compress(data, compresslevel=1, mtime=0))
        self.digest = sha(self.digest.encode() + data)
        check(len(rows) == len(programs), "missing genome")
        for row in rows:
            check(len(row["trials"]) == len(panel), "missing trace")
        return rows


def answers(case):
    return [x for x in case["answers"] if x is not None]


def measure(row, panel):
    """Reconcile all selection trials with their class, failure and wallet ledgers."""
    present = absent = work = expense = bill = 0
    status, words = Counter(), Counter()
    for t, case in zip(row["trials"][:12], panel, strict=True):
        hits = [x for x, y in zip(answers(case), t["outputs"], strict=True) if x == y]
        check(t["absent"] == hits.count(0) and t["present"] == len(hits) - hits.count(0), "hits")
        present += t["present"]
        absent += t["absent"]
        status[t["status"]] += 1
        touches = t["touched"].bit_count()
        words[touches] += 1
        check(t["work"] + touches * case["ports"][0][3] == t["bill"], "tariff")
        check(t["bill"] + t["wallet"] == case["wallet"], "balance")
        work += t["work"]
        bill += t["bill"]
        expense += t["bill"] if t["status"] == "COMPLETE" else case["wallet"]
    expected = [min(present, absent), present + absent, status["COMPLETE"], expense]
    check(row["rank"][:4] == expected, "selection rank")
    return dict(
        sha256=row["sha256"],
        rank=row["rank"],
        present=present,
        absent=absent,
        work=work,
        bill=bill,
        touches=words,
        status=status,
    )


def verify_controls(ledger, block, panel):
    bank = controls()
    rows = ledger.evaluate(block, list(bank.values()), panel)
    result = {k: measure(row, panel) for k, row in zip(bank, rows, strict=True)}
    expected = [
        [0, 24, 12, 72, 12],
        [0, 24, 12, 1674, 60],
        [0, 20, 10, 6216, 404],
        [20, 40, 10, 6216, 404],
    ]
    check([r["rank"] for r in rows] == expected, "control ranks")
    for i, case in enumerate(panel):
        zero, reader, bad, good = [row["trials"][i] for row in rows]
        check(zero["outputs"] == [0] * 4, "zero")
        check(reader["outputs"] == [case["ports"][0][2] + 1] * 4, "reader")
        stop = case["ports"][0][3] == 64 and case["wallet"] == 475
        check(good["status"] == bad["status"] == ("CREDIT_LIMIT" if stop else "COMPLETE"), "scan")
        check(good["bill"] == bad["bill"], "scan expense")
        check(good["outputs"] == ([None] * 4 if stop else answers(case)), "restored scan")
        check(bad["outputs"] == ([None] * 4 if stop else [0] * 4), "impaired scan")
    check(order(rows[3], True) < order(rows[2], True), "scan comparison")
    return result


def verify_pair(ledger, pair):
    parent, child, edit = pair["parent"], pair["child"], pair["receipt"]
    block = child["id"][0]
    check(edit["body"] == -1 and edit["result"] == "APPLIED" and edit["pos"] == 5, "receipt")
    check(edit["parent"] == parent["id"][2] and child["id"] in parent["children"], "lineage")
    check(edit["kind"] == ("INSERT" if block == 56 else "REPLACE"), "store kind")
    rebuilt = apply(parent["material"], edit["pos"], edit["row"], block == 14)
    check(rebuilt == child["material"] == layout(pair, True, STORE)[0], "store replay")
    ablated = layout(pair, False, STORE)[0]
    ab = pair["ablation"]
    check(ablated["main"][ab["position"]] == ab["replacement"], "ablation")
    own, panel = selection(parent), selection(child)
    report = dict(controls=verify_controls(ledger, block, panel))
    (row,) = ledger.evaluate(block, [parent["material"]], own)
    report["parent_own"] = measure(row, own)
    probes = diagnostic(8, block)["cases"]
    check([c["ports"] for c in probes] == pair["inputs"], "archived diagnostic inputs")
    bank = [rebuilt, ablated]
    rows = ledger.evaluate(block, bank, panel + probes)
    cache = {canonical(p): measure(r, panel) for p, r in zip(bank, rows, strict=True)}
    report["child_own"] = cache[canonical(rebuilt)]
    for key, entry in (("parent_own", parent), ("child_own", child)):
        check(all(report[key][k] == entry[k] for k in ("sha256", "rank")), key)
    for row, archive in zip(rows, (child, ab), strict=True):
        ts = row["trials"][12:]
        check(all(t["status"] == "COMPLETE" for t in ts), "diagnostic stop")
        check([t["outputs"] for t in ts] == archive["outputs"], "diagnostic output")
        check(sum(t["bill"] for t in ts) == archive["bill"], "diagnostic bill")
        if archive is child:
            sparse = [[[[i, v] for i, v in enumerate(m) if v] for m in t["after_put"]] for t in ts]
            check(sparse == child["after_put"], "original memory")
        else:
            check([[m[0] for m in t["after_put"]] for t in ts] == ab["word_zero"], "guard off")
    report["diagnostic_bills"] = [child["bill"], ab["bill"]]
    return report, cache


def landscape(rows):
    report = dict(
        parent=paths(rows), child=paths(rows, STORE), no_store=paths(rows, 0, FULL ^ STORE)
    )
    # Installing S recovers the identical child node, including its outgoing edges.
    check(order(rows[0], True) == order(rows[STORE], True), "S-first rank change")
    for field in ("first_by_steps", "nonworsening_by_steps"):
        for d, count in report["child"][field].items():
            check(report["parent"][field][d + 1] >= count, "missing S-first paths")
    status = Counter()
    classes = Counter()
    for r in rows:
        status.update(r["status"])
        classes[f"{r['present']}/{r['absent']}"] += 1
    report.update(
        status=status,
        classes=classes,
        invalid=0,
        work=sum(r["work"] for r in rows),
        bill=sum(r["bill"] for r in rows),
    )
    return report


def develop(ledger, pair, report, cache):
    block = pair["child"]["id"][0]
    panel = selection(pair["child"])
    selected = {FULL ^ STORE}
    masks = {0, STORE, FULL}
    by_guard = {}
    for guard, name in ((True, "protected"), (False, "disabled")):
        check(ledger.states + FULL + 1 <= MAX_STATES, f"state cap after {ledger.states}")
        ledger.states += FULL + 1
        bank = graph(pair, guard)
        keys = [canonical(p) for p in bank]
        missing = list({k: i for i, k in enumerate(keys) if k not in cache}.values())
        for j in range(0, len(missing), 64):
            ids = missing[j : j + 64]
            trials = ledger.evaluate(block, [bank[i] for i in ids], panel)
            for i, row in zip(ids, trials, strict=True):
                cache[keys[i]] = measure(row, panel)
        rows = by_guard[name] = [cache[k] for k in keys]
        summary = report[name] = landscape(rows)
        for start, initial in (("parent", 0), ("child", STORE), ("no_store", 0)):
            for rule in ("shortest", "nonworsening"):
                pick = summary[start][rule]
                if start == "no_store" and (not pick["success"] or rule != "shortest"):
                    continue
                selected.add(pick["mask"] & ~STORE)
                m = initial
                for label in pick["path"]:
                    m |= 1 << LABELS.index(label)
                    masks.add(m)
                check(m == pick["mask"] and success(rows[m]) == pick["success"], "witness path")
        print(
            block,
            name,
            "parent",
            summary["parent"]["first_by_steps"],
            "child",
            summary["child"]["first_by_steps"],
            flush=True,
        )
    check(len(selected) <= 11, "unexpected number of witnesses")
    report["unique_genomes"] = len(cache)
    report["ordinary_masks"] = sorted(selected)
    for m in selected:
        masks.update((m, m | STORE))
    for name, rows in by_guard.items():
        report[name]["witness_steps"] = {str(m): rows[m] for m in sorted(masks)}


def challenge(ledger, pair, report):
    block = pair["child"]["id"][0]
    bank = {}
    aliases = {}
    for guard, name in ((True, "protected"), (False, "disabled")):
        for ordinary in report["ordinary_masks"]:
            for mask in (ordinary, ordinary | STORE):
                p, _ = layout(pair, guard, mask)
                digest = report[name]["witness_steps"][str(mask)]["sha256"]
                check(bank.setdefault(digest, p) == p, "material hash collision")
                aliases[f"{name}/{mask}"] = digest
    results = {k: defaultdict(Counter) for k in bank}
    misses = {k: {} for k in bank}
    tests = list(challenges())
    for i in range(0, len(tests), 16):
        batch = tests[i : i + 16]
        rows = ledger.evaluate(block, list(bank.values()), [c for _, c in batch])
        for digest, row in zip(bank, rows, strict=True):
            check(row["sha256"] == digest, "challenge material")
            for (group, case), t in zip(batch, row["trials"], strict=True):
                need, got = answers(case), t["outputs"]
                ok = t["status"] == "COMPLETE" and need == got
                total = results[digest][group]
                total.update(
                    traces=1,
                    perfect=int(ok),
                    complete=int(t["status"] == "COMPLETE"),
                    bill=t["bill"],
                    work=t["work"],
                )
                for j, (a, b) in enumerate(zip(need, got, strict=True)):
                    label = "present" if a else "absent"
                    total[label] += int(a == b)
                    total[label + "_n"] += 1
                    total[f"get{j + 1}"] += int(a == b)
                if not ok and group not in misses[digest]:
                    misses[digest][group] = dict(
                        id=case["id"],
                        ports=case["ports"],
                        wallet=case["wallet"],
                        expected=need,
                        actual=got,
                        status=t["status"],
                    )
    report["challenges"] = {}
    for name, digest in aliases.items():
        group, mask = name.split("/")
        dev = report[group]["witness_steps"][mask]
        totals = results[digest]
        one = totals["one"]
        check(
            one["traces"] == 6912 and one["present_n"] == 6912 and one["absent_n"] == 13824,
            "fork counts",
        )
        report["challenges"][name] = dict(
            confirmed=success(dev) and one["perfect"] == one["traces"],
            totals=totals,
            first_misses=misses[digest],
        )


def run(ledger, stage):
    frozen = read(ROOT / "docs/fixtures/repair-v1.json")
    check(identities() == frozen, "inputs changed")
    pairs = origins()
    checked = [verify_pair(ledger, pair) for pair in pairs]
    print("Both pairs and controls verified", ledger.traces, flush=True)
    if stage == "controls":
        return
    reports = {}
    for pair, (report, cache) in zip(pairs, checked, strict=True):
        develop(ledger, pair, report, cache)
        reports[str(pair["child"]["id"][0])] = report
    choices = canonical(reports)
    seal = ledger.folder / "development.json"
    if not seal.exists() and ledger.engine is not None:
        publish(seal, choices)
    check(seal.read_bytes() == choices, "development selection changed")
    print("Development frozen", sha(choices), "traces", ledger.traces, flush=True)
    if stage == "development":
        return
    lock = ROOT / "docs/results/checkpoint-9/development.sha256"
    check(sha(choices) == lock.read_text().split()[0], "unregistered development selection")
    for pair, (report, _) in zip(pairs, checked, strict=True):
        challenge(ledger, pair, report)
    output = dict(
        protocol="repair-v1",
        inputs=sha(canonical(frozen)),
        development=sha(choices),
        states=ledger.states,
        traces=ledger.traces,
        evidence=ledger.digest,
        blocks=reports,
    )
    result = ledger.folder / "study.json"
    data = canonical(output) + b"\n"
    if not result.exists() and ledger.engine is not None:
        publish(result, data)
    check(result.read_bytes() == data, "summary mismatch")
    print(result, sha(data), "states", ledger.states, "traces", ledger.traces)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", nargs="?", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stage", choices=["controls", "development", "all"], default="all")
    args = parser.parse_args()
    if args.exe:
        args.out.mkdir(parents=True, exist_ok=True)
    backend = (
        Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference")
        if args.exe
        else nullcontext()
    )
    with backend as vm:
        ledger = Ledger(args.out, vm)
        run(ledger, args.stage)
        print("New reference traces", ledger.dispatched)
