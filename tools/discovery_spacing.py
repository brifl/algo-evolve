"""Checkpoint 26 — Algorithm Discovery. Admit one detached campaign on the tested desktop."""

import argparse
import subprocess
import sys
import time

import campaign
from checkpoint5 import capture
from checkpoint5_summary import check, read
import discovery
import zero_spacing as study


def root(mode):
    return discovery.destination(mode, "desktop", study)


def start(seconds):
    check(300 <= seconds <= study.SPEC["operator_budget_seconds"], "use 300..10800 seconds")
    check(not root("campaign").exists(), "campaign already exists, use progress or read")
    engineering = root("engineering")
    args = argparse.Namespace(
        machine="desktop", mode="engineering", resume=False,
        check=False, extend_seconds=0, budget_seconds=min(900, seconds),
    )
    began = time.monotonic()
    if not engineering.exists():
        print("Building and testing on engineering keys. Keep this terminal open.", flush=True)
        discovery.launch(args, study, __file__)
    out = discovery.current(engineering)
    job = read(out / "launch.json")
    if not (out / "summary.sha256").exists():
        print(f"Waiting for {job['container']} · log {out / 'worker.log'}", flush=True)
        check(capture("docker", "wait", job["container"]) == "0",
              f"engineering stopped, see {out / 'worker.log'}")
    campaign.receipt(out)
    estimate = study.projection(read(out / "report.json"), discovery.RESERVE)
    print(f"Engineering passed. Estimated campaign {estimate['typical_s']} s, "
          f"conservative scenario {estimate['conservative_s']} s.", flush=True)
    args.mode = "campaign"
    args.budget_seconds = int(seconds - (time.monotonic() - began))
    # The common launcher checks the exact revision, worker geometry, image and engine.
    discovery.launch(args, study, __file__)
    print("Campaign detached. You may close this terminal. Keep Docker and the PC running.")


def progress():
    mode = "campaign" if (root("campaign") / "current.json").is_file() else "engineering"
    check((root(mode) / "current.json").is_file(), "no launch found yet")
    out = discovery.current(root(mode))
    data = discovery.progress_report(out)
    phase = data.get("phase", "setup")
    print(f"{mode} · {data['state']} · {phase}")
    if "completed" in data:
        print(f"{data['completed']:,}/{data['plan']:,} {data.get('unit', 'units')} in this phase")
    if "proposals" in data:
        print(f"{data['proposals']:,} proposals recorded")
    stats = data.get("resources", {})
    if data["state"] == "success":
        print("Run python3 -B tools/discovery_spacing.py " +
              ("read" if mode == "campaign" else "read --engineering"))
    elif stats:
        print(f"GPU {stats.get('gpu_percent')}% · device memory {stats.get('gpu_used_mib')} MiB · "
              f"host peak {stats.get('host_peak_bytes', 0)/2**20:.0f} MiB")
    if data["state"] not in ("success", "running"):
        print(f"Inspect {out / 'worker.log'}")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("start", "progress"):
        return discovery.main(study, __file__)
    parser = argparse.ArgumentParser(description=study.TITLE)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("start").add_argument("--budget-seconds", type=int, required=True)
    sub.add_parser("progress")
    args = parser.parse_args()
    try:
        return start(args.budget_seconds) if args.command == "start" else progress()
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())
