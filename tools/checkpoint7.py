"""Pinned Checkpoint 7 launch, local verification and archived CPU replay."""

import argparse
import json
from pathlib import Path
import sys
import time

from checkpoint5 import EXE, OUT, ROOT, hardware, launch, preflight
from checkpoint5_summary import GIB, check, inventory, read, save, sha
from checkpoint6 import RAW, inputs, prepare, supervise
from dictionary_cases import panel_id
from dictionary_engine import Engine
from dictionary_run import commit, replay, run_arm
from pressure import design
from pressure_archive import name, transfer
from pressure_report import CAP, project, summarize
from pressure_stats import analyze

FREEZE = ROOT / "configs/pressure-v1.json"
CAL = ROOT / "docs/results/checkpoint-7/calibration.json"


def input_files():
    files = inputs()
    for pattern in (
        "tools/pressure*.py",
        "tools/checkpoint7.py",
        "tools/value_pressure.py",
        "docs/fixtures/pressure-v1.json",
        "docs/pressure-v1.md",
        "docs/value-pressure.md",
    ):
        for p in ROOT.glob(pattern):
            files[p.relative_to(ROOT).as_posix()] = sha(p.read_bytes())
    return files


def freeze(cal):
    check(
        cal["status"] == "complete" and cal["mode"] == "calibrate" and cal["projection"]["passed"],
        "calibration did not qualify",
    )
    samples = cal["samples"]
    identity = cal["identity"]
    check(
        project(samples[0], samples[1:], identity["setup_s"]) == cal["projection"],
        "projection mismatch",
    )
    return dict(
        schema="algo-evolve.pressure-freeze/1",
        source=cal["revision"],
        image=identity["launch"]["image_id"],
        input_sha256=identity["input_sha256"],
        generator=identity["generator_sha256"],
        endpoints="docs/pressure-v1.md",
        calibration_sha256=sha(CAL.read_bytes()),
        exposure=CAP,
        manifests=design("experiment"),
    )


def verify(image):
    cal = read(CAL)
    record = read(FREEZE)
    check(
        record == freeze(cal)
        and record["image"] == image
        and record["input_sha256"] == panel_id(input_files()),
        "frozen source inputs, manifests, image or calibration changed",
    )
    return cal["projection"]


def measure(root, scope, width, quota):
    root.mkdir()
    started = time.monotonic_ns()
    phases = {}
    for spec in design(scope):
        k = name(spec)
        phases[k] = []
        split = scope != "experiment"
        for resume in [False, True] if split else [False]:
            with Engine(EXE, RAW / "preset.json", "cuda") as engine:
                result = run_arm(
                    engine,
                    root / k,
                    spec,
                    width,
                    stop=2 if split and not resume else None,
                    resume=resume,
                )
            phases[k].append(result)
            check(
                result["generations"] == (2 if split and not resume else len(spec["loads"])),
                "early stop",
            )
        check(inventory(RAW)["bytes"] < quota, "evidence quota")
    start = time.monotonic_ns()
    with Engine(EXE, RAW / "preset.json", "cuda") as engine:
        transfer(engine, root, scope)
    phases["transfer"] = [
        dict(
            elapsed_ns=time.monotonic_ns() - start, engine_ns=engine.elapsed_ns, plans=engine.plans
        )
    ]
    start = time.monotonic_ns()
    result = analyze(root, scope)
    digest = commit(root / "analysis.json.gz", result)
    save(
        root / "timing.json",
        dict(
            phases=phases,
            analysis=digest,
            analysis_ns=time.monotonic_ns() - start,
            elapsed_ns=time.monotonic_ns() - started,
        ),
    )
    check(inventory(RAW)["bytes"] < quota, "disk quota")


def worker():
    job = read(OUT / "launch.json")
    mode = job["mode"]
    width = 8 if job["machine"] == "desktop" else 1
    bounds = verify(job["image_id"]) if mode == "experiment" else None
    quota = prepare(mode, width, input_files, FREEZE, bounds, 18)
    if mode == "calibrate":
        measure(RAW / "short", "smoke", width, quota)
        for i in range(5):
            measure(RAW / f"long-{i}", "calibration", width, quota)
    else:
        if bounds:
            preflight(read(RAW / "preset.json")["physical"], hardware(), quota, GIB)
        measure(RAW / "run", mode, width, quota)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("launch")
    run.add_argument("--mode", choices=["calibrate", "smoke", "experiment"], required=True)
    run.add_argument("--machine", choices=["desktop", "laptop"], required=True)
    run.add_argument("--seconds", required=True, type=int)
    run.add_argument("--revision", required=True)
    run.add_argument("--image-id", required=True)
    run.add_argument("--out", required=True, type=Path)
    sub.add_parser("supervise")
    sub.add_parser("worker")
    sub.add_parser("summarize").add_argument("path", type=Path)
    play = sub.add_parser("replay")
    play.add_argument("path", type=Path)
    play.add_argument("--exe", type=Path, required=True)
    play.add_argument("--batch", choices=[name(s) for s in design("experiment")], required=True)
    for key in ("replicate", "generation", "slot", "case"):
        play.add_argument("--" + key, type=int, required=True)
    args = parser.parse_args()
    if args.cmd == "launch":
        if args.mode == "experiment":
            check(
                args.machine == "desktop" and args.seconds == 3600, "experiment needs desktop hour"
            )
            verify(args.image_id)
        launch(args, checkpoint=7)
    elif args.cmd == "supervise":
        return supervise(__file__, summarize)
    elif args.cmd == "worker":
        worker()
    elif args.cmd == "summarize":
        report = summarize(args.path)
        print((args.path / "summary.md").read_text())
        return int(report["status"] != "complete")
    else:
        with Engine(args.exe, ROOT / "configs/empty-laptop.json", "reference") as engine:
            x = replay(
                engine,
                args.path / "raw/run" / args.batch,
                args.replicate,
                args.generation,
                args.slot,
                args.case,
            )
        print(json.dumps(x, indent=2))


if __name__ == "__main__":
    sys.exit(main())
