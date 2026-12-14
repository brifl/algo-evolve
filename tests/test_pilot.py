"""Reference against a separate, split process across the first stage transition."""

from collections import Counter
from pathlib import Path
import sys
import tempfile
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import read, save
from dictionary_engine import Engine, ROOT
from dictionary_run import manifest, run_arm, history, replay, ARMS, transfer
from dictionary_summary import analyze_pair, classify, observe, paired
from dictionary_cases import diagnostic, panel_id
from dictionary_report import CAP, summarize

exe, backend = sys.argv[1:3]

if len(sys.argv) > 3:
    folder, arm, kind = sys.argv[3:]
    with Engine(exe, ROOT / "configs/empty-desktop.json", backend) as engine:
        result = run_arm(
            engine,
            Path(folder),
            manifest("engineering", arm),
            2 if kind == "pause" else 1,
            7 if kind == "pause" else 3,
            2 if kind == "pause" else None,
            kind == "resume",
        )
        assert result["generations"] == (2 if kind == "pause" else 5)
    sys.exit(0)


def decisions(folder):
    for g in history(folder):
        for w in g["worlds"]:
            yield w["bank"], w["winner"], w["selection_hash"]
            for s in w["slots"]:
                yield s["rank"], s["trials"][:12]
            for c in w.get("children", []):
                yield c["receipt"], c["sha256"]


def endpoints():
    panel = diagnostic(606, 101)["cases"]
    ideal = [
        dict(
            outputs=c["answers"][4:],
            status="COMPLETE",
            present=2,
            absent=2,
            bill=20,
            after_put=[[i] * 16 for _ in range(4)],
        )
        for i, c in enumerate(panel)
    ]
    zero = [dict(t, outputs=[0] * 4, present=0) for t in ideal]
    receipt = dict(u7=1, fallback=False, structural=True, result="APPLIED")

    def score(a, b):
        return classify(
            receipt,
            dict(sha256="a", trials=a * 4),
            dict(sha256="b", trials=b * 4),
            observe(a, panel, Counter()),
            observe(b, panel, Counter()),
        )

    pt = observe(ideal, panel, Counter())
    assert all(
        pt[key] for key in ("key_correct", "value_correct", "binding", "key_store", "value_store")
    )
    assert score(zero, ideal)["improved"] == 1
    cheap = score(zero, [dict(t, bill=10) for t in zero])
    assert cheap["savings"] and not cheap["perfect_savings"] and not cheap["improved"]
    assert score(ideal, [dict(t, bill=10) for t in ideal])["perfect_savings"]
    stopped = [
        dict(t, status="FAULT", outputs=[None] * 4, present=0, absent=0, after_put=[])
        for t in ideal
    ]
    assert observe(stopped, panel, Counter())["key_store"] is None
    assert not score(stopped, ideal)["improved"] and score(stopped, ideal)["completion_gain"]
    assert CAP == 2168848384


endpoints()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)

    def step(folder, arm, kind):
        subprocess.run([sys.executable, __file__, exe, backend, folder, arm, kind], check=True)

    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as cpu:
        for arm in ARMS:
            spec = manifest("engineering", arm)
            ref, split, blind = root / "ref" / arm, root / arm, root / "blind" / arm
            result = run_arm(cpu, ref, spec, 1)
            step(split, arm, "pause")
            step(split, arm, "resume")
            assert read(ref / "latest.json") == read(split / "latest.json")
            assert list(history(split)) == list(history(ref))
            step(split, arm, "resume")
            assert read(ref / "latest.json") == read(split / "latest.json")
            run_arm(cpu, blind, spec, 1, diagnostics=False)
            assert list(decisions(blind)) == list(decisions(ref))
            for q in (0, 12):
                assert replay(cpu, split, 101, 2, 2, q)["frames"]
            print("PASS", backend, arm, result["history"])
        a, b = [list(history(root / k)) for k in ARMS]
        for x, y in zip(a, b, strict=True):
            for lft, rgt in zip(x["worlds"], y["worlds"], strict=True):
                if not x["generation"]:
                    assert lft["bank"] == rgt["bank"]
                assert (
                    lft["selection_hash"] == rgt["selection_hash"]
                    and lft["probe_hash"] == rgt["probe_hash"]
                )
                for c, d in zip(lft.get("children", []), rgt.get("children", []), strict=True):
                    assert all(c["receipt"][k] == d["receipt"][k] for k in ("pair", "u7"))
        transfer(cpu, root)
        report = analyze_pair(root, "engineering")
        assert all(x["totals"]["attempts"] == 84 for x in report["arms"].values())
        null = report["arms"]["baseline"]["replicates"]
        assert paired(null, null)["ties"] == 3 and not paired(null, null)["se"]

        def fail():
            try:
                analyze_pair(root, "engineering")
            except (ValueError, FileNotFoundError):
                return
            raise AssertionError("broken evidence accepted")

        frontier = root / "eligible/latest.json"
        saved = read(frontier)
        save(frontier, dict(saved, records=saved["records"][:-1]))
        fail()
        save(frontier, saved)
        saved["records"][0] = "0" * 64
        save(frontier, saved)
        fail()
        job = dict(mode="smoke", revision="test")
        save(root / "launch.json", job)
        assert summarize(root)["status"] == "incomplete"
        save(
            root / "status.json",
            dict(status="complete", elapsed_s=1, launch_sha256=panel_id(job), raw={}),
        )
        assert summarize(root)["error"] == "raw evidence checksum"
