"""Detached archive-only repair history. Each completed batch is a durable checkpoint."""

import argparse
from contextlib import closing
import fcntl
import gzip
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

import bank_rules as rules
import bank_scores
import campaign
from campaign_progress import Live, Monitor, status
from campaign_tuning import headroom
from checkpoint5 import (
    BUILD,
    EXE,
    IMAGE,
    OUT,
    ROOT,
    capture,
    context_probe,
    hardware,
    pin_checkout,
    preflight,
    start_container,
)
from checkpoint5_summary import GIB, MIB, canonical, check, inventory, publish, read, save, sha
from checkpoint6 import RAW, supervise
from dictionary_engine import Engine
from final_banks import Pause, PooledDeviceLog, current, destination as bank_root
import history_pipeline
import history_store as hs
import lineage
from paired_results import digest

SELECTION = Path("/selection")
BANKS = Path("/banks")
WORK = Path("/history")
DISK = 96 * GIB
RESERVE = 300
FIXTURE = 41


def destination(mode):
    suffix = {"archive": "", "engineering": "-check", "restart": "-test"}[mode]
    return campaign.destination("repair-history-v1" + suffix)


def worker_count(requested, previous=None):
    if previous is not None:
        check(requested in (None, previous), "keep the initial worker count")
        return previous
    if requested is not None:
        return requested
    return history_pipeline.MAX_WORKERS if len(os.sched_getaffinity(0)) >= 8 else 1


def launch(mode, resume, hours, workers=None):
    root = destination(mode)
    selection = campaign.destination("panel-diversity") / "evidence"
    banks = bank_root(False)
    check(
        all(
            p.is_dir() and not root.resolve().is_relative_to(p.resolve())
            for p in (selection, banks)
        ),
        "missing or overlapping archive",
    )
    image = bank_scores.reference()["freeze"]["pins"]["image_id"]
    check(capture("docker", "image", "inspect", "--format", "{{.Id}}", IMAGE) == image, "image pin")
    rev = capture("git", "-C", ROOT, "rev-parse", "HEAD")
    check(not capture("git", "-C", ROOT, "status", "--porcelain"), "use a clean checkout")
    work = root / "data"
    pins = dict(
        host=socket.gethostname(),
        machine="desktop",
        revision=rev,
        mode=mode,
        image_id=image,
        config_sha256=hs.CONFIG_KEY,
    )
    if resume:
        old = current(root)
        job = read(old / "launch.json")
        workers = worker_count(workers, job.get("workers", 1))
        if (old / "paused.json").exists() or (work / "pins.json").exists():
            check(
                (work / "history.sqlite").is_file() and (work / "binary.json").is_file(),
                "missing checkpoint or replay identity",
            )
        check(
            not (old / "summary.sha256").exists()
            and all(job[k] == v for k, v in pins.items())
            and work.is_dir()
            and capture("docker", "inspect", "--format", "{{.State.Status}}", job["container"])
            in ("exited", "dead"),
            "completed, running, or changed launch",
        )
        attempt = job["attempt"] + 1
        source = root / "source"
        seconds = job["seconds"]
        check(hours is None or hours * 3600 == seconds, "keep the initial time budget")
    else:
        workers = worker_count(workers)
        root.mkdir(parents=True, exist_ok=False)
        source = pin_checkout(root, rev)
        attempt = 1
        seconds = (hours or 1) * 3600
        work.mkdir()
        # Reuse a successfully tested scalar build only at the exact same revision.
        eng = destination("engineering")
        if mode != "engineering" and (eng / "current.json").exists():
            tested = current(eng)
            if (tested / "summary.sha256").exists():
                campaign.receipt(tested)
                tested_pins = read(tested / "report.json")["freeze"]["pins"]
                if tested_pins["revision"] == rev:
                    binary = (eng / "data/replay").read_bytes()
                    check(sha(binary) == tested_pins["replay"], "engineering replay digest")
                    publish(work / "replay", binary)
                    save(work / "binary.json", dict(sha256=sha(binary), revision=rev))
    check(3600 <= seconds <= 21600, "time budget")
    data = root / f"attempt-{attempt:04d}"
    data.mkdir()
    save(
        data / "launch.json",
        dict(
            **pins,
            workers=workers,
            attempt=attempt,
            seconds=seconds,
            deadline=time.time() + seconds,
            container="ae-cp19-" + sha(os.fsencode(data))[:12],
        ),
    )
    save(root / "current.json", dict(attempt=attempt))
    start_container(
        source,
        data,
        "tools/repair_history.py",
        ["-v", f"{selection}:/selection:ro", "-v", f"{banks}:/banks:ro", "-v", f"{work}:/history"],
    )


