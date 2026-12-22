"""Checkpoint 20 — Algorithm Discovery. One bounded Docker invocation at a time."""

import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime
import fcntl
import gzip
import json
from math import ceil
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time

import campaign
from campaign_progress import CGROUP, Live, Monitor, status
import channel_memory as cm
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
from checkpoint5_summary import GIB, MIB, canonical, check, publish, read, save
from checkpoint6 import RAW, supervise
from dictionary_engine import Engine
import discovery_eval as ev
import discovery_lineage as dl
import discovery_report as report
from discovery_store import Archive, search, window
from final_banks import current, Pause, PooledDeviceLog
from paired_results import digest
from replacement_plan import material

DATA = Path("/discovery")
RESERVE = 240
PRESET = RAW / "preset.json"
DESKTOP_WORKERS = 5
SCHEDULE_WORKERS = 6


def contexts(workers):
    # The coordinator retains the controls VM during pooled search.
    return workers + int(workers > 1)


def destination(mode, machine, task=cm):
    if task is not cm:
        label = str(task.DESIGN["checkpoint"]).replace(".", "-")
        return campaign.destination(f"cp{label}-{machine[0]}-v1-{mode}")
    if mode != "campaign":
        return campaign.destination(f"cp21-{machine[0]}-v1-{mode}")
    return campaign.destination("cp20-" + machine + "-" + mode)


def disk_gib(machine, task):
    if machine == "laptop":
        return 8
    return (48 if task.DESIGN["pairs"] > 256 else 32) * len(getattr(task, "MEMBERS", (task,)))


def grouped_confirmation(task):
    # Only opt in a protocol after checking serial, grouped and cold restart parity.
    return getattr(task, "GROUPED_CONFIRMATION", False)


def allow_extension(task):
    return task is cm or getattr(task, "ALLOW_RESUME_EXTENSION", False)


def allowance(previous, finished, extension):
    elapsed = ceil(finished - previous["started"])
    check(elapsed > 0 and extension >= 0, "invalid time ledger")
    spent = previous["spent"] + elapsed
    return previous["approved"] + extension, spent


