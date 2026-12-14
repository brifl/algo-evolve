"""Failure cases for the unattended workflow without Docker or a GPU."""

import copy
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5 import capacity, jobs_for, preflight, projection
from checkpoint5_summary import (
    GIB,
    canonical,
    control_rows,
    inventory,
    read,
    save,
    sha,
    summarize,
)


def rejects(match, operation, *args):
    try:
        operation(*args)
    except ValueError as exc:
        assert match in str(exc), str(exc)
    else:
        raise AssertionError(f"expected rejection {match}")


pins = dict(seed=1, generation=0, domain=2, schedules=[{}] * 16)
digest = sha(canonical(pins))
rows = [
    dict(
        replicate=0,
        arm=arm,
        total=512,
        work=43520,
        correct=256,
        schedule_sha256=digest,
        lifetimes=[{"cleared": 16, "correct": 16}] * 16,
    )
    for arm in ("true", "zero")
]
report = dict(known_answer=True, failures=0, replicates=1, schedule_sha256=digest, rows=rows)
smoke = control_rows(report, pins, 1)
larger = dict(pins, schedules=[{}] * 32)
both = dict(
    report,
    replicates=2,
    schedule_sha256=sha(canonical(larger)),
    rows=[
        dict(row, replicate=r, schedule_sha256=sha(canonical(larger)))
        for r in range(2)
        for row in rows
    ],
)
assert smoke[0, "true"] == control_rows(both, larger, 2)[0, "true"]
rejects("missing", control_rows, dict(report, rows=rows[:1]), pins, 1)
bad = copy.deepcopy(report)
bad["rows"][1]["schedule_sha256"] = "wrong"
rejects("hash mismatch", control_rows, bad, pins, 1)
jobs = jobs_for(True, True, 900)
assert "ring4096-900" in jobs and sum(j["kind"] == "lab" for j in jobs.values()) == 30
sizing = projection(jobs)
physical = read(Path(__file__).resolve().parents[1] / "configs/empty-desktop.json")["physical"]
info = dict(free_bytes=22 * GIB, ram_available_bytes=16 * GIB, disk_available_bytes=100 * GIB)
preflight(physical, info, sizing["disk_bytes"], 20 * GIB)
layout = dict(pool_granularity=32 << 20, fixed_counters_aligned=256, per_world=21 << 20)
plan = dict(
    layout_bytes=layout,
    context_allowance_bytes=GIB // 2,
    ceiling_bytes=20 * GIB,
    warmup_free_delta_bytes=0,
    external_headroom_bytes=GIB,
    free_before_allocation_bytes=22 * GIB,
)
probe = dict(before_bytes=22 * GIB, delta_bytes=100 << 20)
cap = capacity(plan, probe, True)
assert 18 * GIB <= cap["projected_peak_bytes"] <= 19 * GIB < 20 * GIB < cap["rejected_peak_bytes"]
rejects("allowance", capacity, plan, dict(probe, delta_bytes=GIB), True)
rejects("width", capacity, plan, dict(probe, before_bytes=10 * GIB), True)
for field, why in (
    ("free_bytes", "VRAM"),
    ("ram_available_bytes", "RAM"),
    ("disk_available_bytes", "disk"),
):
    rejects(why, preflight, physical, {**info, field: 0}, sizing["disk_bytes"], 20 * GIB)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    folder = root / "data/slice7"
    (folder / "out").mkdir(parents=True)
    save(folder / "wall.json", {"peak_host_rss_bytes": 123})
    save(folder / "out/schedules.json", pins)
    save(folder / "out/control.json", report)
    plan = dict(
        identity=dict(
            host="test",
            gpu="test",
            driver="test",
            nvcc="test",
            revision="test",
            image_id="test",
            mode="smoke",
        ),
        capacity={},
        projection={},
        budget_s=300,
        tests=1,
        jobs={k: jobs[k] for k in ("slice7", "cuda")},
    )
    index = dict(
        matrix_sha256=sha(canonical(plan)),
        records={"slice7": inventory(folder)},
        last_good="slice7",
    )
    save(root / "matrix.json", plan)
    save(root / "index.json", index)
    result = summarize(root)
    assert (
        result["status"] == "incomplete"
        and result["last_good"] == "slice7"
        and result["incomplete"] == ["cuda"]
    )
    save(
        root / "status.json",
        dict(status="complete", elapsed_s=3, index_sha256=sha(canonical(index))),
    )
    assert "incomplete" in summarize(root)["error"]
    save(folder / "out/control.json", bad)
    assert "checksum mismatch" in summarize(root)["error"]
    save(root / "index.json", {})
    assert "index checksum" in summarize(root)["error"]
