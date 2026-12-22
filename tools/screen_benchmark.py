"""Checkpoint 30 — Engineering and Optimization. Post-search screening on sealed fixtures."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import shutil
import subprocess
import sys
from threading import Event
import time

import association_selection as task
import campaign
from checkpoint5 import OUT, ROOT, capture, docker_gpu, hardware, preflight
from checkpoint5_summary import GIB, check, read, save
import discovery as d
import discovery_benchmark as bench
from paired_results import digest
from screen_trial import TAG, ENGINE, FIXTURE, QUOTA, prepare, reference
from search_window import Memory

SCRIPT = "tools/screen_benchmark.py"


def validate(machine):
    ref = reference(machine)
    pins = ref["pins"]
    source = d.destination("engineering", machine, task)
    out = d.current(source)
    campaign.receipt(out)
    check(
        digest(out / "report.json") == ref["report_sha256"]
        and digest(source / "data/engine") == pins["binary"],
        "expected 29.1 engineering release",
    )
    check(not capture("docker", "ps", "-q", "--filter", "name=ae-"), "active job")
    check(shutil.disk_usage(source).free >= QUOTA + GIB, "need 5 GiB free")
    return source / "data", pins


def profile(machine, root):
    source, pins = validate(machine)
    revision = capture("git", "rev-parse", "HEAD")
    check(not capture("git", "status", "--porcelain"), "clean checkout required")
    root.mkdir()
    save(
        root / "job.json",
        dict(
            **TAG, machine=machine, revision=revision, order=["profile"], deadline=time.time() + 300
        ),
    )
    limit = str(pins["physical"]["host_ceiling_bytes"])
    subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--init",
            *docker_gpu(machine),
            "--memory",
            limit,
            "--memory-swap",
            limit,
            "-v",
            f"{ROOT}:/work:ro",
            "-v",
            f"{source}:/fixture:ro",
            "-v",
            f"{root}:/evidence",
            "-w",
            "/work",
            pins["image_id"],
            "timeout",
            "-k",
            "5",
            "295",
            "python3",
            "-B",
            SCRIPT,
            "worker",
        ],
        check=True,
    )
    print(root / "result.json", digest(root / "result.json"))


def worker():
    job = read(OUT / "job.json")
    ref = reference(job["machine"])
    pins = ref["pins"]
    observed = hardware()
    check((observed["gpu"], observed["driver"]) == (pins["gpu"], pins["driver"]), "device drift")
    preflight(pins["physical"], observed, QUOTA, 2 * GIB)
    shutil.copyfile(FIXTURE / "engine", ENGINE)
    ENGINE.chmod(0o700)
    check(digest(ENGINE) == pins["binary"], "wrong engine")
    preset = read(ROOT / f"configs/empty-{job['machine']}.json")
    preset["physical"] = pins["physical"]
    save(OUT / "preset.json", preset)
    start = time.perf_counter()
    fixtures = {}
    for policy in task.POLICIES:
        folder = OUT / policy
        folder.mkdir()
        fixtures[policy] = prepare(folder, ref, policy)
        save(folder / "fixture.json", dict(**TAG, **fixtures[policy]))
    setup = time.perf_counter() - start
    records = []
    stop = Event()
    memory = Memory()
    with ThreadPoolExecutor(1) as pool:
        samples = pool.submit(bench.sample, stop, observe=memory.observe, minimum=1)
        try:
            for name in job["order"]:
                for policy in task.POLICIES:
                    print(name, policy, flush=True)
                    subprocess.run(
                        [sys.executable, "-B", "tools/screen_trial.py", name, policy], check=True
                    )
                    check(
                        sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) < QUOTA,
                        "benchmark disk limit",
                    )
                    if name != "pause":
                        records.append(read(OUT / policy / name / "trial.json"))
        finally:
            stop.set()
    summary = dict(
        **TAG,
        job=job,
        source=pins,
        fixtures=fixtures,
        setup_s=setup,
        trials=records,
        memory=memory.report(pins["physical"]),
        samples=samples.result(),
    )
    save(OUT / "result.json", summary)
    save(OUT / "receipt.json", dict(**TAG, sha256=digest(OUT / "result.json")))


def main():
    p = argparse.ArgumentParser(description=TAG["title"])
    p.add_argument("action", choices=("profile", "worker"))
    p.add_argument("--machine", choices=("laptop", "desktop"), default="desktop")
    args = p.parse_args()
    if args.action == "worker":
        return worker()
    root = campaign.destination(f"cp30-{args.machine[0]}-profile")
    return profile(args.machine, root)


if __name__ == "__main__":
    main()