def launch(args, task=cm, script=__file__):
    mode, machine = args.mode, args.machine
    engineering = mode != "campaign"
    check(engineering or machine == "desktop", "campaign requires desktop")
    root = destination(mode, machine, task)
    data = root / "data"
    rev = capture("git", "-C", ROOT, "rev-parse", "HEAD")
    check(not capture("git", "-C", ROOT, "status", "--porcelain"), "clean checkout required")
    image = capture("docker", "image", "inspect", "--format", "{{.Id}}", IMAGE)
    common = dict(
        title=task.TITLE,
        track=task.TRACK,
        revision=rev,
        image_id=image,
        host=socket.gethostname(),
        machine=machine,
        search_workers=DESKTOP_WORKERS if machine == "desktop" else 1,
        schedule_workers=SCHEDULE_WORKERS if machine == "desktop" else 1,
        mode=mode,
        design=task.KEY,
        vectors=task.VECTOR_KEY,
        grouped=grouped_confirmation(task),
    )
    if hasattr(task, "MEMBERS"):
        common.update(task.launch_pins(engineering))
    if args.resume:
        check(not args.check, "--check validates new invocations only")
        check(
            args.budget_seconds is None,
            "resume uses remaining allowance",
        )
        old = current(root)
        job = read(old / "launch.json")
        check(
            not (old / "summary.sha256").exists() and all(job[k] == v for k, v in common.items()),
            "completed campaign or changed pins",
        )
        state = json.loads(
            capture("docker", "inspect", "--format", "{{json .State}}", job["container"])
        )
        check(state["Status"] in ("exited", "dead"), "job still active")
        finished = datetime.fromisoformat(state["FinishedAt"].replace("Z", "+00:00")).timestamp()
        approved, spent = allowance(job, finished, args.extend_seconds)
        attempt = job["attempt"] + 1
        source = root / "source"
        for folder in (
            [data / m.selection / "data" for m in task.MEMBERS]
            if hasattr(task, "MEMBERS")
            else [data]
        ):
            if (folder / "identity.json").exists():
                check(
                    (folder / "history.sqlite").is_file() and (data / "binary.json").is_file(),
                    "missing checkpoint",
                )
        check(data.is_dir() and source.is_dir(), "missing launch")
    else:
        check(
            not args.extend_seconds and (engineering or args.budget_seconds is not None),
            "explicit operator --budget-seconds required",
        )
        approved = args.budget_seconds if args.budget_seconds is not None else 900
        spent = 0
        attempt = 1
    seconds = approved - spent
    if task is not cm:
        extra = allow_extension(task) and args.resume and not engineering
        limit = 10800 * len(getattr(task, "MEMBERS", (task,)))
        check(
            extra or (not args.extend_seconds and 0 < approved <= limit),
            f"initial budget must be within {limit} seconds",
        )
        check(
            shutil.disk_usage(Path.home()).free >= (disk_gib(machine, task) + 1) * GIB,
            "insufficient space for evidence and scratch",
        )
    check(seconds >= RESERVE + 60, "less than five minutes remain, return to operator review")
    if not args.resume:
        if not engineering:
            tested = destination("engineering", machine, task)
            receipt = current(tested)
            campaign.receipt(receipt)
            ref = read(receipt / "report.json")
            tested_pins = ref["freeze"]["pins"]
            check(
                ref["study"]["engineering"]
                and tested_pins["revision"] == rev
                and tested_pins["image_id"] == image
                and tested_pins.get("grouped", False) == common["grouped"]
                and tested_pins["width"] == 8
                and tested_pins["search_workers"] == common["search_workers"]
                and tested_pins["schedule_workers"] == common["schedule_workers"]
                and digest(tested / "data/engine") == tested_pins["binary"],
                "run the exact engineering checkout first",
            )
            if task is not cm:
                check(
                    tested_pins["science"]["design"] == task.KEY
                    and tested_pins["science"]["vectors"] == task.VECTOR_KEY,
                    "engineering recipe",
                )
                estimate = task.projection(ref, RESERVE)
                common["estimate"] = estimate
                check(estimate["typical_s"] <= seconds, "approval below the engineering estimate")
                check(
                    estimate["disk_with_margin_bytes"]
                    <= tested_pins["physical"]["disk_quota_bytes"],
                    "engineering evidence projection exceeds quota",
                )
        if args.check:
            check(not root.exists(), "destination already exists")
            print(
                canonical(
                    dict(**common, seconds=seconds, action="preflight only", destination=str(root))
                ).decode()
            )
            return
        root.mkdir(parents=True, exist_ok=False)
        source = pin_checkout(root, rev)
        data.mkdir()
        if not engineering:
            publish(data / "engine", (tested / "data/engine").read_bytes())
            save(data / "binary.json", dict(revision=rev, sha256=tested_pins["binary"]))
            save(data / "admission.json", tested_pins)
    out = root / f"attempt-{attempt:04d}"
    out.mkdir()
    now = time.time()
    job = dict(
        **common,
        attempt=attempt,
        started=now,
        seconds=seconds,
        approved=approved,
        spent=spent,
        deadline=now + seconds,
        container=f"ae-cp{task.DESIGN['checkpoint']}-" + cm.key(str(out))[:12],
    )
    save(out / "launch.json", job)
    save(root / "current.json", dict(attempt=attempt))
    start_container(source, out, "tools/" + Path(script).name, ["-v", f"{data}:/discovery"])


