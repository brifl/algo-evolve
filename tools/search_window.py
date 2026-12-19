"""Checkpoint 24 — Engineering and Optimization. Fixed zero-write engineering windows."""

import argparse
from collections import Counter
import gzip
import json
import math
import os
from pathlib import Path
import shutil
from statistics import median
from struct import Struct
import subprocess
import sys
import time
import zlib

import channel_memory as cm
from checkpoint5 import BUILD, EXE, IMAGE, OUT, ROOT, capture, hardware, preflight
from checkpoint5_summary import GIB, MIB, check, read, save
import discovery_benchmark as bench
from discovery_store import Archive, LEDGER, TURN, WINDOW
from paired_results import digest
import zero_write as task

PROTOCOL = "414859b6ce6b049c5257c7fd7985d3964b3259251c4028e2bc090558001e8d46"
RECEIPT = "2122380c20c9c375ad575d53a45bd1136c957e64b915363b5d554ce32cb3d28f"
LABEL = dict(
    title="Checkpoint 24 — Engineering and Optimization",
    track="Engineering and Optimization",
    protocol=PROTOCOL,
)
CONFIG = read(ROOT / "configs/benchmarks/search-window-v1.json")
check(cm.key(CONFIG) == PROTOCOL, "benchmark recipe changed")
REF = read(ROOT / CONFIG["reference"])
check(cm.key(REF) == RECEIPT, "reference changed")
A = REF["pins"]
GROUPS = CONFIG["profile"]["groups"]


def inputs(pins, rounds):
    check(
        pins["engineering"]
        and pins["seed"] == CONFIG["engineering_seed"]
        and pins["channel_version"] == 2
        and pins["design"] == task.KEY
        and pins["pairs"] == CONFIG["pairs"]
        and pins["rounds"] == rounds,
        "engineering inputs only",
    )


def distribution(values):
    ordered = sorted(values)
    return dict(
        n=len(values),
        total=sum(values),
        minimum=ordered[0],
        median=median(ordered),
        p95=ordered[math.ceil(0.95 * len(ordered)) - 1],
        maximum=ordered[-1],
    )


def plans(path, count, detailed, *, warmup=0):
    with gzip.open(path, "rt") as stream:
        windows = [
            p
            for p in map(json.loads, stream)
            if p["batch"] == 8
            and p["active_episode_lanes"] == 6144
            and p["layout_bytes"]["dictionary"] > 500000
        ]
    check(len(windows) == count + warmup, "window coverage")
    windows = windows[warmup:]
    check(
        all(
            len(p.get("stage_ns", [])) == (WINDOW * len(GROUPS) if detailed else 0) for p in windows
        ),
        "stage timer coverage",
    )
    result = {
        k: distribution([p["measurement"][k] for p in windows])
        for k in ("upload_us", "compute_and_breed_ns", "collect_us")
    }
    result["steady_bytes"] = {
        k: [min(p[k] for p in windows), max(p[k] for p in windows)]
        for k in (
            "live_payload_bytes",
            "reserved_bytes",
            "peak_reserved_bytes",
            "estimated_attributable_peak_bytes",
        )
    }
    if detailed:
        result["stage_ns"] = {
            name: distribution([v for p in windows for v in p["stage_ns"][i :: len(GROUPS)]])
            for i, name in enumerate(GROUPS)
        }
    return result


def warp_work(path):
    # Threads index consecutive slot-major trials. Compare useful primitive
    # work to a lockstep envelope within each warp, not to hardware occupancy.
    costs = Struct("<12I8x")
    check(costs.size * 64 + 8 == LEDGER, "ledger geometry")
    useful = envelope = warps = 0
    archive = Archive(path, readonly=True)
    try:
        for (packed,) in archive.db.execute("SELECT log FROM turns"):
            raw = zlib.decompress(packed)
            for g in range(WINDOW):
                offset = TURN * WINDOW + LEDGER * g
                lanes = [
                    v & 2047
                    for row in costs.iter_unpack(raw[offset : offset + LEDGER - 8])
                    for v in row
                ]
                useful += sum(lanes)
                warps += len(lanes) // 32
                envelope += 32 * sum(max(lanes[i : i + 32]) for i in range(0, len(lanes), 32))
    finally:
        archive.db.close()
    return dict(warps=warps, useful=useful, envelope=envelope, fraction=useful / envelope)


def counters(name):
    return {
        k: int(v)
        for k, v in (line.split() for line in (bench.CGROUP / name).read_text().splitlines())
    }


class Memory:
    def __init__(self):
        self.peaks = Counter()
        self.temperatures = []

    def observe(self, temperature):
        self.temperatures.append(temperature)
        stat = counters("memory.stat")
        self.peaks |= Counter(
            anon=stat["anon"],
            file=stat["file"],
            current=int((bench.CGROUP / "memory.current").read_text()),
        )

    def report(self, physical):
        events = counters("memory.events")
        peak = int((bench.CGROUP / "memory.peak").read_text())
        check(
            peak <= physical["host_ceiling_bytes"]
            and not any(events[k] for k in ("oom", "oom_kill", "max")),
            "cgroup limit",
        )
        psi = bench.CGROUP / "memory.pressure"
        return dict(
            sampled_peak_bytes=dict(self.peaks),
            cgroup_peak_bytes=peak,
            events=events,
            pressure_us={
                line.split()[0]: int(line.split("total=")[1])
                for line in psi.read_text().splitlines()
            }
            if psi.exists()
            else None,
            temperature_c=[min(self.temperatures), max(self.temperatures)],
        )


