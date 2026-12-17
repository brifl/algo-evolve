"""Detached archive analysis. Engineering uses a separate synthetic source and destination."""

import argparse
from collections import Counter
from contextlib import closing
import fcntl
import gzip
import os
from pathlib import Path
import signal
import socket
import time

import bank_report
import bank_rules as rules
import bank_store
import campaign
from campaign_progress import Live, Monitor, status
from campaign_tuning import headroom
from checkpoint5 import (
    EXE,
    IMAGE,
    OUT,
    ROOT,
    capture,
    hardware,
    pin_checkout,
    preflight,
    start_container,
)
from checkpoint5_summary import GIB, MIB, canonical, check, read, save, sha, publish
from checkpoint6 import RAW, prepare, supervise
from dictionary_engine import Engine
from opportunity_run import plan_summary
from paired_results import digest
import tournament_run as run

ARCHIVE = Path("/archive")
WORK = Path("/analysis")
PAIRS = 31
DISK = 48 * GIB
RESERVE = 300
SECONDS = 3600


def destination(engineering):
    return campaign.destination("final-banks-v2-eng" if engineering else "final-banks-v2")


def launch(engineering, resume, *, pause_test=False):
    check(not pause_test or (engineering and not resume), "pause test requires a fresh fixture")
    config = rules.configuration()
    name = config["source"]["campaign"]
    image = campaign.configuration(name)[0]["image_id"]
    check(capture("docker", "image", "inspect", "--format", "{{.Id}}", IMAGE) == image, "image pin")
    root = destination(engineering)
    archive = campaign.destination(name) / "evidence"
    check(engineering or (archive / "summary.sha256").is_file(), "missing archive receipt")
    check(not root.resolve().is_relative_to(archive.resolve()), "output inside archive")
    rev = capture("git", "-C", ROOT, "rev-parse", "HEAD")
    check(not capture("git", "-C", ROOT, "status", "--porcelain"), "use a clean checkout")
    work = root / "data"
    restore = None
    recovery = None
    if not engineering and (root / "recovery.json").is_file():
        recovery = read(root / "recovery.json")
        expected = config["recovery"]
        restore = expected["binary_sha256"]
        check(
            recovery["previous"] == expected
            and recovery["completed"] == expected["pairs"]
            and recovery["revision"] == rev
            and recovery["config_sha256"] == rules.CONFIG_KEY
            and digest(work / "engine") == restore
            and (work / "banks.sqlite").is_file(),
            "changed recovery pins",
        )
    elif not engineering:
        check(
            not campaign.destination("final-banks-v1").exists(),
            "preserve the interrupted analysis, prepare recovery first",
        )
    if resume:
        source = root / "source"
        previous = current(root)
        job = read(previous / "launch.json")
        check(
            not (previous / "summary.sha256").exists()
            and job["revision"] == rev
            and job["mode"] == ("engineering" if engineering else "archive")
            and job["image_id"] == image
            and job["config_sha256"] == rules.CONFIG_KEY
            and job["seconds"] == SECONDS
            and job["recovery"] == recovery
            and work.is_dir(),
            "completed or changed pins",
        )
        check(
            capture("docker", "inspect", "--format", "{{.State.Status}}", job["container"])
            in ("exited", "dead"),
            "invocation still running",
        )
        attempt = job["attempt"] + 1
        if recovery:
            check(job["restore_sha256"] == restore, "recovery binary changed")
        elif (work / "binary.json").is_file():
            first = read(work / "binary.json")["attempt"]
            identity = read(root / f"attempt-{first:04d}/raw/identity.json")
            restore = identity["binary_sha256"]
            check(
                identity["launch"]["revision"] == rev and digest(work / "engine") == restore,
                "saved engine mismatch",
            )
        else:
            check(not (work / "banks.sqlite").exists(), "missing engine pin")
    elif recovery:
        check(
            not (root / "current.json").exists()
            and digest(work / "banks.sqlite") == recovery["database_sha256"],
            "already started or changed recovery database",
        )
        source = root / "source"
        attempt = 1
    else:
        root.mkdir(parents=True, exist_ok=False)
        source = pin_checkout(root, rev)
        work.mkdir()
        attempt = 1
    data = root / f"attempt-{attempt:04d}"
    data.mkdir()
    mounts = ["-v", f"{work}:/analysis"]
    if not engineering:
        mounts.extend(["-v", f"{archive}:/archive:ro"])
    job = dict(
        host=socket.gethostname(),
        revision=rev,
        machine="desktop",
        image_id=image,
        config_sha256=rules.CONFIG_KEY,
        mode="engineering" if engineering else "archive",
        attempt=attempt,
        restore_sha256=restore,
        recovery=recovery,
        pause_test=pause_test,
        seconds=SECONDS,
        deadline=time.time() + SECONDS,
        container="ae-cp17-" + sha(os.fsencode(data))[:12],
    )
    save(data / "launch.json", job)
    # Record the attempt before Docker can start. An existing output is never overwritten.
    save(root / "current.json", dict(attempt=attempt))
    start_container(source, data, "tools/final_banks.py", mounts)


