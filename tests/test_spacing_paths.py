"""Checkpoint 26 — Algorithm Discovery. Post hoc checks on the four supplied listings."""

from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import read, sha
from dictionary_engine import Engine, ROOT
from replacement_plan import material
import zero_eval as ze
from zero_write import oracle


def trace(ops):
    ports = [[op, a, v, 1] for op, a, v in ops]
    return dict(ports=ports, answers=oracle(ports)[0], wallet=5120)


def main(exe):
    examples = read(ROOT / "docs/fixtures/spacing-paths-v1.json")["examples"]
    assert [e["island"] for e in examples] == [124, 307, 699, 846]
    cross = [
        trace([(1, 0, 41), (1, b, 17), (0, b, 0), (0, 0, 0), (0, b, 0)])
        for b in range(1, 16)
    ]
    repeats = [
        trace([(1, a, 41), (0, a, 0), (0, a, 0), (1, a, 0), (0, a, 0)])
        for a in range(16)
    ]
    cases = cross + repeats
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as vm:
        for entry in examples:
            i = entry["island"]
            p = entry["nominee"]
            assert sha(material(p)).startswith(entry["nominee_prefix"])
            trials = ze.detailed(vm, p, cases)
            assert all(ze.correct(t, c) for t, c in zip(trials, cases, strict=True))
            # Each trace has three reads and two writes. Check the instruction bill by operation.
            per_read, per_write = {124: (6, 6), 307: (10, 8), 699: (6, 5), 846: (6, 5)}[i]
            assert all(t["op_work"][:2] == [3 * per_read, 2 * per_write] for t in trials)
            earlier = ze.detailed(vm, entry["prior"], cases)
            assert all(t["status"] == "COMPLETE" for t in earlier)
            expected = [17, 17, 17] if i == 307 else [17, 0, 17]
            assert all(t["outputs"] == expected for t in earlier[:len(cross)])
            prior_pass = [ze.correct(t, c) for t, c in zip(earlier[len(cross):], repeats, strict=True)]
            assert prior_pass == [i == 307] + [True] * 15
            print(i, "prior cross-read", expected, "nominee", trials[0]["outputs"])
            if i == 307:
                # Same opcode, address, touches and bill. Store the read payload instead of the old word.
                changed = deepcopy(p)
                assert changed["main"][-1] == ["ST", 1, 7]
                changed["main"][-1] = ["ST", 1, 4]
                altered = ze.detailed(vm, changed, repeats)
                for before, after in zip(trials[len(cross):], altered, strict=True):
                    assert before["outputs"] == [41, 41, 0] and after["outputs"] == [41, 0, 0]
                    assert all(before[k] == after[k] for k in ("status", "touched", "work", "bill"))
                print("307 restore operand changed the second read on 16/16 addresses")


if __name__ == "__main__":
    main(sys.argv[1])
