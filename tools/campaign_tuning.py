"""Short paired engineering timings. Never construct a measured manifest here."""

import gzip
import hashlib
from math import isfinite
from pathlib import Path
import signal
import time

from checkpoint5_summary import GIB, canonical, check, read, save, sha
from paired_results import digest
import tournament_run as run

TUNING_S = 300
PARTIAL = run.BATCH + 2
ORDER = ("serial", "overlap", "overlap", "serial")


def decoded(path):
    # These streams are canonical JSON or CSV. Ignore gzip timestamps and filenames.
    with gzip.open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def scientific_digest(root, spec, stats):
    result = root / "results"
    meta = read(result / "study.json")
    choices = result / "choices.csv.gz"
    check(meta.pop("choices_sha256") == digest(choices), "choice checksum")
    check(meta["sha256"] == digest(result / "pairs.csv"), "pair checksum")
    check(read(root / "manifest.json") == spec, "engineering manifest")
    check(meta["panel_maxima"] == [24, 24, 12], "panel scores")
    files = ["controls.gz"] + [
        f"{name}-{i:03d}.gz"
        for i in range(spec["bounds"]["batches"])
        for name in ("selection", "challenge")
    ]
    return sha(
        canonical(
            dict(
                evidence=[decoded(root / name) for name in files],
                seal=read(root / "seal.json"),
                challenge=read(root / "challenge.json"),
                counts={k: v for k, v in stats.items() if k not in ("verify_s", "per_batch")},
                choices=decoded(choices),
                study=meta,
                review=read(result / "review.json"),
            )
        )
    )


def select(rows):
    if len(rows) != 4:
        return dict(profile="serial", reason="incomplete comparisons")
    check(
        tuple(r["profile"] for r in rows) == ORDER
        and all(r["shape"] == "gated" and r["pairs"] == run.CAL_BLOCKS for r in rows),
        "timing protocol",
    )
    check(len({r["science_sha256"] for r in rows}) == 1, "schedule parity")
    times = [r["wall_s"] for r in rows]
    if not all(isfinite(t) and t > 0 for t in times):
        return dict(profile="serial", reason="invalid timing")
    gains = [times[0] / times[1], times[3] / times[2]]
    use = min(gains) >= 1.10
    return dict(
        profile="overlap" if use else "serial",
        throughput_ratios=gains,
        reason="both gains at least 10%" if use else "gain below 10% in one or both orders",
    )


def headroom(out, physical):
    resources = read(out / "progress.json")["resources"]
    tree = resources["tree_peak_bytes"]
    peak = int(Path("/sys/fs/cgroup/memory.peak").read_text())
    check(
        0 < max(peak, tree) <= physical["host_ceiling_bytes"] - 2 * GIB and min(peak, tree) > 0,
        "calibration host headroom",
    )
    return dict(cgroup_peak_bytes=peak, tree_peak_bytes=tree)


def calibrate(raw, recipe, physical, execute, live, deadline):
    start = time.perf_counter()
    trials = []
    baseline = {}

    def trial(name, profile, n=run.CAL_BLOCKS, *, gated=True):
        shape = "gated" if gated else "padded"
        spec = run.manifest(recipe["engineering_seed"], n, recipe, gated=gated)
        root = raw / name
        wall = execute(root, spec, recipe["name"] + " engineering only", physical, profile, live)
        timing, device = read(root / "timing.json"), read(root / "device.json")
        audit = timing["verification"]
        schedule = timing["schedule"]
        check(
            len(timing["selection"])
            == len(timing["challenge"])
            == len(audit["per_batch"])
            == spec["bounds"]["batches"]
            and schedule["profile"] == profile,
            "trial coverage",
        )
        check(
            gated or audit["additional_traces"] == spec["bounds"]["additional_traces"],
            "missing stress work",
        )
        key = scientific_digest(root, spec, audit)
        check(baseline.setdefault((shape, n), key) == key, "schedule parity")
        trials.append(
            dict(
                name=name,
                shape=shape,
                pairs=n,
                batches=spec["bounds"]["batches"],
                wall_s=wall,
                verified_pairs_s=n / wall,
                science_sha256=key,
                selection_s=sum(r["seconds"] for r in timing["selection"]),
                challenge_s=sum(r["seconds"] for r in timing["challenge"]),
                verify_s=audit["verify_s"],
                additional_traces=audit["additional_traces"],
                gpu_s=device["gpu_seconds"],
                copy_s=device["totals"]["blocking_copy_ns"] / 1e9,
                **schedule,
                **headroom(raw.parent, physical),
            )
        )

    # The established padded serial calibration still drives admission.
    trial("calibration", "serial", gated=False)
    incremental = time.perf_counter()
    remaining = min(TUNING_S, deadline - time.time())
    check(remaining > 0, "no tuning time")

    def expired(*_):
        raise TimeoutError("engineering tuning deadline")

    previous = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, remaining)
    try:
        trial("stress", "overlap", gated=False)
        for profile in ("serial", "overlap"):
            trial("partial-" + profile, profile, PARTIAL)
        for i, profile in enumerate(ORDER):
            trial(f"timed-{i}", profile)
        decision = select(trials[4:])
        finish = time.perf_counter()
        check(finish - incremental < remaining, "engineering tuning deadline")
        result = dict(
            **decision,
            trials=trials,
            parity=True,
            calibration_s=finish - start,
            tuning_s=finish - incremental,
            overhead_s=finish - start - sum(t["wall_s"] for t in trials),
            tuning_limit_s=TUNING_S,
            engineering_seed=recipe["engineering_seed"],
        )
        save(raw / "schedule.json", result)
        return result
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
