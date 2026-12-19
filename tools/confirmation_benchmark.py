"""Checkpoint 27 — Engineering and Optimization. Compare grouping on engineering keys only."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import gzip
from pathlib import Path
import shutil
import subprocess
import sys
from threading import Event
import time

import campaign
from campaign_progress import Live
from checkpoint5 import EXE, IMAGE, OUT, ROOT, capture, hardware, pin_checkout, preflight
from checkpoint5_summary import GIB, MIB, check, read, save
import discovery as d
import discovery_benchmark as bench
from discovery_store import Archive
from paired_results import digest
from search_window import Memory
import zero_spacing as z

TITLE = "Checkpoint 27 — Engineering and Optimization"
TRACK = "Engineering and Optimization"
TAG = dict(title=TITLE, track=TRACK)
SOURCE = "31739266caa92d1bea81aa84eee37910bbd49761"
ORDER = ("serial-1", "grouped-1", "grouped-2", "serial-2")
LIMIT = 900
QUOTA = 4 * GIB
SCRIPT = "tools/confirmation_benchmark.py"


def inputs(p):
    s = p["science"]
    check(
        p["mode"] == "engineering" and p["revision"] == SOURCE
        and s["engineering"] and s["seed"] == z.SEEDS["engineering"]
        and s["design"] == z.KEY and (s["pairs"], s["rounds"]) == (24, 1024)
        and (p["width"], p["search_workers"], p["schedule_workers"]) == (8, 5, 6)
        and p["physical"]["host_ceiling_bytes"] == 8 * GIB and "4090" in p["gpu"],
        "expected the original desktop spacing engineering fixture",
    )


def launch(root):
    check(not root.exists(), "benchmark exists, use status or read")
    check(not capture("git", "status", "--porcelain"), "clean checkout required")
    rev = capture("git", "rev-parse", "HEAD")
    source = d.destination("engineering", "desktop", z)
    out = d.current(source)
    campaign.receipt(out)
    ref = read(out / "report.json")
    pins = ref["freeze"]["pins"]
    inputs(pins)
    check(ref["study"]["engineering"] and ref["study"]["pairs"] == 24, "engineering receipt")
    image = capture("docker", "image", "inspect", "--format", "{{.Id}}", IMAGE)
    engine = source / "data/engine"
    check(image == pins["image_id"] and digest(engine) == pins["binary"], "image or engine changed")
    check(shutil.disk_usage(Path.home()).free >= QUOTA + GIB, "need 5 GiB free")
    root.mkdir(parents=True)
    src = pin_checkout(root, rev)
    evidence = root / "results"
    evidence.mkdir()
    name = "ae-cp27-" + rev[:10]
    job = dict(**TAG, revision=rev, engine_pins=pins, container=name, order=ORDER,
               expected=z.cm.key(ref["study"]), seconds=LIMIT, fixture_report=digest(out/"report.json"))
    save(evidence / "job.json", job)
    ceiling = str(pins["physical"]["host_ceiling_bytes"])
    capture(
        "docker", "run", "--detach", "--init", "--name", name, "--gpus", "all",
        "--memory", ceiling, "--memory-swap", ceiling,
        "-v", f"{src}:/work:ro", "-v", f"{engine}:/fixture-engine:ro",
        "-v", f"{evidence}:/evidence", "-w", "/work", image,
        "timeout", "-k", "5", str(LIMIT-5), "python3", "-B", SCRIPT, "worker",
    )
    print(f"{TITLE} · detached {name} · engineering only · {LIMIT//60} minute limit")


class RestartProbe(Live):
    def step(self, phase, completed, plan, peaks, *, unit=None):
        super().step(phase, completed, plan, peaks, unit=unit)
        if phase == "confirmation" and completed == 1:
            raise d.Pause()


def trial(name):
    job = read(OUT / "job.json")
    pins = job["engine_pins"]
    inputs(pins)
    restart = name in ("pause", "resume")
    check(name in ORDER or restart, "unknown trial")
    grouped = not name.startswith("serial")
    # This subprocess has its own data root. Only the two restart halves share one.
    folder = OUT / name
    folder.mkdir()
    d.OUT = folder
    d.RAW = folder / "raw"
    d.RAW.mkdir()
    d.PRESET = d.RAW / "preset.json"
    d.DATA = OUT / (("recovery" if restart else name) + "-data")
    d.DATA.mkdir(exist_ok=name == "resume")
    base = {k: v for k, v in pins.items() if k not in ("science", "directed", "nvcc")}
    base.update(revision=job["revision"], **TAG)
    base["physical"]["disk_quota_bytes"] = QUOTA
    preset = read(ROOT / "configs/empty-desktop.json")
    preset["physical"] = base["physical"]
    save(d.PRESET, preset)
    start = time.time()
    info = dict(**TAG, mode="engineering", started=start, deadline=start + LIMIT,
                approved=LIMIT, seconds=LIMIT, spent=0, attempt=1, grouped=grouped)
    if name == "resume":
        info["started"] = read(OUT / "pause/launch.json")["started"]
        info.update(attempt=2, deadline=info["started"] + LIMIT)
    save(folder / "launch.json", info)
    live = (RestartProbe if name == "pause" else Live)(folder)
    store = Archive(d.DATA / "history.sqlite")
    with closing(store.db), gzip.open(d.RAW / "plans.gz", "wb", compresslevel=1) as log:
        if name == "resume":
            check(store.get("replay", 0) and not store.get("replay", 1), "restart position")
        try:
            d.run(info, live, base, store, log, z, grouped=grouped)
        except d.Pause:
            check(name == "pause" and store.get("replay", 0) and not store.get("replay", 1),
                  "unexpected interruption")
            return
    result = read(d.RAW / "checked.json")
    actual = result["freeze"]["pins"]
    check(
        name != "pause" and actual["science"] == pins["science"]
        and actual["directed"] == pins["directed"] and actual["nvcc"] == pins["nvcc"]
        and z.cm.key(result["study"]) == job["expected"],
        "engineering parity failed",
    )
    phases = result["phases"]
    save(folder / "trial.json", dict(
        **TAG, name=name, grouped=grouped, study=job["expected"],
        phases=phases, device=result["device"], archive=result["store_sha256"],
        wall_s=sum(v["wall_s"] for v in phases.values() if "wall_s" in v),
        confirmation_s=phases["confirmation"]["wall_s"],
    ))


def decision(results, expected):
    check([r["name"] for r in results] == [*ORDER, "resume"]
          and all(r["study"] == expected and r["grouped"] == (not r["name"].startswith("serial"))
                  for r in results), "missing comparison or changed study")
    pairs = ((results[0], results[1]), (results[3], results[2]))

    def savings(key):
        return 1 - sum(b[key] for a, b in pairs) / sum(a[key] for a, b in pairs)

    return dict(
        confirmation_saved=savings("confirmation_s"), pipeline_saved=savings("wall_s"),
        passed=savings("wall_s") >= 0.05 and all(
            b["confirmation_s"] < a["confirmation_s"] and b["wall_s"] < a["wall_s"]
            for a, b in pairs
        ),
    )


def worker():
    job = read(OUT / "job.json")
    pins = job["engine_pins"]
    inputs(pins)
    gpu = hardware()
    check((gpu["gpu"], gpu["driver"]) == (pins["gpu"], pins["driver"]), "device or driver changed")
    preflight(pins["physical"], gpu, QUOTA, 6*GIB)
    EXE.parent.mkdir(exist_ok=True)
    shutil.copyfile("/fixture-engine", EXE)
    EXE.chmod(0o755)
    check(digest(EXE) == pins["binary"], "engine mismatch")
    stop = Event()
    memory = Memory()
    rows = []
    with ThreadPoolExecutor(1) as pool:
        samples = pool.submit(bench.sample, stop, observe=memory.observe)
        try:
            for name in (*ORDER, "pause", "resume"):
                print(name, flush=True)
                save(OUT / "progress.json", dict(**TAG, trial=name))
                subprocess.run([sys.executable, "-B", SCRIPT, "trial", name], check=True)
                if name != "pause":
                    rows.append(read(OUT / name / "trial.json"))
                check(sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) < QUOTA,
                      "benchmark storage bound")
        finally:
            stop.set()
    metrics = samples.result()
    summary = dict(
        **TAG, job=job, trials=rows, decision=decision(rows, job["expected"]),
        memory=memory.report(pins["physical"]), samples=metrics,
    )
    save(OUT / "result.json", summary)
    save(OUT / "receipt.json", dict(**TAG, sha256=digest(OUT / "result.json")))


def report(out):
    check(read(out/"receipt.json")["sha256"] == digest(out/"result.json"), "damaged receipt")
    r = read(out / "result.json")
    job = read(out / "job.json")
    inputs(job["engine_pins"])
    rows = r["trials"]
    verdict = decision(rows, job["expected"])
    check(job == r["job"] and verdict == r["decision"], "benchmark identity")
    print(TITLE, "· engineering results")
    print("Serial/grouped order · confirmation s · pipeline s · screen s")
    for row in rows[:4]:
        print(f"{row['name']} · {row['confirmation_s']:.3f} · {row['wall_s']:.3f} · "
              f"{row['phases']['screen']['wall_s']:.3f}")
    print(f"Confirmation saved {verdict['confirmation_saved']:.1%}, "
          f"pipeline saved {verdict['pipeline_saved']:.1%}. Gate passed · {verdict['passed']}.")
    mem = r["memory"]
    print("Peak MiB ·", " · ".join(
        f"{k} {v/MIB:.1f}" for k, v in mem["sampled_peak_bytes"].items()
    ), f"· cgroup {mem['cgroup_peak_bytes']/MIB:.1f} · events {mem['events']}")
    print("Pressure us", mem["pressure_us"], "· aggregate VRAM bound MiB",
          round(max(v["device"]["aggregate_bounds"]["estimated_attributable_peak_bytes"]
                    for v in rows) / MIB, 1))
    print("All four trials and a cold resume match engineering study", job["expected"])
    print("Source", job["revision"], "· result", digest(out/"result.json"))


def main():
    parser = argparse.ArgumentParser(description=TITLE)
    parser.add_argument("action", choices=("launch", "status", "read", "worker", "trial"))
    parser.add_argument("name", nargs="?")
    args = parser.parse_args()
    root = campaign.destination("cp27-confirm-v1")
    out = root / "results"
    if args.action == "worker":
        return worker()
    if args.action == "trial":
        return trial(args.name)
    if args.action == "launch":
        return launch(root)
    job = read(out / "job.json")
    if (out / "receipt.json").exists():
        return report(out)
    state = capture("docker", "inspect", "--format", "{{.State.Status}}", job["container"])
    phase = read(out / "progress.json")["trial"] if (out / "progress.json").exists() else "setup"
    print(TITLE, "·", state, "·", phase)
    if state != "running":
        print("No complete result. Inspect docker logs", job["container"])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as e:
        sys.exit(str(e))