def pilot(meta, physical, memory):
    workers = meta["search_workers"]
    rounds = CONFIG["profile"]["rounds"]
    pins, seals, _ = task.resolve(
        True, CONFIG["pairs"], rounds, bench.noop, workers=meta["schedule_workers"]
    )
    inputs(pins, rounds)
    parity, result = bench.trial(OUT, pins, seals, workers, physical, observe=memory.observe)
    spans = plans(OUT / "plans.gz", parity["totals"]["island_rounds"] // 128, meta["detailed"])
    if meta["detailed"]:
        spans["warp_work"] = warp_work(OUT / "history.sqlite")
        check(spans["warp_work"]["useful"] == parity["totals"]["work"], "decoded work")
    return dict(**result, spans=spans, parity=parity, science=cm.key(pins))


def worker():
    meta = read(OUT / "trial.json")
    observed = hardware()
    check(all(observed[k] == A[k] for k in ("gpu", "driver")), "target hardware")
    physical = meta["physical"]
    preflight(physical, observed, GIB, 6 * GIB)
    BUILD.mkdir()
    shutil.copyfile("/engine", EXE)
    EXE.chmod(0o755)
    check(digest(EXE) == meta["binary"], "pinned engine")
    preset = read(ROOT / "configs/empty-desktop.json")
    preset["physical"] = physical
    memory = Memory()
    save(OUT / "preset.json", preset)
    if meta["detailed"]:
        os.environ["AE_SEARCH_PROFILE"] = "1"
    result = pilot(meta, physical, memory)
    check(
        result["device"]["nvcc"] == A["nvcc"]
        and result["tree_peak_bytes"] <= physical["host_ceiling_bytes"]
        and result["gpu_peak_mib"] * MIB <= physical["vram_ceiling_bytes"],
        "toolkit or resource bound",
    )
    save(OUT / "result.json", dict(**meta, **result, memory=memory.report(physical)))


def destination(path):
    out = path.resolve()
    check(
        not out.is_relative_to((Path.home() / "algo-evolve-runs").resolve())
        and not out.is_relative_to(ROOT.resolve())
        and out.name.startswith("cp24-")
        and not out.exists(),
        "use a fresh cp24-* directory outside the repository and campaign tree",
    )
    return out


def checkout():
    check(not capture("git", "-C", ROOT, "status", "--porcelain"), "clean checkout required")
    return capture("git", "-C", ROOT, "rev-parse", "HEAD")


def launch(mode, path):
    out = destination(path)
    revision = checkout()
    image = capture("docker", "image", "inspect", "--format", "{{.Id}}", IMAGE)
    check(image == A["image_id"], "desktop image")
    check(shutil.disk_usage(out.parent).free >= 33 * GIB, "disk headroom")
    out.mkdir()
    deadline = time.monotonic() + 600

    def docker(folder, args, mounts=()):
        check(not capture("docker", "ps", "-q"), "competing job")
        check(checkout() == revision, "source changed")
        remaining = int(deadline - time.monotonic())
        check(remaining > 0, "benchmark deadline")
        subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--init",
                "--name",
                "ae-search-window",
                "--gpus",
                "all",
                "--memory",
                "8g",
                "--memory-swap",
                "8g",
                "-v",
                f"{ROOT}:/work:ro",
                "-v",
                f"{folder}:/evidence",
                "-w",
                "/work",
                *mounts,
                image,
                "timeout",
                "-k",
                "5",
                str(remaining),
                *args,
            ],
            check=True,
        )
        check(
            sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
            < A["physical"]["disk_quota_bytes"],
            "new evidence quota",
        )

    docker(
        out,
        [
            "bash",
            "-ec",
            "git config --global --add safe.directory /work && "
            "cmake -S . -B /tmp/build -DCMAKE_BUILD_TYPE=Release -DALGO_EVOLVE_CUDA=ON && "
            "cmake --build /tmp/build --parallel 4 && cp /tmp/build/algo-evolve /evidence/engine",
        ],
    )
    binary = out / "engine"
    meta = dict(
        **LABEL,
        mode=mode,
        revision=revision,
        binary=digest(binary),
        image_id=image,
        gpu=A["gpu"],
        driver=A["driver"],
        physical=A["physical"],
        seed=CONFIG["engineering_seed"],
        search_workers=CONFIG["workers"]["search"],
        schedule_workers=CONFIG["workers"]["schedule"],
        interval_ms=bench.INTERVAL_MS,
    )
    trials = []
    for name in ["plain", "timed"] if mode == "profile" else ["plain"]:
        folder = out / name
        folder.mkdir()
        save(folder / "trial.json", dict(**meta, detailed=name == "timed"))
        docker(
            folder,
            ["python3", "-B", "tools/search_window.py", "worker"],
            ["-v", f"{binary}:/engine:ro"],
        )
        result = read(folder / "result.json")
        if trials:
            check(
                trials[0]["parity"] == result["parity"]
                and trials[0]["science"] == result["science"],
                "pilot drift",
            )
        trials.append(result)
    save(out / "benchmark.json", dict(**LABEL, trials=trials))
    print(out / "benchmark.json", digest(out / "benchmark.json"))


if __name__ == "__main__":
    if sys.argv[1:] == ["worker"]:
        worker()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("mode", choices=("profile", "pilot"))
        parser.add_argument("out", type=Path)
        args = parser.parse_args()
        launch(args.mode, args.out)
