"""Post-hoc Checkpoint 8 reference controls. No breeding or transfer."""

import argparse
from collections import Counter
from copy import deepcopy
from itertools import permutations
from pathlib import Path

from checkpoint5_summary import check, read
from dictionary_cases import STAGES, diagnostic, trace, training
from dictionary_engine import Engine, ROOT, order

# Each bit represents one hand-chosen change. No candidate is fed into search.
READ, OP, ADD = 1, 2, 4


def edit(original, block, mask):
    program = deepcopy(original)
    rows = program["main"]
    if mask & READ:
        if block == 14:
            check(rows[0] == ["IN", 1, 1], "unexpected key input")
            rows[0] = ["LD", 7, 3]  # r3 is still zero here. OUT already reads r7.
        else:
            check(rows[2] == ["OUT", 1], "unexpected output")
            rows[2] = ["OUT", 4]  # r4 holds the original word.
    if mask & (OP | ADD):
        reg = 3 if block == 14 else 7
        i = rows.index(["ST", 0 if block == 14 else 1, reg])
        extra = []
        if mask & OP:
            extra.append(["IN", 6, 0])
        if mask & ADD:
            extra.append(["ADD", reg, reg, 6])
        for row in rows:
            if row[0] == "JNZ" and row[2] >= i:
                row[2] += len(extra)
        rows[i:i] = extra
    return program


def evaluate(engine, block, programs, panel):
    world = dict(id=block, programs=programs, panel=panel)
    return engine.evaluate([world], policy="P", slice=7, breed=False)["worlds"][0]


def hits(row):
    return tuple(sum(t[k] for t in row["trials"][:12]) for k in ("present", "absent"))


def tied_paths(rows):
    scores = [order(row, deferred=True) for row in rows]
    count = 0
    for path in permutations((READ, OP, ADD)):
        a, b, _ = path
        count += scores[0] == scores[a] == scores[a | b] == scores[7]
    return count


def forks(engine, block, programs):
    for v in (0, 7, 65535):
        prefix = [[1, 11, v], [1, 22, 29], [1, 33, 31]]
        # Cross an unrelated write vs an update with a live vs missing query.
        tests = [
            trace(prefix + [[1, dest, 42], [0, query, 0]])
            for dest in (44, 11)
            for query in (11, 55)
        ]
        check([t["answers"][-1] for t in tests] == [v + 1, 0, 43, 0], "answer key")
        # The VM records post-PUT states for diagnostic slots from index 12.
        panel = training(8, block, 0, 1)["cases"] + tests
        rows = evaluate(engine, block, programs, panel)
        first = v or 29
        checks = [(0, first), (first, first), (v + 1, v + 1)]
        for row, (answer, stored) in zip(rows, checks, strict=True):
            suffix = row["trials"][12:]
            check(len(suffix) == 4, "missing query")
            for t in suffix:
                check(t["after_put"] == suffix[0]["after_put"], "key-dependent memory")
                check(t["status"] == "COMPLETE" and t["outputs"] == [answer], "GET fork")
                check(t["after_put"][-1][0] == stored, "protected value")


def probe(engine, origin):
    child, parent = origin["child"], origin["parent"]
    block, birth, _ = child["id"]
    check(block in (14, 56) and STAGES[birth] == 1, "unexpected origin")
    programs = [edit(child["material"], block, m) for m in range(8)]
    probes = diagnostic(8, block)["cases"]
    check(origin["inputs"] == [p["ports"] for p in probes], "diagnostic inputs")
    results = Counter()
    for g, load in enumerate(STAGES):
        panel = training(8, block, g, load)["cases"]
        rows = evaluate(engine, block, programs, panel)
        check(all(r["rank"][2] == 12 for r in rows), "incomplete selection trace")
        results[load, hits(rows[0]), hits(rows[READ]), hits(rows[7]), tied_paths(rows)] += 1
        if g != birth:
            continue
        check(rows[0]["rank"] == child["rank"] and rows[0]["sha256"] == child["sha256"], "origin")
        for k in (0, READ, 7):
            print(block, "mask", k, "birth rank", rows[k]["rank"])
        base = parent["material"]
        bank = [base, edit(base, block, READ), programs[0], programs[READ]]
        before, control, actual, exposed = evaluate(engine, block, bank, panel + probes)
        check(before["sha256"] == parent["sha256"], "parent")
        for old, new in zip(before["trials"], control["trials"], strict=True):
            check(old["outputs"] == new["outputs"] == [0] * 4, "parent intervention")
        check(actual["trials"][:12] == rows[0]["trials"], "panel changed")
        for case, old, new in zip(panel + probes, actual["trials"], exposed["trials"], strict=True):
            check(old["outputs"] == [0] * 4, "original output")
            check(new["outputs"] == [case["ports"][0][2]] * 4, "raw output")
            for k in ("status", "after_put", "bill", "work", "touched"):
                check(old[k] == new[k], "intervention changed " + k)
    forks(engine, block, [programs[i] for i in (0, READ, 7)])
    print(block, "load, original/raw/encoded hits, tied orders -> panels", dict(results))
    for load, count in ((1, 14), (2, 10), (4, 8)):
        encoded, ties = ((24, 0), 2) if load == 1 else ((0, 0), 0)
        key = load, (0, 24), (0, 0), encoded, ties
        check(results[key] == count, "panel or rank difference")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    audit = read(ROOT / "docs/results/checkpoint-8/audit.json")
    with Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference") as engine:
        check([o["child"]["id"][0] for o in audit["origins"]] == [14, 56], "origins")
        for candidate in audit["origins"]:
            probe(engine, candidate)
