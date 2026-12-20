"""Cross-check the reported failure modes on two hand-traced requests per program."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import association as a
from checkpoint5_summary import read, sha
from dictionary_engine import Engine, ROOT
from replacement_plan import material
import zero_eval as ze


def check_example(vm, case, keys, expected):
    program = case["program"]
    assert sha(material(program)) == case["sha256"]
    key, other = keys
    # A decoy followed by a live read, then two reads after replacement.
    cases = [
        a.trace(0, [(key, 41), (other, None), (key, None), (key, value), (key, None), (key, None)])
        for value in (83, 0)
    ]
    assert [t["answers"] for t in cases] == [
        [None, 0, 41, None, 83, 83],
        [None, 0, 41, None, 0, 0],
    ]
    trials = ze.detailed(vm, program, cases)
    assert all(t["status"] == "COMPLETE" for t in trials)
    assert [t["outputs"] for t in trials] == expected


def main(exe):
    review = read(ROOT / "docs/results/checkpoint-29/review.json")
    assert review["pins"]["science"]["design"] == a.KEY
    data = review["diagnostic"]
    near = data["near_misses"]
    hits = data["perfect_panels"]
    assert len(hits) == review["search"]["totals"]["perfect"] == 10
    assert all(x["island"] % 2 == 0 and not x["mixed"] for x in hits)
    sampled = [x for x in hits if "program" in x]
    assert [(x["island"], x["generation"], x["slot"]) for x in sampled] == [
        (764, 3392, 20),
        (764, 3392, 50),
    ]
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as vm:
        check_example(vm, near["377"], (16, 32), [[41, 41, 83, 83], [41, 41, 0, 0]])
        for i in ("620", "750"):
            check_example(vm, near[i], (4, 5), [[0, 41, 83, 0], [0, 41, 0, 0]])
        for item in sampled:
            check_example(vm, item, (4, 5), [[0, 41, 83, 83], [0, 41, 41, 41]])

        contest = data["contest"]
        assert (contest["island"], contest["generation"], contest["slot"]) == (377, 1984, 21)
        assert contest["slot"] == near["377"]["slot"] and not contest["offspring"]
        assert len(contest["contests"]) == 4
        panel = a.panel(a.SEEDS["search"], 188, 1, 1984)
        programs = [near["377"]["program"]] + [d["winner"]["program"] for d in contest["contests"]]
        world = dict(id=0, programs=programs, panel=panel)
        first, *others = vm.evaluate([world], breed=False)["worlds"][0]
        p, z, complete, cost, size, _ = contest["score"]
        assert first["rank"] == [min(p, z), p + z, complete, cost, size] == [10, 46, 12, 1326, 64]
        for draw, result in zip(contest["contests"], others, strict=True):
            winner = draw["winner"]
            assert contest["slot"] in draw["draw"] and winner["slot"] in draw["draw"]
            assert draw["score"][:4] == [29, 11, 12, 702]
            assert result["rank"] == [11, 40, 12, 702, draw["score"][4]]
            check_example(vm, winner, (16, 32), [[41, 0, 83, 0], [41, 0, 0, 0]])
    print("Checkpoint 29 — Algorithm Discovery · near misses, perfect slots and winners PASS")


if __name__ == "__main__":
    main(sys.argv[1])
