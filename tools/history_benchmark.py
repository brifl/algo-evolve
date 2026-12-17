"""Run the Checkpoint 19 engineering comparison in isolation on robot1-x."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import time

import bank_rules as rules
from campaign_progress import CGROUP, Live, rss_tree, utilization
from checkpoint5 import BUILD, EXE, OUT, ROOT, capture, hardware, preflight
from checkpoint5_summary import GIB, check, publish, read, save
from dictionary_engine import Engine
import history_pipeline
import history_store as hs
from paired_results import digest
import repair_history as runner

PAIRS = 181
ORDER = (1, 6, 6, 1)


def launch(out, pins):
    revision = capture("git", "-C", ROOT, "rev-parse", "HEAD")
    check(not capture("git", "-C", ROOT, "status", "--porcelain"), "use a clean checkout")
    replay = runner.destination("engineering") / "data/replay"
    evaluator = runner.bank_root(False) / "data/engine"
    check(
        digest(replay) == pins["replay"] and digest(evaluator) == pins["evaluator"], "binary pins"
    )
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
            f"{replay}:/replay:ro",
            "-v",
            f"{evaluator}:/evaluator:ro",
            "-w",
            "/work",
            pins["image_id"],
            "timeout",
            "300",
            "python3",
            "-B",
            "tools/history_benchmark.py",
            "worker",
            revision,
        ],
        check=True,
    )
    print(out / "benchmark.json", digest(out / "benchmark.json"))


def cpu_seconds():
    return int((CGROUP / "cpu.stat").read_text().split("usage_usec ")[1].split()[0]) / 1e6


def sample(stop):
    peak = 0
    snapshots = []
    cores = []
    last, used = time.perf_counter(), cpu_seconds()
    while not stop.is_set():
        peak = max(peak, rss_tree())
        gpu = utilization()
        if gpu["gpu_percent"] is not None:
            snapshots.append(gpu)
        if not stop.wait(0.4):
            now, cpu = time.perf_counter(), cpu_seconds()
            cores.append((cpu - used) / (now - last))
            last, used = now, cpu
    return dict(
        tree_peak_bytes=peak,
        cpu_cores_max=max(cores, default=None),
        gpu_samples=len(snapshots),
        gpu_percent_max=max((s["gpu_percent"] for s in snapshots), default=None),
        gpu_used_mib_max=max((s["gpu_used_mib"] for s in snapshots), default=None),
    )


def trial(root, preset, evaluator, pins):
    # Open a fresh source reader and empty output database even in the reverse pass.
    source = hs.fixture(None, root / "fixture", PAIRS)
    with (
        closing(source.old.db),
        TemporaryDirectory(dir=root) as temp,
        ThreadPoolExecutor(1) as sampler,
    ):
        work = Path(temp)
        live = Live(work)
        save(work / "preset.json", preset)
        job = dict(mode="engineering", seconds=600, deadline=time.time() + 600)
        stop = Event()
        samples = sampler.submit(sample, stop)
        cpu = cpu_seconds()
        start = time.perf_counter()
        try:
            runner.analyze(job, live, source, pins, evaluator, work=work, raw=work)
        finally:
            wall = time.perf_counter() - start
            cpu = cpu_seconds() - cpu
            stop.set()
        report = read(work / "checked.json")
        device = report["device"]
        check(
            report["verified_pairs"] == report["study"]["pairs"] == PAIRS
            and report["charges"]["calls"] == device["calls"] > 0
            and digest(work / "history.sqlite") == report["store_sha256"]
            and digest(work / "batches.sha256") == report["index_sha256"],
            "incomplete benchmark",
        )
        parity = dict(
            science_sha256=report["science_sha256"],
            study_sha256=rules.key(report["study"]),
            charges={k: v for k, v in report["charges"].items() if not k.endswith("_s")},
        )
        trial = dict(
            workers=pins["workers"],
            wall_s=wall,
            verified_pairs_s=PAIRS / wall,
            analysis_s=report["timing"]["analysis_s"],
            cpu_cores=cpu / wall,
            gpu_compute_s=device["totals"]["compute_and_breed_ns"] / 1e9,
            blocking_copy_s=device["totals"]["blocking_copy_ns"] / 1e9,
            device_bounds=device["aggregate_bounds"],
            store_bytes=report["store_bytes"],
            **samples.result(),
        )
        print(pins["workers"], round(wall, 3), parity["science_sha256"], flush=True)
        return parity, trial


def worker(revision, original):
    git = ("git", "-c", f"safe.directory={ROOT}")
    check(
        capture(*git, "rev-parse", "HEAD") == revision
        and not capture(*git, "status", "--porcelain"),
        "source changed",
    )
    physical = original["physical"]
    observed = hardware()
    check(
        all(observed[k] == original[k] for k in ("gpu", "driver"))
        and hs.CONFIG_KEY == original["config_sha256"],
        "target pins",
    )
    hs.configuration()
    preflight(physical, observed, GIB, max(ORDER) * GIB)
    BUILD.mkdir()
    evaluator = BUILD / "evaluator"
    for name, path in [("replay", EXE), ("evaluator", evaluator)]:
        publish(path, Path("/" + name).read_bytes())
        check(digest(path) == original[name], "binary changed")
        path.chmod(0o755)
    preset = read(ROOT / "configs/empty-desktop.json")
    preset["physical"] = physical
    keys = ("gpu", "driver", "nvcc", "image_id", "physical", "replay", "evaluator", "config_sha256")
    pins = dict(
        revision=revision,
        cpus=len(os.sched_getaffinity(0)),
        pairs=PAIRS,
        batch=hs.run.BATCH,
        validation_chunk=hs.WIDTH,
        **{k: original[k] for k in keys},
    )
    results = []
    with TemporaryDirectory(dir=OUT) as temp:
        root = Path(temp)
        save(root / "preset.json", preset)
        with Engine(evaluator, root / "preset.json", "cuda") as engine:
            source = hs.fixture(engine, root / "fixture", PAIRS)
            pins["source"] = source.identity
            source.old.db.close()
        baseline = None
        for workers in ORDER:
            check(workers <= history_pipeline.MAX_WORKERS, "worker limit")
            parity, result = trial(root, preset, evaluator, dict(**pins, workers=workers))
            baseline = baseline or parity
            check(baseline == parity, "different evidence, table or work counts")
            results.append(result)
    peak = int((CGROUP / "memory.peak").read_text())
    check(
        max(peak, *(t["tree_peak_bytes"] for t in results)) <= physical["host_ceiling_bytes"],
        "host bound",
    )
    save(
        OUT / "benchmark.json",
        dict(pins=pins, trials=results, parity=baseline, cgroup_peak_bytes=peak),
    )


if __name__ == "__main__":
    pins = read(ROOT / "docs/results/checkpoint-19/engineering.json")["pins"]
    if len(sys.argv) == 3 and sys.argv[1] == "worker":
        worker(sys.argv[2], pins)
    elif len(sys.argv) == 2:
        launch(Path(sys.argv[1]).resolve(), pins)
    else:
        raise SystemExit("usage: python3 -B tools/history_benchmark.py NEW_OUTPUT_DIRECTORY")