def current(root):
    return root / f"attempt-{read(root / 'current.json')['attempt']:04d}"


class DeviceLog:
    def __init__(self, physical, file):
        self.physical, self.file = physical, file
        self.peaks, self.totals = Counter(), Counter()
        self.nvcc = None
        self.calls = 0

    def __call__(self, p):
        data = plan_summary([p], self.physical)
        check(
            p["batch"] <= rules.WIDTH
            and data["peaks"]["traffic_bytes"]
            <= self.physical["pinned_staging_bytes"]
            <= 256 * MIB,
            "analysis request bound",
        )
        self.nvcc = self.nvcc or p["build_nvcc"]
        check(self.nvcc == p["build_nvcc"], "toolkit drift")
        self.peaks |= data["peaks"]
        self.totals.update(data["totals"])
        self.calls += 1
        self.file.write(canonical(p) + b"\n")

    def summary(self):
        return dict(calls=self.calls, peaks=self.peaks, totals=self.totals, nvcc=self.nvcc)


def fixture(engine, root, n):
    """Only the engineering key. No original challenges or campaign audit."""
    recipe = campaign.configuration("panel-diversity")[1]
    spec = run.manifest(recipe["engineering_seed"], n, recipe)
    root.mkdir()
    save(root / "manifest.json", spec)
    seals = []
    bank = rules.founders()
    for index, ids in run.batches(n):
        part, _ = run.select(engine, root, spec, index, ids, rules.WIDTH, bank)
        seals.extend(part)
    save(root / "seal.json", seals)
    save(
        root / "challenge.json",
        dict(cases=rules.challenge_cases(spec["seed"]), seal=rules.key(seals)),
    )


class PooledDeviceLog(DeviceLog):
    """Enforce the common budget even if every context hits its peak together."""

    def __init__(self, physical, stream, workers):
        super().__init__(physical, stream)
        self.workers = workers

    def __call__(self, plan):
        super().__call__(plan)
        check(
            self.peaks["estimated_attributable_peak_bytes"] <= GIB
            and self.workers * self.peaks["estimated_attributable_peak_bytes"]
            <= self.physical["vram_ceiling_bytes"]
            and self.workers * self.peaks["traffic_bytes"] <= self.physical["pinned_staging_bytes"],
            "aggregate device budget",
        )

    def bounds(self):
        return {k: self.workers * v for k, v in self.peaks.items()}

    def summary(self):
        return dict(**super().summary(), workers=self.workers, aggregate_bounds=self.bounds())


class Pause(Exception):
    pass


def projection(report, db_bytes):
    n = report["pairs"]
    target = rules.configuration()["source"]["pairs"]
    factor = target / n
    timing = report["timing"]
    # Includes every transaction, checkpoint check and report reduction. Large indexes,
    # storage contention and different survival fractions are outside this small sample.
    point = timing["analysis_s"] * factor
    return dict(
        fixture_pairs=n,
        target_pairs=target,
        scaled_analysis_s=point,
        planning_s=2 * point + report["setup_s"] + RESERVE,
        scaled_store_bytes=int(factor * db_bytes),
        reserved_bytes=DISK,
        usable_per_invocation_s=SECONDS - RESERVE - report["setup_s"],
    )


