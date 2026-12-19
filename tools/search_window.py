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
    host = []
    parity, result = bench.trial(
        OUT,
        pins,
        seals,
        workers,
        physical,
        observe=memory.observe,
        timing_sink=host.append if meta["detailed"] else None,
    )
    spans = plans(OUT / "plans.gz", parity["totals"]["island_rounds"] // 128, meta["detailed"])
    if meta["detailed"]:
        check(len(host) == 96, "host window coverage")
        spans["host"] = {k: distribution([row[k] for row in host]) for k in host[0]}
        spans["warp_work"] = warp_work(OUT / "history.sqlite")
        check(spans["warp_work"]["useful"] == parity["totals"]["work"], "decoded work")
    return dict(**result, spans=spans, parity=parity, science=cm.key(pins))


def commitments(study):
    return dict(
        search_sha256=study["search"]["root"],
        nominations_sha256=study["nominations"],
        same_study_sha256=cm.key(study),
    )


def verified(result):
    check(
        result["parity"]["totals"] == REF["effort"]
        and result["parity"]["root"] == REF["restart"]["search_sha256"]
        and result["commitments"]
        == {
            k: REF["restart"][k]
            for k in ("search_sha256", "nominations_sha256", "same_study_sha256")
        }
        and result["science"] == cm.key(A["science"]),
        "historical parity",
    )


def pipeline(meta, physical, memory):
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import closing
    from threading import Event
    import discovery as d

    d.RAW.mkdir()
    save(d.PRESET, read(OUT / "preset.json"))
    attempt = meta["attempt"]
    recovery = meta["mode"] == "recovery"
    approved, spent = REF["restart"]["approved_engineering_s"], 0
    if attempt == 2:
        previous = read(d.DATA / "pause.json")
        approved, spent = d.allowance(previous["launch"], previous["finished"], 0)
        check(previous["rounds"] == 128 and 0 < spent < approved - d.RESERVE, "resume budget")
    started = time.time()
    job = dict(
        started=started,
        spent=spent,
        approved=approved,
        seconds=approved - spent,
        deadline=started + approved - spent,
        mode="restart" if recovery else "engineering",
        attempt=attempt,
    )
    base = {
        k: meta[k]
        for k in (
            "revision",
            "image_id",
            "binary",
            "physical",
            "gpu",
            "driver",
            "search_workers",
            "schedule_workers",
        )
    }
    base.update(
        title=task.TITLE,
        track=task.TRACK,
        width=physical["batch_cap"],
        window=WINDOW,
        mode=job["mode"],
    )
    store = Archive(d.DATA / "history.sqlite")
    stop = Event()
    with (
        closing(store.db),
        gzip.open(d.RAW / "plans.gz", "wb", compresslevel=1) as log,
        ThreadPoolExecutor(1) as pool,
    ):
        sampler = pool.submit(bench.sample, stop, observe=memory.observe, minimum=1)
        start = time.perf_counter()
        try:
            d.run(job, bench.Live(OUT), base, store, log, task)
        except d.Pause:
            cursor = store.get("restart")
            check(
                recovery
                and attempt == 1
                and cursor["windows"] * WINDOW == 128
                and cursor["next_generation"] == [16] * 8 + [0] * 40
                and read(OUT / "cursor.json")["durable_rounds"] == 128,
                "unexpected pause",
            )
            save(
                d.DATA / "pause.json",
                dict(launch=job, finished=time.time(), rounds=128, cursor=cursor),
            )
        finally:
            wall = time.perf_counter() - start
            stop.set()
        samples = sampler.result()
    if recovery and attempt == 1:
        return dict(**samples, paused=read(d.DATA / "pause.json"), wall_s=wall)
    data = read(d.RAW / "checked.json")
    study = data["study"]
    freeze = data["freeze"]["pins"]
    check(freeze["directed"] == A["directed"] and study["engineering"], "directed checks")
    phases = data["phases"]
    charged = phases["search"]["wall_s"] + phases["verify"]["wall_s"]
    # All elapsed time between schedule generation and the end of reduction.
    # Engineering calibration between resolution and search is charged too.
    duration = sum(
        phases[k]["wall_s"]
        for k in (
            "resolve",
            "calibration",
            "search",
            "screen",
            "confirmation",
            "verify",
            "reduction",
        )
    )
    result = dict(
        **samples,
        profile=data["profile"],
        device=data["device"],
        phases={k: v["wall_s"] for k, v in phases.items() if "wall_s" in v},
        search_device=phases["search"]["device"],
        cpu_cores_search=phases["search"]["cpu_s"] / phases["search"]["wall_s"],
        parity=study["search"],
        science=cm.key(freeze["science"]),
        commitments=commitments(study),
        archive_sha256=data["store_sha256"],
        store_bytes=data["store_bytes"],
        wall_s=wall,
        pipeline_s=duration,
        setup_s=phases["controls"]["wall_s"],
        shutdown_s=wall - duration - phases["controls"]["wall_s"],
        spent_s=spent,
        remaining_at_start_s=job["seconds"],
        verified_proposals_s=study["search"]["totals"]["nonelite_proposals"] / charged,
        verified_changes_s=study["search"]["totals"]["changed"] / charged,
    )
    if meta["mode"] != "laptop":
        inputs(freeze["science"], 1024)
        verified(result)
        result["spans"] = plans(d.RAW / "plans.gz", 384 - (attempt - 1), False, warmup=1)
    return result


def decision(trials, recovery):
    check(
        [t["implementation"] for t in trials] == CONFIG["comparison"]["order"], "comparison order"
    )
    for t in [*trials, recovery]:
        verified(t)
        check(
            t["resource_checks"]
            and not t["detailed"]
            and t["physical"] == A["physical"]
            and (t["search_workers"], t["schedule_workers"]) == (5, 6)
            and t["device"]["nvcc"] == A["nvcc"]
            and all(t[k] == A[k] for k in ("driver", "gpu", "image_id"))
            and t["seed"] == 230001
            and t["protocol"] == PROTOCOL,
            "invalid trial",
        )
        expected = A if t["implementation"] == "baseline" else trials[1]
        check(all(t[k] == expected[k] for k in ("revision", "binary")), "build drift")
    check(
        recovery["implementation"] == "candidate"
        and recovery["mode"] == "recovery"
        and recovery["spent_s"] > 0
        and recovery["remaining_at_start_s"] + recovery["spent_s"] == 600,
        "unverified restart",
    )

    def rate(ts):
        duration = sum(t["phases"]["search"] + t["phases"]["verify"] for t in ts)
        return dict(
            verified_proposals_s=len(ts) * REF["effort"]["nonelite_proposals"] / duration,
            verified_changes_s=len(ts) * REF["effort"]["changed"] / duration,
            primary_s=duration,
            pipeline_s=sum(t["pipeline_s"] for t in ts),
        )

    baseline = rate([trials[0], trials[3]])
    candidate = rate(trials[1:3])
    pairs = [
        rate([trials[i]])["primary_s"] / rate([trials[j]])["primary_s"] for i, j in ((0, 1), (3, 2))
    ]
    # Verified proposal counts are identical. Divide times directly to avoid
    # introducing two extra roundings at the inclusive 5% boundary.
    gain = baseline["primary_s"] / candidate["primary_s"]
    ratio = candidate["pipeline_s"] / baseline["pipeline_s"]
    adopt = (
        min(pairs) > 1
        and gain >= CONFIG["comparison"]["minimum_pooled_speedup"]
        and ratio <= CONFIG["comparison"]["max_pooled_full_pipeline_time_ratio"]
    )
    return dict(
        baseline=baseline,
        candidate=candidate,
        paired_speedups=pairs,
        pooled_speedup=gain,
        pipeline_ratio=ratio,
        adopt="candidate" if adopt else "baseline",
    )


def audit(folder):
    """Recompute the comparison using only compact engineering receipts."""

    def load(name):
        report = read(folder / (name + ".json"))
        check(all(report[k] == v for k, v in LABEL.items()), "wrong benchmark")
        return report

    plain, profile = load("profile")["trials"]
    warp, four, diagnostic, laptop = [
        load(k)["trials"][0] for k in ("warp", "four", "diagnostic", "laptop")
    ]
    for t in (plain, profile, warp, four, diagnostic):
        check(
            t["parity"] == plain["parity"]
            and t["science"] == plain["science"]
            and t["parity"]["totals"]["nonelite_proposals"] == 774144
            and t["spans"]["compute_and_breed_ns"]["n"] == 96,
            "pilot comparison",
        )
        check(
            math.isclose(t["verified_proposals_s"], 774144 / (t["wall_s"] + t["offline_verify_s"])),
            "pilot rate",
        )
    for t in (profile, diagnostic):
        stages = t["spans"]["stage_ns"]
        check(
            set(stages) == set(GROUPS)
            and all(x["n"] == 1536 for x in stages.values())
            and t["binary"] == plain["binary"]
            and t["detailed"],
            "stage coverage",
        )
    check(
        diagnostic["workers"] == 1
        and all(t["workers"] == 5 for t in (plain, profile, warp, four))
        and not any(t["detailed"] for t in (plain, warp, four))
        and four["verified_proposals_s"]
        > max(plain["verified_proposals_s"], warp["verified_proposals_s"]),
        "candidate selection",
    )
    check(
        laptop["search_workers"] == 1
        and laptop["parity"]["totals"]["island_rounds"] == 128
        and laptop["parity"]["root"] == laptop["commitments"]["search_sha256"],
        "laptop",
    )
    report = load("comparison")
    trials = report["trials"]
    pause = report["pause"]
    resume = report["recovery"]
    previous = pause["paused"]
    check(
        previous["rounds"] == 128
        and previous["cursor"]["windows"] == 8
        and previous["cursor"]["next_generation"] == [16] * 8 + [0] * 40
        and previous["cursor"]["elapsed_s"] <= resume["spent_s"]
        and math.ceil(previous["finished"] - previous["launch"]["started"]) == resume["spent_s"]
        and pause["binary"] == resume["binary"] == four["binary"]
        and resume["revision"] == four["revision"]
        and pause["attempt"] == 1
        and resume["attempt"] == 2
        and resume["spans"]["compute_and_breed_ns"]["n"] == 383,
        "cold recovery",
    )
    sequence = [pause, resume, *trials]
    check(
        all(
            a["started"] + a["container_s"] <= b["started"] and a["harness"] == b["harness"]
            for a, b in zip(sequence, sequence[1:])
        ),
        "overlapping trials or changed harness",
    )
    for t in [plain, profile, warp, four, diagnostic, laptop, pause, resume, *trials]:
        memory = t["memory"]
        p = t["physical"]
        check(
            t["seed"] == 230001
            and t["protocol"] == PROTOCOL
            and max(memory["cgroup_peak_bytes"], t["tree_peak_bytes"]) <= p["host_ceiling_bytes"]
            and not any(memory["events"][k] for k in ("oom", "max", "oom_kill"))
            and t["gpu_peak_mib"] * MIB <= p["vram_ceiling_bytes"]
            and t.get("evidence_bytes", t.get("store_bytes", 0)) < p["disk_quota_bytes"],
            "resource ceiling",
        )
        if t is not pause:
            bounds = t["device"]["aggregate_bounds"]
            check(
                bounds["estimated_attributable_peak_bytes"] <= p["vram_ceiling_bytes"]
                and bounds["traffic_bytes"] <= p["pinned_staging_bytes"],
                "device or staging ceiling",
            )
    for t in trials:
        p = t["phases"]
        charged = p["search"] + p["verify"]
        check(
            t["mode"] == "compare"
            and t["attempt"] == 1
            and t["spent_s"] == 0
            and set(p)
            == {
                "controls",
                "resolve",
                "calibration",
                "search",
                "screen",
                "confirmation",
                "verify",
                "reduction",
            }
            and all(seconds > 0 for seconds in p.values())
            and t["spans"]["compute_and_breed_ns"]["n"] == 384
            and t["spans"]["compute_and_breed_ns"]["total"]
            == t["search_device"]["compute_and_breed_ns"]
            and "stage_ns" not in t["spans"]
            and math.isclose(t["pipeline_s"], sum(p.values()) - p["controls"])
            and math.isclose(t["wall_s"], t["pipeline_s"] + t["setup_s"] + t["shutdown_s"])
            and math.isclose(t["verified_proposals_s"], 3096576 / charged)
            and math.isclose(t["verified_changes_s"], REF["effort"]["changed"] / charged),
            "pipeline accounting",
        )
    result = decision(trials, resume)
    check(report["decision"] == result, "decision mismatch")
    return result


def worker():
    meta = read(OUT / "trial.json")
    observed = hardware()
    physical = meta["physical"]
    laptop = meta["mode"] == "laptop"
    diagnostic = meta["mode"] == "diagnostic"
    workers = (1, 1) if laptop else (1 if diagnostic else 5, 6)
    check(
        meta["protocol"] == PROTOCOL
        and meta["seed"] == 230001
        and meta["mode"] in ("pilot", "profile", "compare", "recovery", "laptop", "diagnostic")
        and (not meta["detailed"] or meta["mode"] == "profile" or diagnostic)
        and (meta["search_workers"], meta["schedule_workers"]) == workers,
        "invalid trial",
    )
    check(all(observed[k] == meta[k] for k in ("gpu", "driver")), "target hardware")
    preflight(physical, observed, GIB, (2 if laptop else 6) * GIB)
    BUILD.mkdir()
    shutil.copyfile("/engine", EXE)
    EXE.chmod(0o755)
    check(digest(EXE) == meta["binary"], "pinned engine")
    preset = read(ROOT / ("configs/empty-laptop.json" if laptop else "configs/empty-desktop.json"))
    preset["physical"] = physical
    memory = Memory()
    save(OUT / "preset.json", preset)
    os.environ.pop("AE_SEARCH_PROFILE", None)
    if meta["detailed"]:
        os.environ["AE_SEARCH_PROFILE"] = "1"
    run = pilot if meta["mode"] in ("profile", "pilot", "diagnostic") else pipeline
    result = run(meta, physical, memory)
    check(
        ("paused" in result or result["device"]["nvcc"] == A["nvcc"])
        and result["tree_peak_bytes"] <= physical["host_ceiling_bytes"]
        and result["gpu_peak_mib"] * MIB <= physical["vram_ceiling_bytes"],
        "toolkit or resource bound",
    )
    save(
        OUT / "result.json",
        dict(**meta, **result, memory=memory.report(physical), resource_checks=True),
    )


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


def size(folder):
    return sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())


