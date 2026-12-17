"""Fresh engineering keys only. Run as a script to exercise real spawn semantics."""

from contextlib import ExitStack
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import campaign
from campaign_progress import Live, status
import campaign_tuning as tuning
from checkpoint5_summary import GIB, read, save
import tournament_run as run
import verification_pipeline as pipe


def rejects(fn, error=ValueError):
    try:
        fn()
    except error:
        return
    raise AssertionError("accepted failed operation")


def failed_consumer(root, stage, key, seal, label, pending, events):
    events.send("ready")
    assert pending.get(timeout=3) == 0
    while not (root / "fail").exists():
        time.sleep(0.01)
    time.sleep(0.1)
    sys.exit(7)


def stalled_consumer(root, stage, key, seal, label, pending, events):
    events.send("ready")
    time.sleep(10)


def test_shutdown(root):
    for worker in (failed_consumer, stalled_consumer):
        with patch.object(pipe, "verify_worker", worker):
            with pipe.Pipeline(root, "fixture", None) as p:
                p.start({}, "fixture")
                p.submit(0)
                if worker == failed_consumer:
                    p.submit(1)
                    (root / "fail").touch()
                p.stall_s = 1 if worker == failed_consumer else 0.15
                rejects(lambda: p.submit(2))
                assert p.stalls
                rejects(p.publish)
            assert not p.process.is_alive() and not (root / "results").exists()
    with patch.object(pipe, "verify_worker", stalled_consumer):
        try:
            with pipe.Pipeline(root, "fixture", None) as p:
                p.start({}, "fixture")
                raise KeyboardInterrupt
        except KeyboardInterrupt:
            pass
        assert not p.process.is_alive()


def test_selection():
    rows = [
        dict(profile=p, shape="gated", pairs=60, wall_s=s, science_sha256="same")
        for p, s in zip(tuning.ORDER, [11, 10, 10, 11])
    ]
    assert tuning.select(rows)["profile"] == "overlap"
    rows[-1]["wall_s"] = 10.99
    assert tuning.select(rows)["profile"] == "serial"
    assert tuning.select(rows[:3])["profile"] == "serial"
    rows[-1]["science_sha256"] = "wrong"
    rejects(lambda: tuning.select(rows))
    assert pipe.overlap([(0, 2), (3, 4), (6, 9)], [(1, 5), (7, 8)]) == 3


def test_progress(root):
    out = root / "status"
    out.mkdir()
    job = dict(container="mock", seconds=900, deadline=time.time() + 900)
    save(out / "launch.json", job)
    live = Live(out)
    live.begin("study", 30, "overlap", {})
    live.update("selected", 30)
    live.update("challenged", 20)
    live.update("verified", 10)
    assert read(out / "pulse.json")["eta_s"] is None
    live.update("verified", 20)
    data = read(out / "pulse.json")
    assert data["phase"] == "challenge" and data["eta_s"] > 0
    live.update("draining", None)
    live.update("challenged", 30)
    live.update("draining", None)
    live.update("verified", 30)
    assert read(out / "pulse.json")["phase"] == "draining"
    with patch("campaign_progress.container_state", return_value="running"):
        assert status(out, campaign.checksums)["state"] == "running"
        save(out / "progress.json", dict(sampled=time.time() - 30))
        assert status(out, campaign.checksums)["state"] == "stale"
    with patch("campaign_progress.container_state", return_value="exited"):
        assert status(out, campaign.checksums)["state"] == "exited without valid receipt"
    save(out / "status.json", dict(status="complete"))
    report = dict(
        status="complete",
        freeze=dict(launch=job),
        resources=dict(status="complete", elapsed_s=2, host_peak_bytes=1),
        study=dict(pairs=30),
        device=dict(peaks={}),
    )
    real = campaign.publish

    def interrupt(path, payload):
        if path.name == "summary.sha256":
            raise InterruptedError
        real(path, payload)

    with patch.object(campaign, "publish", interrupt):
        rejects(lambda: campaign.issue(out, report, "hidden"), InterruptedError)
    assert not (out / "summary.sha256").exists()
    campaign.issue(out, report, "hidden")
    (out / "progress.json").unlink()
    complete = status(out, campaign.checksums)
    assert complete["state"] == "success" and "hidden" not in str(complete)
    (out / "summary.md").write_text("damage")
    assert status(out, campaign.checksums)["state"] == "invalid receipt"
    save(out / "progress.json", dict(resources=dict(tree_peak_bytes=6 * GIB + 1)))
    with patch("campaign_tuning.Path") as path:
        path.return_value.read_text.return_value = str(GIB)
        rejects(lambda: tuning.headroom(out, dict(host_ceiling_bytes=8 * GIB)))


