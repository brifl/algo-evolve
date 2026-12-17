"""Summarize the two completed Checkpoint 20 engineering receipts without a VM."""

import gzip
import json
from pathlib import Path
import sys

import campaign
import channel_memory as cm
from checkpoint5_summary import check, read, save
from discovery import RESERVE, destination
from final_banks import current
from paired_results import digest


def engineering():
    root = destination("engineering", "desktop")
    restart = destination("restart", "desktop")
    a, b = current(root), current(restart)
    campaign.receipt(a)
    campaign.receipt(b)
    baseline, resumed = [read(out / "report.json") for out in (a, b)]
    pins = baseline["freeze"]["pins"]
    study = baseline["study"]
    prior = read(restart / "attempt-0001/paused.json")
    job = resumed["freeze"]["launch"]
    check(
        study["engineering"]
        and pins["mode"] == "engineering"
        and job["mode"] == "restart"
        and pins["science"] == resumed["freeze"]["pins"]["science"]
        and pins["revision"] == job["revision"]
        and job["attempt"] == 2
        and prior["rounds"] == 128
        and job["approved"] == job["spent"] + job["seconds"]
        and job["spent"] > 0
        and study == resumed["study"],
        "engineering restart comparison",
    )
    totals = study["search"]["totals"]
    phases = baseline["phases"]
    wall = phases["search"]["wall_s"]
    resources = baseline["resources"]
    with gzip.open(a / "raw/plans.gz", "rt") as stream:
        windows = [
            p
            for p in map(json.loads, stream)
            if p["batch"] == 8
            and p["active_episode_lanes"] == 6144
            and p["layout_bytes"]["dictionary"] > 500000
        ]
    check(len(windows) == 1 + totals["island_rounds"] // 128, "window plan coverage")
    steady = {
        k: [min(p[k] for p in windows), max(p[k] for p in windows)]
        for k in (
            "live_payload_bytes",
            "reserved_bytes",
            "peak_reserved_bytes",
            "estimated_attributable_peak_bytes",
        )
    }
    return dict(
        title=cm.TITLE,
        track=cm.TRACK,
        pins=pins,
        report_sha256=digest(a / "report.json"),
        resume_report_sha256=digest(b / "report.json"),
        restart=dict(
            paused_after_island_rounds=prior["rounds"],
            prior_seconds_charged=job["spent"],
            remaining_at_restart_s=job["seconds"],
            approved_engineering_s=job["approved"],
            same_study_sha256=cm.key(study),
            search_sha256=study["search"]["root"],
            nominations_sha256=study["nominations"],
        ),
        effort=totals,
        assessment=study["validation"],
        replay=study["replay_charges"],
        wall_s=resources["elapsed_s"],
        search_proposals_s=totals["nonelite_proposals"] / wall,
        search_rounds_s=totals["island_rounds"] / wall,
        search_traces_s=totals["selection_traces"] / wall,
        phases=phases,
        profile=baseline["profile"],
        device=baseline["device"],
        window_ranges=steady,
        tree_peak_bytes=resources["monitor"]["tree_peak_bytes"],
        cgroup_peak_bytes=resources["monitor"]["cgroup_peak_bytes"],
        store_bytes=baseline["store_bytes"],
        reserve_s=RESERVE,
    )


if __name__ == "__main__":
    target = Path(sys.argv[1])
    check(not target.exists(), "choose a fresh output")
    save(target, engineering())
    print(digest(target))