def analyze(job, identity, live, engineering):
    physical = identity["physical"]
    start = time.perf_counter()
    with gzip.open(RAW / "plans.jsonl.gz", "wb", compresslevel=1) as stream:
        devices = DeviceLog(physical, stream)
        with Engine(EXE, RAW / "preset.json", "cuda", device_log=devices) as engine:
            if engineering:
                root = WORK / "fixture"
                if not root.exists():
                    stage = WORK / f"fixture-{job['attempt']}.tmp"
                    fixture(engine, stage, PAIRS)
                    stage.rename(root)
                source = rules.Source(root, fixture_pairs=PAIRS)
            else:
                source = rules.Source(
                    ARCHIVE,
                    progress=lambda done, n: live.step("input preflight", done, n, devices.peaks),
                )
            pins = dict(
                revision=job["revision"],
                image_id=job["image_id"],
                config_sha256=rules.CONFIG_KEY,
                mode=job["mode"],
                seconds=SECONDS,
                binary=identity["binary_sha256"],
                inputs=identity["input_sha256"],
                physical=physical,
                driver=identity["driver"],
                gpu=identity["gpu"],
                source=source.receipt,
                manifest_sha256=rules.key(source.spec),
                source_seal=rules.key(source.seals),
                settings=source.settings,
                pairs=source.n,
                first_cases=rules.FIRST,
                program_batch=bank_store.CHUNK,
                reserve_s=RESERVE,
                disk_bytes=DISK,
            )
            if job["recovery"]:
                check(
                    rules.key(pins) == job["recovery"]["pins_sha256"], "recovery identity mismatch"
                )
            save(RAW / "pins.json", pins)
            preflight(physical, hardware(), DISK, GIB)
            headroom(OUT, physical)
            checked = time.perf_counter()

            high_water = 0
            boundary = time.monotonic()

            def progress(phase, done, plan):
                nonlocal high_water, boundary
                now = time.monotonic()
                if phase in ("election", "validation", "reduction"):
                    high_water = max(high_water, now - boundary)
                boundary = now
                live.step(phase, done, plan, devices.peaks)
                if engineering and job["pause_test"] and phase == "validation":
                    raise Pause()

            def admit():
                # Keep the publication reserve intact even for slower index writes
                # and batches with unusually many validation survivors.
                if time.time() + 4 * high_water >= job["deadline"] - RESERVE:
                    raise Pause()
                check(
                    sum(p.stat().st_size for p in WORK.iterdir() if p.is_file()) < DISK - GIB,
                    "analysis storage reserve",
                )

            path = WORK / "banks.sqlite"
            if job["recovery"]:
                check(path.exists(), "missing recovery database")
            store = bank_store.Store(path, pins)
            with closing(store.db):
                if job["recovery"]:
                    check(
                        store.get("import")
                        == dict(
                            completed=job["recovery"]["completed"],
                            programs=job["recovery"]["programs"],
                            previous_pins=job["recovery"]["previous"]["pins_sha256"],
                        ),
                        "missing recovery provenance",
                    )
                costs = bank_store.run(store, engine, source, progress, admit)
                reduction = time.perf_counter()
                report = bank_report.reduce(store, RAW / "pairs.csv.gz", progress, admit)
                check(
                    report["pairs"] == source.n and store.get("seal") == costs["seal"],
                    "result size",
                )
    finish = time.perf_counter()
    live.step("publication", source.n, source.n, devices.peaks)
    check(not engineering or devices.calls > 0, "missing GPU plans")
    usage = report["logical_validation"]
    election = costs["election"]
    validation = costs["validation"]
    check(
        election["logical_traces"] == source.n * 128 * 24
        and 0 < election["traces"] <= election["logical_traces"]
        and validation["traces"] <= usage["traces"] <= usage["maximum_traces"],
        "logical coverage",
    )
    costs["reuse"] = dict(
        election_scores=(election["logical_traces"] - election["traces"]) // 12,
        validation_slots=usage["eligible_slots"] - validation["eligible"],
        validation_cases_skipped=validation["eligible"] * 160 - validation["traces"],
    )
    report.update(
        engineering=engineering,
        device=devices.summary(),
        charges=costs,
        setup_s=identity["setup_s"],
        tests=identity["tests"],
        compiler=identity["compiler"],
        timing=dict(
            source_s=checked - start,
            analysis_s=finish - checked,
            longest_progress_interval_s=high_water,
            reduction_s=finish - reduction,
        ),
        verified_pairs=source.n,
        flags_sha256=digest(RAW / "pairs.csv.gz"),
        cases_sha256=digest(RAW / "cases.sha256"),
        store_bytes=path.stat().st_size,
        store_sha256=digest(path),
    )
    if engineering and job["attempt"] == 1:
        report["projection"] = projection(report, path.stat().st_size)
    save(RAW / "checked.json", report)


