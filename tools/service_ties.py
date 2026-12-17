"""Detached scoring of saved final banks, with VM-free verification and case lookup."""

import argparse
import gzip
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

import bank_scores as scores
from bank_rules import key
import campaign
from campaign_progress import Live, Monitor, status
from campaign_tuning import headroom
from checkpoint5 import (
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
from final_banks import DeviceLog, destination as bank_root
from paired_results import digest
import tie_report

ARCHIVE = Path("/archive")
TABLE = "scores.jsonl.gz"
SECONDS = 6 * 3600
DISK = GIB


def destination(engineering):
    return campaign.destination("service-ties-v1" + ("-eng" if engineering else ""))


def launch(engineering):
    source = bank_root(False)
    root = destination(engineering)
    image = scores.reference()["freeze"]["pins"]["image_id"]
    check(capture("docker", "image", "inspect", "--format", "{{.Id}}", IMAGE) == image, "image pin")
    check(not root.resolve().is_relative_to(source.resolve()) and source.is_dir(), "archive path")
    rev = capture("git", "-C", ROOT, "rev-parse", "HEAD")
    check(not capture("git", "-C", ROOT, "status", "--porcelain"), "use a clean checkout")
    root.mkdir(parents=True, exist_ok=False)
    checkout = pin_checkout(root, rev)
    data = root / "evidence"
    data.mkdir()
    save(
        data / "launch.json",
        dict(
            host=socket.gethostname(),
            revision=rev,
            machine="desktop",
            image_id=image,
            config_sha256=scores.CONFIG_KEY,
            mode="engineering" if engineering else "archive",
            seconds=SECONDS,
            deadline=time.time() + SECONDS,
            container="ae-cp18-" + sha(os.fsencode(data))[:12],
        ),
    )
    start_container(checkout, data, "tools/service_ties.py", ["-v", f"{source}:/archive:ro"])


def reduce_table(path, binding, n):
    records = scores.records(path, binding, n)
    checks = scores.configuration()["checks"] if binding["mode"] == "archive" else None
    return tie_report.summarize(records, n, checks)


def worker():
    signal.signal(signal.SIGTERM, campaign.interrupt)
    job = read(OUT / "launch.json")
    live = Live(OUT)
    check(os.statvfs(ARCHIVE).f_flag & os.ST_RDONLY, "archive must be read-only")
    db, raw, report = scores.archive(ARCHIVE)
    pins = report["freeze"]["pins"]
    git = ("git", "-c", f"safe.directory={ROOT}")
    check(
        job["revision"] == capture(*git, "rev-parse", "HEAD")
        and not capture(*git, "status", "--porcelain")
        and job["machine"] == "desktop"
        and job["image_id"] == pins["image_id"]
        and job["mode"] in ("engineering", "archive")
        and job["seconds"] == SECONDS
        and job["config_sha256"] == scores.CONFIG_KEY,
        "analysis identity",
    )
    observed = hardware()
    physical = pins["physical"]
    check(observed["gpu"] == pins["gpu"] and observed["driver"] == pins["driver"], "GPU or driver")
    preflight(physical, observed, DISK, GIB)
    check(context_probe()["delta_bytes"] <= 512 * MIB, "context exceeds allowance")
    preset = RAW / "preset.json"
    save(preset, read(raw / "preset.json"))
    # The archived file has no execute bit. Only chmod the private, verified copy.
    exe = Path("/tmp/engine")
    publish(exe, (ARCHIVE / "data/engine").read_bytes())
    check(digest(exe) == pins["binary"], "VM binary")
    exe.chmod(0o755)
    engineering = job["mode"] == "engineering"
    if engineering:
        # Exercise the identical path with synthetic slots and cold CPU reference scores.
        raw = RAW / "fixture"
        subprocess.run(
            [sys.executable, "-B", ROOT / "tests/test_service_ties.py", exe, "reference", raw],
            check=True,
        )
        db, report = raw / "banks.sqlite", read(raw / "fixture.json")
    binding = dict(
        mode=job["mode"],
        revision=job["revision"],
        config_sha256=scores.CONFIG_KEY,
        report_sha256=digest(raw / "fixture.json")
        if engineering
        else scores.configuration()["source"]["report_sha256"],
        binary=pins["binary"],
        flags_sha256=report["flags_sha256"],
        store_sha256=report["store_sha256"],
        cases_sha256=report["cases_sha256"],
        settings=report["freeze"]["pins"]["settings"],
    )
    path = RAW / TABLE
    start = time.perf_counter()
    with gzip.open(RAW / "plans.jsonl.gz", "wb", compresslevel=1) as stream:
        device = DeviceLog(physical, stream)
        with Engine(exe, preset, "cuda", device_log=device) as engine:
            executed = scores.collect(
                engine,
                db,
                raw,
                report,
                path,
                binding,
                lambda done, n: live.step("scoring", done, n, device.peaks),
            )
    end = time.perf_counter()
    study = reduce_table(path, binding, report["pairs"])
    reduced = time.perf_counter()
    live.step("publication", study["pairs"], study["pairs"], device.peaks)
    headroom(OUT, physical)
    logical = study["logical"]
    check(
        device.nvcc == scores.reference()["device"]["nvcc"]
        and device.calls == executed["calls"]
        and all(
            0 < executed[k] == study["unique"][k] <= logical[k] for k in ("traces", "work", "bill")
        ),
        "device identity or execution totals",
    )
    if engineering:
        check(
            key(list(scores.records(path, binding, study["pairs"]))) == report["reference_scores"],
            "CUDA and cold reference disagree",
        )
    save(
        RAW / "checked.json",
        dict(
            study=study,
            verified_pairs=study["pairs"],
            executed=executed,
            reused_scores=(logical["traces"] - executed["traces"]) // 12,
            timing=dict(scoring_s=end - start, reduction_s=reduced - end),
            freeze=dict(
                launch=job,
                binding=binding,
                physical=physical,
                gpu=observed["gpu"],
                driver=observed["driver"],
            ),
            device=device.summary(),
            table_sha256=digest(path),
            table_bytes=path.stat().st_size,
        ),
    )


def issue(out):
    resources, job = read(out / "status.json"), read(out / "launch.json")
    check(
        resources["status"] == "complete" and resources["launch_sha256"] == key(job),
        resources["error"] or "incomplete worker",
    )
    report = read(out / "raw/checked.json")
    check(
        report["freeze"]["launch"] == job
        and resources["raw"]["bytes"] <= DISK
        and report["table_sha256"] == digest(out / "raw" / TABLE),
        "publication binding",
    )
    report.update(status="complete", resources=resources)
    return campaign.issue(out, report, tie_report.brief(report))


def inspect(out, pair=None):
    """Verify totals or show one pair from the local table, independently of the source or VM."""
    brief = campaign.receipt(out)
    report = read(out / "report.json")
    binding = report["freeze"]["binding"]
    job = read(out / "launch.json")
    path = out / "raw" / TABLE
    check(
        report["freeze"]["launch"] == job
        and report["resources"] == read(out / "status.json")
        and binding["config_sha256"] == scores.CONFIG_KEY
        and binding["mode"] == job["mode"]
        and (
            binding["mode"] == "engineering"
            or binding["report_sha256"] == scores.configuration()["source"]["report_sha256"]
        )
        and digest(path) == report["table_sha256"],
        "damaged election table or binding",
    )
    n = report["verified_pairs"]
    if pair is None:
        check(
            inventory(out / "raw") == report["resources"]["raw"]
            and reduce_table(path, binding, n) == report["study"]
            and brief == tie_report.brief(report),
            "offline totals disagree",
        )
        return dict(verified_pairs=n, table_sha256=report["table_sha256"])
    check(0 <= pair < n, "pair index")
    for data in scores.records(path, binding, n):
        if data["pair"] == pair:
            return tie_report.describe(data)
        if data["pair"] > pair:
            break
    return dict(pair=pair, arms=dict.fromkeys(tie_report.ARMS))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("launch", "read", "status", "verify", "case"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--engineering", action="store_true")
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
    out = destination(args.engineering) / "evidence"
    try:
        if args.command == "launch":
            return launch(args.engineering)
        if args.command == "read":
            print(campaign.receipt(out), end="")
            return
        result = (
            status(out, campaign.checksums)
            if args.command == "status"
            else inspect(out, getattr(args, "pair", None))
        )
        print(canonical(result).decode())
    except (OSError, ValueError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())
