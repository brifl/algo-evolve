"""Ensure every warmed measurement counts all independent cases and useful work."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as folder:
    preset = Path(__file__).resolve().parents[1] / "configs/empty-laptop.json"
    for name, work in {
        "light": 128 * 8,
        "divergent": 79 * 4 * 8 - 74 * 4,
        "ring5": 5 * 4 * 8,
        "ring256": 256 * 4 * 8,
        "ring4096": 4096 * 4 * 8,
    }.items():
        output = Path(folder) / name
        args = [sys.argv[1], "bench", "--config", preset, "--workload", name, "--out", output]
        report = json.loads(subprocess.check_output(args))
        assert report == json.loads((output / "result.json").read_bytes())
        assert report["plan"]["batch"] == 1
        assert len(report["samples"]) == 5
        for sample in report["samples"]:
            assert sample["completed"] == 256 and not sample["faults"]
            assert sample["work"] == work * 32
            assert sample["elapsed_us"] > 0 and sample["event_ns"] > 0
