"""Launch a pinned Checkpoint 5 measurement or rebuild its report without Docker."""

import argparse
import copy
import ctypes
import math
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time

from checkpoint3 import ROOT, compare
from checkpoint4 import measure
from checkpoint5_summary import GIB, MIB, canonical, check, inventory, read, save, sha, summarize

IMAGE = "algo-evolve-cp2:cuda13.5.1"
OUT = Path("/evidence")
BUILD = Path("/tmp/build")
EXE = BUILD / "algo-evolve"
VECTORS = ROOT / "docs/fixtures/platform-v1.json"


def capture(*args):
    return subprocess.check_output(args, text=True).strip()


def hardware():
    smi = shutil.which("nvidia-smi") or "/usr/lib/wsl/lib/nvidia-smi"
    name, driver, total, free = capture(
        smi,
        "--query-gpu=name,driver_version,memory.total,memory.free",
        "--format=csv,noheader,nounits",
    ).split(", ")
    ram = next(
        int(line.split()[1]) * 1024
        for line in Path("/proc/meminfo").read_text().splitlines()
        if line.startswith("MemAvailable:")
    )
    return dict(
        gpu=name,
        driver=driver,
        vram_bytes=int(total) * MIB,
        free_bytes=int(free) * MIB,
        ram_available_bytes=ram,
        disk_available_bytes=shutil.disk_usage(OUT).free,
    )


def preflight(physical, observed, disk, vram):
    check(
        observed["free_bytes"] >= physical["external_headroom_bytes"] + vram,
        f"VRAM unavailable, need {vram // MIB} MiB plus external headroom",
    )
    check(
        observed["ram_available_bytes"] >= physical["host_ceiling_bytes"], "insufficient host RAM"
    )
    check(
        disk <= physical["disk_quota_bytes"] and disk + GIB <= observed["disk_available_bytes"],
        "insufficient disk quota or space",
    )


def launch(args, checkpoint=5, *, campaign=None):
    limit = 3600
    if campaign is not None:
        check(args.machine == "desktop" and (checkpoint, args.mode) in
              ((15, "experiment"), (16, "engineering")),
              "paired campaign requires desktop")
        if args.mode == "experiment":
            limit = 21600
    check(120 <= args.seconds <= limit, f"budget must be 120..{limit} seconds")
    check(
        args.mode == "smoke" or args.machine == "desktop",
        "full matrix requires robot1-x desktop preset",
    )
    revision = capture("git", "-C", ROOT, "rev-parse", "HEAD")
    check(revision == args.revision, "checkout does not match pinned revision")
    image = capture("docker", "image", "inspect", "--format", "{{.Id}}", IMAGE)
    check(image == args.image_id, "Docker image ID differs from pin")
    root = args.out.resolve()
    root.mkdir(parents=True, exist_ok=False)
    source = pin_checkout(root, revision)
    data = root / "evidence"
    data.mkdir()
    name = f"ae-cp{checkpoint}-" + sha(os.fsencode(root))[:12]
    save(
        data / "launch.json",
        dict(
            host=socket.gethostname(),
            image_id=image,
            revision=revision,
            machine=args.machine,
            mode=args.mode,
            container=name,
            **({"campaign": campaign} if campaign is not None else {}),
            seconds=args.seconds,
            deadline=time.time() + args.seconds,
            **(
                {"binary_sha256": args.binary_sha256}
                if getattr(args, "binary_sha256", None)
                else {}
            ),
        ),
    )
    script = "tools/campaign.py" if campaign is not None else f"tools/checkpoint{checkpoint}.py"
    start_container(source, data, script)


def pin_checkout(root, revision):
    # Separate immutable checkout so edits or a pull cannot affect a detached build.
    source = root / "source"
    subprocess.run(
        ["git", "clone", "--quiet", "--no-hardlinks", "--no-checkout", ROOT, source], check=True
    )
    subprocess.run(["git", "-C", source, "checkout", "--quiet", "--detach", revision], check=True)
    return source


def docker_gpu(machine):
    return (
        ["--gpus", "all"]
        if machine == "desktop"
        else [
            "--device=/dev/dxg",
            "-v",
            "/usr/lib/wsl:/usr/lib/wsl:ro",
            "-e",
            "LD_LIBRARY_PATH=/usr/lib/wsl/lib",
        ]
    )


