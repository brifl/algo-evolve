"""Verify the planner and bounded GPU smoke through their normal entry points."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(*args):
    result = subprocess.run([exe, *args], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


exe, fixtures = map(Path, sys.argv[1:])
example = fixtures / "recall-run-v1.json"
plan = invoke("plan", "--backend", "cuda", "--config", example)
assert plan["logical_sha256"] == "c923ac90c18f2457c48948666c0be7d2f466a18acec670c741532660c87eeb8b"
device = plan["provenance"]["device_plan"]
assert device["batch"] == 1 and device["limiting_factor"] == "workload"
assert device["live_payload_bytes"] <= device["arena_request_bytes"] <= device["reserved_bytes"]
assert device["estimated_attributable_peak_bytes"] <= device["ceiling_bytes"]

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    config = root / "run.json"
    for profile in ("vm32-v1", "ring-lut-v1"):
        manifest = json.loads(example.read_text())
        physical = manifest["physical"]
        logical = manifest["logical"]
        logical.update(profile=profile, replicate_ids=[40, 7, 52, 3])
        logical["founders"]["catalog"] = str(fixtures / "platform-v1.json")
        if profile == "ring-lut-v1":
            del logical["private_words"]
            logical.update(population=1)
            logical["founders"]["names"] = ["recall"]
            expected = (32, 32, 32, 0, 640)
        else:
            expected = (128, 96, 64, 32, 2272)
        digest = None
        for cap, slice_work in [(1, 64), (3, 5)]:
            physical.update(batch_cap=cap, slice_work=slice_work)
            config.write_text(json.dumps(manifest))
            out = root / f"{profile}-{cap}"
            run = invoke("smoke", "--backend", "cuda", "--config", config, "--out", out)
            saved = json.loads((out / "resolved.json").read_text())
            assert saved["logical_sha256"] == run["logical_sha256"]
            reopened = invoke("plan", "--config", out / "resolved.json", "--backend", "reference")
            assert reopened["logical_sha256"] == run["logical_sha256"]
            if digest is not None:
                assert digest == run["logical_sha256"]
            digest = run["logical_sha256"]
            smoke = run["smoke"]
            assert tuple(smoke[k] for k in ("episodes","completed","correct","faults","work")) == expected
            assert smoke["waves"] == (4 if cap == 1 else 2)

    for mode in ("invoke", "carry"):
        manifest = json.loads(example.read_text())
        manifest["logical"].update(population=1, tier_price={"mode": mode, "a": [1,1], "k": [1,1]})
        manifest["logical"]["founders"] = {"catalog": str(fixtures / "platform-v1.json"), "names": ["nested"]}
        config.write_text(json.dumps(manifest))
        stats = invoke("smoke", "--backend", "cuda", "--config", config, "--out", root / mode)["smoke"]
        assert stats["work"] == 256 and stats["completed"] == 8
        assert stats["invocation_price"] == (128 if mode == "invoke" else 0)
        assert stats["carry_price"] == (4 if mode == "carry" else 0)
