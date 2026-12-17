"""Bounded Checkpoint 6 Docker runs, CPU replay and offline verification."""

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from checkpoint5 import BUILD, EXE, OUT, ROOT, capture, context_probe, hardware, launch, preflight
from checkpoint5_summary import GIB, check, inventory, read, save, sha
from dictionary_cases import panel_id
from dictionary_engine import Engine
from dictionary_report import CAP, summarize
from dictionary_run import ARMS, commit, manifest, replay, run_arm, transfer
from dictionary_summary import analyze_pair

RAW = OUT / "raw"
FREEZE = ROOT / "configs/dictionary-pilot-v1.json"
CALIBRATION = ROOT / "docs/results/checkpoint-6/calibration.json"


def inputs():
    paths = [
        ROOT / "CMakeLists.txt",
        ROOT / "docs/dictionary-pilot-v1.md",
        ROOT / "configs/empty-desktop.json",
        ROOT / "tools/checkpoint6.py",
        ROOT / "tools/checkpoint5.py",
        ROOT / "tools/checkpoint5_summary.py",
    ]
    for pattern in (
        "src/**/*",
        "include/**/*",
        "tools/dictionary*.py",
        "docs/fixtures/dictionary*.json",
        "tests/test_*.py",
    ):
        paths.extend(p for p in ROOT.glob(pattern) if p.is_file())
    return {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in paths}


def verify_freeze(image):
    freeze = read(FREEZE)
    calibration = read(CALIBRATION)
    bounds = calibration["projection"]
    check(
        freeze["schema"] == "algo-evolve.dictionary-freeze/1"
        and freeze["calibration_sha256"] == sha(CALIBRATION.read_bytes())
        and freeze["input_sha256"] == calibration["input_sha256"] == panel_id(inputs())
        and image == calibration["image_id"]
        and bounds["work_cap"] == CAP
        and bounds["passed"]
        and bounds["full_seconds"] <= 2700,
        "calibration pin or projection",
    )
    for arm in ARMS:
        spec = read(ROOT / f"configs/dictionary-{arm}-v1.json")
        check(
            spec == manifest("pilot", arm) and panel_id(spec) == freeze["manifests"][arm],
            "changed protocol",
        )
    return bounds


def run_pair(folder, scope, width, quota):
    folder.mkdir()
    start = time.monotonic_ns()
    phases = {}
    for arm in ARMS:
        phases[arm] = []
        spec = manifest(scope, arm)
        split = scope != "pilot"
        for resume in [False, True] if split else [False]:
            with Engine(EXE, RAW / "preset.json", "cuda") as engine:
                result = run_arm(
                    engine,
                    folder / arm,
                    spec,
                    width,
                    stop=2 if split and not resume else None,
                    resume=resume,
                )
            phases[arm].append(result)
            check(
                result["generations"] == (2 if split and not resume else len(spec["loads"])),
                "early stop",
            )
            check(inventory(RAW)["bytes"] < quota, "evidence budget")
    begin = time.monotonic_ns()
    with Engine(EXE, RAW / "preset.json", "cuda") as engine:
        transfer(engine, folder)
    phases["transfer"] = [
        dict(
            plans=engine.plans, engine_ns=engine.elapsed_ns, elapsed_ns=time.monotonic_ns() - begin
        )
    ]
    begin = time.monotonic_ns()
    analysis = analyze_pair(folder, scope)
    digest = commit(folder / "analysis.json.gz", analysis)
    save(
        folder / "timing.json",
        dict(
            phases=phases,
            analysis=digest,
            analysis_ns=time.monotonic_ns() - begin,
            elapsed_ns=time.monotonic_ns() - start,
        ),
    )
    check(inventory(RAW)["bytes"] < quota, "disk budget")


