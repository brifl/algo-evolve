"""Checkpoint 21 — Engineering and Optimization. Matched window scheduling on robot1-x."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import gzip
import os
from pathlib import Path
import shutil
from statistics import mean
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import time

from campaign_progress import CGROUP, Live, rss_tree
import channel_memory as cm
from checkpoint5 import BUILD, EXE, OUT, ROOT, capture, hardware, preflight
from checkpoint5_summary import GIB, check, publish, read, save
from dictionary_engine import Engine
from discovery import contexts, cpu_time, SCHEDULE_WORKERS
from discovery_store import Archive, search, WINDOW
from final_banks import PooledDeviceLog
from paired_results import digest

PAIRS, ROUNDS = 24, 256
ORDER = (1, 2, 4, 6, 6, 4, 2, 1)
INTERVAL_MS = 250


def launch(out, pins, confirm=False):
    rev = capture("git", "-C", ROOT, "rev-parse", "HEAD")
    check(not capture("git", "-C", ROOT, "status", "--porcelain"), "use a clean checkout")
    check(not capture("docker", "ps", "-q", "--filter", "name=ae-"), "active experiment")
    engine = Path.home() / "algo-evolve-runs/cp20-d-v1-engineering/data/engine"
    check(digest(engine) == pins["binary"], "original engineering engine")
    out.mkdir()
    subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--init",
            "--gpus",
            "all",
            "--memory",
            "8g",
            "--memory-swap",
            "8g",
            "-v",
            f"{ROOT}:/work:ro",
            "-v",
            f"{out}:/evidence",
            "-v",
            f"{engine}:/engine:ro",
            "-w",
            "/work",
            pins["image_id"],
            "timeout",
            "300",
            "python3",
            "-B",
            "tools/discovery_benchmark.py",
            "confirm" if confirm else "worker",
            rev,
        ],
        check=True,
    )
    print(out / "benchmark.json", digest(out / "benchmark.json"))


def sample(stop, *, observe=None, minimum=12):
    readings = []
    peak = 0
    with subprocess.Popen(
        [
            shutil.which("nvidia-smi") or "/usr/lib/wsl/lib/nvidia-smi",
            "--query-gpu=utilization.gpu,memory.used,power.draw"
            + (",temperature.gpu" if observe else ""),
            "--format=csv,noheader,nounits",
            "-lms",
            str(INTERVAL_MS),
        ],
        stdout=subprocess.PIPE,
        text=True,
    ) as smi:
        try:
            for line in smi.stdout:
                if stop.is_set():
                    break
                fields = line.strip().split(",")
                if observe:
                    observe(float(fields.pop()))
                gpu, memory, power = fields
                readings.append(
                    (float(gpu), float(memory), float(power) if "N/A" not in power else None)
                )
                peak = max(peak, rss_tree())
        finally:
            smi.terminate()
    check(len(readings) >= minimum, "insufficient GPU samples")
    gpu, memory, power = zip(*readings, strict=True)
    return dict(
        samples=len(gpu),
        gpu_percent=mean(gpu),
        gpu_peak_percent=max(gpu),
        gpu_steady_percent=mean(gpu[4:-4] or gpu),
        gpu_used_mib=mean(memory),
        gpu_peak_mib=max(memory),
        power_w=None if None in power else mean(power),
        tree_peak_bytes=peak,
    )


def noop(*args):
    pass


def trial(root, pins, seals, workers, physical, *, observe=None, timing_sink=None):
    store = Archive(root / "history.sqlite")
    width = physical["batch_cap"]
    live = Live(root)
    with (
        closing(store.db),
        gzip.open(root / "plans.gz", "wb", compresslevel=1) as log,
        ThreadPoolExecutor(1) as sampler,
    ):
        devices = PooledDeviceLog(physical, log, contexts(workers))
        profile = Counter()

        def progress(phase, done, plan):
            save(root / "cursor.json", dict(durable_rounds=done))
            live.step(phase, done, plan, devices.bounds(), unit="island rounds")

        stop = Event()
        samples = sampler.submit(sample, stop, observe=observe)
        start = time.perf_counter()
        cpu = cpu_time()
        try:
            with Engine(EXE, root / "preset.json", "cuda", device_log=devices) as vm:
                search(
                    store,
                    vm,
                    pins,
                    seals,
                    width,
                    progress,
                    noop,
                    profile,
                    workers=workers,
                    timing_sink=timing_sink,
                )
        finally:
            wall = time.perf_counter() - start
            cpu = cpu_time() - cpu
            stop.set()
        start = time.perf_counter()
        count, chain, charges = store.verify(pins, noop)
        parity = store.get("search")
        check(
            count * WINDOW == pins["pairs"] * 2 * pins["rounds"]
            and devices.calls * width == count
            and chain.hexdigest() == parity["root"]
            and all(parity["totals"][k] == v for k, v in charges.items()),
            "unverified search",
        )
        verify = time.perf_counter() - start
        store.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        result = dict(
            workers=workers,
            wall_s=wall,
            offline_verify_s=verify,
            proposals_s=parity["totals"]["nonelite_proposals"] / wall,
            verified_proposals_s=parity["totals"]["nonelite_proposals"] / (wall + verify),
            cpu_cores=cpu / wall,
            store_bytes=(root / "history.sqlite").stat().st_size,
            device=devices.summary(),
            profile=dict(profile),
            **samples.result(),
        )
        print(
            workers,
            round(wall, 3),
            round(result["proposals_s"]),
            round(result["gpu_percent"], 1),
            round(result["cpu_cores"], 2),
            parity["root"],
            flush=True,
        )
        return parity, result


def worker(rev, original):
    git = ("git", "-c", f"safe.directory={ROOT}")
    check(
        capture(*git, "rev-parse", "HEAD") == rev and not capture(*git, "status", "--porcelain"),
        "source changed",
    )
    physical = original["physical"]
    observed = hardware()
    check(all(observed[k] == original[k] for k in ("gpu", "driver")), "target hardware")
    preflight(physical, observed, GIB, contexts(max(ORDER)) * GIB)
    BUILD.mkdir()
    publish(EXE, Path("/engine").read_bytes())
    EXE.chmod(0o755)
    check(digest(EXE) == original["binary"], "binary changed")
    preset = read(ROOT / "configs/empty-desktop.json")
    preset["physical"] = physical
    schedule_trials = []
    # Independently reproduce the original full-depth engineering commitments.
    reference = original["science"]
    for workers in (1, SCHEDULE_WORKERS):
        cpu = cpu_time()
        start = time.perf_counter()
        resolved, _, _ = cm.resolve(
            True, reference["pairs"], reference["rounds"], noop, workers=workers
        )
        wall = time.perf_counter() - start
        schedule_trials.append(
            dict(workers=workers, wall_s=wall, cpu_cores=(cpu_time() - cpu) / wall)
        )
        check(resolved == reference, "schedule or held-out input drift")
    pins, seals, _ = cm.resolve(True, PAIRS, ROUNDS, noop)
    trials = []
    baseline = None
    for workers in ORDER:
        with TemporaryDirectory(dir=OUT) as tmp:
            root = Path(tmp)
            save(root / "preset.json", preset)
            parity, result = trial(root, pins, seals, workers, physical)
            baseline = baseline or parity
            check(parity == baseline and result["device"]["nvcc"] == original["nvcc"], "parity")
            trials.append(result)
    peak = int((CGROUP / "memory.peak").read_text())
    check(
        max(peak, *(t["tree_peak_bytes"] for t in trials)) <= physical["host_ceiling_bytes"],
        "host ceiling",
    )
    save(
        OUT / "benchmark.json",
        dict(
            title="Checkpoint 21 — Engineering and Optimization",
            track="Engineering and Optimization",
            revision=rev,
            cpus=len(os.sched_getaffinity(0)),
            interval_ms=INTERVAL_MS,
            pins=pins,
            vm={
                k: original[k]
                for k in ("revision", "image_id", "gpu", "driver", "nvcc", "physical", "binary")
            },
            trials=trials,
            schedule_trials=schedule_trials,
            schedule_reference=cm.key(reference),
            parity=baseline,
            cgroup_peak_bytes=peak,
        ),
    )


if __name__ == "__main__":
    original = read(ROOT / "docs/results/checkpoint-20/engineering.json")["pins"]
    if len(sys.argv) == 3 and sys.argv[1] in ("worker", "confirm"):
        if sys.argv[1] == "confirm":
            ORDER, ROUNDS = (4, 5, 5, 4), 512
        worker(sys.argv[2], original)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument(
            "--confirm", action="store_true", help="compare four and five workers at 512 rounds"
        )
        parser.add_argument("out", type=Path)
        args = parser.parse_args()
        launch(args.out.resolve(), original, confirm=args.confirm)
