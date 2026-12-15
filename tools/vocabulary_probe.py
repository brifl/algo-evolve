"""Replay one Checkpoint 7 definition and enumerate a fixed-site ADD intervention.

These are post-hoc evaluator comparisons. No breeding, winner selection or transfer.
"""

import argparse
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path

from checkpoint5_summary import check, read
from dictionary_cases import STAGES, diagnostic, training
from dictionary_engine import Engine, ROOT, program


def parents():
    audit = read(ROOT / "docs/results/checkpoint-7/audit.json")
    (event,) = (v for v in audit["exceptions"]["C"] if v["example"][0]["id"] == [11, 29, 37])
    child, parent = event["example"]
    original = parent["material"]
    check(parent["id"] == [11, 28, 9], "wrong parent")
    check(original["main"][4] == ["CALL", 2, 7, 3, 2, 7], "call site changed")
    check(original["definitions"]["2"] == [["SLT", 0, 1, 1], ["ST", 1, 2]], "body changed")

    # Index 3 is unused by this body. Change only its binding, keeping bytes and work fixed.
    rebound = deepcopy(original)
    rebound["main"][4][-1] = 6

    # Both CALLs occur once. Inline, substitute aliases, rebase both exit jumps and
    # drop all definitions, including the unreferenced copy. Specific to this parent.
    flat = program(
        ["MUL", 6, 7, 4], ["IMM", 5, 4294967294], ["SLT", 5, 2, 3],
        ["IN", 7, 2], ["OUT", 7], ["SLT", 7, 3, 3], ["ST", 3, 2],
        ["JNZ", 4, 9], ["JNZ", 4, 9],
    )
    return child, parent, [original, rebound, flat]


def insert(p, fields):
    mutant = deepcopy(p)
    add = ["ADD", *fields]
    if mutant["definitions"]:
        mutant["definitions"]["2"].insert(0, add)
    else:
        mutant["main"].insert(5, add)
        for row in mutant["main"][-2:]:
            row[2] += 1
    return mutant


def evaluate(engine, bank, panel, slice_work):
    world = dict(id=11, programs=bank, panel=panel)
    return engine.evaluate([world], policy="C", slice=slice_work, breed=False)["worlds"][0]


def classify(trials, target):
    if any(t["status"] != "COMPLETE" for t in trials):
        return "stopped"
    check(all(t["outputs"] == [0] * 4 for t in trials), "unexpected delivered answer")
    if [t["after_put"] for t in trials] == target:
        return "double"
    return "other_complete"


def probe(engine, slice_work):
    child, parent, bank = parents()
    panel = training(7, 11, 28, STAGES[28])["cases"] + diagnostic(7, 11)["cases"]
    rows = evaluate(engine, bank, panel, slice_work)
    check(rows[0]["sha256"] == parent["sha256"] and rows[0]["rank"] == parent["rank"],
          "archived parent mismatch")
    check(rows[0]["trials"] == rows[1]["trials"] == rows[2]["trials"], "unequal parents")
    check(rows[0]["rank"] == rows[1]["rank"], "rebind changed price")
    masks = [engine.request("sites", program=p) for p in bank]
    check(masks[0] == masks[1], "rebind changed eligibility")
    check(all([2, 0] in m["INSERT"] for m in masks[:2]) and [-1, 5] in masks[2]["INSERT"],
          "unavailable site")

    target = [[[2 * p[2]] + [0] * 15 for p in c["ports"][:4]] for c in panel[12:]]
    observed = insert(bank[0], (2, 3, 3))
    check(observed == child["material"], "wrong recorded edit")
    replay = evaluate(engine, [observed], panel, slice_work)[0]
    check(replay["sha256"] == child["sha256"] and classify(replay["trials"][12:], target) == "double",
          "child replay failed")

    control = insert(bank[1], (2, 3, 3))
    reread = evaluate(engine, [control], panel, slice_work)[0]
    check(all(t["after_put"] == [[0] * 16] * 4 for t in reread["trials"][12:]),
          "rebound edit should now store zero")
    check(replay["trials"][12]["after_put"][1][0] == 55346, "second PUT changed")

    results = {}
    for name, parent_body, row in zip(("original", "rebound", "flat"), bank, rows, strict=True):
        registers = 4 if parent_body["definitions"] else 8
        fields = list(product(range(registers), repeat=3))
        counts = Counter()
        hits = []
        for start in range(0, len(fields), 64):
            chunk = fields[start:start + 64]
            variants = [insert(parent_body, f) for f in chunk]
            trials = evaluate(engine, variants, panel, slice_work)
            for f, v in zip(chunk, trials, strict=True):
                result = classify(v["trials"][12:], target)
                counts[result] += 1
                if result == "double":
                    hits.append(f)
        results[name] = dict(bytes=row["rank"][4], total=len(fields), counts=dict(counts), hits=hits)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    with Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference") as engine:
        results = probe(engine, 7)
        check(results == probe(engine, 64), "slice-dependent results")
    for name, result in results.items():
        print(name, result)


if __name__ == "__main__":
    main()