def prepare(scope, width, input_files, freeze, bounds, minimum_tests, *, restore_binary=None):
    launch_info = read(OUT / "launch.json")
    desktop = launch_info["machine"] == "desktop"
    preset = read(ROOT / f"configs/empty-{launch_info['machine']}.json")
    physical = preset["physical"]
    physical["batch_cap"] = width
    save(RAW / "preset.json", preset)
    observed = hardware()
    save(RAW / "preflight.json", observed)
    check(("4090" if desktop else "4060") in observed["gpu"], "wrong GPU")
    check(scope in ("engineering", "smoke") or desktop, "desktop required")
    subprocess.run(["git", "config", "--global", "--add", "safe.directory", ROOT], check=True)
    check(
        capture("git", "rev-parse", "HEAD") == launch_info["revision"]
        and not capture("git", "status", "--porcelain"),
        "dirty or mismatched source",
    )
    quota = bounds["disk_bytes"] if bounds else GIB
    preflight(physical, observed, quota, GIB)
    subprocess.run(
        ["cmake", "-S", ".", "-B", BUILD, "-DALGO_EVOLVE_CUDA=ON", "-DCMAKE_BUILD_TYPE=Release"],
        check=True,
    )
    if restore_binary is None:
        subprocess.run(["cmake", "--build", BUILD, "--parallel", "4" if desktop else "3"], check=True)
    else:
        # CUDA rebuilds need not be byte-stable. Check the original executable
        # before running even the first test in a new container.
        binary = restore_binary.read_bytes()
        check(sha(binary) == launch_info["restore_sha256"], "resume binary mismatch")
        EXE.write_bytes(binary)
        EXE.chmod(0o755)
    tests = int(capture("ctest", "--test-dir", BUILD, "-N").split("Total Tests: ")[-1])
    check(tests >= minimum_tests, "missing tests")
    subprocess.run(["ctest", "--test-dir", BUILD, "--output-on-failure"], check=True)
    probe = context_probe()
    check(probe["delta_bytes"] <= 512 * 1024**2, "context exceeds allowance")
    preflight(physical, hardware(), quota, GIB)
    hashes = input_files()
    save(RAW / "inputs.json", hashes)
    setup = time.time() - launch_info["deadline"] + launch_info["seconds"]
    identity = dict(
        launch=launch_info,
        tests=tests,
        **observed,
        physical=physical,
        setup_s=setup,
        compiler=capture("g++", "-dumpfullversion"),
        context=probe,
        input_sha256=panel_id(hashes),
        generator_sha256=hashes["tools/dictionary_cases.py"],
        binary_sha256=sha(EXE.read_bytes()),
        bounds=bounds,
        freeze_sha256=sha(freeze.read_bytes()) if bounds else None,
    )
    save(RAW / "identity.json", identity)
    if bounds:
        check(
            setup + bounds["full_seconds"] < launch_info["seconds"], "insufficient time remaining"
        )
    return quota


def worker():
    job = read(OUT / "launch.json")
    scope = {"smoke": "engineering", "pilot": "pilot", "calibrate": "calibration"}[job["mode"]]
    width = 8 if scope != "engineering" else 2 if job["machine"] == "desktop" else 1
    bounds = verify_freeze(job["image_id"]) if scope == "pilot" else None
    quota = prepare(scope, width, inputs, FREEZE, bounds, 16)
    for i in range(5 if scope == "calibration" else 1):
        run_pair(RAW / f"pair-{i}", scope, width, quota)


def supervise(script=__file__, summarizer=summarize, *, monitor=None):
    import resource

    RAW.mkdir()
    job = read(OUT / "launch.json")
    error = None
    with (OUT / "worker.log").open("wb") as log:
        child = subprocess.Popen(
            [sys.executable, "-B", script, "worker"],
            start_new_session=True,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            timeout = max(1, job["deadline"] - time.time() - min(180, job["seconds"] // 4))
            result = monitor.wait(child, timeout) if monitor else child.wait(timeout=timeout)
            if result:
                lines = (OUT / "worker.log").read_text(errors="replace").splitlines()
                error = lines[-1] if lines else f"worker exit {result}"
        except (subprocess.TimeoutExpired, TimeoutError) as e:
            error = "deadline reserve reached" if isinstance(e, subprocess.TimeoutExpired) else str(e)
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
        finally:
            if monitor:
                # A crashed worker may have left its engine or spawned verifier in the group.
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait()
    peak = Path("/sys/fs/cgroup/memory.peak")
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss * 1024
    host = max(rss, int(peak.read_text()) if peak.exists() else 0)
    if monitor:
        host = max(host, monitor.tree_peak)
    if (RAW / "preset.json").exists() and host > read(RAW / "preset.json")["physical"][
        "host_ceiling_bytes"
    ]:
        error = "host ceiling"
    status = dict(
        status="incomplete" if error else "complete",
        error=error,
        launch_sha256=panel_id(job),
        raw=inventory(RAW),
        worker_rss_bytes=rss,
        host_peak_bytes=host,
        **({"monitor": monitor.resources} if monitor else {}),
        elapsed_s=time.time() - job["deadline"] + job["seconds"],
    )
    save(OUT / "status.json", status)
    report = summarizer(OUT)
    print((OUT / "summary.md").read_text(), flush=True)
    return int(
        report["status"] != "complete" or not report.get("projection", {}).get("passed", True)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("launch")
    run.add_argument("--mode", choices=["calibrate", "smoke", "pilot"], required=True)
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
    play.add_argument("--arm", choices=ARMS, required=True)
    for key in ("replicate", "generation", "slot", "case"):
        play.add_argument("--" + key, type=int, required=True)
    args = parser.parse_args()
    if args.cmd == "launch":
        if args.mode == "pilot":
            check(
                args.seconds == 3600 and args.machine == "desktop",
                "pilot requires the full one-hour desktop envelope",
            )
            verify_freeze(args.image_id)
        launch(args, checkpoint=6)
    elif args.cmd == "supervise":
        return supervise()
    elif args.cmd == "worker":
        worker()
    elif args.cmd == "summarize":
        report = summarize(args.path)
        print((args.path / "summary.md").read_text())
        return int(report["status"] != "complete")
    else:
        with Engine(args.exe, ROOT / "configs/empty-laptop.json", "reference") as engine:
            result = replay(
                engine,
                args.path / "raw/pair-0" / args.arm,
                args.replicate,
                args.generation,
                args.slot,
                args.case,
            )
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    sys.exit(main())