def setup(job, live, task=cm):
    subprocess.run(["git", "config", "--global", "--add", "safe.directory", ROOT], check=True)
    check(
        capture("git", "rev-parse", "HEAD") == job["revision"]
        and not capture("git", "status", "--porcelain")
        and job["design"] == task.KEY
        and job["grouped"] == grouped_confirmation(task)
        and job["vectors"] == task.VECTOR_KEY
        and job["seconds"] + job["spent"] == job["approved"]
        and job["track"] == cm.TRACK,
        "source or budget changed",
    )
    desktop = job["machine"] == "desktop"
    workers = job["search_workers"]
    check(workers == (DESKTOP_WORKERS if desktop else 1), "changed search schedule")
    check(job["schedule_workers"] == (SCHEDULE_WORKERS if desktop else 1), "changed panel schedule")
    required = max(2, contexts(workers)) * GIB
    observed = hardware()
    check(("4090" if desktop else "4060") in observed["gpu"], "unexpected device")
    preset = read(ROOT / f"configs/empty-{job['machine']}.json")
    physical = preset["physical"]
    width = physical["batch_cap"] = 8 if desktop else 2
    disk = physical["disk_quota_bytes"] = min(
        disk_gib(job["machine"], task) * GIB, physical["disk_quota_bytes"]
    )
    save(PRESET, preset)
    save(RAW / "hardware.json", observed)
    preflight(physical, observed, disk, required)
    check(context_probe()["delta_bytes"] <= 512 * MIB, "context overhead")
    meta = DATA / "binary.json"
    if not meta.exists():
        check(
            job["mode"] != "campaign" and not (DATA / "history.sqlite").exists(),
            "missing pinned engine",
        )
        subprocess.run(
            [
                "cmake",
                "-S",
                ".",
                "-B",
                BUILD,
                "-DCMAKE_BUILD_TYPE=Release",
                "-DALGO_EVOLVE_CUDA=ON",
            ],
            check=True,
        )
        subprocess.run(
            ["cmake", "--build", BUILD, "--parallel", "4" if desktop else "2"], check=True
        )
        publish(DATA / "engine", EXE.read_bytes())
        save(meta, dict(revision=job["revision"], sha256=digest(EXE)))
    BUILD.mkdir(exist_ok=True)
    publish(EXE, (DATA / "engine").read_bytes())
    EXE.chmod(0o755)
    check(read(meta) == dict(revision=job["revision"], sha256=digest(EXE)), "engine changed")
    if job["mode"] != "campaign" and job["attempt"] == 1:
        default_test = "tests/test_discovery.py" if task is cm else "tests/test_zero_write.py"
        for backend in ("reference", "cuda"):
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    getattr(task, "ENGINEERING_TEST", default_test),
                    EXE,
                    backend,
                ],
                check=True,
            )
    preflight(physical, hardware(), disk, required)
    live.step("ready", 0, 1, {})
    return dict(
        title=task.TITLE,
        track=task.TRACK,
        revision=job["revision"],
        image_id=job["image_id"],
        binary=digest(EXE),
        physical=physical,
        gpu=observed["gpu"],
        driver=observed["driver"],
        width=width,
        search_workers=workers,
        schedule_workers=job["schedule_workers"],
        window=16,
        mode=job["mode"],
    )


def cpu_time():
    return int((CGROUP / "cpu.stat").read_text().split("usage_usec ")[1].split()[0]) / 1e6


