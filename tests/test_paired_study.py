"""No measured simulation. Check design, engineering pipeline and large synthetic reduction."""

from copy import deepcopy
import gzip
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import campaign
from checkpoint5 import launch
from checkpoint5_summary import canonical, read, save, sha
from dictionary_engine import ROOT
import experiment
import paired_results as report
from paired_protocol import validate
from tournament import panels, worlds
import tournament_run as run

exe, backend = sys.argv[1:]
config, recipe = campaign.configuration("panel-diversity")
seed = recipe["engineering_seed"]
n = recipe["target_pairs"]
bounds = run.limits(n, maximum=n)
assert n == 32000 and config["seconds"] == 21600
assert experiment.plan(recipe)["proposals"] == 60480000


def rejects(fn, *args):
    try:
        fn(*args)
    except (ValueError, OSError):
        return
    raise AssertionError("invalid input accepted")


for b in range(16):
    original = panels(seed, b)
    repeat, spread = panels(seed, b, recipe)
    assert repeat == original
    for j in range(0, 12, 2):
        assert sorted(canonical(p[j : j + 2]) for p in repeat) == sorted(
            canonical(p[j : j + 2]) for p in spread
        )
    for g, bank in enumerate(spread):
        assert bank[:2] == repeat[g][:2] and len(bank) == 12
        assert sum((b + g + s) % 16 < 8 for s in recipe["arms"][1]["offsets"]) == 3
        assert any(t["ports"][0][2] != 0 and t["ports"][1][2] == 0 for t in bank[1::2])
for change in (
    {"width": 2},
    {"width": 3},
    {"offsets": [0] * 6},
    {"offsets": [0, 1, 2, 3, 4, 16]},
    {"offsets": [1] * 6},
    {"name": "Repeat"},
):
    bad = deepcopy(recipe)
    bad["arms"][1].update(change)
    rejects(validate, bad)
rejects(run.manifest, seed, 1, {})
rejects(run.manifest, recipe["measurement_seed"], 2, recipe)
rejects(run.manifest, seed + 1, 2, recipe)
widths = deepcopy(recipe)
widths["arms"][0]["width"] = 2
widths["arms"][1]["offsets"] = [0] * 6
validate(widths)
bank = run.founders()
assert list(worlds(bank, seed, 0, panels(seed, 0))) == list(
    worlds(bank, seed, 0, panels(seed, 0, widths), widths)
)

archive = ROOT / "docs/results/checkpoint-14"
old = report.reduce_pairs(archive)
assert old["confirmed"] == dict(first=[9, 46], final=[8, 36], either=[9, 47])
assert old["first_only"] == [1, 11] and old["comparison"]["favors"] == "right"
assert report.reduce_pairs(archive, "lost", 3)["matched"] == 12
cal = read(archive / "calibration.json")
projection = campaign.estimate(cal["timing"], cal["gpu_seconds"], bounds)
assert 3600 < projection["required_s"] < config["seconds"]
rejects(campaign.admit, projection, projection["required_s"])
campaign.admit(projection, config["seconds"])
cal["timing"]["verification"]["additional_traces"] -= 1
rejects(campaign.estimate, cal["timing"], cal["gpu_seconds"], bounds)
rejects(launch, type("Args", (), dict(seconds=3601))())
device = campaign.Devices(BytesIO(), cal["physical"], bounds)
p = dict(
    cal["device"]["peaks"],
    batch=20,
    requested_replicates=20,
    build_nvcc="test",
    allocation_retries=0,
    upload_bytes=1,
    download_bytes=2,
    blocking_copy_ns=0,
    measurement=dict(compute_and_breed_ns=7),
)
for _ in range(bounds["batches"]):
    device(p)
