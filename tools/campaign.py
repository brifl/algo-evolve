"""Detached paired studies. Calibrate and admit one fixed sample on the same GPU."""

import argparse
from collections import Counter
import gzip
from math import ceil
from pathlib import Path
import re
import signal
import time

from checkpoint5 import EXE, OUT, ROOT, capture, hardware, launch, preflight
from checkpoint5_summary import GIB, canonical, check, publish, read, save, sha
from checkpoint6 import RAW, prepare, supervise
from campaign_progress import Live, Monitor, status
from campaign_tuning import calibrate, headroom, select
from experiment import export
from opportunity_run import plan_summary
from paired_protocol import recipe_digest, valid_label
from paired_results import brief, digest, reduce_pairs
import tournament_run as run
from verification_pipeline import Pipeline


def configuration(name):
    check(valid_label(name), "invalid name")
    config = read(ROOT / "configs/campaigns" / (name + ".json"))
    recipe = read(ROOT / "configs/studies" / (name + ".json"))
    check(
        config["schema"] == "algo-evolve.campaign/1"
        and recipe["name"] == name
        and recipe_digest(recipe) == config["recipe_sha256"]
        and re.fullmatch("sha256:[0-9a-f]{64}", config["image_id"])
        and type(config["seconds"]) is int
        and 120 <= config["seconds"] <= 21600,
        "campaign or recipe drift",
    )
    return config, recipe


def inputs():
    paths = (
        capture(
            "git",
            "ls-files",
            "-z",
            "--",
            "CMakeLists.txt",
            "src",
            "include",
            "tests",
            "tools",
            "configs",
            "docs/fixtures",
        )
        .strip("\0")
        .split("\0")
    )
    return {p: digest(ROOT / p) for p in paths}


class Devices:
    """Check and stream each plan immediately. Keep only totals and high-water marks."""

    def __init__(self, stream, physical, bounds):
        self.stream, self.physical, self.bounds = stream, physical, bounds
        self.peaks, self.totals, self.compute = Counter(), Counter(), Counter()
        self.calls = 0
        self.nvcc = None

    def __call__(self, p):
        data = plan_summary([p], self.physical)
        check(
            data["peaks"]["traffic_bytes"]
            <= min(self.bounds["staging_bytes"], self.physical["pinned_staging_bytes"]),
            "staging limit",
        )
        self.peaks |= data["peaks"]
        self.totals.update(data["totals"])
        self.nvcc = self.nvcc or p["build_nvcc"]
        check(self.nvcc == p["build_nvcc"], "toolkit drift")
        selection = self.calls < self.bounds["batches"]
        if selection:
            n = self.bounds["pairs"] - self.calls * run.BATCH
            check(p["batch"] == min(run.DESKTOP_WIDTH, 2 * n), "selection batch")
        else:
            check(p["batch"] <= 8, "challenge width")
        self.compute["selection" if selection else "challenge"] += p["measurement"][
            "compute_and_breed_ns"
        ]
        self.stream.write(canonical(p) + b"\n")
        self.calls += 1

    def summary(self):
        check(self.compute["selection"] > 0 and self.compute["challenge"] > 0, "missing GPU timing")
        return dict(
            peaks=self.peaks,
            totals=self.totals,
            calls=self.calls,
            nvcc=self.nvcc,
            gpu_seconds={k: v / 1e9 for k, v in self.compute.items()},
        )


def estimate(timing, gpu, target):
    """Charge the slowest engineering batch per phase plus extra cap-scaled compute."""
    worst = run.limits(run.CAL_BLOCKS)
    v = timing["verification"]
    n = worst["batches"]
    series = [[r["seconds"] for r in timing[k]] for k in ("selection", "challenge")]
    series.append(v["per_batch"])
    check(
        all(len(s) == n and min(s) > 0 for s in series)
        and v["additional_traces"] == worst["additional_traces"],
        "incomplete calibration",
    )
    extra = (
        sum(
            gpu[k] * worst[field] / v[field]
            for k, field in (("selection", "selection_work"), ("challenge", "additional_work"))
        )
        / n
    )
    per_batch = sum(map(max, series)) + extra
    # Setup, manifest construction and calibration have already elapsed. Leave room
    # for bookkeeping, reduction, hashing and the supervisor's own deadline reserve.
    return dict(
        per_batch_s=per_batch,
        extra_s=extra,
        required_s=ceil(1.35 * per_batch * target["batches"]) + 420,
    )