def launch(mode, path, engine):
    out = destination(path)
    revision = checkout()
    laptop = mode == "laptop"
    image = capture("docker", "image", "inspect", "--format", "{{.Id}}", IMAGE)
    check(laptop or image == A["image_id"], "desktop image")
    physical = read(ROOT / "configs/empty-laptop.json")["physical"] if laptop else A["physical"]
    if laptop:
        physical["batch_cap"] = 2
    check(shutil.disk_usage(out.parent).free >= physical["disk_quota_bytes"] + GIB, "disk headroom")
    ceiling = str(physical["host_ceiling_bytes"])
    device = (
        [
            "--device=/dev/dxg",
            "-v",
            "/usr/lib/wsl:/usr/lib/wsl:ro",
            "-e",
            "LD_LIBRARY_PATH=/usr/lib/wsl/lib",
        ]
        if laptop
        else ["--gpus", "all"]
    )
    out.mkdir()
    deadline = time.monotonic() + (900 if mode == "compare" else 600)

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
                *device,
                "--memory",
                ceiling,
                "--memory-swap",
                ceiling,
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
        check(size(out) < physical["disk_quota_bytes"], "new evidence quota")

    trials = []
    meta = dict(
        **LABEL,
        harness=revision,
        image_id=image,
        physical=physical,
        seed=CONFIG["engineering_seed"],
        search_workers=1 if laptop else CONFIG["workers"]["search"],
        schedule_workers=1 if laptop else CONFIG["workers"]["schedule"],
        interval_ms=bench.INTERVAL_MS,
    )
    if laptop:
        name, driver = capture(
            "nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader,nounits"
        ).split(", ")
        check("4060" in name, "laptop GPU")
        meta.update(gpu=name, driver=driver)
    else:
        meta.update(gpu=A["gpu"], driver=A["driver"])
    builds = {}
    if mode in ("compare", "diagnostic"):
        check(
            engine is not None
            and engine.resolve().name == "engine"
            and not engine.resolve().is_relative_to((Path.home() / "algo-evolve-runs").resolve()),
            "pilot engine",
        )
    if mode == "diagnostic":
        plain = read(ROOT / "docs/results/checkpoint-24/profile.json")["trials"][0]
        check(digest(engine) == plain["binary"], "use the profiling build")
        builds["baseline"] = (engine.resolve(), plain["revision"])
        meta.update(search_workers=1)
    elif mode == "compare":
        winner = read(ROOT / "docs/results/checkpoint-24/four.json")["trials"][0]
        original = Path.home() / "algo-evolve-runs/cp23-d-v1-engineering/data/engine"
        check(
            digest(original) == A["binary"] and digest(engine) == winner["binary"], "frozen builds"
        )
        check(
            not capture("git", "-C", ROOT, "diff", winner["revision"], "HEAD", "--", "src"),
            "candidate source drift",
        )
        builds = {
            "baseline": (original, A["revision"]),
            "candidate": (engine.resolve(), winner["revision"]),
        }
    else:
        check(engine is None, "unexpected pilot binary")
        docker(
            out,
            [
                "bash",
                "-ec",
                "git config --global --add safe.directory /work && "
                "cmake -S . -B /tmp/build -DCMAKE_BUILD_TYPE=Release -DALGO_EVOLVE_CUDA=ON && "
                "cmake --build /tmp/build --parallel "
                + ("2" if laptop else "4")
                + " && cp /tmp/build/algo-evolve /evidence/engine",
            ],
        )
        builds["candidate"] = (out / "engine", revision)
    pins = {
        name: dict(revision=rev, binary=digest(binary)) for name, (binary, rev) in builds.items()
    }
    save(out / "freeze.json", dict(**meta, mode=mode, builds=pins))
    if mode in ("compare", "laptop"):
        for name, (binary, _) in builds.items():
            fixtures = "dictionary discovery zero_write" + (
                " search_window" if name == "candidate" else ""
            )
            docker(
                out,
                [
                    "bash",
                    "-ec",
                    "cp /engine /tmp/vm && chmod +x /tmp/vm; "
                    f"for suite in {fixtures}; do for backend in reference cuda; do "
                    "python3 -B tests/test_${suite}.py /tmp/vm $backend; done; done",
                ],
                ["-v", f"{binary}:/engine:ro"],
            )

    def run(name, implementation, phase, attempt=1, data=None):
        folder = out / name
        folder.mkdir()
        data = data or folder / "data"
        data.mkdir(exist_ok=attempt == 2)
        binary = builds[implementation][0]
        save(
            folder / "trial.json",
            dict(
                **meta,
                **pins[implementation],
                implementation=implementation,
                mode=phase,
                detailed=name == "timed",
                attempt=attempt,
            ),
        )
        start = time.time()
        docker(
            folder,
            ["python3", "-B", "tools/search_window.py", "worker"],
            ["-v", f"{binary}:/engine:ro", "-v", f"{data}:/discovery"],
        )
        result = read(folder / "result.json")
        result.update(started=start, container_s=time.time() - start, evidence_bytes=size(folder))
        print(
            name,
            implementation,
            round(result["wall_s"], 3),
            result.get("verified_proposals_s"),
            flush=True,
        )
        return result

    report = dict(**LABEL, trials=trials)
    if mode == "diagnostic":
        trials.append(run("timed", "baseline", mode))
        check(all(plain[k] == trials[0][k] for k in ("parity", "science")), "diagnostic drift")
    elif mode == "compare":
        data = out / "resume-data"
        report["pause"] = run("pause", "candidate", "recovery", data=data)
        report["recovery"] = run("resume", "candidate", "recovery", 2, data)
        for i, name in enumerate(CONFIG["comparison"]["order"], 1):
            trials.append(run(f"trial-{i}", name, mode))
        report["decision"] = decision(trials, report["recovery"])
    else:
        trials.append(run("plain", "candidate", mode))
        if mode == "profile":
            trials.append(run("timed", "candidate", mode))
            check(all(trials[0][k] == trials[1][k] for k in ("parity", "science")), "pilot drift")
    save(out / "benchmark.json", report)
    print(out / "benchmark.json", digest(out / "benchmark.json"))


if __name__ == "__main__":
    if sys.argv[1:] == ["worker"]:
        worker()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument(
            "mode", choices=("profile", "pilot", "compare", "laptop", "diagnostic", "verify")
        )
        parser.add_argument("--engine", type=Path)
        parser.add_argument("out", type=Path)
        args = parser.parse_args()
        if args.mode == "verify":
            check(args.engine is None, "offline verification takes only the results directory")
            print(json.dumps(audit(args.out), indent=2))
        else:
            launch(args.mode, args.out, args.engine)