rejects(device.summary)
device(p)
assert device.summary()["gpu_seconds"] == dict(selection=3200 * 7 / 1e9, challenge=7 / 1e9)
rejects(device, dict(p, allocation_retries=1))

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    f = root / "pairs.csv.gz"
    arms = ["Repeat", "Spread"]
    header = ",".join(report.fields(arms)) + "\n"

    def fixture(data, count):
        f.write_bytes(gzip.compress((header + data).encode()))
        save(
            root / "study.json",
            dict(
                schema=report.SCHEMA,
                status="complete",
                scope="synthetic",
                primary="final",
                pairs=count,
                arms=arms,
                file=f.name,
                sha256=report.digest(f),
            ),
        )

    fixture("".join(f"{i},1,0,0,1\n" if i % 100 == 0 else f"{i},0,0,0,0\n" for i in range(n)), n)
    result = report.reduce_pairs(root)
    assert result["comparison"]["right_only"] == 320 and result["comparison"]["favors"] == "right"
    assert result["confirmed"]["either"] == [320, 320]
    assert len(report.brief(result).encode()) < 2048
    cases = report.reduce_pairs(root, "lost", 2)
    assert cases["matched"] == 320 and [r["block"] for r in cases["examples"]] == [0, 100]
    # Exercise successful and damaged receipts at full size with synthetic outcomes.
    mock = root / "synthetic"
    folder = mock / "raw/study"
    results = folder / "results"
    results.mkdir(parents=True)
    spec = dict(recipe=recipe, seed=recipe["measurement_seed"], bounds=bounds)
    key = sha(canonical(spec))
    meta = read(root / "study.json")
    meta.update(
        manifest_sha256=key,
        recipe_sha256=config["recipe_sha256"],
        totals={
            a: dict(
                perfect_final=0,
                working_prior_failed_final=0,
                selection_work=5,
                selection_bill=6,
                selection_completed=7,
                operation=0,
                payload=0,
                correction=0,
                shortcut_panels=0,
                exposed=0,
            )
            for a in arms
        },
    )
    (results / f.name).write_bytes(f.read_bytes())
    save(results / "study.json", meta)
    save(results / "review.json", report.reduce_pairs(results))
    job = dict(
        campaign=recipe["name"],
        revision="test",
        image_id=config["image_id"],
        seconds=config["seconds"],
        mode="experiment",
        machine="desktop",
    )
    save(mock / "launch.json", job)
    save(
        mock / "status.json",
        dict(
            status="complete",
            launch_sha256=sha(canonical(job)),
            raw=dict(bytes=1, sha256="fixture"),
            elapsed_s=2,
        ),
    )
    pin = dict(launch=job, input_sha256="test", binary_sha256="test")
    save(
        mock / "raw/identity.json", dict(**pin, gpu="synthetic", driver="test", tests=29, setup_s=1)
    )
    save(mock / "raw/freeze.json", dict(**pin, manifest_sha256=key, campaign=config))
    save(folder / "manifest.json", spec)
    save(folder / "device.json", device.summary())
    durations = [dict(seconds=1)] * bounds["batches"]
    save(
        folder / "timing.json",
        dict(
            selection=durations,
            challenge=durations,
            verification=dict(
                per_batch=[1] * len(durations), selection_work=10, selection_bill=12, verify_s=1
            ),
        ),
    )
    rejects(campaign.receipt, mock)
    assert campaign.finalize(mock)["status"] == "complete"
    assert "32,000" in campaign.receipt(mock)
    (mock / "summary.md").write_text("corrupt")
    rejects(campaign.receipt, mock)
    with f.open("ab") as corrupt:
        corrupt.write(b"!")
    rejects(report.reduce_pairs, root)
    for bad in ("", "0,0,1,1,0\n", "0,0,1,1,0\n0,0,1,1,0\n", "0,2,0,1,0\n1,0,0,0,1\n"):
        fixture(bad, 2)
        rejects(report.reduce_pairs, root)

    raw = root / "raw"
    raw.mkdir()
    spec = run.manifest(seed, 2, recipe)
    out = root / "results"
    rejects(lambda: experiment.export(spec, out, lambda emit: None, scope="partial"))
    assert not out.exists()

    def consume(emit):
        run.execute(
            raw, exe, ROOT / "configs/empty-desktop.json", spec, 2, backend=backend, emit=emit
        )

    r = experiment.export(spec, out, consume, scope="engineering")
    assert not (raw / "counts.gz").exists() and r["pairs"] == 2
    assert r["selection_work"] and r["selection_perfect_final"] == [0, 0]
    with patch.object(run, "execute", side_effect=AssertionError("no rerun")):
        rebuilt = experiment.compact(raw, root / "rebuilt")
        assert dict(rebuilt, scope=r["scope"]) == r
        assert (out / "pairs.csv").read_bytes() == (root / "rebuilt/pairs.csv").read_bytes()
    save(root / "status.json", dict(status="incomplete", error="deadline"))
    save(root / "launch.json", {})
    assert campaign.summarize(root)["status"] == "incomplete"
    assert not (root / "summary.sha256").exists()
    assert "deadline" in (root / "summary.md").read_text()

# Inspect the fully assembled detached launch without calling Git or Docker.
with TemporaryDirectory() as tmp:
    home = Path(tmp)

    def stub(*args):
        if args[0] == "git":
            return "" if "status" in args else "fixture"
        if args[1] == "image":
            return config["image_id"]
        assert "21595" in args
        assert args[-2:] == ("tools/campaign.py", "supervise") and "--detach" in args
        return "container-id"

    def clone(cmd, check):
        if "clone" in cmd:
            path = cmd[-1] / "configs"
            path.mkdir(parents=True)
            (path / "empty-desktop.json").write_bytes(
                (ROOT / "configs/empty-desktop.json").read_bytes()
            )

    with patch.object(Path, "home", return_value=home), patch.object(
        campaign, "capture", stub
    ), patch("checkpoint5.capture", stub), patch("checkpoint5.subprocess.run", clone), patch.object(
        sys, "argv", ["campaign.py", "launch", recipe["name"]]
    ):
        campaign.main()
        job = read(campaign.destination(recipe["name"]) / "evidence/launch.json")
        assert job["seconds"] == 21600 and job["campaign"] == "panel-diversity"
        rejects(campaign.main)

print("Engineering pairs, archive, malformed studies and 32,000 synthetic rows passed.")
