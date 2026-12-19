"""Checkpoint 29 — Algorithm Discovery. Evaluator-only feasibility, no search inputs."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import read
from dictionary_engine import Engine, ROOT
import zero_eval as ze


def controls():
    # R7 starts at zero. Private words 0 and 1 store the key and payload.
    reference = dict(main=[
        ["IN", 0, 0], ["IN", 1, 1], ["IMM", 2, 1], ["JNZ", 0, 12],
        ["LD", 3, 7], ["SLT", 4, 1, 3], ["SLT", 5, 3, 1], ["ADD", 4, 4, 5],
        ["JNZ", 4, 16], ["LD", 6, 2], ["OUT", 6], ["END"],
        ["IN", 6, 2], ["ST", 7, 1], ["ST", 2, 6], ["END"], ["OUT", 7],
    ], definitions={})
    fixture = read(ROOT / "docs/fixtures/spacing-paths-v1.json")
    prior = next(v["prior"] for v in fixture["examples"] if v["island"] == 307)
    return reference, prior, ze.control_programs()["direct_index"]


def cases(keys):
    for (a, b), reverse, miss, replacement, price in product(
            keys, (False, True), range(4), (0, 83), (1, 64)):
        if reverse:
            a, b = b, a
        ports, answers = [[1, a, 41, price]], [None]
        for j in range(4):
            if j == 2:
                ports.append([1, a, replacement, price])
                answers.append(None)
            ports.append([0, b if j == miss else a, 0, price])
            answers.append(0 if j == miss else (41 if j < 2 else replacement))
        yield dict(ports=ports, answers=answers, wallet=475)


def main(exe):
    control, prior, direct = controls()
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as vm:
        for label, keys in (("addressed", [(0, 1), (14, 15)]),
                            ("opaque", [(16, 32), (65535, 31), (17, 18), (32767, 32768)])):
            panel = list(cases(keys))
            counts = []
            for p in (control, prior, direct):
                trials = ze.detailed(vm, p, panel)
                counts.append(sum(ze.correct(t, c) for t, c in zip(trials, panel, strict=True)))
                if p == direct and label == "opaque":
                    assert all(t["status"] == "FAULT" for t in trials)
            n = len(panel)
            assert counts == [n, n // 4, n if label == "addressed" else 0]
            print(label, n, "keyed / one-word / direct", counts)
    print("Checkpoint 29 — Algorithm Discovery · evaluator controls PASS")


if __name__ == "__main__":
    main(sys.argv[1])