def admit(admission, remaining):
    check(
        0 < admission["required_s"] < remaining,
        f"Insufficient time. Need {admission['required_s']} s, have {remaining:.0f} s.",
    )


def execute(root, spec, label, physical, profile, live):
    check(profile in ("serial", "overlap"), "unknown schedule")
    root.mkdir()
    start = time.perf_counter()
    with gzip.open(root / "devices.jsonl.gz", "wb", compresslevel=1) as f:
        devices = Devices(f, physical, spec["bounds"])
        live.begin(root.name, spec["bounds"]["pairs"], profile, devices.peaks)

        def consume(emit=None, pipeline=None):
            run.execute(
                root,
                EXE,
                RAW / "preset.json",
                spec,
                run.DESKTOP_WIDTH,
                emit=emit,
                device_log=devices,
                pipeline=pipeline,
                progress=live.update,
            )
            save(root / "device.json", devices.summary())
            live.update("publication", None)

        if profile == "overlap":
            with Pipeline(root, label, live.update) as pipeline:
                consume(pipeline=pipeline)
                pipeline.publish()
        else:
            export(spec, root / "results", consume, scope=label)
    return time.perf_counter() - start


ENGINEERING_S = 900


def interrupt(*_):
    raise InterruptedError("campaign interrupted")


def worker():
    signal.signal(signal.SIGTERM, interrupt)
    live = Live(OUT)
    job = read(OUT / "launch.json")
    name = job["campaign"]
    config, recipe = configuration(name)
    engineering = job["mode"] == "engineering"
    check(
        job["machine"] == "desktop"
        and job["mode"] in ("engineering", "experiment")
        and job["image_id"] == config["image_id"]
        and job["seconds"] == (ENGINEERING_S if engineering else config["seconds"]),
        "launch mismatch",
    )
    n = recipe["target_pairs"]
    bounds = run.limits(n, maximum=n)
    budget = run.limits(8 * run.CAL_BLOCKS) if engineering else bounds
    prepare(
        job["mode"],
        run.DESKTOP_WIDTH,
        inputs,
        ROOT / "configs/campaigns" / (name + ".json"),
        dict(**budget, full_seconds=420),
        31,
    )
    identity = read(RAW / "identity.json")
    physical = identity["physical"]
    cal = RAW / "calibration"
    schedule = calibrate(RAW, recipe, physical, execute, live, job["deadline"])
    pin = dict(
        launch=job,
        binary_sha256=digest(EXE),
        input_sha256=identity["input_sha256"],
        campaign=config,
        profile=schedule["profile"],
        schedule_sha256=digest(RAW / "schedule.json"),
        **headroom(OUT, physical),
    )
    check(pin["binary_sha256"] == identity["binary_sha256"], "binary changed")
    if engineering:
        save(RAW / "freeze.json", pin)
        return
    admission = estimate(
        read(cal / "timing.json"), read(cal / "device.json")["gpu_seconds"], bounds
    )
    save(RAW / "admission.json", admission)
    admit(admission, job["deadline"] - time.time())
    live.update("admission", None)
    spec = run.manifest(recipe["measurement_seed"], n, recipe)
    preflight(physical, hardware(), bounds["disk_bytes"], GIB)
    used = sum(p.stat().st_size for p in RAW.rglob("*") if p.is_file())
    check(used < GIB, "engineering evidence exhausted campaign reserve")
    pin.update(headroom(OUT, physical))
    freeze = dict(
        **pin,
        manifest_sha256=sha(canonical(spec)),
        admission=admission,
        remaining_s=job["deadline"] - time.time(),
    )
    save(RAW / "freeze.json", freeze)
    check(
        read(RAW / "freeze.json") == freeze
        and freeze["binary_sha256"] == identity["binary_sha256"]
        and freeze["remaining_s"] > admission["required_s"],
        "pin or remaining time",
    )
    execute(RAW / "study", spec, name, physical, freeze["profile"], live)


def checked_schedule(raw, frozen):
    path = raw / "schedule.json"
    schedule = read(path)
    rows = schedule["trials"]
    check(
        digest(path) == frozen["schedule_sha256"]
        and schedule["parity"]
        and len(rows) == 8
        and schedule["profile"] == frozen["profile"] == select(rows[4:])["profile"]
        and rows[0]["science_sha256"] == rows[1]["science_sha256"]
        and rows[2]["science_sha256"] == rows[3]["science_sha256"],
        "schedule drift",
    )
    return schedule