def stress(engine, width, pools, task=cm):
    # Fixed artificial banks never touch the campaign store or its random keys.
    loop = dict(main=[["IMM", 0, 1], ["JNZ", 0, 1]], definitions={})
    fault = dict(main=[["IMM", 0, 16], ["LD", 1, 0]], definitions={})
    long = dict(main=[["ADD", 1, 1, 0]] * 63 + [["OUT", 1]], definitions={})
    start = time.perf_counter()
    seed = task.DESIGN["seeds"]["engineering"]
    version = getattr(task, "VERSION", 1 if task is cm else 2)
    worlds = [
        dict(
            id=i // 2,
            arm=i % 2,
            programs=[loop, fault, long, long] * 16,
            panels=[task.panel(seed, i // 2, i % 2, j) for j in range(16)],
        )
        for i in range(width)
    ]
    result = window(
        engine,
        seed,
        0,
        worlds,
        version=version,
        spacing="ordering" in task.DESIGN,
        selection=getattr(task, "selection", None),
    )
    metrics = dict(
        mixed_window_s=time.perf_counter() - start,
        rounds=16 * width,
        work=sum(w["work"] for w in result["worlds"]),
    )
    for name, control in (("dense", "direct_index"), ("sparse", "zero")):
        p = read(cm.VECTORS)["controls"][control]["program"]
        if version == 3:
            p = task.control("keyed" if name == "dense" else "zero")
        start = time.perf_counter()
        rows = ev.classify(
            engine,
            [material(p)] * (64 * width),
            (pools[task.ARMS[1]] if version == 3 else pools)["screen"],
            width,
            version=version,
        )
        check(
            all(
                ev.bits(r, "ABF" if version == 3 else "ABC") == (7 if name == "dense" else 0)
                for r in rows
            ),
            "stress controls",
        )
        metrics[name] = dict(seconds=time.perf_counter() - start, slots=len(rows), **ev.costs(rows))
    return metrics


def run(job, live, base, store, log, task=cm, *, data=DATA, prior_rounds=0):
    engineering = job["mode"] != "campaign"
    grouped = job.get("grouped", False)
    check(not grouped or grouped_confirmation(task), "unapproved grouped confirmation")
    if "grouped" in job:
        base["grouped"] = grouped
    workers = base["search_workers"]
    pairs, rounds = (4, 4096) if engineering else (64, 4096)
    if engineering and workers > 1:
        pairs, rounds = 24, 512
    analysis = dl
    directed = ev.controls
    if task is not cm:
        import zero_lineage
        import zero_eval

        analysis = zero_lineage
        directed = getattr(task, "directed", zero_eval.directed)
        pairs, rounds = (task.DESIGN["pairs"], task.SCHEDULE["last_bank"])
        if engineering:
            pairs, rounds = (24, 1024) if workers > 1 else (1, 64)
    physical = base["physical"]
    width = base["width"]
    profile = Counter()
    profile["setup_s"] = time.time() - job["started"] if not prior_rounds else 0

    def elapsed():
        return job["spent"] + time.time() - job["started"]

    restart = store.get("restart")
    check(not restart or restart["elapsed_s"] <= elapsed(), "time ledger moved backward")
    devices = PooledDeviceLog(physical, log, contexts(workers))
    phase = "controls"
    metrics = {}
    last = time.perf_counter()
    cpu = cpu_time()
    previous = Counter()

    def split(name):
        nonlocal last, cpu, previous
        now, used = time.perf_counter(), cpu_time()
        metrics[name] = dict(
            wall_s=now - last, cpu_s=used - cpu, device=dict(devices.totals - previous)
        )
        previous = devices.totals.copy()
        last, cpu = now, used

    def admit():
        if time.time() >= job["deadline"] - RESERVE:
            raise Pause()
        check(
            sum(p.stat().st_size for p in data.iterdir() if p.is_file())
            < physical["disk_quota_bytes"] // len(job.get("policies", [None])) - GIB,
            "evidence ceiling",
        )

    def progress(stage, done, n):
        nonlocal phase
        if (
            stage in ("screen", "confirmation") or (task is not cm and stage == "reduction")
        ) and phase != stage:
            split(phase)
            phase = stage
        if stage == "search":
            save(
                OUT / "cursor.json",
                dict(
                    durable_rounds=prior_rounds + done,
                    completed_banks=(prior_rounds + done) // (pairs * 2),
                    approved_s=job["approved"],
                    elapsed_total_s=elapsed(),
                ),
            )
        unit = "island rounds" if stage in ("schedules", "search", "checking") else "islands"
        if stage == "accounting":
            unit = "verified verdicts"
        live.step(stage, done, n, devices.bounds(), unit=unit)
        if (
            stage == "search"
            and job["mode"] == "restart"
            and job["attempt"] == 1
            and ("policies" not in job or prior_rounds)
        ):
            raise Pause()
        admit()

    with (
        Engine(EXE, PRESET, "reference") as cpu_vm,
        Engine(EXE, PRESET, "cuda", device_log=devices) as engine,
    ):
        vectors = directed(cpu_vm)
        check(vectors == directed(engine), "directed parity")
        base.update(nvcc=devices.nvcc, directed=vectors)
        if not engineering:
            tested = read(DATA / "admission.json")
            check(
                all(tested[k] == v for k, v in base.items() if k != "mode"),
                "changed engineering admission",
            )
        split("controls")
        freeze = store.get("freeze")
        if freeze is None:
            pins, seals, pools = task.resolve(
                engineering, pairs, rounds, progress, workers=base["schedule_workers"]
            )
            freeze = dict(**base, science=pins)
            with store.db:
                store.put("schedule", seals)
                store.put("pools", pools)
                store.put("freeze", freeze)
        else:
            pins = freeze["science"]
            check(
                freeze == dict(**base, science=pins)
                and pins["pairs"] == pairs
                and pins["rounds"] == rounds
                and pins["engineering"] == engineering,
                "resume identity",
            )
            seals, pools = store.get("schedule"), store.get("pools")
        manifest = data / "identity.json"
        if manifest.exists():
            check(read(manifest) == freeze, "manifest changed")
        else:
            save(manifest, freeze)
        split("resolve")
        if engineering:
            metrics["stress"] = stress(engine, width, pools, task)
            split("calibration")
        phase = "search"
        search(
            store, engine, pins, seals, width, progress, admit, profile, elapsed, workers=workers
        )
        # Close the search VM before any assessment. No outcomes flow back to breeding.
    with (
        Engine(EXE, PRESET, "reference") as cpu_vm,
        Engine(EXE, PRESET, "cuda", device_log=devices) as engine,
    ):
        split("search")
        phase = "screen"
        options = {"grouped": True} if grouped else {}
        # The coordinator and peer fit within the already admitted search contexts.
        # Limit the new schedule to the grouped desktop association geometry.
        if (
            grouped
            and pins.get("channel_version") == 3
            and width == 8
            and workers == DESKTOP_WORKERS
        ):
            options["parallel_screen"] = True
            profile["screen_vms"] = 2
        analysis.assess(store, engine, cpu_vm, pins, pools, width, progress, admit, **options)
        split(phase)
    phase = "verify"
    study = report.verify_store(store, freeze, progress, admit)
    if store.accounting_s is not None:
        profile["accounting_s"] = store.accounting_s
    split("verify_and_reduce" if task is cm else phase)
    store.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    check(
        store.db.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete", "unsealed journal"
    )
    path = data / "history.sqlite"
    admit()
    live.step("publication", pairs, pairs, devices.bounds())
    result = dict(
        title=task.TITLE,
        track=task.TRACK,
        study=study,
        freeze=dict(launch=job, pins=freeze),
        profile=dict(profile),
        phases=metrics,
        device=devices.summary(),
        store_bytes=path.stat().st_size,
        store_sha256=digest(path),
    )
    admit()
    return result


def worker(task=cm):
    signal.signal(signal.SIGTERM, campaign.interrupt)
    live = Live(OUT)
    job = read(OUT / "launch.json")
    with (DATA / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        base = setup(job, live, task)
        with gzip.open(RAW / "plans.gz", "wb", compresslevel=1) as log:
            if hasattr(task, "MEMBERS"):
                return task.sequence(job, live, base, log)
            store = Archive(DATA / "history.sqlite")
            with closing(store.db):
                try:
                    save(RAW / "checked.json", run(job, live, base, store, log, task))
                except Pause:
                    cursor = store.get("cursor") or dict(windows=0)
                    save(
                        OUT / "paused.json",
                        dict(title=task.TITLE, track=task.TRACK, rounds=cursor["windows"] * 16),
                    )


def progress_report(out):
    data = status(out, campaign.checksums)
    job = read(out / "launch.json")
    if (out / "cursor.json").exists():
        data.update(read(out / "cursor.json"))
    if "elapsed_s" in data:
        data["elapsed_total_s"] = job["spent"] + data["elapsed_s"]
    if (out / "paused.json").exists() and data.get("container") == "exited":
        data.update(state="paused", durable_rounds=read(out / "paused.json")["rounds"])
    if data["state"] == "success":
        result = read(out / "report.json")
        data["durable_rounds"] = result["study"]["search"]["totals"]["island_rounds"]
        data["resources"] = result["resources"]["monitor"]
        device = result["device"]
        data["device_peaks"] = device.get("aggregate_bounds", device["peaks"])
    if data.get("phase") == "search":
        data["durable_rounds"] = data.get("prior_rounds", 0) + data["completed"]
    if "durable_rounds" in data:
        data.update(proposals=data["durable_rounds"] * 63, traces=data["durable_rounds"] * 768)
    data.update(approved_s=job["approved"], prior_s=job["spent"])
    return data


def main(task=cm, script=__file__):
    parser = argparse.ArgumentParser(description=task.TITLE)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("launch", "read", "verify", "status", "case", "export"):
        c = sub.add_parser(name)
        modes = c.add_mutually_exclusive_group()
        modes.add_argument(
            "--engineering",
            dest="mode",
            action="store_const",
            const="engineering",
            default="campaign",
        )
        modes.add_argument("--pause-test", dest="mode", action="store_const", const="restart")
        c.add_argument("--machine", choices=("desktop", "laptop"), default="desktop")
        if name == "launch":
            c.add_argument("--budget-seconds", type=int)
            c.add_argument(
                "--check",
                action="store_true",
                help="validate launch pins without starting Docker or creating a run",
            )
            c.add_argument("--resume", action="store_true")
            if allow_extension(task):
                c.add_argument("--extend-seconds", type=int, default=0)
            else:
                c.set_defaults(extend_seconds=0)
        if name in ("case", "export"):
            c.add_argument("island", type=int)
            if hasattr(task, "MEMBERS"):
                c.add_argument("--policy", choices=task.POLICIES, required=True)
        if name == "export":
            c.add_argument(
                "lead",
                choices=("A", "AB", "ABC", "champion", "chain")
                if task is cm
                else task.DESIGN["assessment"]["slots"],
            )
            c.add_argument("out", type=Path)
    p = sub.add_parser("replay")
    p.add_argument("path", type=Path)
    p.add_argument("--exe", required=True, type=Path)
    if hasattr(task, "MEMBERS"):
        p.add_argument("--policy", choices=task.POLICIES, required=True)
    sub.add_parser("worker")
    sub.add_parser("supervise")
    args = parser.parse_args()
    if args.command == "supervise":
        monitor = Monitor(OUT, read(OUT / "launch.json"), measure_phase="search")
        return supervise(script, report.publish, monitor=monitor)
    if args.command == "worker":
        return worker(task)
    try:
        if args.command == "launch":
            return launch(args, task, script)
        if args.command == "replay":
            result = report.replay(args.path, args.exe, selection=getattr(args, "policy", None))
        else:
            root = destination(args.mode, args.machine, task)
            out = current(root)
            if args.command == "status":
                result = progress_report(out)
            else:
                brief = campaign.receipt(out)
                if args.command == "read":
                    print(brief, end="")
                    return
                r = read(out / "report.json")
                if args.command == "verify":
                    result = (
                        task.verify(root, out, r)
                        if hasattr(task, "MEMBERS")
                        else report.verify(root, out, r)
                    )
                else:
                    if hasattr(task, "MEMBERS"):
                        root, r = task.member_report(root, r, args.policy)
                    check(0 <= args.island < len(r["study"]["catalog"]), "unknown island")
                    result = (
                        r["study"]["catalog"][args.island]
                        if args.command == "case"
                        else report.artifact(root, r, args.island, args.lead, args.out)
                    )
        print(canonical(result).decode())
    except (ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())