def engines(job, expected):
    # Rebuild only the scalar replay extension, never the historical evaluator.
    BUILD.mkdir()
    meta = WORK / "binary.json"
    if not meta.exists():
        check(not (WORK / "history.sqlite").exists(), "cannot replace a pinned replay binary")
        subprocess.run(["cmake", "-S", ".", "-B", BUILD, "-DCMAKE_BUILD_TYPE=Release"], check=True)
        subprocess.run(["cmake", "--build", BUILD, "--parallel", "4"], check=True)
        publish(WORK / "replay", EXE.read_bytes())
        save(meta, dict(sha256=digest(EXE), revision=job["revision"]))
    binary = read(meta)
    publish(EXE, (WORK / "replay").read_bytes())
    evaluator = BUILD / "evaluator"
    publish(evaluator, (BANKS / "data/engine").read_bytes())
    check(
        binary == dict(sha256=digest(EXE), revision=job["revision"])
        and digest(evaluator) == expected,
        "binary identity",
    )
    for path in (EXE, evaluator):
        path.chmod(0o755)
    return evaluator


def setup(job, live):
    git = ("git", "-c", f"safe.directory={ROOT}")
    report = bank_scores.reference()
    pinned = report["freeze"]["pins"]
    check(
        capture(*git, "rev-parse", "HEAD") == job["revision"]
        and not capture(*git, "status", "--porcelain")
        and job["machine"] == "desktop"
        and job["image_id"] == pinned["image_id"]
        and job["config_sha256"] == hs.CONFIG_KEY
        and 1 <= job["workers"] <= history_pipeline.MAX_WORKERS
        and 3600 <= job["seconds"] <= 21600
        and job["mode"] in ("engineering", "restart", "archive"),
        "worker identity",
    )
    check(
        all(os.statvfs(p).f_flag & os.ST_RDONLY for p in (BANKS, SELECTION)),
        "read-only mounts required",
    )
    observed = hardware()
    check(
        observed["gpu"] == pinned["gpu"] and observed["driver"] == pinned["driver"], "GPU identity"
    )
    physical = pinned["physical"]
    preflight(physical, observed, DISK, job["workers"] * GIB)
    check(context_probe()["delta_bytes"] <= 512 * MIB, "context allowance")
    save(RAW / "preset.json", read(current(BANKS) / "raw/preset.json"))
    evaluator = engines(job, pinned["binary"])
    source = hs.measured(SELECTION, BANKS)
    if job["mode"] != "archive":
        # No measured selection block is opened on the engineering path.
        source.old.db.close()
        for backend in ("reference", "cuda"):
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    ROOT / "tests/test_repair_history.py",
                    EXE,
                    backend,
                    evaluator,
                ],
                check=True,
            )
        with Engine(evaluator, RAW / "preset.json", "cuda") as engine:
            fixture = WORK / "fixture"
            if not fixture.exists():
                stage = WORK / f"fixture-{job['attempt']}.tmp"
                temp = hs.fixture(engine, stage, FIXTURE)
                temp.old.db.close()
                stage.rename(fixture)
            source = hs.fixture(engine, fixture, FIXTURE)
    pins = dict(
        revision=job["revision"],
        mode=job["mode"],
        workers=job["workers"],
        seconds=job["seconds"],
        image_id=job["image_id"],
        config_sha256=hs.CONFIG_KEY,
        source=source.identity,
        pairs=source.n,
        source_report=hs.configuration()["source"]["report_sha256"],
        replay=digest(EXE),
        evaluator=digest(evaluator),
        physical=physical,
        gpu=observed["gpu"],
        driver=observed["driver"],
        nvcc=report["device"]["nvcc"],
        batch=hs.run.BATCH,
        validation_chunk=hs.WIDTH,
        disk_bytes=DISK,
        reserve_s=RESERVE,
    )
    preflight(physical, hardware(), DISK, job["workers"] * GIB)
    headroom(OUT, physical)
    live.step("ready", 0, source.n, {})
    return source, pins, evaluator


