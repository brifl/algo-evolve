"""Post-hoc Checkpoint 9 CPU replay. Only development cases and explicit edits to keys."""

import argparse
from collections import Counter
from itertools import permutations
from pathlib import Path

from checkpoint5_summary import canonical, check
from dictionary_cases import STAGES, trace, training
from dictionary_engine import Engine, ROOT, order
from repair_paths import bits, layout, success
from repair_plan import FULL, STORE, origins, selection

SHORT = {14: 4071, 56: 1339}
NO_OP_INPUT = FULL ^ (1 << 9)  # Block 56 without edit I. Uses the comparison as increment.


def evaluate(engine, block, bank, panel):
    programs = list(bank.values())
    rows = []
    for i in range(0, len(programs), 64):
        world = dict(id=block, programs=programs[i : i + 64], panel=panel)
        result = engine.evaluate([world], policy="P", slice=7, breed=False)
        rows.extend(result["worlds"][0])
    check(all(row["rank"][2] == 12 for row in rows), "incomplete evaluation")
    return dict(zip(bank, rows, strict=True))


def change_key(case, zero):
    ports = case["ports"]
    live, deleted = ports[0][1], ports[1][1]
    (missing,) = {k for op, k, _, _ in ports if op == 0 and k not in (live, deleted)}
    check(0 not in (live, deleted, missing), "unexpected zero key")
    change = {live: 0} if zero else {live: missing, missing: live}
    ops = [[op, change.get(k, k), v] for op, k, v, _ in ports]
    changed = trace(ops, ports[0][3], case["wallet"])
    check(changed["answers"] == case["answers"], "oracle changed")
    return changed


def routes(rows, start, delay_cost):
    # Same scored trials. Vary only the final two rank fields for imperfect service.
    def rank(mask):
        score = order(rows[mask], deferred=True)
        return score[:3] + (0, 0) if delay_cost and not success(rows[mask]) else score

    count = 0
    for edits in permutations(bits(FULL ^ start)):
        mask = start
        for bit in edits:
            if rank(mask | bit) > rank(mask):
                break
            mask |= bit
        else:
            count += 1
    return count


def compare_panels(engine, pair):
    block = pair["child"]["id"][0]
    base = selection(pair["child"])
    swap = base[:6] + [change_key(t, False) for t in base[6:]]
    edge = [change_key(t, True) for t in base[:6]] + swap[6:]
    # Score each distinct protected genome with the observed store once per panel.
    bank, aliases = {}, {}
    for mask in range(STORE, FULL + 1, 2):
        program, _ = layout(pair, True, mask)
        key = canonical(program)
        bank[key] = program
        aliases[mask] = key
    short = SHORT[block]
    report = []
    for name, panel in (("birth", base), ("swap", swap), ("zero+swap", edge)):
        results = evaluate(engine, block, bank, panel)
        rows = {m: results[k] for m, k in aliases.items()}
        passing = [m for m, r in rows.items() if success(r)]
        best = min(rows, key=lambda m: order(rows[m], deferred=True))
        paths = [routes(rows, short, delay) for delay in (False, True)]
        print(block, name, "perfect masks", passing, "best", best, "nondeclining", paths)
        check(FULL in passing and success(rows[best]), "missing full repair")
        if block == 56 and name == "zero+swap":
            tests = rows[NO_OP_INPUT]["trials"][:6]
            check(all(t["present"] == 0 and t["absent"] == 2 for t in tests), "zero key")
        report.append((len(passing), best, *paths))
    expected = {
        14: [(4, 4071, 0, 0), (1, FULL, 0, 2), (1, FULL, 0, 2)],
        56: [(18, 1339, 0, 0), (2, NO_OP_INPUT, 0, 0), (1, FULL, 28, 56)],
    }
    check(report == expected[block], "role or rank comparison changed")


def replay_schedule(engine, pairs):
    bank = {}
    for pair in pairs:
        b = pair["child"]["id"][0]
        masks = (SHORT[b], FULL) if b == 14 else (SHORT[b], NO_OP_INPUT, FULL)
        for m in masks:
            bank[b, m] = layout(pair, True, m)[0]
    wins = Counter()
    keys = []
    for g, load in enumerate(STAGES):
        if load != 1:
            continue
        for r in range(64):
            panel = training(8, r, g, 1)["cases"]
            keys.append(panel[0]["ports"][0][1])
            rows = evaluate(engine, r, bank, panel)
            for (b, m), row in rows.items():
                full = rows[b, FULL]
                check(success(full), "full reader failed")
                if m == FULL:
                    continue
                wins[m] += order(row, True) < order(full, True)
                if m == NO_OP_INPUT:
                    for t, ref in zip(row["trials"], full["trials"], strict=True):
                        check(t["outputs"] == ref["outputs"], "different output")
                        check(t["bill"] + 1 == ref["bill"], "expected one credit saved")
    print(len(keys), "panels,", len(set(keys)), "distinct live keys, wins over full", dict(wins))
    check(len(keys) == 896 and len(set(keys)) == 891 and 0 not in keys, "one-key schedule")
    check(wins == {4071: 288, 1339: 64, NO_OP_INPUT: 896}, "schedule results")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    pairs = origins()
    with Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference") as engine:
        for pair in pairs:
            compare_panels(engine, pair)
        replay_schedule(engine, pairs)
