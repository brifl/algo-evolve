"""Check the reported lineages and label counterexample without the archives."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import association as a
import association_selection as task
from checkpoint5_summary import read, sha
from dictionary_engine import Engine, ROOT
from replacement_plan import material
import selection_review as review
import zero_eval as ze


def main(exe):
    r = read(ROOT / "docs/results/checkpoint-29-1/review.json")
    assert (
        r["report_sha256"] == review.REPORT
        and r["origins_sha256"] == task.baseline()["origins_sha256"]
    )
    rate, total = [r["members"][name] for name in task.POLICIES]
    assert [{e["island"] for e in m["winners"]} for m in (rate, total)] == [
        {118, 592, 852, 872, 896},
        {118, 298, 666, 776, 852},
    ]
    misses = rate["opaque_AB"]
    assert len(misses) == 14
    for x, y in zip(misses, total["opaque_AB"], strict=True):
        assert all(x[k] == y[k] for k in ("island", "generation", "slot", "sha256", "probes"))
        assert x["generation"] == x["screen"]["AB"][0]
        assert x["probes"]["query_key"] == x["probes"]["written_key"] == [0, 0]
        p = x["program"]
        assert all(
            ins[0] != "IN" or ins[2] != 1
            for body in (p["main"], *p["definitions"].values())
            for ins in body
        )

    failures = []
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as vm:
        for m in (rate, total):
            event = m["contest_377"]
            assert event["elite"] == 21 and event["terminal_descendants"] == 64
            assert event["winners"] == [[33, 21], [46, 21], [52, 21], [62, 21]]
            assert all(event["same_former_winners"])
            for case in m["winners"] + m["opaque_AB"] + m["terminal_champions"]:
                assert sha(material(case["program"])) == case["sha256"]
            for x in m["winners"]:
                assert x["verified"] and x["joint_C"] and all(x["gates"].values())
                assert x["fault_pairs"]["opaque_only"] == 12
                assert review.label_check(vm, x["program"]) == x["post_hoc_B"]
                for probe in x["post_hoc_B"]:
                    assert probe["status"] == "COMPLETE"
                    if probe["outputs"] != [0, 41, 83, 83]:
                        failures.append((x["island"], probe["key"], probe["outputs"]))
        assert failures == [(298, 0, [0, 41, 83, 0])]
        # Only the query label changes. A key-blind endpoint still emits the live value.
        cases = [
            a.trace(5, [(16, 41), (q, None), (16, None), (16, 83), (16, None), (16, None)])
            for q in (16, 32)
        ]
        for x in misses:
            live, decoy = ze.detailed(vm, x["program"], cases)
            assert ze.correct(live, cases[0]) and not ze.correct(decoy, cases[1])
            assert live["outputs"] == decoy["outputs"] == [41, 41, 83, 83]
    print(task.TITLE, "matched draws, Opaque decoys and label checks PASS")


if __name__ == "__main__":
    main(*sys.argv[1:])
