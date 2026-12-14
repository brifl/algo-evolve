"""Offline reference controls for Checkpoint 6. No breeding, transfer or founder injection."""

import argparse
from collections import Counter
from copy import deepcopy
from itertools import permutations
from pathlib import Path

from checkpoint5_summary import check
from dictionary_cases import trace, training
from dictionary_engine import Engine, ROOT, cases, order, program


# Store by operation code. On PUT, word 1 receives v+1. Other operations write elsewhere.
ROWS = [
    ["IN", 1, 0],
    ["IN", 2, 2],
    ["ADD", 2, 2, 1],
    ["ST", 1, 2],
    ["IMM", 3, 1],
    ["LD", 4, 3],
]
OUTPUT = ["OUT", 4]


def variants():
    # Every ordered subsequence of these six specific rows followed by the same OUT.
    return [
        program(*(row for i, row in enumerate(ROWS) if mask & (1 << i)), OUTPUT)
        for mask in range(1 << len(ROWS))
    ]


def panel(rep, hits):
    original = training(6, rep, 0, 1)["cases"]
    result = []
    for case in original:
        ops = [p[:3] for p in case["ports"]]
        if hits == 3:
            # Replace the never-written key, preserving the probe of the deleted key.
            live, deleted = ops[0][1], ops[1][1]
            misses = [i for i, (op, key, _) in enumerate(ops) if op == 0 and key not in (live, deleted)]
            check(len(misses) == 1, "expected one never-written key")
            ops[misses[0]][1] = live
        result.append(trace(ops, case["ports"][0][3], case["wallet"]))
    return result


def measure(engine, rep, hits):
    probes = panel(rep, hits)

    def evaluate(bank):
        world = dict(id=rep, programs=bank, panel=probes)
        return engine.evaluate([world], breed=False)["worlds"][0]

    rows = evaluate(variants())
    good = cases()["evaluator_only"]["linear_scan"]
    impaired = deepcopy(good)
    check(impaired["main"][16] == ["OUT", 5], "scan fixture changed")
    impaired["main"][16] = ["OUT", 2]  # GET opcode = 0, even when present
    scan, damaged = evaluate([good, impaired])
    check(order(scan) < order(damaged), "repair did not improve rank")
    for row in rows:
        check(row["rank"][2] == 12, "incomplete evaluation")
    # Check the actual response, separately from cost or rank.
    for i, case in enumerate(probes):
        expected = [v for v in case["answers"] if v is not None]
        check(expected.count(0) == 4 - hits, "class balance")
        check(rows[0]["trials"][i]["outputs"] == [0] * 4, "zero control")
        check(rows[-1]["trials"][i]["outputs"] == [case["ports"][0][2] + 1] * 4, "last value")
        reference = scan["trials"][i]
        damaged_trace = damaged["trials"][i]
        check(damaged_trace["bill"] == reference["bill"], "unexpected repair cost")
        if case["ports"][0][3] == 64 and case["wallet"] == 475:
            check(
                reference["status"] == "CREDIT_LIMIT" and reference["outputs"] == [None] * 4,
                "expensive scan should run out of credit before answering",
            )
        else:
            check(reference["outputs"] == expected, "linear scan")
            check(damaged_trace["outputs"] == [0] * 4, "impaired scan")
    return {
        "zero": rows[0]["rank"],
        "last_value": rows[-1]["rank"],
        "scan": scan["rank"],
        "impaired_scan": damaged["rank"],
        "original": paths_by_losses(rows, False),
        "deferred": paths_by_losses(rows, True),
    }


def paths_by_losses(rows, deferred):
    # Intrinsic comparison before slot tie-break. The VM always charged the full tariff.
    scores = [order(r)[:3] if deferred and r["rank"][0] == 0 else order(r) for r in rows]
    paths = Counter()
    tied_paths = 0
    for sequence in permutations(range(len(ROWS))):
        mask, losses, tied = 0, 0, True
        for bit in sequence:
            child = mask | (1 << bit)
            losses += scores[child] > scores[mask]
            tied &= scores[child] == scores[mask]
            mask = child
        paths[losses] += 1
        tied_paths += tied
    return {
        "intermediates_beating_zero": sum(s < scores[0] for s in scores[1:-1]),
        "all_steps_tied": tied_paths,
        "paths_by_worse_steps": dict(sorted(paths.items())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    with Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference") as engine:
        for hits in (2, 3):
            results = [measure(engine, r, hits) for r in range(8)]
            print(f"{hits} present queries per trace, eight generation-zero panels")
            for key in results[0]:
                check(all(r[key] == results[0][key] for r in results), f"panel difference in {key}")
                print(f"  {key}  {results[0][key]}")


if __name__ == "__main__":
    main()