def analyze(job, live, source, pins, evaluator, *, work=WORK, raw=RAW):
    path = work / "history.sqlite"
    start = time.perf_counter()
    setup_s = time.time() - job["deadline"] + job["seconds"]
    if (work / "pins.json").exists():
        check(read(work / "pins.json") == pins, "resume pins changed")
    store = hs.History(path, pins)
    save(work / "pins.json", pins)
    longest = 0
    boundary = start

    def progress(phase, done, n):
        nonlocal longest, boundary
        now = time.perf_counter()
        longest = max(longest, now - boundary)
        boundary = now
        live.step(phase, done, n, devices.peaks)
        if job["mode"] == "restart" and job["attempt"] == 1 and phase == "history":
            raise Pause()

    def admit():
        if time.time() + 4 * longest >= job["deadline"] - RESERVE:
            raise Pause()
        check(
            sum(p.stat().st_size for p in work.iterdir() if p.is_file()) < DISK - GIB,
            "storage reserve",
        )

    with closing(store.db), gzip.open(raw / "plans.jsonl.gz", "wb", compresslevel=1) as stream:
        devices = PooledDeviceLog(pins["physical"], stream, pins["workers"])
        history_pipeline.analyze(
            store,
            source,
            progress,
            admit,
            replay_exe=EXE,
            evaluator=evaluator,
            preset=raw / "preset.json",
            backend="cuda",
            workers=pins["workers"],
            device_log=devices,
        )
        scored = time.perf_counter()
        check(not devices.calls or devices.nvcc == pins["nvcc"], "toolkit changed")
        checks = hs.configuration()["checks"] if job["mode"] == "archive" else None
        report, index = store.reduce(source.n, checks, progress, admit)
        reduced = time.perf_counter()
        store.scan(source.n, lambda done, n: progress("verifying", done, n), admit)
        store.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        check(
            store.db.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete", "unsealed WAL"
        )
    live.step("publication", source.n, source.n, devices.peaks)
    publish(raw / "batches.sha256", index)
    report.update(
        verified_pairs=source.n,
        freeze=dict(launch=job, pins=pins),
        device=devices.summary(),
        store_bytes=path.stat().st_size,
        store_sha256=digest(path),
        timing=dict(
            setup_s=setup_s,
            analysis_s=scored - start,
            reduction_s=reduced - scored,
            verification_s=time.perf_counter() - reduced,
            longest_interval_s=longest,
        ),
    )
    save(raw / "checked.json", report)


