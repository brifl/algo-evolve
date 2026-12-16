"""Structural and oracle checks for Checkpoint 10. No VM dispatch."""

from collections import Counter
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from checkpoint10 import Ledger, MAX64, add, answers
from checkpoint5_summary import canonical, read, sha
from dictionary_engine import ROOT, program
from replacement_plan import (
    COUNTS,
    DEVELOPMENT,
    FRESH,
    FRESH_IDS,
    PROPOSALS,
    apply,
    base_programs,
    cases,
    development,
    generated,
    identities,
    material,
    reads,
)
from replacement_review import LOCK, RESULTS, challenge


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


def predict(name, ports):
    """Post-study model of the two readers, their interventions and branch costs."""
    block, variant = name.split("/")
    pair = variant.startswith("pair")
    added = 2 if pair else int(variant.endswith("_only"))
    guard = not variant.endswith("disabled")
    memory = [0] * 16
    outputs, writes = [], []
    work, touched = 0, 0
    for op, k, v, _ in ports:
        old = memory[0]
        key = memory[2 if block == "14" else 1]
        match = k == key
        if op == 0:
            outputs.append(old if match else 0)
        if block == "14":
            # Two comparisons may skip the new rows and the load. Every
            # frame writes a key and value, even a GET.
            work += 15 if key < k else 17 if k < key else 18 + added
            redirect = int(guard and old != 0)
            if match and (pair or variant == "consumer_only"):
                source = op if pair else key
                redirect = int(source < redirect)
            touched |= 5 | (5 << redirect)
            memory[redirect], memory[2 + redirect] = v + op, k
        else:
            # A matching non-GET with both edits jumps directly to ADD.
            touched = 3
            work += 8 if key < k else 10
            work += added if match else 0
            bypass = match and pair and op != 0
            if bypass:
                work += 5
            else:
                work += int(match) + 2 + 6 * int(not guard or old == 0)
            if bypass or not guard or old == 0:
                memory[0], memory[1] = v + op, k
        if op == 1:
            writes.append(memory.copy())
    return outputs, writes[:4], work, touched


def check_saved(folder):
    seal = read(LOCK)
    assert seal == read(folder / "selection.json")
    names = {}
    report = read(folder / "challenge.json")
    for name, result in report["results"].items():
        names[result["sha256"]] = name
    fresh = [c for i in FRESH_IDS for c in cases(FRESH, i)]
    check_oracle(fresh)
    compared = Counter()

    class Audit(Ledger):
        def evaluate(self, programs, panel, tag=None):
            rows = super().evaluate(programs, panel, tag)
            if "id" in panel[0]:
                for row in rows:
                    name = names[row["sha256"]]
                    for j, (c, t) in enumerate(zip(panel, row["trials"], strict=True)):
                        outputs, writes, work, touched = predict(name, c["ports"])
                        assert t["status"] == "COMPLETE" and t["outputs"] == outputs
                        assert t["after_put"] == (writes if j >= 12 else [])
                        assert t["work"] == work and t["touched"] == touched
                        assert t["bill"] == work + touched.bit_count() * c["ports"][0][3]
                        compared[name] += 1
            return rows

    ledger = Audit(folder, None)
    replay = challenge(ledger, seal)
    assert canonical(replay) == canonical(report)
    assert ledger.dispatched == 0 and compared == Counter(dict.fromkeys(names.values(), 5376))
    if (RESULTS / "challenge.json").exists():
        assert report == read(RESULTS / "challenge.json")
    print(
        "PASS branch models, outputs, recorded memory and tariffs on",
        sum(compared.values()),
        "traces",
    )
    # Sum actual VM responses once, excluding reuse for rank and controls.
    counts = Counter()
    for i in range(ledger.calls):
        _, rows = json.loads(gzip.decompress(ledger.file(i).read_bytes()))
        for row in rows:
            for trial in row["trials"]:
                counts[trial["status"]] += 1
                counts["work"] += trial["work"]
                counts["bill"] += trial["bill"]
    assert counts == Counter(
        COMPLETE=1251139, FAULT=105099, FRAME_LIMIT=69637, work=141066304, bill=151630572
    )
    assert report["traces"] == counts["COMPLETE"] + counts["FAULT"] + counts["FRAME_LIMIT"]
    short = report["results"]["14/consumer_only"]
    first = ledger.lookup("gate", short["sha256"])
    assert [t["outputs"] for t in first] == [[8, 0, 0, 0], [43, 0, 0, 0]]
    assert short["fork"]["changes"] == [1, 1] and short["one"]["changes"] == [-1, 1]
    print("PASS physical trace count and charges", counts)


if __name__ == "__main__":
    assert identities() == read(ROOT / "docs/fixtures/replacement-v1.json")
    structure()
    bounds()
    panel = development()
    assert len(panel) == 396 and [answers(c) for c in panel[:2]] == [[8, 0, 8, 0], [43, 0, 43, 0]]
    check_oracle(panel)
    if len(sys.argv) == 2:
        check_selection(read(Path(sys.argv[1]) / "selection.json"))
        if (Path(sys.argv[1]) / "challenge.json").exists():
            check_saved(Path(sys.argv[1]))
    print("PASS instruction sets, consumer aliases, branch targets, bounds and development oracle")