def engineering_report(out, job, status, identity, frozen):
    raw = out / "raw"
    config, recipe = configuration(job["campaign"])
    schedule = checked_schedule(raw, frozen)
    check(
        identity["launch"] == frozen["launch"] == job
        and frozen["input_sha256"] == identity["input_sha256"]
        and frozen["binary_sha256"] == identity["binary_sha256"]
        and frozen["campaign"] == config
        and job["seconds"] == ENGINEERING_S
        and job["image_id"] == config["image_id"]
        and status["elapsed_s"] < ENGINEERING_S
        and status["raw"]["bytes"] <= identity["bounds"]["disk_bytes"]
        and not (raw / "study").exists()
        and schedule["engineering_seed"] == recipe["engineering_seed"],
        "engineering identity or quota",
    )
    device = read(raw / "calibration/device.json")
    peaks = Counter()
    for trial in schedule["trials"]:
        folder = raw / trial["name"]
        dev = read(folder / "device.json")
        check(dev["nvcc"] == device["nvcc"], "compiler drift")
        peaks |= dev["peaks"]
    report = dict(
        status="complete",
        freeze=frozen,
        resources=status,
        schedule=schedule,
        gpu=identity["gpu"],
        driver=identity["driver"],
        compiler=identity["compiler"],
        tests=identity["tests"],
        setup_s=identity["setup_s"],
        physical=identity["physical"],
        device=dict(nvcc=device["nvcc"], peaks=peaks),
        verified_pairs=sum(t["pairs"] for t in schedule["trials"]),
    )
    ratios = ", ".join(f"{x:.3f}x" for x in schedule["throughput_ratios"])
    return report, (
        f"Engineering only. {identity['gpu']} verified both schedules.\n"
        f"Overlap / serial throughput {ratios}. Selected {schedule['profile']}.\n"
        f"Incremental tuning {schedule['tuning_s']:.2f} s. No measured study.\n"
    )


def issue(out, receipt, text):
    save(out / "report.json", receipt)
    publish(out / "summary.md", text.encode())
    job = receipt["freeze"]["launch"]
    if "deadline" in job:
        check(time.time() < job["deadline"], "publication deadline")
    publish(out / "summary.sha256", checksums(out).encode())
    return receipt


def finalize(out):
    """One CPU audit in the worker. The supervisor checks its receipt and compact table."""
    status = read(out / "status.json")
    job = read(out / "launch.json")
    check(
        status["status"] == "complete" and status["launch_sha256"] == sha(canonical(job)),
        status.get("error") or "incomplete launch",
    )
    raw = out / "raw"
    identity = read(raw / "identity.json")
    frozen = read(raw / "freeze.json")
    if job["mode"] == "engineering":
        return issue(out, *engineering_report(out, job, status, identity, frozen))
    folder = raw / "study"
    spec = read(folder / "manifest.json")
    config, recipe = configuration(job["campaign"])
    expected = recipe["target_pairs"]
    bounds = run.limits(expected, maximum=expected)
    review = read(folder / "results/review.json")
    check(
        identity["launch"] == frozen["launch"] == job
        and status["elapsed_s"] < config["seconds"]
        and job["image_id"] == config["image_id"]
        and job["seconds"] == config["seconds"]
        and job["mode"] == "experiment"
        and job["machine"] == "desktop"
        and frozen["campaign"] == config
        and frozen["input_sha256"] == identity["input_sha256"]
        and frozen["binary_sha256"] == identity["binary_sha256"]
        and spec["seed"] == recipe["measurement_seed"]
        and spec["recipe"] == recipe
        and spec["bounds"] == bounds
        and status["raw"]["bytes"] <= bounds["disk_bytes"]
        and frozen["manifest_sha256"] == review["manifest_sha256"] == sha(canonical(spec))
        and review["pairs"] == expected
        and review["primary"] == recipe["primary"]
        and review["arms"] == [a["name"] for a in recipe["arms"]]
        and review["recipe_sha256"] == config["recipe_sha256"]
        and review == reduce_pairs(folder / "results"),
        "inconsistent completion evidence",
    )
    device = read(folder / "device.json")
    timing = read(folder / "timing.json")
    if "deadline" in job:
        check(
            timing["schedule"]["profile"] == checked_schedule(raw, frozen)["profile"],
            "unfrozen execution",
        )
    verification = timing["verification"]
    check(
        len(timing["selection"])
        == len(timing["challenge"])
        == len(verification["per_batch"])
        == bounds["batches"]
        and all(sum(review[k]) == verification[k] for k in ("selection_work", "selection_bill")),
        "timing or ledger drift",
    )
    receipt = dict(
        status="complete",
        study=review,
        freeze=frozen,
        resources=status,
        device=device,
        gpu=identity["gpu"],
        driver=identity["driver"],
        tests=identity["tests"],
        selection_s=sum(t["seconds"] for t in timing["selection"]),
        challenge_s=sum(t["seconds"] for t in timing["challenge"]),
        verify_s=verification["verify_s"],
        setup_s=identity["setup_s"],
    )
    text = brief(review) + (
        f"\n{identity['gpu']} · {status['elapsed_s']:.1f} s through worker exit including setup and calibration. "
        f"{bounds['proposals']:,} measured proposals.\n"
        f"Source `{job['revision']}` · archive `{status['raw']['sha256']}`\n"
    )
    return issue(out, receipt, text)


