"""Pin and run the matched D/P comparison on the detached pressure workflow."""

import sys

import checkpoint7
import slot_priority
from checkpoint5 import ROOT
from checkpoint5_summary import check, read, sha
from dictionary_cases import panel_id
from pressure import exposure
from pressure_report import CAP, project

FREEZE = ROOT / "configs/slot-priority-v1.json"
CAL = ROOT / "docs/results/checkpoint-8/calibration.json"


def input_files():
    files = checkpoint7.input_files()
    for path in (
        "tools/checkpoint8.py",
        "tools/slot_priority.py",
        "tools/priority_stats.py",
        "tools/priority_flow.py",
        "docs/fixtures/slot-priority-v1.json",
        "docs/checkpoint-8-handoff.md",
        "docs/slot-priority-v1.md",
    ):
        files[path] = sha((ROOT / path).read_bytes())
    return files


def freeze(cal):
    identity = cal["identity"]
    samples = cal["samples"]
    manifests = slot_priority.design("experiment")
    check(
        cal["status"] == "complete"
        and cal["mode"] == "calibrate"
        and cal["schema"] == "algo-evolve.slot-priority-report/1"
        and identity["launch"]["machine"] == "desktop"
        and identity["tests"] >= 20
        and cal["projection"]["passed"]
        and project(samples[0], samples[1:], identity["setup_s"]) == cal["projection"]
        and exposure(manifests) == CAP,
        "unqualified priority calibration",
    )
    return dict(
        schema="algo-evolve.slot-priority-freeze/1",
        source=cal["revision"],
        image=identity["launch"]["image_id"],
        calibration_binary=identity["binary_sha256"],
        input_sha256=identity["input_sha256"],
        generator=identity["generator_sha256"],
        endpoints="docs/slot-priority-v1.md",
        calibration_sha256=sha(CAL.read_bytes()),
        exposure=CAP,
        width=8,
        slice=64,
        manifests=manifests,
    )


def verify(image):
    cal = read(CAL)
    record = read(FREEZE)
    check(
        record == freeze(cal)
        and record["image"] == image
        and record["input_sha256"] == panel_id(input_files()),
        "frozen priority inputs, manifests, image or calibration changed",
    )
    return cal["projection"]


if __name__ == "__main__":
    sys.exit(checkpoint7.main(slot_priority, __file__, input_files, FREEZE, verify))
