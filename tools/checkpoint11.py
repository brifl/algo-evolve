"""Checkpoint 11. Launch pinned containers and verify sealed archives without simulation."""

import argparse
import math
from pathlib import Path
import re

from checkpoint5 import EXE, OUT, ROOT, launch
from checkpoint5_summary import canonical, check, inventory, publish, read, save, sha
from checkpoint6 import RAW, prepare, supervise
from dictionary_cases import panel_id
from opportunity import ENGINEERING, MEASURED
from opportunity_run import (
    CAL_BLOCKS,
    SCALES,
    archive,
    execute,
    limits,
    manifest,
    plan_summary,
    verify,
)
from opportunity_stats import analyze

FREEZE = ROOT / "configs/opportunity-v1.json"
CAL = ROOT / "docs/results/checkpoint-11/calibration.json"


def inputs():
    paths = [
        ROOT / "CMakeLists.txt",
        ROOT / "docs/opportunity-v1.md",
        ROOT / "docs/results/checkpoint-8/audit.json",
        ROOT / "docs/results/checkpoint-9/study.json",
        ROOT / "docs/results/checkpoint-10/selection.json",
    ]
    for pattern in (
        "src/**/*",
        "include/**/*",
        "tests/test_*.py",
        "tools/*.py",
        "configs/empty-*.json",
        "docs/fixtures/*.json",
    ):
        paths.extend(p for p in ROOT.glob(pattern) if p.is_file())
    return {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in paths}


def projection(cal):
    # Double-count the observed kernel time before adding cap-scaled compute.
    # Use the slowest observed block per phase and a second independent verification.
    t = cal["timing"]
    v = t["verification"]
    phase = [max(r["seconds"] for r in t[key]) for key in ("selection", "challenge")]
    verify_s = max(v["per_block"])
    gpu = cal["gpu_seconds"]
    worst = limits(CAL_BLOCKS)
    check(v["additional_traces"] == worst["additional_traces"], "unfilled calibration")
    extra = (
        gpu["selection"] * worst["selection_work"] / v["selection_work"]
        + gpu["challenge"] * worst["additional_work"] / v["additional_work"]
    ) / CAL_BLOCKS
    per_block = sum(phase) + 2 * verify_s + extra
    setup = math.ceil(cal["setup_s"] * 1.3 + 30)
    estimates = {str(n): math.ceil(setup + 1.35 * per_block * n + 180) for n in SCALES}
    size = next((n for n in SCALES if estimates[str(n)] < 2700), None)
    return dict(
        passed=bool(size),
        blocks=size,
        estimates_s=estimates,
        setup_s=setup,
        phases_s=phase,
        verify_s=verify_s,
        extra_compute_s=extra,
        per_block_s=per_block,
        full_seconds=estimates[str(size)] if size else None,
    )


def frozen(cal, image):
    plan = projection(cal)
    check(
        plan["passed"]
        and cal["image_id"] == image
        and cal["input_sha256"] == panel_id(inputs())
        and cal["blocks"] == CAL_BLOCKS
        and "4090" in cal["gpu"],
        "calibration mismatch",
    )
    return dict(
        schema="algo-evolve.opportunity/1",
        calibration_sha256=sha(CAL.read_bytes()),
        source=cal["revision"],
        input_sha256=cal["input_sha256"],
        image_id=image,
        projection=plan,
        manifest=manifest(MEASURED, plan["blocks"]),
    )


def validate(image):
    spec = frozen(read(CAL), image)
    check(read(FREEZE) == spec, "freeze mismatch")
    return spec


def worker():
    job = read(OUT / "launch.json")
    mode = job["mode"]
    width = 24 if job["machine"] == "desktop" else 1
    bounds = None
    if mode == "experiment":
        freeze = validate(job["image_id"])
        spec = freeze["manifest"]
        bounds = dict(**spec["bounds"], full_seconds=freeze["projection"]["full_seconds"])
    else:
        spec = manifest(ENGINEERING, CAL_BLOCKS if mode == "calibrate" else 1)
    prepare(mode, width, inputs, FREEZE, bounds, 22)
    identity = read(RAW / "identity.json")
    if "binary_sha256" in job or mode == "experiment":
        check(identity["binary_sha256"] == job["binary_sha256"], "binary pin mismatch")
    execute(RAW, EXE, RAW / "preset.json", spec, width)