def summarize(out):
    try:
        return finalize(out)
    except Exception as e:
        publish(out / "summary.md", f"Incomplete campaign. {str(e)[:400]}\n".encode())
        return dict(status="incomplete")


def destination(name):
    check(valid_label(name), "invalid name")
    return Path.home() / "algo-evolve-runs" / name


def receipt(out):
    marker = out / "summary.sha256"
    if not marker.exists():
        reason = "No completion receipt. Check the container and worker.log."
        if (out / "summary.md").exists():
            text = (out / "summary.md").read_text()
            if text.startswith("Incomplete campaign."):
                reason = text.strip()
        raise ValueError(reason)
    check(marker.read_text() == checksums(out), "damaged summary or receipt")
    report = read(out / "report.json")
    check(report["status"] == "complete", "incomplete report")
    text = (out / "summary.md").read_text()
    if report["freeze"]["launch"]["revision"] == "b8f65483e178952e66e00c2e889335d047bb25b0":
        text = re.sub(
            r"^Perfect on the final selection panel .*?$",
            "Selection panel count unavailable in this export. Run the campaign audit.",
            text,
            flags=re.MULTILINE,
        )
    return text


def checksums(out):
    return "".join(
        f"{digest(out / name)}  {name}\n"
        for name in ("report.json", "summary.md", "launch.json", "status.json")
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("launch").add_argument("name")
    sub.add_parser("read").add_argument("name")
    bench = sub.add_parser("benchmark", help="detached engineering only")
    bench.add_argument("name")
    bench.add_argument("--out", type=Path, required=True)
    progress = sub.add_parser("status", help="read live progress without results")
    source = progress.add_mutually_exclusive_group(required=True)
    source.add_argument("name", nargs="?")
    source.add_argument("--out", type=Path)
    audit = sub.add_parser("audit", help="recover panel counts from saved selections only")
    audit.add_argument("name")
    audit.add_argument("--json", action="store_true")
    sub.add_parser("worker")
    sub.add_parser("supervise")
    args = p.parse_args()
    if args.command == "status":
        folder = args.out or destination(args.name)
        print(canonical(status(folder / "evidence", checksums)).decode())
    elif args.command in ("read", "audit"):
        try:
            out = destination(args.name) / "evidence"
            text = receipt(out)
            if args.command == "read":
                print(text, end="")
            else:
                from panel_audit import audit_campaign, format_audit

                result = audit_campaign(out, args.name)
                print(canonical(result).decode() if args.json else format_audit(result))
        except (ValueError, OSError, KeyError, EOFError, TypeError) as e:
            p.error(str(e))
    elif args.command == "worker":
        worker()
    elif args.command == "supervise":
        signal.signal(signal.SIGTERM, interrupt)
        return supervise(__file__, summarize, monitor=Monitor(OUT, read(OUT / "launch.json")))
    else:
        config, recipe = configuration(args.name)
        check(not capture("git", "-C", ROOT, "status", "--porcelain"), "use a clean checkout")
        args.image_id = config["image_id"]
        args.revision = capture("git", "-C", ROOT, "rev-parse", "HEAD")
        if args.command == "benchmark":
            args.seconds = ENGINEERING_S
            args.machine, args.mode = "desktop", "engineering"
            return launch(args, checkpoint=16, campaign=args.name)
        args.seconds = config["seconds"]
        args.machine, args.mode = "desktop", "experiment"
        args.out = destination(recipe["name"])
        check(not args.out.exists(), f"campaign already started, inspect {args.out}/evidence")
        launch(args, checkpoint=15, campaign=args.name)


if __name__ == "__main__":
    raise SystemExit(main())
