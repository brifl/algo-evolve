"""Launch or follow a detached experiment. Only the owning runner can certify a result."""

import argparse
from dataclasses import dataclass
from datetime import datetime
from importlib import import_module
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time

from checkpoint5_summary import check, read
from dictionary_engine import ROOT
import discovery
import screen_benchmark

INTERVAL = 30
# Checkpoint, entry point and protocol. All discovery jobs share one archive layout.
DISCOVERY = {
    "20": ("discovery", "channel_memory"),
    "23": ("discovery_zero", "zero_write"),
    "26": ("discovery_spacing", "zero_spacing"),
    "29": ("discovery_association", "association"),
    "29.1": ("discovery_selection", "association_selection"),
}


@dataclass(frozen=True)
class Run:
    root: Path
    runner: str
    options: tuple
    benchmark: bool = False

    def marker(self, out):
        return out / ("receipt.json" if self.benchmark else "summary.sha256")

    def job_path(self):
        if self.benchmark:
            return self.root / "results/job.json"
        if (self.root / "current.json").is_file():
            return discovery.current(self.root) / "launch.json"
        return None

    def command(self, action, *extra):
        # Old campaigns require their original revision, even after main has advanced.
        source = self.root / "source" if self.root.exists() else ROOT
        script = source / "tools" / (self.runner + ".py")
        check(script.is_file(), f"Missing runner {script}")
        return [sys.executable, "-B", str(script), action, *self.options, *extra]


def arguments(argv):
    p = argparse.ArgumentParser(prog="./run", description=__doc__)
    p.add_argument("checkpoint", choices=[*DISCOVERY, "30"])
    p.add_argument("--resume", action="store_true", help="continue an exited, incomplete run")
    p.add_argument("--smoke", action="store_true", help="use the benchmark restart fixture")
    p.add_argument("--machine", choices=("laptop", "desktop"), default="desktop")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--engineering", action="store_true")
    mode.add_argument("--pause-test", action="store_true")
    p.add_argument("--budget-seconds", type=int, help="initial discovery budget only")
    args = p.parse_args(argv)
    if args.checkpoint == "30":
        if (
            args.engineering
            or args.pause_test
            or args.machine != "desktop"
            or args.budget_seconds is not None
        ):
            p.error(
                "30 uses the fixed desktop engineering benchmark. Use --smoke for the restart fixture."
            )
        return args, Run(
            screen_benchmark.destination(args.smoke),
            "screen_benchmark",
            ("--smoke",) if args.smoke else (),
            True,
        )
    if args.smoke:
        p.error("--smoke is for 30. Use --engineering or --pause-test for discovery.")
    runner, module = DISCOVERY[args.checkpoint]
    mode = "engineering" if args.engineering else "restart" if args.pause_test else "campaign"
    options = ["--machine", args.machine]
    if mode != "campaign":
        options.append("--engineering" if args.engineering else "--pause-test")
    return args, Run(
        discovery.destination(mode, args.machine, import_module(module)), runner, tuple(options)
    )