def rebuild(out, status):
    root = out / "raw"
    identity = read(root / "identity.json")
    launch_info = read(out / "launch.json")
    mode = launch_info["mode"]
    check(
        identity["launch"] == launch_info
        and panel_id(launch_info) == status["launch_sha256"]
        and inventory(root) == status["raw"],
        "launch or inventory",
    )
    check(
        identity["tests"] >= 22
        and inputs() == read(root / "inputs.json")
        and identity["input_sha256"] == panel_id(inputs()),
        "source or tests",
    )
    if mode == "experiment":
        spec = validate(launch_info["image_id"])["manifest"]
        check(
            identity["freeze_sha256"] == sha(FREEZE.read_bytes())
            and identity["binary_sha256"] == launch_info["binary_sha256"],
            "experiment identity",
        )
    else:
        spec = manifest(ENGINEERING, CAL_BLOCKS if mode == "calibrate" else 1)
    check(
        read(root / "manifest.json") == spec
        and status["raw"]["bytes"] <= spec["bounds"]["disk_bytes"],
        "manifest or storage",
    )
    blocks, v = verify(root, spec)
    check(blocks == archive(root / "counts.gz"), "count reconstruction")
    t = read(root / "timing.json")
    check(
        all(t["verification"][k] == v[k] for k in v if k not in ("verify_s", "per_block")),
        "work or controls",
    )
    plans = archive(root / "plans.gz")
    physical = identity["physical"]
    device = plan_summary(plans, physical)
    split = len(blocks) * 24 // physical["batch_cap"]
    gpu = {
        name: sum(p["measurement"]["compute_and_breed_ns"] for p in group) / 1e9
        for name, group in (("selection", plans[:split]), ("challenge", plans[split:]))
    }
    check(min(gpu.values()) > 0, "missing device intervals")
    evidence = dict(
        revision=launch_info["revision"],
        image_id=launch_info["image_id"],
        binary_sha256=identity["binary_sha256"],
        input_sha256=identity["input_sha256"],
        compiler=identity["compiler"],
        nvcc=plans[0]["build_nvcc"],
        gpu=identity["gpu"],
        driver=identity["driver"],
        setup_s=identity["setup_s"],
        blocks=len(blocks),
        gpu_seconds=gpu,
        device=device,
        context=identity["context"],
        physical=physical,
        timing=t,
        inventory=status["raw"],
        host_peak_bytes=status["host_peak_bytes"],
        rss_bytes=status["worker_rss_bytes"],
        elapsed_s=status["elapsed_s"],
        analysis_sha256=sha(canonical(blocks)),
        tests=identity["tests"],
        proposals_per_s=spec["bounds"]["proposals"] / status["elapsed_s"],
    )
    analysis = analyze(blocks)
    report = dict(
        status="complete",
        mode=mode,
        evidence=evidence,
        analysis=analysis,
        manifest_sha256=sha(canonical(spec)),
        bounds=spec["bounds"],
    )
    if mode == "calibrate":
        report["projection"] = projection(evidence)
    save(out / "report.json", report)
    save(out / "evidence.json", evidence)
    effect = analysis["effects"]["14/consumer_only"]
    lines = [
        "# Checkpoint 11 · " + mode,
        "",
        f"{len(blocks)} complete matched blocks with neutral identity.",
        f"Selection used {v['selection_work']:,} primitives. Challenges used {v['additional_traces']:,} traces and {v['additional_work']:,} primitives.",
        "Both evaluator controls passed required service.",
        f"Worker elapsed {status['elapsed_s']:.2f} seconds including setup. {evidence['proposals_per_s']:.1f} proposals/s.",
        f"Inventory SHA-256 `{status['raw']['sha256']}`.",
    ]
    if mode == "experiment":
        lines.append(
            f"Primary mean {effect['mean']:.4f} with paired SE {effect['paired_se']:.4f} and 95% interval {effect['interval']}."
        )
    if mode == "calibrate":
        lines.append(f"Projected seconds by size {report['projection']['estimates_s']}.")
    publish(out / "summary.md", ("\n".join(lines) + "\n").encode())
    files = ("report.json", "evidence.json", "summary.md", "status.json", "launch.json")
    publish(
        out / "summary.sha256",
        "".join(f"{sha((out / f).read_bytes())}  {f}\n" for f in files).encode(),
    )
    return report


def summarize(out):
    status = read(out / "status.json")
    if status["status"] == "complete":
        try:
            return rebuild(out, status)
        except Exception as e:
            publish(out / "summary.md", f"Incomplete verification. {e}\n".encode())
            raise
    publish(out / "summary.md", f"Incomplete worker. {status['error']}\n".encode())
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("launch")
    run.add_argument("--mode", choices=["calibrate", "smoke", "experiment"], required=True)
    run.add_argument("--machine", choices=["desktop", "laptop"], required=True)
    run.add_argument("--seconds", type=int, required=True)
    run.add_argument("--revision", required=True)
    run.add_argument("--image-id", required=True)
    run.add_argument("--binary-sha256")
    run.add_argument("--out", type=Path, required=True)
    sub.add_parser("worker")
    sub.add_parser("supervise")
    sub.add_parser("freeze")
    sub.add_parser("summarize").add_argument("path", type=Path)
    args = parser.parse_args()
    if args.cmd == "launch":
        if args.mode == "experiment":
            check(
                args.machine == "desktop"
                and args.seconds == 3600
                and re.fullmatch("[0-9a-f]{64}", args.binary_sha256 or ""),
                "desktop hour and binary pin required",
            )
            validate(args.image_id)
        launch(args, checkpoint=11)
    elif args.cmd == "worker":
        worker()
    elif args.cmd == "supervise":
        return supervise(__file__, summarize)
    elif args.cmd == "freeze":
        check(not FREEZE.exists(), "freeze exists")
        save(FREEZE, frozen(read(CAL), read(CAL)["image_id"]))
    else:
        return int(summarize(args.path)["status"] != "complete")


if __name__ == "__main__":
    raise SystemExit(main())
