"""Checkpoint 30 — Engineering and Optimization. Post-search screening on sealed fixtures."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from math import ceil
import shutil
import subprocess
import sys
from threading import Event
import time

import association_selection as task
import campaign
from checkpoint5 import OUT, ROOT, capture, docker_gpu, hardware, pin_checkout, preflight
from campaign_progress import container_state, Live, Monitor
from checkpoint5_summary import GIB, check, read, save
import discovery as d
import discovery_benchmark as bench
from paired_results import digest
from screen_trial import TAG, ENGINE, FIXTURE, QUOTA, prepare, reference
from search_window import Memory

SCRIPT = "tools/screen_benchmark.py"
SPEC = read(ROOT / "configs/benchmarks/screen-v1.json")
KEY = "3ecd0fed297099fd652c9215ecd3dba9b7f4130103fa58af74ee5f42ed1e523c"
check(task.a.cm.key(SPEC) == KEY and SPEC["policies"] == task.POLICIES, "benchmark design")
PROFILE = ROOT / "docs/results/checkpoint-30/profile.json"
ORDER = SPEC["order"]
RECOVERY = ["pause", "resume"]


def timing(rows):
    check(
        [(r["name"], r["policy"]) for r in rows] == [(n, p) for n in ORDER for p in task.POLICIES],
        "incomplete or reordered trials",
    )
    pairs = []
    for i in range(0, 8, 2):
        row = rows[i : i + 2]
        check(all(0 < x["phases_s"]["screen"] <= x["post_s"] for x in row), "invalid duration")
        pairs.append((sum(x["phases_s"]["screen"] for x in row), sum(x["post_s"] for x in row)))
    a, b, c, d = pairs
    savings = 1 - (b[0] + c[0]) / (a[0] + d[0])
    passed = (
        a[0] > b[0]
        and d[0] > c[0]
        and b[0] + c[0] <= (1 - SPEC["decision"]["minimum_pooled_screen_saving"]) * (a[0] + d[0])
        and b[1] + c[1] <= a[1] + d[1]
    )
    return dict(
        screen_s=[x[0] for x in pairs],
        post_s=[x[1] for x in pairs],
        screen_saved=savings,
        post_saved=1 - (b[1] + c[1]) / (a[1] + d[1]),
        passed=passed,
    )


def recipe(smoke):
    return dict(
        **TAG,
        protocol=KEY,
        machine="desktop",
        smoke=smoke,
        order=RECOVERY if smoke else ORDER + RECOVERY,
        policies=task.POLICIES[:1] if smoke else task.POLICIES,
    )


def launch(root, smoke, resume):
    source, pins = validate("desktop")
    rev = capture("git", "-C", ROOT, "rev-parse", "HEAD")
    check(not capture("git", "-C", ROOT, "status", "--porcelain"), "clean checkout required")
    out = root / "results"
    spec = dict(**recipe(smoke), revision=rev)
    if resume:
        old = read(out / "job.json")
        check(old == read(out / f"launch-{old['attempt']}.json"), "changed time ledger")
        check(
            not (out / "receipt.json").exists() and all(old[k] == v for k, v in spec.items()),
            "completed benchmark or changed release",
        )
        state = json.loads(
            capture("docker", "inspect", "--format", "{{json .State}}", old["container"])
        )
        check(state["Status"] == "exited", "prior container not stopped")
        finished = datetime.fromisoformat(state["FinishedAt"].replace("Z", "+00:00")).timestamp()
        seconds = old["seconds"] - ceil(finished - old["started"])
        check(finished > old["started"] and seconds >= 60, "insufficient remaining budget")
        attempt = old["attempt"] + 1
        src = root / "source"
        check(
            capture("git", "-C", src, "rev-parse", "HEAD") == rev
            and not capture("git", "-C", src, "status", "--porcelain"),
            "pinned source drift",
        )
    else:
        root.mkdir()
        src = pin_checkout(root, rev)
        out.mkdir()
        attempt, seconds = 1, SPEC["seconds"]
    name = f"ae-{root.name}-{attempt}"
    start = time.time()
    job = dict(
        **spec,
        container=name,
        attempt=attempt,
        started=start,
        seconds=seconds,
        deadline=start + seconds,
    )
    save(out / f"launch-{attempt}.json", job)
    save(out / "job.json", job)
    limit = str(pins["physical"]["host_ceiling_bytes"])
    cid = capture(
        "docker",
        "run",
        "--detach",
        "--init",
        "--name",
        name,
        *docker_gpu("desktop"),
        "--memory",
        limit,
        "--memory-swap",
        limit,
        "-v",
        f"{src}:/work:ro",
        "-v",
        f"{source}:/fixture:ro",
        "-v",
        f"{out}:/evidence",
        "-w",
        "/work",
        pins["image_id"],
        "timeout",
        "-k",
        "5",
        str(seconds - 5),
        "python3",
        "-B",
        SCRIPT,
        "worker",
    )
    print(f"{name} ({cid[:12]}) · {seconds} seconds remaining · engineering only")


def decision(job, rows, fixtures):
    check(all(job[k] == v for k, v in recipe(job["smoke"]).items()), "recipe drift")
    check(digest(PROFILE) == SPEC["profile_sha256"], "profile drift")
    baseline = read(PROFILE)
    originals = {r["policy"]: r for r in baseline["trials"]}
    check(
        [(r["name"], r["policy"]) for r in rows]
        == [(n, p) for n in job["order"] if n != "pause" for p in job["policies"]],
        "missing verification",
    )
    for row in rows:
        policy = row["policy"]
        original = originals[policy]
        check(
            fixtures[policy] == baseline["fixtures"][policy]
            and all(row[k] == original[k] for k in ("verified", "parity", "charges")),
            "parity failure",
        )
        if row["name"] != "resume":
            check(
                all(row["screen"][k] == original["screen"][k] for k in ("unique", "traces"))
                and row["screen"]["device"]["calls"] == original["screen"]["device"]["calls"],
                "coverage",
            )
    if job["smoke"]:
        return dict(smoke=True, parity=True)
    return dict(parity=True, **timing(rows[: -len(task.POLICIES)]))


def storage():
    return sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())


def step(job, name, policy, memory, ledger):
    folder = OUT / policy / name
    receipt = folder / ("paused.json" if name == "pause" else "trial.json")
    key = policy + "/" + name
    if key in ledger:
        check(digest(receipt) == ledger[key]["sha256"], "changed completed trial")
    else:
        # Only retry unsealed scratch for this step. A recovered tally owns
        # the interrupted database in the separate pause directory.
        check(policy in task.POLICIES and name in ORDER + RECOVERY + ["profile"], "unknown step")
        if folder.exists():
            check(folder.resolve() == folder and not folder.is_symlink(), "unsafe scratch")
            shutil.rmtree(folder)
        check(storage() + GIB <= QUOTA, "benchmark disk reserve")
        print(name, policy, flush=True)
        # A resume may follow hours of operator downtime. Start the watchdog
        # on this process launch, before it can sample the prior attempt's pulse.
        live = Live(OUT)
        live.context = dict(trial=name, policy=policy)
        live.step("opening", 0, 1, {})
        with subprocess.Popen(
            [sys.executable, "-B", "tools/screen_trial.py", name, policy]
        ) as child:
            try:
                check(
                    Monitor(OUT, job).wait(child, max(1, job["deadline"] - time.time() - 5)) == 0,
                    "trial failed",
                )
            except BaseException:
                child.terminate()
                raise
        used = storage()
        check(used < QUOTA, "benchmark storage bound")
        ledger[key] = dict(
            sha256=digest(receipt),
            attempt=job["attempt"],
            disk_bytes=used,
            memory=memory.report(reference(job["machine"])["pins"]["physical"]),
        )
        save(OUT / "steps.json", dict(**TAG, protocol=KEY, steps=ledger))
    return read(receipt)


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
    pilot = job["order"] == ["profile"]
    if pilot:
        job.update(seconds=300, policies=task.POLICIES, attempt=1)
    else:
        check(all(job[k] == v for k, v in recipe(job["smoke"]).items()), "wrong protocol")
    fixtures = {}
    ledger = read(OUT / "steps.json")["steps"] if (OUT / "steps.json").exists() else {}
    for policy in job["policies"]:
        folder = OUT / policy
        folder.mkdir(exist_ok=True)
        file = folder / "fixture.json"
        if not file.exists():
            source = prepare(folder, ref, policy)
            save(file, dict(**TAG, **source))
        entry = read(file)
        fixtures[policy] = {k: entry[k] for k in ("expected", "fixed")}
        if not pilot:
            check(
                fixtures[policy] == read(PROFILE)["fixtures"][policy], "post-search input mismatch"
            )
    setup = time.perf_counter() - start
    records = []
    pauses = {}
    stop = Event()
    memory = Memory()
    with ThreadPoolExecutor(1) as pool:
        samples = pool.submit(bench.sample, stop, observe=memory.observe, minimum=1)
        try:
            for name in job["order"]:
                for policy in job["policies"]:
                    result = step(job, name, policy, memory, ledger)
                    if name == "pause":
                        check(
                            0 < result["done"] < result["total"]
                            and result["cursor"] == fixtures[policy]["expected"]["cursor"]
                            and result["device"]["nvcc"] == pins["nvcc"]
                            and result["screen_calls"] > 0,
                            "pause position",
                        )
                        pauses[policy] = result
                        if job["smoke"] and job["attempt"] == 1:
                            print("Smoke stopped during accounting. Resume the exited container.")
                            return
                    else:
                        records.append(result)
        finally:
            stop.set()
    summary = dict(
        **TAG,
        job=job,
        source=pins,
        fixtures=fixtures,
        setup_s=setup,
        trials=records,
        pauses=pauses,
        ledger=ledger,
        memory=memory.report(pins["physical"]),
        samples=samples.result(),
    )
    if not pilot:
        summary["decision"] = decision(job, records, fixtures)
    check(time.time() < job["deadline"] and storage() < QUOTA, "publication limits")
    save(OUT / "result.json", summary)
    save(OUT / "receipt.json", dict(**TAG, sha256=digest(OUT / "result.json")))


def report(out):
    check(read(out / "receipt.json")["sha256"] == digest(out / "result.json"), "damaged receipt")
    r = read(out / "result.json")
    job = read(out / "job.json")
    check(
        job == r["job"] and r["decision"] == decision(job, r["trials"], r["fixtures"]),
        "unverified decision",
    )
    check(r["ledger"] == read(out / "steps.json")["steps"], "step ledger")
    for step_name, row in r["ledger"].items():
        name = "paused.json" if step_name.endswith("/pause") else "trial.json"
        check(row["sha256"] == digest(out / step_name / name), "changed trial")
    print(TAG["title"], json.dumps(r["decision"], sort_keys=True))
    print("Compact receipt", out / "result.json", digest(out / "result.json"))


def destination(smoke=False):
    return campaign.destination("cp30-screen-check" if smoke else "cp30-screen-v1")


def main():
    p = argparse.ArgumentParser(description=TAG["title"])
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("profile").add_argument(
        "--machine", choices=("laptop", "desktop"), default="desktop"
    )
    sub.add_parser("worker")
    for action in ("launch", "status", "read"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--smoke", action="store_true")
        if action == "launch":
            cmd.add_argument("--resume", action="store_true")
    args = p.parse_args()
    if args.action == "worker":
        return worker()
    if args.action == "profile":
        root = campaign.destination(f"cp30-{args.machine[0]}-profile")
        return profile(args.machine, root)
    root = destination(args.smoke)
    if args.action == "launch":
        return launch(root, args.smoke, args.resume)
    out = root / "results"
    if args.action == "read" or (out / "receipt.json").exists():
        return report(out)
    job = read(out / "job.json")
    state = container_state(job["container"])
    pulse = read(out / "pulse.json") if (out / "pulse.json").exists() else {}
    print(json.dumps(dict(container=state, attempt=job["attempt"], **pulse)))
    if state == "exited":
        print("No sealed result. Check docker logs", job["container"])


if __name__ == "__main__":
    main()
