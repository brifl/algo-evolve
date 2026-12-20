"""Compact engineering evidence for Checkpoint 29 — Algorithm Discovery. Never opens a campaign."""

import argparse
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import association as task
import campaign
from checkpoint5_summary import canonical, check, read, save
from dictionary_engine import Engine
import discovery
import discovery_report as report
from discovery_store import Archive
from paired_results import digest
import reread
import zero_lineage


def noop(*args):
    pass


def verified(machine, mode):
    root = discovery.destination(mode, machine, task)
    out = discovery.current(root)
    campaign.receipt(out)
    r = read(out / "report.json")
    pins = r["freeze"]["pins"]
    check(
        pins["mode"] == mode
        and pins["grouped"]
        and pins["science"]["engineering"]
        and pins["science"]["design"] == task.KEY
        and pins["science"]["seed"] == task.SEEDS["engineering"]
        and pins["binary"] == digest(root / "data/engine"),
        "engineering identity",
    )
    return root, out, r, report.verify(root, out, r)


def serial(root, report_data):
    """Recheck grouped confirmation on a private copy with one CPU request per occurrence."""
    pins = report_data["freeze"]["pins"]
    with TemporaryDirectory() as tmp:
        source = Archive(root / "data/history.sqlite", readonly=True)
        scratch = Archive(Path(tmp) / "scratch.sqlite")
        with closing(source.db), closing(scratch.db):
            source.db.backup(scratch.db)
            with scratch.db:
                scratch.db.execute("DELETE FROM evidence WHERE kind='replay'")
            with Engine(
                reread.engine(root, tmp, pins["binary"]), reread.PRESET, "reference"
            ) as cpu:
                zero_lineage.assess(
                    scratch,
                    None,
                    cpu,
                    pins["science"],
                    scratch.get("pools"),
                    pins["width"],
                    noop,
                    noop,
                    grouped=False,
                )
            study = report.verify_store(scratch, pins, noop, noop)
            check(canonical(study) == canonical(report_data["study"]), "serial confirmation drift")
            return task.cm.key(study)


def compact(machine):
    root, out, r, claims = verified(machine, "engineering")
    pins = r["freeze"]["pins"]
    log = (out / "worker.log").read_text().splitlines()
    test = {}
    for backend in ("reference", "cuda"):
        prefix = f"{task.TITLE} {backend} "
        [test[backend]] = [s[len(prefix) :] for s in log if s.startswith(prefix)]
    check(test["reference"] == test["cuda"] and len(test["cuda"]) == 64, "fixture parity")
    evidence = dict(
        title=task.TITLE,
        track=task.TRACK,
        mode="engineering",
        fixture=test,
        pins=pins,
        verified=claims,
        totals=r["study"]["search"]["totals"],
        profile=r["profile"],
        phases={
            k: {f: v[f] for f in ("wall_s", "cpu_s")}
            for k, v in r["phases"].items()
            if "wall_s" in v
        },
        monitor=r["resources"]["monitor"],
        wall_s=r["resources"]["elapsed_s"],
        bounds=r["device"]["aggregate_bounds"],
        store_bytes=r["store_bytes"],
        store_sha256=r["store_sha256"],
        report_sha256=digest(out / "report.json"),
    )
    if machine == "desktop":
        other, restarted, resume, after = verified(machine, "restart")
        check(
            claims == after and pins["revision"] == resume["freeze"]["pins"]["revision"],
            "restart mismatch",
        )
        first = other / "attempt-0001"
        paused = read(first / "paused.json")
        job = resume["freeze"]["launch"]
        check(
            paused["rounds"] == 128
            and job["attempt"] == 2
            and job["spent"] > 0
            and job["seconds"] + job["spent"] == job["approved"],
            "checkpoint or time ledger",
        )
        evidence.update(
            projection=task.projection(r, discovery.RESERVE),
            serial_study=serial(root, r),
            restart=dict(
                verified=after,
                paused_rounds=paused["rounds"],
                charged_s=job["spent"],
                remaining_s=job["seconds"],
                wall_s=resume["resources"]["elapsed_s"],
                binary=resume["freeze"]["pins"]["binary"],
                report_sha256=digest(restarted / "report.json"),
            ),
        )
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("machine", choices=("desktop", "laptop"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    check(not args.output.exists(), "fresh output required")
    save(args.output, compact(args.machine))
    print(digest(args.output))
