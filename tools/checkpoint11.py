"""Checkpoint 11. Launch pinned containers and verify sealed archives without simulation."""

import argparse
from dataclasses import dataclass
from functools import partial
from types import ModuleType
import math
from pathlib import Path
import re

from checkpoint5 import EXE, OUT, ROOT, launch
from checkpoint5_summary import canonical, check, inventory, publish, read, save, sha
from checkpoint6 import RAW, prepare, supervise
from dictionary_cases import panel_id
import opportunity_run
import opportunity_stats
from opportunity_run import archive, plan_summary


@dataclass(frozen=True)
class Study:
    number: int
    script: str
    name: str
    run: ModuleType
    stats: ModuleType
    tests: int
    primary: str
    match: str
    controls: str
    extra: tuple = ()
    desktop_width: int = 24
    smoke_blocks: int = 1

    @property
    def calibration(self):
        return ROOT / f"docs/results/checkpoint-{self.number}/calibration.json"

    @property
    def freeze(self):
        return ROOT / f"configs/{self.name}-v1.json"


LEGACY = Study(
    11,
    __file__,
    "opportunity",
    opportunity_run,
    opportunity_stats,
    22,
    "14/consumer_only",
    "neutral identity",
    "Both evaluator controls passed required service.",
)
FREEZE, CAL = LEGACY.freeze, LEGACY.calibration


