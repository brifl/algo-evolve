"""Structural and oracle checks for Checkpoint 10. No VM dispatch."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from checkpoint10 import Ledger, MAX64, add, answers
from checkpoint5_summary import read, sha
from dictionary_engine import ROOT, program
from replacement_plan import (
    COUNTS,
    DEVELOPMENT,
    PROPOSALS,
    apply,
    base_programs,
    development,
    generated,
    identities,
    material,
    reads,
)


def structure():
    base = base_programs()[0]
    for b, length in ((14, 18), (56, 20)):
        assert len(base[b]["main"]) == length
        sizes = []
        for n in range(length, length + 3):
            rows = list(generated(n))
            counts = Counter(r[0] for r in rows)
            assert counts == dict(
                IMM=48,
                ADD=512,
                MUL=512,
                SLT=512,
                LD=64,
                ST=64,
                IN=32,
                OUT=8,
                JNZ=8 * (n + 1),
                END=1,
            )
            assert len(rows) == len(set(rows)) and ("JNZ", 7, n) in rows
            assert [k for op, x, k in (r for r in rows if r[0] == "IMM") if x == 0] == [
                0,
                1,
                2,
                3,
                2**32 - 1,
                2**32 - 2,
            ]
            sizes.append(len(rows))
        for d in range(8):
            uses = Counter(r[0] for r in rows if d in reads(r))
            assert uses == dict(ADD=120, MUL=120, SLT=120, LD=8, ST=15, OUT=1, JNZ=length + 3)
        assert COUNTS[b] == (
            length * (sizes[0] + 1) + (length + 1) * sizes[1],
            (length + 1) * 32 * sum(uses.values()),
        )
    p = program(["JNZ", 1, 1], ["JNZ", 2, 2])
    q = apply(p, [("INSERT", 1, ("IN", 3, 1)), ("INSERT", 2, ("JNZ", 3, 4))])
    assert list(map(tuple, q["main"])) == [
        ("JNZ", 1, 3),
        ("IN", 3, 1),
        ("JNZ", 3, 4),
        ("JNZ", 2, 4),
    ]
    restored = apply(q, [("DELETE", 1, ()), ("DELETE", 1, ())])
    assert list(map(list, restored["main"])) == p["main"]
    assert apply(p, [("DELETE", 1, ())])["main"][0][2] == 1


def bounds():
    for cap in (MAX64, PROPOSALS):
        assert add(cap - 1, 1, cap) == cap
        try:
            add(cap, 1, cap)
        except ValueError:
            pass
        else:
            raise AssertionError("cap")
    ledger = Ledger(None, None)
    ledger.traces = DEVELOPMENT - 1
    try:
        ledger.evaluate([{}], [{}, {}])
    except ValueError:
        assert ledger.dispatched == 0 and ledger.traces == DEVELOPMENT - 1
    else:
        raise AssertionError("development reserve")


def check_oracle(cases):
    for c in cases:
        live, expected = {}, []
        for op, k, v, _ in c["ports"]:
            if op == 1:
                live[k] = v + 1
            elif op == 2:
                live.pop(k, None)
            else:
                expected.append(live.get(k, 0))
        assert expected == answers(c)
    for keep, update in zip(cases, cases[1:]):
        if keep.get("group") in ("keep", "long_keep"):
            diff = [(a, b) for a, b in zip(keep["ports"], update["ports"], strict=True) if a != b]
            ((a, b),) = diff
            assert a[0] == b[0] == 1 and a[2:] == b[2:] and b[1] == keep["ports"][0][1]
            assert keep["wallet"] == update["wallet"]


def check_selection(lock):
    """Rebuild successful pairs from their final positions, without using apply()."""
    base = base_programs()[0]
    assert lock["proposals"] == sum(sum(v) for v in COUNTS.values()) <= PROPOSALS
    assert lock["traces"] <= DEVELOPMENT
    for key, info in lock["families"].items():
        b, family = key.split("/")
        c = info["counts"]
        assert c["attempts"] == sum(c[k] for k in ("unique", "invalid", "noops", "aliases"))
        assert sum(info["gate"][k] for k in ("COMPLETE", "FAULT", "FRAME_LIMIT")) == 2 * c["unique"]
        assert c["passes"] == len(info["passers"])
        pick = lock["witnesses"][key]
        if family == "single":
            assert not info["passers"] and pick is None
            continue
        best = min(info["passers"], key=lambda x: (x["bill"], x["bytes"], x["sha256"]))
        assert all(pick[k] == v for k, v in best.items())
        p = base[int(b)]
        for v in info["passers"]:
            (a, i, r), (z, j, s) = v["edits"]
            assert a == z == "INSERT" and j == i + 1 and r[0] == "IN" and r[1] in reads(s)
            assert tuple(s) in set(generated(len(p["main"]) + 2))
            old = [
                [op[0], op[1], op[2] + 2] if op[0] == "JNZ" and op[2] >= i else op
                for op in p["main"]
            ]
            rebuilt = dict(p, main=old[:i] + [r, s] + old[i:])
            assert sha(material(rebuilt)) == v["sha256"] and len(material(rebuilt)) == v["bytes"]
            if v == best:
                assert rebuilt == pick["program"]
    print("PASS independent edit replay and cost/bytes/hash selection")


if __name__ == "__main__":
    assert identities() == read(ROOT / "docs/fixtures/replacement-v1.json")
    structure()
    bounds()
    panel = development()
    assert len(panel) == 396 and [answers(c) for c in panel[:2]] == [[8, 0, 8, 0], [43, 0, 43, 0]]
    check_oracle(panel)
    if len(sys.argv) == 2:
        check_selection(read(Path(sys.argv[1]) / "selection.json"))
    print("PASS instruction sets, consumer aliases, branch targets, bounds and development oracle")