def worker():
    signal.signal(signal.SIGTERM, campaign.interrupt)
    job = read(OUT / "launch.json")
    live = Live(OUT)
    engineering = job["mode"] == "engineering"
    check(
        job["mode"] in ("engineering", "archive")
        and job["machine"] == "desktop"
        and job["config_sha256"] == rules.CONFIG_KEY
        and job["seconds"] == SECONDS
        and job["image_id"] == campaign.configuration("panel-diversity")[0]["image_id"],
        "invocation identity",
    )
    check(engineering or os.statvfs(ARCHIVE).f_flag & os.ST_RDONLY, "archive must be read-only")
    with (WORK / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        prepare(
            job["mode"],
            rules.WIDTH,
            campaign.inputs,
            rules.CONFIG,
            dict(disk_bytes=DISK, full_seconds=RESERVE),
            33,
            restore_binary=WORK / "engine" if job["restore_sha256"] else None,
        )
        if not job["restore_sha256"]:
            check(not (WORK / "banks.sqlite").exists(), "cannot rebuild a pinned analysis")
            publish(WORK / "engine", EXE.read_bytes())
            save(WORK / "binary.json", dict(attempt=job["attempt"]))
        try:
            analyze(job, read(RAW / "identity.json"), live, engineering)
        except Pause:
            save(OUT / "paused.json", dict(checked_boundary=True))


def summarize(out):
    try:
        resources = read(out / "status.json")
        job = read(out / "launch.json")
        check(
            resources["status"] == "complete" and resources["launch_sha256"] == rules.key(job),
            "worker failed",
        )
        if (out / "paused.json").is_file():
            publish(
                out / "summary.md", b"Paused at a committed boundary. Resume with the same pins.\n"
            )
            return dict(status="complete")
        raw = out / "raw"
        report = read(raw / "checked.json")
        pins = read(raw / "pins.json")
        n = PAIRS if report["engineering"] else rules.configuration()["source"]["pairs"]
        check(
            report["pairs"] == pins["pairs"] == report["primary"]["pairs"] == n
            and pins["mode"]
            == job["mode"]
            == ("engineering" if report["engineering"] else "archive")
            and pins["binary"] == read(raw / "identity.json")["binary_sha256"]
            and pins["revision"] == job["revision"]
            and report["flags_sha256"] == digest(raw / "pairs.csv.gz")
            and report["cases_sha256"] == digest(raw / "cases.sha256")
            and report["store_bytes"] + resources["raw"]["bytes"] <= DISK,
            "incomplete analysis",
        )
        report.update(freeze=dict(launch=job, pins=pins), resources=resources, status="complete")
        return campaign.issue(out, report, bank_report.brief(report))
    except Exception:
        publish(
            out / "summary.md",
            b"Incomplete analysis. Inspect worker.log and the last checkpoint.\n",
        )
        raise


def lookup(root, out, b):
    campaign.receipt(out)
    report = read(out / "report.json")
    check(0 <= b < report["pairs"], "pair index")
    path = root / "data/banks.sqlite"
    check(path.stat().st_size == report["store_bytes"], "store size")
    proofs = out / "raw/cases.sha256"
    check(digest(proofs) == report["cases_sha256"], "case index")
    store = bank_store.Store.readonly(path)
    with closing(store.db), proofs.open("rb") as f:
        item = store.bank(b)
        record = bank_report.case(item, store.outcomes(item))
        f.seek(b * 32)
        check(record["pair"] == b and f.read(32).hex() == rules.key(record), "case binding")
        return record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("launch", "read", "status", "case"):
        parser = sub.add_parser(command)
        parser.add_argument("--engineering", action="store_true")
        if command == "launch":
            parser.add_argument("--resume", action="store_true")
            parser.add_argument(
                "--pause-test",
                action="store_true",
                help="stop an engineering fixture after one validation batch",
            )
        if command == "case":
            parser.add_argument("pair", type=int)
    sub.add_parser("worker")
    sub.add_parser("supervise")
    args = p.parse_args()
    if args.command == "worker":
        return worker()
    if args.command == "supervise":
        signal.signal(signal.SIGTERM, campaign.interrupt)
        return supervise(__file__, summarize, monitor=Monitor(OUT, read(OUT / "launch.json")))
    try:
        if args.command == "launch":
            return launch(args.engineering, args.resume, pause_test=args.pause_test)
        root = destination(args.engineering)
        out = current(root)
        if args.command == "read":
            print(campaign.receipt(out), end="")
        elif args.command == "case":
            print(canonical(lookup(root, out, args.pair)).decode())
        else:
            data = status(out, campaign.checksums)
            if (out / "paused.json").exists() and data.get("container") == "exited":
                data["state"] = "paused"
            print(canonical(data).decode())
    except (ValueError, OSError) as e:
        p.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())