def start_container(source, data, script, mounts=()):
    job = read(data / "launch.json")
    name, image, machine = job["container"], job["image_id"], job["machine"]
    preset = read(source / f"configs/empty-{machine}.json")
    ceiling = preset["physical"]["host_ceiling_bytes"]
    cid = capture(
        "docker",
        "run",
        "--detach",
        "--init",
        "--name",
        name,
        "--memory",
        str(ceiling),
        "--memory-swap",
        str(ceiling),
        *docker_gpu(machine),
        *mounts,
        "-v",
        f"{source}:/work:ro",
        "-v",
        f"{data}:/evidence",
        "-w",
        "/work",
        image,
        "timeout",
        "-k",
        "5",
        str(job["seconds"] - 5),
        "python3",
        "-B",
        script,
        "supervise",
    )
    print(f"Started {name} ({cid[:12]})\n{data}/summary.md\nExit status: docker wait {name}")


def context_probe():
    # WSL's cudaMemGetInfo and nvidia-smi can disagree by GiB. Use the same
    # external counter on both sides of a primary context lifetime. No kernels
    # or arenas here. The engine measures its own kernel warmup separately.
    driver = ctypes.CDLL("libcuda.so.1")
    context = ctypes.c_void_p()
    before = hardware()["free_bytes"]
    check(
        driver.cuInit(0) == 0 and driver.cuDevicePrimaryCtxRetain(ctypes.byref(context), 0) == 0,
        "could not measure primary CUDA context",
    )
    try:
        during = hardware()["free_bytes"]
    finally:
        check(driver.cuDevicePrimaryCtxRelease_v2(0) == 0, "context release failed")
    return dict(before_bytes=before, during_bytes=during, delta_bytes=before - during)


