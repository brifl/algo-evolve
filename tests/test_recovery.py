"""Fresh processes across scored banks and live first-frame boundaries."""

import gzip
import os
import shutil
import time
import json
from pathlib import Path
import subprocess
import sys
import tempfile

exe, fixtures = map(Path, sys.argv[1:3])
backend = sys.argv[3]
repo = fixtures.parents[1]


def call(*args, ok=True):
    p = subprocess.run([exe, *map(str, args)], text=True, capture_output=True)
    if ok:
        assert p.returncode == 0, (args, p.stderr)
        return json.loads(p.stdout)
    assert p.returncode != 0, (args, p.stdout)
    return p.stderr


def load(path):
    return json.loads(path.read_bytes())


def generations(run):
    return {str(p.relative_to(run)): p.read_bytes() for p in run.glob("replicate-*/*.json")}


with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    manifest = load(repo / "configs/empty-desktop.json")
    manifest["physical"].update(vram_ceiling_bytes=4 << 30, disk_quota_bytes=8 << 30)
    config = root / "config.json"

    def run(name, *args):
        config.write_text(json.dumps(manifest))
        return call("run", "--config", config, "--out", root / name, "--backend", backend, *args)

    def resume(name, *args, ok=True):
        return call(
            "resume",
            "--checkpoint",
            root / name / "checkpoints/latest",
            "--backend",
            backend,
            *args,
            ok=ok,
        )

    control = run("control")
    manifest["observation"].update(checkpoint_every_generations=2, keep_last=2)
    pause = run("split", "--pause-after-generations", 5)
    assert pause["status"] == "paused"
    latest = root / "split/checkpoints/latest"
    cp = latest.parent / load(latest)["id"]
    chunk = cp / "frontier-0"
    good = chunk.read_bytes()
    chunk.write_bytes(bytes([good[0] ^ 1]) + good[1:])
    assert "checksum" in resume("split", ok=False)
    fallback = root / "earlier"
    shutil.copytree(root / "split", fallback)
    older = next(
        d for d in (fallback / "checkpoints").iterdir() if d.is_dir() and d.name != cp.name
    )
    recovered = call("resume", "--checkpoint", older, "--backend", backend, "--batch-cap", 1)
    assert recovered["worlds"] == control["worlds"]
    assert generations(fallback) == generations(root / "control")
    chunk.write_bytes(good)
    header = cp / "manifest.json"
    raw = header.read_bytes()
    h = load(header)
    h["schema"] = "incompatible"
    header.write_text(json.dumps(h))
    assert "incompatible" in resume("split", ok=False)
    header.write_bytes(raw)
    before = latest.read_bytes()
    assert "required_bytes" in resume("split", "--disk-quota-bytes", 1, ok=False)
    assert latest.read_bytes() == before
    acknowledged_files = set((root / "split").glob("replicate-*/generation-*.json"))
    # Interrupt after the full replacement has been flushed, before publication.
    shim = root / "interrupt.so"
    subprocess.run(
        ["cc", "-shared", "-fPIC", repo / "tests/interrupt_writer.c", "-ldl", "-o", shim],
        check=True,
    )
    proc = subprocess.Popen(
        [
            exe,
            "resume",
            "--checkpoint",
            latest,
            "--backend",
            backend,
            "--batch-cap",
            "1",
            "--slice-work",
            "7",
        ],
        env={**os.environ, "LD_PRELOAD": str(shim)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(1000):
            if proc.poll() is not None:
                raise AssertionError("writer exited before interruption")
            if "State:\tT" in Path(f"/proc/{proc.pid}/status").read_text():
                break
            time.sleep(0.01)
        else:
            raise AssertionError("writer never reached publication")
        assert (
            latest.read_bytes() == before and (latest.parent / ".staging/manifest.json").is_file()
        )
        assert "already has a writer" in resume("split", ok=False)
    finally:
        proc.kill()
        proc.wait()
    assert latest.read_bytes() == before
    tail = next(
        iter(set((root / "split").glob("replicate-*/generation-*.json")) - acknowledged_files)
    )
    raw = tail.read_bytes()
    changed = load(tail)
    changed["best_slot"] += 1
    tail.write_text(json.dumps(changed))
    assert "conflicting committed record" in resume(
        "split", "--batch-cap", 1, "--slice-work", 7, ok=False
    )
    tail.write_bytes(raw)
    # Existing required output is reused; only the replacement needs more space.
    committed = sum(
        f.stat().st_size
        for f in (root / "split").rglob("*")
        if f.is_file() and ".staging" not in f.parts
    )
    error = resume(
        "split", "--batch-cap", 1, "--slice-work", 7, "--disk-quota-bytes", committed, ok=False
    )
    assert "checkpoint insufficient storage" in error, error
    assert latest.read_bytes() == before
    print(backend, "retained after writer kill and quota refusal", cp.name, error.strip())
    result = resume("split", "--batch-cap", 1, "--slice-work", 7)
    assert generations(root / "split") == generations(root / "control")
    assert result["worlds"] == control["worlds"]
    assert result["episodes"] == 8192 and result["work"] == 155316
    assert resume("split") == result == resume("split")
    previous = next(
        d for d in latest.parent.iterdir() if d.is_dir() and d.name != load(latest)["id"]
    )
    assert call("resume", "--checkpoint", previous, "--backend", backend) == result
    assert latest.parent.is_dir() and len(list(latest.parent.glob("*/manifest.json"))) == 2
    for name in ("parent", "child"):
        assert load(root / "control" / (name + ".json")) == load(root / "split" / (name + ".json"))
    print(backend, "generation restart", result["work"], result["worlds"])

    with gzip.open(
        repo / "docs/results/checkpoint-3/empty-library-lineages.jsonl.gz", "rt"
    ) as archived:
        for line in archived:
            g = json.loads(line)
            assert (
                load(
                    root
                    / "split"
                    / f"replicate-{g['replicate']}"
                    / f"generation-{g['generation']}.json"
                )
                == g
            )
    selected = call("inspect", "--run", root / "split", "--select", "0,7,30")
    assert selected["selected"]["score"]["work"] == 64
    assert [e["output"] for e in selected["selected"]["episodes"]] == [0] * 8
    assert selected["generations"][0]["best"]["work"] == 160
    damaged = root / "split/replicate-0/generation-2.json"
    raw = damaged.read_bytes()
    record = load(damaged)
    record["slots"][0]["score"]["work"] += 1
    damaged.write_text(json.dumps(record))
    assert "checksum" in resume("split", ok=False)
    damaged.write_bytes(raw)
    manifest["observation"]["progress_every_generations"] = 0
    off = run("off")
    manifest["observation"]["progress_every_generations"] = 1
    slow = run("slow", "--sample-delay-ms", 60000)
    assert slow["worlds"] == off["worlds"] == control["worlds"]
    sample = slow["recovery"]["observation"]
    assert sample["dropped"] > 0 and sample["dropped"] + sample["delivered"] == 32
    assert off["recovery"]["observation"]["delivered"] == 0
    print(backend, "slow consumer", sample)
    manifest = load(fixtures / "recall-run-v1.json")
    logical = manifest["logical"]
    logical.update(population=1, replicate_ids=[0], evaluated_generations=2)
    for name, profile, boundary in [("nested", "vm32-v1", 4), ("recall", "ring-lut-v1", 5)]:
        logical.update(
            profile=profile,
            founders={"catalog": str(fixtures / "platform-v1.json"), "names": [name]},
        )
        if name == "nested":
            logical["private_words"] = 4096  # span several bounded chunks on restore
            logical["tier_price"] = {"mode": "invoke", "a": [1, 1], "k": [1, 1]}
        if profile == "ring-lut-v1":
            logical.pop("private_words", None)
            logical["tier_price"] = {"mode": "off"}
        manifest["observation"]["trace_episode_ids"] = list(range(8))
        plain = run(name + "-control")
        assert run(name, "--pause-at-work", boundary)["status"] == "paused"

        def snapshot(run_name, e):
            return call("inspect", "--run", root / run_name, "--select", "0,0,0", "--episode", e)[
                "active_lane"
            ]

        lane = snapshot(name, 4)
        state = lane["state"]
        print(
            backend,
            name,
            "committed lane",
            lane["id"],
            "work",
            state["frame"]["work"],
            "state",
            [(f["id"], f["next"]) for f in state["stack"]]
            if name == "nested"
            else state["signals"],
        )
        if name == "nested":
            assert (
                state["frame"]["work"] == 4
                and state["regs"][3] == 12
                and state["invoke_price"] == 4
            )
            assert [(f["id"], f["next"]) for f in state["stack"]] == [(1, 1), (0, 1)]
            assert resume(name, "--pause-at-work", 8, "--slice-work", 3)["status"] == "paused"
            run(name + "-direct", "--pause-at-work", 8)
            for e in range(8):
                lane = snapshot(name, e)
                assert lane == snapshot(name + "-direct", e)
                frame = lane["state"]["frame"]
                assert (frame["work"], frame["delivered"], frame["staged"], lane["next_frame"]) == (
                    8,
                    22,
                    None,
                    1,
                )
        else:
            assert state["signals"] == [0, 1, 0, 0, 0]
            assert (
                lane["next_frame"] == 1
                and state["frame"]["work"] == 5
                and state["frame"]["ports"] == [0] * 4
            )
        end = resume(name, "--slice-work", 5)
        assert end["worlds"] == plain["worlds"]
        assert generations(root / name) == generations(root / (name + "-control"))
        traces = load(root / name / "replicate-0/episodes-0.json")
        assert len(traces) == 8 and all(t["status"] == "COMPLETE" for t in traces)
        if name == "nested":
            assert all(
                t["work"] == 32 and t["output"] == 22 and t["invocation_price"] == 16
                for t in traces
            )
        else:
            assert [t["output"] for t in traces] == [0, 0, 0, 1, 1, 0, 1, 1]
        print(backend, name, end["work"])

    # Old candidate exports remain readable and missing script provenance stays explicit.
    control = root / "factored"
    subprocess.run(
        [
            exe,
            "conform",
            "--backend",
            backend,
            "--vectors",
            fixtures / "platform-v1.json",
            "--out",
            control,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    scripted = call("inspect", "--run", control)
    selected = scripted["selected"]
    assert (
        scripted["source"]["draws"]
        and selected["op"] == "FACTOR"
        and selected["result"] == "APPLIED"
    )
    assert (
        selected["score"]["correct"],
        selected["score"]["work"],
        selected["score"]["bytes"],
    ) == (8, 360, 152)
    archived = load(repo / "docs/results/checkpoint-3/factored-replay.json")
    assert selected["episodes"] == archived["episodes"] and selected["sha256"] == archived["sha256"]
    (control / "inspection.json").unlink()
    old = call("inspect", "--run", control)
    assert old["source"] == "unrecorded" and old["selected"]["episodes"] == selected["episodes"]