def worker():
    signal.signal(signal.SIGTERM, campaign.interrupt)
    job = read(OUT / "launch.json")
    live = Live(OUT)
    with (WORK / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        source, pins, evaluator = setup(job, live)
        with closing(source.old.db):
            try:
                analyze(job, live, source, pins, evaluator)
            except Pause:
                save(OUT / "paused.json", dict(committed_boundary=True))


def issue(out):
    job, resources = read(out / "launch.json"), read(out / "status.json")
    check(
        resources["status"] == "complete" and resources["launch_sha256"] == rules.key(job),
        resources["error"] or "worker failed",
    )
    if (out / "paused.json").exists():
        publish(
            out / "summary.md", b"Paused at a committed boundary. Resume with the original pins.\n"
        )
        return dict(status="complete")
    report = read(out / "raw/checked.json")
    check(
        report["freeze"]["launch"] == job
        and report["verified_pairs"]
        == report["study"]["pairs"]
        == report["freeze"]["pins"]["pairs"]
        and report["store_bytes"] + resources["raw"]["bytes"] <= DISK
        and report["index_sha256"] == digest(out / "raw/batches.sha256"),
        "publication identity",
    )
    report.update(resources=resources, status="complete")
    return campaign.issue(out, report, lineage.brief(report))


def inspect(root, out, pair=None):
    brief = campaign.receipt(out)
    report = read(out / "report.json")
    pins = report["freeze"]["pins"]
    n = pins["pairs"]
    path = root / "data/history.sqlite"
    index = (out / "raw/batches.sha256").read_bytes()
    check(
        pins["config_sha256"] == hs.CONFIG_KEY
        and sha(index) == report["index_sha256"]
        and path.stat().st_size == report["store_bytes"]
        and not path.with_suffix(".sqlite-wal").exists(),
        "store identity",
    )
    history = hs.History.readonly(path)
    with closing(history.db):
        check(history.get("pins") == pins, "cache pins")
        if pair is not None:
            check(0 <= pair < n, "pair index")
            i = pair // pins["batch"]
            start = i * pins["batch"]
            stop, data, cost, proof = history.db.execute(
                "SELECT stop,payload,costs,digest FROM batches WHERE phase='history' AND start=?",
                (start,),
            ).fetchone()
            check(
                index[32 * i : 32 * i + 32].hex()
                == proof
                == rules.key(["history", start, stop, sha(data), json.loads(cost)]),
                "batch commitment",
            )
            b, arms = json.loads(data)[pair - start]
            check(b == pair, "pair binding")
            return dict(
                pair=b,
                arms={
                    a: dict(**lineage.follow(r), masks=r["masks"])
                    for a, r in zip(lineage.ARMS, arms, strict=True)
                },
            )

        def noop(*args):
            pass

        check(
            inventory(out / "raw") == report["resources"]["raw"]
            and digest(path) == report["store_sha256"],
            "evidence checksum",
        )
        checks = hs.configuration()["checks"] if pins["mode"] == "archive" else None
        result, proofs = history.reduce(n, checks, noop, noop)
        check(
            proofs == index
            and all(report[k] == v for k, v in result.items())
            and lineage.brief(report) == brief,
            "offline reduction",
        )
    return dict(verified=n, science_sha256=report["science_sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("launch", "read", "status", "case", "verify"):
        cmd = sub.add_parser(name)
        mode = cmd.add_mutually_exclusive_group()
        mode.add_argument(
            "--engineering",
            dest="mode",
            action="store_const",
            const="engineering",
            default="archive",
        )
        mode.add_argument("--pause-test", dest="mode", action="store_const", const="restart")
        if name == "launch":
            cmd.add_argument("--resume", action="store_true")
            cmd.add_argument("--hours", type=int, choices=range(1, 7))
            cmd.add_argument(
                "--workers",
                type=int,
                choices=range(1, history_pipeline.MAX_WORKERS + 1),
                help="default 6 with at least 8 logical CPUs, otherwise 1. Resume keeps the original count.",
            )
        if name == "case":
            cmd.add_argument("pair", type=int)
    sub.add_parser("supervise")
    sub.add_parser("worker")
    args = parser.parse_args()
    if args.command == "worker":
        return worker()
    if args.command == "supervise":
        signal.signal(signal.SIGTERM, campaign.interrupt)
        return supervise(__file__, issue, monitor=Monitor(OUT, read(OUT / "launch.json")))
    try:
        if args.command == "launch":
            return launch(args.mode, args.resume, args.hours, args.workers)
        root = destination(args.mode)
        out = current(root)
        if args.command == "read":
            print(campaign.receipt(out), end="")
            return
        if args.command == "status":
            data = status(out, campaign.checksums)
            if (out / "paused.json").exists() and data.get("container") == "exited":
                data["state"] = "paused"
        else:
            data = inspect(root, out, getattr(args, "pair", None))
        print(canonical(data).decode())
    except (ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())
