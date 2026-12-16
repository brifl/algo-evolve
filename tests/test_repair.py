"""CPU-only checks for repair-v1. Optionally audit local evidence without VM calls."""

import sys
from collections import Counter
from itertools import permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from checkpoint9 import Ledger, answers, run
from checkpoint5_summary import canonical, read
from dictionary_engine import ROOT, order
from repair_paths import apply, layout, paths
from repair_plan import FULL, MAX_TRACES, STORE, challenges, identities, origins


def check_paths():
    # Four bits. Either S+A or A+B+C is sufficient. The S-only state ties
    # despite expense. Going through B alone loses service.
    rows = []
    for m in range(16):
        good = m & 3 == 3 or m & 14 == 14
        score = [24, 48, 12] if good else [0, 0 if m == 4 else 24, 12]
        rows.append(dict(rank=score + [m + 1, 12]))
    for start, ceiling in ((0, 15), (1, 15), (0, 14)):
        actual = paths(rows, start, ceiling)
        first, safe = set(), set()
        for seq in permutations(b for b in (1, 2, 4, 8) if (ceiling ^ start) & b):
            m = start
            for j, bit in enumerate(seq):
                m |= bit
                if rows[m]["rank"][0] == 24:
                    first.add(seq[: j + 1])
                    if start or seq[0] != 4:
                        safe.add(seq[: j + 1])
                    break
        assert actual["first_by_steps"] == Counter(map(len, first))
        assert actual["nonworsening_by_steps"] == Counter(map(len, safe))
        assert (
            actual["shortest"]["path"]
            == {(0, 15): "SA", (1, 15): "A", (0, 14): "ABC"}[start, ceiling]
        )
    # If every first step worsens service, the cheapest successful path
    # still has one decline and the best nonworsening fallback stays put.
    rows[1] = rows[2] = rows[4]
    result = paths(rows, 0, 3)
    assert result["shortest"]["declines"] == 1
    assert not result["nonworsening"]["success"] and result["nonworsening"]["mask"] == 0


def check_material():
    for pair in origins():
        p = pair["parent"]["material"]
        assert layout(pair, True, 0)[0] == p
        assert layout(pair, True, STORE)[0] == pair["child"]["material"]
        r = pair["receipt"]
        assert apply(p, r["pos"], r["row"], r["kind"] == "REPLACE") == pair["child"]["material"]
    pair = origins()[1]
    for guard in (True, False):
        rows = layout(pair, guard, FULL)[0]["main"]
        assert rows[7] == rows[9] == ["JNZ", 6, 11]
        assert rows[11] == ["JNZ", 4 if guard else 2, 18] and rows[18] == ["END"]
        assert rows[12] == ["JNZ", 2, 1]
        assert rows[15:18] == [["ST", 1, 7], ["IN", 0, 1], ["ST", 3, 0]]
    ledger = Ledger(None, None)
    ledger.traces = MAX_TRACES
    try:
        ledger.evaluate(14, [p], [{}])
    except ValueError as err:
        assert "trace cap" in str(err) and ledger.dispatched == 0
    else:
        raise AssertionError("budget overrun")


def check_cases():
    assert identities() == read(ROOT / "docs/fixtures/repair-v1.json")
    one = [c for group, c in challenges() if group == "one"]
    assert len(one) == 6912
    assert answers(one[0]) == [1, 0, 0] and answers(one[72]) == [65536, 0, 0]
    for i in range(0, len(one), 12):
        for a, b in zip(one[i : i + 6], one[i + 6 : i + 12], strict=True):
            assert a["ports"][:-3] == b["ports"][:-3]
            assert a["ports"][-3:] == b["ports"][-3:][::-1]
            assert answers(a) == answers(b)[::-1]
            assert answers(a).count(0) == 2 and a["wallet"] == b["wallet"]


def predict(block, guard, mask, ports):
    """Post-study explanations of the selected programs, independent of the VM."""
    key = word = 0
    outputs = []
    for op, k, v, _ in ports:
        if mask in (0, 1) or not mask & STORE:
            match = False
        elif mask == FULL:
            match = k == key
        elif block == 14:
            assert mask == 4071
            match = k >= key
        else:
            assert mask == 1339
            match = k <= word
        if op == 0:
            outputs.append(word if match else 0)
        if not guard or not word:
            increment = int(word < k) if block == 56 and mask == 1339 else op
            key, word = k, v + increment
    return outputs


def check_saved(folder):
    study = read(ROOT / "docs/results/checkpoint-9/study.json")
    assert study == read(folder / "study.json")
    names, dev, compared, charges = {}, {}, Counter(), Counter()
    for b, r in study["blocks"].items():
        for name in r["challenges"]:
            condition, mask = name.split("/")
            digest = r[condition]["witness_steps"][mask]["sha256"]
            names[int(b), digest] = (condition == "protected", int(mask))

    class Audit(Ledger):
        def evaluate(self, block, programs, panel):
            rows = super().evaluate(block, programs, panel)
            for p, row in zip(programs, rows, strict=True):
                for t in row["trials"]:
                    charges.update(work=t["work"], bill=t["bill"])
                    charges[t["status"]] += 1
                if "id" not in panel[0]:
                    dev[canonical(p)] = order(row, deferred=True)
                    continue
                key = block, row["sha256"]
                guard, mask = names[key]
                for case, t in zip(panel, row["trials"], strict=True):
                    assert t["status"] == "COMPLETE"
                    assert predict(block, guard, mask, case["ports"]) == t["outputs"]
                    compared[key] += 1
            return rows

    ledger = Audit(folder, None)
    run(ledger, "all")
    assert ledger.dispatched == 0 and compared == Counter(dict.fromkeys(names, 7584))
    assert charges == Counter(work=22484420, bill=40295747, COMPLETE=354176, CREDIT_LIMIT=8)
    for pair in origins():
        # Check the supplied order S,A,...,K and every step away from the shortcut.
        def score(m):
            return dev[canonical(layout(pair, True, m)[0])]

        path = [score((1 << j) - 1) for j in range(13)]
        assert len(set(path[:-1])) == 1 and path[-1] < path[0]
        summary = study["blocks"][str(pair["child"]["id"][0])]["protected"]
        short = summary["child"]["shortest"]["mask"]
        assert score(short) < path[-1]
        for j in range(12):
            if not short & (1 << j):
                assert score(short) < score(short | (1 << j))
    print(
        "PASS full paths, shortcut costs and output predictions on",
        sum(compared.values()),
        "traces",
    )


if __name__ == "__main__":
    check_paths()
    check_material()
    check_cases()
    print("PASS repair-v1 paths, budgets, rebasing, frozen inputs and fork symmetry")
    if len(sys.argv) == 2:
        check_saved(Path(sys.argv[1]))