def duration(seconds):
    hours, rest = divmod(max(0, int(seconds)), 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def elapsed(out, job, now):
    prior = job.get("spent", 0)
    if "order" in job and job["attempt"] > 1:
        prior = read(out / "launch-1.json")["seconds"] - job["seconds"]
    return duration(prior + max(0, now - job["started"]))


def progress(out, job, now):
    path = out / "pulse.json"
    pulse = read(path) if path.is_file() else {}
    if pulse.get("updated", 0) < job["started"]:
        pulse = {}
    parts = [elapsed(out, job, now), "running"]
    if "order" in job:
        ledger = out / "steps.json"
        steps = len(read(ledger)["steps"]) if ledger.exists() else 0
        total = len(job["order"]) * len(job["policies"])
        if steps < total:
            parts.append(f"{100 * steps / total:.1f}% steps ({steps}/{total})")
        else:
            parts.append("sealing report")
    parts.extend(pulse[k] for k in ("trial", "policy") if pulse.get(k))
    phase = pulse.get("phase", "setup")
    done, plan = pulse.get("completed", 0), pulse.get("plan", 0)
    if plan and phase not in ("setup", "publication"):
        parts.append(
            f"{phase} {100 * done / plan:.1f}% ({done:,}/{plan:,} {pulse.get('unit', 'units')})"
        )
    else:
        parts.append("setup 0%" if phase == "setup" else phase)
    if now - pulse.get("updated", now) > 120:
        parts.append("stale progress")
    return " · ".join(parts)


def state(container):
    raw = subprocess.check_output(
        ["docker", "inspect", "--format", "{{json .State}}", container], text=True
    )
    return json.loads(raw)


def follow(out, job):
    # docker wait wakes immediately on exit. Interrupting this local client
    # leaves the detached experiment and all its checkpoints untouched.
    with subprocess.Popen(
        ["docker", "wait", job["container"]], stdout=subprocess.PIPE, text=True
    ) as child:
        # Use wall time once to include work done before attachment. WSL can
        # adjust its wall clock while the local Docker client is waiting.
        began, attached = time.monotonic(), time.time()
        try:
            while True:
                now = attached + (time.monotonic() - began)
                print(progress(out, job, now), flush=True)
                try:
                    code = child.wait(timeout=INTERVAL)
                except subprocess.TimeoutExpired:
                    continue
                check(code == 0, "Docker wait failed. Reconnect by repeating the command.")
                return int(child.stdout.read().strip()), attached + (time.monotonic() - began)
        finally:
            if child.poll() is None:
                child.terminate()


def finish(run, out, job, marker, finished=None):
    report = subprocess.check_output(run.command("read"), text=True)
    # Receipt time avoids counting days since a previous successful run.
    stamp = marker.stat().st_mtime if finished is None else finished
    print(f"{elapsed(out, job, stamp)} · 100% · complete", flush=True)
    print(report.rstrip())
    if run.benchmark and not job["smoke"]:
        decision = read(out / "result.json")["decision"]
        verdict = "PASS" if decision["passed"] else "KEEP BASELINE"
        print(
            f"{verdict} · screening time saved {decision['screen_saved']:.1%} · "
            f"post-search time saved {decision['post_saved']:.1%}"
        )


def operate(args, run):
    job_path = run.job_path()
    exists = job_path is not None and job_path.is_file()
    if not exists:
        check(not args.resume, "No run to resume. Omit --resume to start.")
        check(not run.root.exists(), f"Incomplete setup at {run.root}. Inspect before launching.")
        extra = (
            [] if args.budget_seconds is None else ["--budget-seconds", str(args.budget_seconds)]
        )
        subprocess.run(run.command("launch", *extra), check=True)
    else:
        out = job_path.parent
        job = read(job_path)
        marker = run.marker(out)
        if marker.is_file():
            return finish(run, out, job, marker)
        current = state(job["container"])
        if current["Status"] in ("exited", "dead"):
            if marker.is_file():
                return finish(run, out, job, marker)
            if not args.resume:
                return stopped(args, run, out, job, current)
            subprocess.run(run.command("launch", "--resume"), check=True)
        else:
            check(
                current["Status"] in ("running", "restarting", "paused"), "Container is not running"
            )
            print(f"Attached to {job['container']}", flush=True)
    job_path = run.job_path()
    check(job_path and job_path.is_file(), "The launcher did not publish its job metadata")
    out, job = job_path.parent, read(job_path)
    exit_code, finished = follow(out, job)
    marker = run.marker(out)
    if exit_code == 0 and marker.is_file():
        return finish(run, out, job, marker, finished)
    return stopped(args, run, out, job, state(job["container"]))


def stopped(args, run, out, job, info):
    end = datetime.fromisoformat(info["FinishedAt"].replace("Z", "+00:00")).timestamp()
    status = (
        "paused"
        if (out / "paused.json").exists() or (job.get("smoke") and info["ExitCode"] == 0)
        else "failed"
    )
    opts = list(run.options)
    if opts[:2] == ["--machine", "desktop"]:
        opts = opts[2:]
    retry = shlex.join(["./run", args.checkpoint, *opts, "--resume"])
    print(
        f"{elapsed(out, job, end)} · {status} · {job['container']} exited {info['ExitCode']}",
        file=sys.stderr,
    )
    print(
        f"Inspect with docker logs --tail 20 {job['container']}\nResume with {retry}",
        file=sys.stderr,
    )
    return 1


def main():
    try:
        return operate(*arguments(sys.argv[1:]))
    except KeyboardInterrupt:
        print("\nStopped watching. Repeat the command to reconnect.", file=sys.stderr)
        return 130
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(f"Experiment error · {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