def capacity(plan, probe, full):
    # The driver may have other users. Leave a further GiB inside the process
    # ceiling and project the marginal context separately from the arena.
    layout = plan["layout_bytes"]
    quantum = layout["pool_granularity"]
    fixed = layout["fixed_counters_aligned"]
    world = layout["per_world"]
    context = plan["context_allowance_bytes"]
    ceiling = plan["ceiling_bytes"]
    check(
        probe["delta_bytes"] + plan["warmup_free_delta_bytes"] <= context,
        "observed context and warmup exceed allowance",
    )
    free = (
        min(plan["free_before_allocation_bytes"], probe["before_bytes"] - context)
        - plan["external_headroom_bytes"]
    )
    available = min(ceiling - context, free)
    max_width = (available // quantum * quantum - fixed) // world
    target = ((ceiling - GIB - context) // quantum * quantum - fixed) // world
    check(
        max_width >= 1 and (not full or max_width >= target),
        "insufficient GPU for frozen target width",
    )

    def peak(n):
        return context + math.ceil((fixed + n * world) / quantum) * quantum

    return dict(
        limit="ceiling" if ceiling - context <= free else "free_memory",
        profile="ring4096",
        context_probe=probe,
        context_allowance_bytes=context,
        max_admissible=max_width,
        next_rejected=max_width + 1,
        rejected_peak_bytes=peak(max_width + 1),
        projected_peak_bytes=peak(target if full else 1),
        full_width=target,
        world_bytes=world,
        calibration=plan,
    )


def jobs_for(full, desktop, target):
    jobs = {
        name: dict(kind="control", replicates=n)
        for name, n in [("slice7", 1), ("reference", 16), ("cuda", 16)]
    }
    for workload in ("light", "divergent", "ring5", "ring256", "ring4096"):
        widths = [1] if not full else [4, 64]
        if full and workload == "ring4096":
            widths.extend([256, target])
        for width in widths:
            jobs[f"{workload}-{width}"] = dict(
                kind="kernel", workload=workload, width=width, population=256 if desktop else 32
            )
    groups = [("baseline", 4 if desktop else 1, 3 if desktop else 1, 32)]
    if full:
        groups.extend([("medium", 4, 4, 256), ("wide", 32, 32, 256)])
    for group, reps, width, pop in groups:
        common = dict(group=group, replicates=reps, population=pop, width=width)
        for n in range(5):
            for interval in [2, 0] if n % 2 else [0, 2]:
                name = f"{group}-{'on' if interval else 'off'}-{n}"
                jobs[name] = dict(kind="lab", repeat=n, interval=interval, **common)
        if group == "baseline":
            jobs["restart"] = dict(kind="restart", interval=2, **common)
    return jobs


def projection(jobs):
    # One current population on host. Generous disk allowance per slot includes
    # both banks of evidence, headers, retained snapshots, and raw statistics.
    labs = [j for j in jobs.values() if j["kind"] in ("lab", "restart")]
    slots = sum(j["replicates"] * j["population"] * 8 for j in labs)
    return dict(
        disk_bytes=256 * MIB + slots * 16384,
        lab_slots=slots,
        host_staging_bytes=max(
            262144 + j["replicates"] * 2048 + j["population"] * 131072 for j in labs
        ),
    )


def config_for(base, job):
    cfg = copy.deepcopy(base)
    if job["kind"] == "control":
        if job["replicates"] == 1:
            cfg["physical"].update(slice_work=7, batch_cap=1)
    else:
        cfg["logical"].update(
            replicate_ids=list(range(job.get("replicates", job["width"]))),
            population=job["population"],
        )
        cfg["physical"]["batch_cap"] = job["width"]
        cfg["observation"].update(
            checkpoint_every_generations=job.get("interval", 0), progress_every_generations=1
        )
    return cfg


def execute(folder, name, job, base):
    folder.mkdir()
    cfg = config_for(base, job)
    path = folder / "config.json"
    save(path, cfg)
    dest = folder / "out"
    args = ["--config", path, "--out", dest]
    kind = job["kind"]
    if kind == "control":
        scope = "smoke" if job["replicates"] == 1 else "development"
        _, wall = measure(
            EXE,
            "control",
            *args,
            "--scope",
            scope,
            "--backend",
            "reference" if name == "reference" else "cuda",
            "--vectors",
            VECTORS,
        )
    elif kind == "kernel":
        _, wall = measure(EXE, "bench", *args, "--workload", job["workload"])
    elif kind == "lab":
        report, wall = measure(EXE, "run", *args)
        check(
            "worlds" in report and report == read(dest / "result.json"),
            "stopped before durable result",
        )
        check(
            max(p["batch"] for p in report["device_plans"]) == job["width"],
            "requested width not admitted",
        )
    else:
        pause, first = measure(EXE, "run", *args, "--pause-after-generations", 2 * job["width"])
        check(pause["status"] == "paused", "expected committed pause")
        save(folder / "pause.json", dict(result=pause, wall=first))
        _, wall = measure(
            EXE,
            "resume",
            "--checkpoint",
            dest / "checkpoints/latest",
            "--backend",
            "cuda",
            "--batch-cap",
            1,
            "--slice-work",
            7,
        )
        baseline = folder.parent / "baseline-off-0" / "out"
        ids = cfg["logical"]["replicate_ids"]
        digests = compare(baseline, dest, ids)
        archive = read(ROOT / "docs/results/checkpoint-3/measurements.json")["robot1-x"][
            "replicate_digests"
        ]
        check(all(digests[i] == archive[str(i)] for i in ids), "archived history mismatch")
        save(folder / "digests.json", digests)
    save(folder / "wall.json", wall)


def worker():
    launch = read(OUT / "launch.json")
    desktop = launch["machine"] == "desktop"
    full = launch["mode"] == "full"
    base = read(ROOT / f"configs/empty-{launch['machine']}.json")
    p = base["physical"]
    observed = hardware()
    save(OUT / "preflight.json", observed)
    check(("4090" if desktop else "4060") in observed["gpu"], "wrong GPU for preset")
    preflight(p, observed, 256 * MIB, p["vram_ceiling_bytes"] if full else GIB)
    subprocess.run(["git", "config", "--global", "--add", "safe.directory", ROOT], check=True)
    check(capture("git", "rev-parse", "HEAD") == launch["revision"], "mounted source mismatch")
    subprocess.run(
        ["cmake", "-S", ".", "-B", BUILD, "-DALGO_EVOLVE_CUDA=ON", "-DCMAKE_BUILD_TYPE=Release"],
        check=True,
    )
    subprocess.run(["cmake", "--build", BUILD, "--parallel", "4" if desktop else "3"], check=True)
    tests = capture("ctest", "--test-dir", BUILD, "-N").split("Total Tests: ")[-1]
    subprocess.run(["ctest", "--test-dir", BUILD, "--output-on-failure"], check=True)
    warm = OUT / "calibration"
    probe = context_probe()
    execute(
        warm,
        "ring4096",
        dict(kind="kernel", workload="ring4096", width=1, population=256 if desktop else 32),
        base,
    )
    plan = read(warm / "out/result.json")["plan"]
    cap = capacity(plan, probe, full)
    jobs = jobs_for(full, desktop, cap["full_width"])
    sizing = projection(jobs)
    check(sizing["host_staging_bytes"] <= p["host_ceiling_bytes"], "host staging ceiling")
    preflight(p, hardware(), sizing["disk_bytes"], cap["projected_peak_bytes"])
    identity = {
        **launch,
        **observed,
        "binary_sha256": sha(EXE.read_bytes()),
        "nvcc": plan["build_nvcc"],
        "compiler": capture("g++", "-dumpfullversion"),
    }
    matrix = dict(
        identity=identity,
        capacity=cap,
        tests=int(tests),
        projection=sizing,
        jobs=jobs,
        budget_s=launch["seconds"],
        base=base,
        control=dict(
            seed=1,
            generation=0,
            domain=2,
            entities=list(range(16)),
            replicates=list(range(16)),
            frame=256,
            lifetime=65536,
        ),
        repeats=5,
        stop="first failure, deadline, or all jobs complete",
    )
    save(OUT / "matrix.json", matrix)
    index = {"matrix_sha256": sha(canonical(matrix)), "records": {}}
    save(OUT / "index.json", index)
    data = OUT / "data"
    data.mkdir()
    size = 0
    for name, job in jobs.items():
        print("Starting", name, flush=True)
        obs = hardware()
        preflight(
            p,
            obs,
            max(0, sizing["disk_bytes"] - size),
            cap["projected_peak_bytes"] if name == f"ring4096-{cap['full_width']}" else GIB,
        )
        folder = data / name
        execute(folder, name, job, base)
        save(folder / "before.json", obs)
        wall = read(folder / "wall.json")
        check(wall["peak_host_rss_bytes"] <= p["host_ceiling_bytes"], "host ceiling")
        record = inventory(folder)
        size += record["bytes"]
        check(size <= sizing["disk_bytes"], "disk projection exceeded")
        index["records"][name] = record
        index["last_good"] = name
        save(OUT / "index.json", index)


def supervise():
    launch = read(OUT / "launch.json")
    end = launch["deadline"]
    error = None
    with (OUT / "worker.log").open("wb") as log:
        process = subprocess.Popen(
            [sys.executable, "-B", __file__, "worker"],
            start_new_session=True,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            result = process.wait(
                timeout=max(1, end - time.time() - min(120, launch["seconds"] // 5))
            )
            if result:
                last = (OUT / "worker.log").read_text(errors="replace").splitlines()
                error = next(
                    (line for line in last if line.startswith("FAIL ")),
                    last[-1] if last else f"exit {result}",
                )
        except subprocess.TimeoutExpired:
            error = "time limit reached, inspect last_good and any checkpoints/latest"
            os.killpg(process.pid, signal.SIGTERM)
            time.sleep(8)
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
    index = read(OUT / "index.json") if (OUT / "index.json").exists() else {}
    status = dict(
        status="incomplete" if error else "complete",
        error=error,
        last_good=index.get("last_good"),
        index_sha256=sha(canonical(index)),
        elapsed_s=round(time.time() - end + launch["seconds"], 2),
    )
    save(OUT / "status.json", status)
    summary = summarize(OUT)
    if summary["status"] != "complete":
        status.update(status="incomplete", error=summary["error"])
        save(OUT / "status.json", status)
        print(summary["error"], file=sys.stderr)
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("launch")
    run.add_argument("--machine", choices=["desktop", "laptop"], required=True)
    run.add_argument("--mode", choices=["smoke", "full"], required=True)
    run.add_argument("--seconds", type=int, required=True)
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--revision", required=True)
    run.add_argument("--image-id", required=True)
    sub.add_parser("summarize").add_argument("path", type=Path)
    sub.add_parser("supervise")
    sub.add_parser("worker")
    args = parser.parse_args()
    if args.cmd == "launch":
        launch(args)
    elif args.cmd == "summarize":
        report = summarize(args.path)
        print((args.path / "summary.md").read_text())
        return int(report["status"] != "complete")
    elif args.cmd == "supervise":
        return supervise()
    else:
        worker()


if __name__ == "__main__":
    sys.exit(main())
