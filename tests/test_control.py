"""Pinned development schedules and signed feedback at the public CLI."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

exe, backend = sys.argv[1:]
root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "control"
    cmd = [
        exe,
        "control",
        "--config",
        root / "configs/empty-laptop.json",
        "--vectors",
        root / "docs/fixtures/platform-v1.json",
        "--scope",
        "smoke",
        "--backend",
        backend,
        "--out",
        out,
    ]
    report = json.loads(subprocess.check_output(cmd))
    assert report == json.loads((out / "control.json").read_bytes())
    assert (
        report["schedule_sha256"]
        == "0589d0d28a1dae1ec8b57457c2eabfa4e7758055c8e72a83b56237f6fd347e82"
    )
    schedule = json.loads((out / "schedules.json").read_bytes())["schedules"][0]
    # Philox counter [0,0,0,2<<24] gives 203017321,2232477412,1717601058,2443899563.
    # y=4 ties, 68 negatives and 204 positives. 4+67+203+31+31 draws.
    assert schedule["line"] == [0, 1, -4, 1] and schedule["draws"] == 336
    assert schedule["points"][:2] == [[-5, 8, 0], [1, 7, 0]]
    assert schedule["points"][31:33] == [[2, -6, 1], [4, 5, 0]]
    for arm, score in zip(report["rows"], [465, 236], strict=True):
        assert arm["correct"] == score and arm["total"] == 512 and arm["work"] == 43520
        assert all(t["cleared"] == 16 for t in arm["lifetimes"])
        trace = json.loads((out / (arm["arm"] + "-trace.json")).read_bytes())
        assert trace[0]["weights"] == [0, 0, 0] and trace[1]["weights"] == [5, -8, -1]
        assert len(trace) == 96
        for i, row in enumerate(trace):
            x, y, label = schedule["points"][i // 2 if i < 64 else i - 32]
            phase = i % 2 if i < 64 else 2
            feedback = label if arm["arm"] == "true" and phase == 1 else 0
            assert row["ports"] == [x % 2**32, y % 2**32, feedback, phase]
            if i >= 64:
                assert row["weights"] == trace[63]["weights"]
