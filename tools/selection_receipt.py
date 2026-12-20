"""Checkpoint 29.1 — Algorithm Discovery. Publish bounded engineering checks only."""

import argparse
import json

import association_selection as task
import campaign
from checkpoint5_summary import check, read
import discovery
from paired_results import digest


def evidence(machine, mode):
    check(mode in ("engineering", "restart"), "fixture required")
    root = discovery.destination(mode, machine, task)
    out = discovery.current(root)
    campaign.receipt(out)
    r = read(out / "report.json")
    pins = r["freeze"]["pins"]
    check(
        r["study"]["engineering"]
        and pins["mode"] == mode
        and pins["science"]["design"] == task.KEY
        and pins["science"]["policies"] == task.POLICIES
        and pins["binary"] == digest(root / "data/engine"),
        "wrong fixture",
    )
    log = (root / "attempt-0001/worker.log").read_text().splitlines()
    fixtures = {}
    for name in task.POLICIES:
        hashes = []
        for backend in ("reference", "cuda"):
            prefix = f"{task.TITLE} {backend} {name} "
            [value] = [s[len(prefix) :] for s in log if s.startswith(prefix)]
            hashes.append(value)
        check(hashes[0] == hashes[1] and len(hashes[0]) == 64, "backend disagreement")
        fixtures[name] = hashes[0]
    return r, dict(
        pins=pins,
        small_studies=fixtures,
        verified=task.verify(root, out, r),
        report_sha256=digest(out / "report.json"),
        elapsed_s=r["resources"]["elapsed_s"],
        monitor=r["resources"]["monitor"],
        device=r["device"]["aggregate_bounds"],
        origins_sha256=r["study"]["origins_sha256"],
        policies={
            name: dict(
                phases_s={k: x["wall_s"] for k, x in member["phases"].items() if "wall_s" in x},
                setup_s=member["profile"]["setup_s"],
                search_profile=member["profile"],
                store_bytes=member["store_bytes"],
                store_sha256=member["store_sha256"],
                totals=member["study"]["search"]["totals"],
                charged_verdicts=sum(
                    x["unique"] for v in member["study"]["validation"].values() for x in v.values()
                ),
            )
            for name, member in r["members"].items()
        },
    )


def compact(machine):
    ref, data = evidence(machine, "engineering")
    if machine == "desktop":
        data["projection"] = task.projection(ref, discovery.RESERVE)
    resumed, after = evidence(machine, "restart")
    check(
        ref["study"] == resumed["study"]
        and data["verified"] == after["verified"]
        and data["pins"]["revision"] == after["pins"]["revision"],
        "cold restart",
    )
    pins = data["pins"]
    first = discovery.destination("restart", machine, task) / "attempt-0001"
    pause = read(first / "paused.json")
    job = resumed["freeze"]["launch"]
    check(
        job["attempt"] == 2
        and job["seconds"] + job["spent"] == job["approved"]
        and 0 < job["spent"] < job["approved"]
        and pause["selection"] == task.POLICIES[1]
        and pause["rounds"]
        == data["verified"][task.POLICIES[0]]["verified"] + pins["width"] * pins["window"],
        "restart positions or budget",
    )
    data["restart"] = dict(
        pause=pause,
        charged_s=job["spent"],
        remaining_s=job["seconds"],
        verified=after["verified"],
        report_sha256=after["report_sha256"],
        binary=after["pins"]["binary"],
    )
    return dict(title=task.TITLE, track=task.TRACK, machine=machine, **data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("machine", choices=["laptop", "desktop"])
    print(json.dumps(compact(parser.parse_args().machine), sort_keys=True, indent=2))