def test_science(root, exe, backend):
    _, recipe = campaign.configuration("panel-diversity")
    spec = run.manifest(recipe["engineering_seed"], 2, recipe, gated=True)
    assert not run.padded(spec)
    rejects(lambda: run.manifest(recipe["measurement_seed"], 2, recipe, gated=True))
    live = Live(root)
    preset = read(campaign.ROOT / "configs/empty-laptop.json")
    preset["physical"]["batch_cap"] = 8
    save(root / "preset.json", preset)
    baseline = None
    real = run.execute

    def runner(*args, **kwargs):
        return real(*args, backend=backend, **kwargs)

    with ExitStack() as stack:
        stack.enter_context(patch.object(campaign, "EXE", exe))
        stack.enter_context(patch.object(campaign, "RAW", root))
        stack.enter_context(patch.object(run, "execute", runner))
        if backend == "reference":
            stack.enter_context(patch.object(campaign.Devices, "summary", return_value={}))
        for profile in ("serial", "overlap"):
            raw = root / profile
            campaign.execute(raw, spec, "fixture", preset["physical"], profile, live)
            audit = read(raw / "timing.json")["verification"]
            key = tuning.scientific_digest(raw, spec, audit)
            assert baseline in (None, key)
            baseline = key
            assert read(raw / "results/review.json")["selection_perfect_final"] == [1, 0]
            assert read(root / "pulse.json")["verified"] == 2
            assert audit["additional_traces"] < spec["bounds"]["additional_traces"]
        print("checked", backend, baseline)
        # A producer error after submission must leave private results unpublished.
        original = pipe.Pipeline.submit

        def fail(p, index):
            original(p, index)
            raise InterruptedError

        with patch.object(pipe.Pipeline, "submit", fail):
            interrupted = root / "interrupted"
            rejects(
                lambda: campaign.execute(
                    interrupted, spec, "fixture", preset["physical"], "overlap", live
                ),
                InterruptedError,
            )
            assert (interrupted / "challenge-000.gz").exists()
            assert not (interrupted / "results").exists()

    def verifier():
        return run.Verifier(raw, spec, lambda *_: None)

    check = verifier()
    rejects(lambda: check.batch(1))
    rejects(check.finish)
    check.batch(0)
    rejects(lambda: check.batch(0))
    extra = raw / "challenge-001.gz"
    extra.touch()
    rejects(check.finish)
    extra.unlink()
    check.finish()
    path = raw / "challenge-000.gz"
    original = path.read_bytes()
    path.unlink()
    rejects(lambda: verifier().batch(0), FileNotFoundError)
    path.write_bytes(original)
    logs = run.load_block(raw, "challenge", 0)
    run.save_block(raw, "challenge", 0, dict(logs, ids=[0, 0]))
    rejects(lambda: verifier().batch(0))
    logs["original"][0][0][1] = 4097
    run.save_block(raw, "challenge", 0, logs)
    rejects(lambda: verifier().batch(0))
    assert baseline != tuning.scientific_digest(raw, spec, audit)
    path.write_bytes(original)
    binding = read(raw / "challenge.json")
    save(raw / "challenge.json", dict(binding, seal="bad"))
    rejects(verifier)
    save(raw / "challenge.json", binding)
    run.write_archive(raw / "controls.gz", [])
    rejects(verifier)


def test_engineering_only(root):
    with (
        patch.object(campaign, "capture", return_value=""),
        patch.object(campaign, "launch") as launch,
        patch.object(
            sys, "argv", ["campaign.py", "benchmark", "panel-diversity", "--out", str(root)]
        ),
    ):
        campaign.main()
        args = launch.call_args.args[0]
        assert args.mode == "engineering" and args.seconds == 900 and args.out == root
        assert launch.call_args.kwargs["checkpoint"] == 16


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        test_selection()
        test_progress(root)
        test_shutdown(root)
        test_engineering_only(root)
        test_science(root, *sys.argv[1:])