def inputs(study=LEGACY):
    paths = [
        ROOT / "CMakeLists.txt",
        ROOT / f"docs/{study.name}-v1.md",
        *study.extra,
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


def projection(cal, study=LEGACY):
    if hasattr(study.run, "projection"):
        return study.run.projection(cal)
    # Double-count the observed kernel time before adding cap-scaled compute.
    # Use the slowest observed block per phase and a second independent verification.
    t = cal["timing"]
    v = t["verification"]
    phase = [max(r["seconds"] for r in t[key]) for key in ("selection", "challenge")]
    verify_s = max(v["per_block"])
    gpu = cal["gpu_seconds"]
    worst = study.run.limits(study.run.CAL_BLOCKS)
    check(v["additional_traces"] == worst["additional_traces"], "unfilled calibration")
    extra = (
        gpu["selection"] * worst["selection_work"] / v["selection_work"]
        + gpu["challenge"] * worst["additional_work"] / v["additional_work"]
    ) / study.run.CAL_BLOCKS
    per_block = sum(phase) + 2 * verify_s + extra
    setup = math.ceil(cal["setup_s"] * 1.3 + 30)
    estimates = {str(n): math.ceil(setup + 1.35 * per_block * n + 180) for n in study.run.SCALES}
    size = next((n for n in study.run.SCALES if estimates[str(n)] < 2700), None)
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


def frozen(cal, image, study=LEGACY):
    plan = projection(cal, study)
    check(
        plan["passed"]
        and cal["image_id"] == image
        and cal["input_sha256"] == panel_id(inputs(study))
        and cal["blocks"] == study.run.CAL_BLOCKS
        and "4090" in cal["gpu"],
        "calibration mismatch",
    )
    return dict(
        schema=f"algo-evolve.{study.name}/1",
        calibration_sha256=sha(study.calibration.read_bytes()),
        source=cal["revision"],
        input_sha256=cal["input_sha256"],
        image_id=image,
        projection=plan,
        manifest=study.run.manifest(study.run.MEASURED, plan["blocks"]),
    )


def validate(image, study=LEGACY):
    spec = frozen(read(study.calibration), image, study)
    check(read(study.freeze) == spec, "freeze mismatch")
    return spec


def worker(study=LEGACY):
    job = read(OUT / "launch.json")
    mode = job["mode"]
    width = study.desktop_width if job["machine"] == "desktop" else 1
    bounds = None
    if mode == "experiment":
        freeze = validate(job["image_id"], study)
        spec = freeze["manifest"]
        bounds = dict(**spec["bounds"], full_seconds=freeze["projection"]["full_seconds"])
    else:
        spec = study.run.manifest(
            study.run.ENGINEERING, study.run.CAL_BLOCKS if mode == "calibrate" else study.smoke_blocks
        )
    prepare(mode, width, partial(inputs, study), study.freeze, bounds, study.tests)
    identity = read(RAW / "identity.json")
    if "binary_sha256" in job or mode == "experiment":
        check(identity["binary_sha256"] == job["binary_sha256"], "binary pin mismatch")
    study.run.execute(RAW, EXE, RAW / "preset.json", spec, width)


def rebuild(out, status, study=LEGACY):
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
        identity["tests"] >= study.tests
        and inputs(study) == read(root / "inputs.json")
        and identity["input_sha256"] == panel_id(inputs(study)),
        "source or tests",
    )
    if mode == "experiment":
        spec = validate(launch_info["image_id"], study)["manifest"]
        check(
            identity["freeze_sha256"] == sha(study.freeze.read_bytes())
            and identity["binary_sha256"] == launch_info["binary_sha256"],
            "experiment identity",
        )
    else:
        spec = study.run.manifest(
            study.run.ENGINEERING, study.run.CAL_BLOCKS if mode == "calibrate" else study.smoke_blocks
        )
    check(
        read(root / "manifest.json") == spec
        and status["raw"]["bytes"] <= spec["bounds"]["disk_bytes"],
        "manifest or storage",
    )
    blocks, v = study.run.verify(root, spec)
    check(blocks == archive(root / "counts.gz"), "count reconstruction")
    t = read(root / "timing.json")
    check(
        all(t["verification"][k] == v[k] for k in v if k not in ("verify_s", "per_block", "per_batch")),
        "work or controls",
    )
    plans = archive(root / "plans.gz")
    physical = identity["physical"]
    device = plan_summary(plans, physical)
    split = spec["bounds"]["populations"] // physical["batch_cap"]
    check(len(blocks) == spec["bounds"]["blocks"]
          and sum(p["batch"] for p in plans[:split]) == spec["bounds"]["populations"],
          "selection batch count")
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
    analysis = study.stats.analyze(blocks)
    report = dict(
        status="complete",
        mode=mode,
        evidence=evidence,
        analysis=analysis,
        manifest_sha256=sha(canonical(spec)),
        bounds=spec["bounds"],
    )
    if mode == "calibrate":
        report["projection"] = projection(evidence, study)
    save(out / "report.json", report)
    save(out / "evidence.json", evidence)
    lines = [
        f"# Checkpoint {study.number} · " + mode,
        "",
        f"{len(blocks)} complete matched blocks with {study.match}.",
        f"Selection used {v['selection_work']:,} primitives. Challenges used {v['additional_traces']:,} traces and {v['additional_work']:,} primitives.",
        study.controls,
        f"Worker elapsed {status['elapsed_s']:.2f} seconds including setup. {evidence['proposals_per_s']:.1f} proposals/s.",
        f"Inventory SHA-256 `{status['raw']['sha256']}`.",
    ]
    if mode == "experiment" and hasattr(study.stats, "summary"):
        lines.append(study.stats.summary(analysis))
    elif mode == "experiment":
        effect = analysis["effects"][study.primary]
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


def summarize(out, study=LEGACY):
    status = read(out / "status.json")
    if status["status"] == "complete":
        try:
            return rebuild(out, status, study)
        except Exception as e:
            publish(out / "summary.md", f"Incomplete verification. {e}\n".encode())
            raise
    publish(out / "summary.md", f"Incomplete worker. {status['error']}\n".encode())
    return status


def main(study=LEGACY):
    parser = argparse.ArgumentParser(
        description=f"Checkpoint {study.number}. Launch a pinned run or verify its archive offline."
    )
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
            validate(args.image_id, study)
        launch(args, checkpoint=study.number)
    elif args.cmd == "worker":
        worker(study)
    elif args.cmd == "supervise":
        return supervise(study.script, partial(summarize, study=study))
    elif args.cmd == "freeze":
        check(not study.freeze.exists(), "freeze exists")
        save(
            study.freeze,
            frozen(read(study.calibration), read(study.calibration)["image_id"], study),
        )
    else:
        return int(summarize(args.path, study)["status"] != "complete")


if __name__ == "__main__":
    raise SystemExit(main())
