"""CPU-only checks for repair-v1. No population, challenge scoring or VM calls."""

import sys
from collections import Counter
from itertools import permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from checkpoint9 import Ledger, answers
from checkpoint5_summary import read
from dictionary_engine import ROOT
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


if __name__ == "__main__":
    check_paths()
    check_material()
    check_cases()
    print("PASS repair-v1 paths, budgets, rebasing, frozen inputs and fork symmetry")
