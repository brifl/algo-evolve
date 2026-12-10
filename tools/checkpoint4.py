"""Measure a baseline, periodic writes and a fresh-process restart in the CUDA image."""

import argparse
import datetime
import hashlib
import json
import os
import tempfile
from pathlib import Path
import subprocess
import shutil
import time

from checkpoint3 import compare, read, save, ROOT


def measure(exe, *args):
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    t = time.perf_counter_ns()
    with (
        tempfile.TemporaryFile() as output,
        subprocess.Popen([exe, *map(str, args)], stdout=output) as process,
    ):
        _, status, usage = os.wait4(process.pid, 0)
        process.returncode = os.waitstatus_to_exitcode(status)
        elapsed_us = (time.perf_counter_ns() - t) // 1000
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, process.args)
        output.seek(0)
        result = json.load(output)
    return result, {
        "started_utc": start,
        "elapsed_us": elapsed_us,
        "peak_host_rss_bytes": usage.ru_maxrss * 1024,
    }


def review(args):
    exe = args.exe.resolve()
    root = args.out.resolve()
    root.mkdir(parents=True, exist_ok=False)
    preset = ROOT / "configs" / f"empty-{args.machine}.json"
    config = read(preset)
    ids = config["logical"]["replicate_ids"]
    report = {
        "machine": args.machine,
        "image_id": args.image_id,
        "preset": preset.name,
        "binary_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
        "runs": {},
    }
    smi = shutil.which("nvidia-smi") or "/usr/lib/wsl/lib/nvidia-smi"
    report["driver"] = subprocess.check_output(
        [smi, "--query-gpu=driver_version", "--format=csv,noheader"], text=True
    ).strip()

    def run(name, path, *extra):
        result, wall = measure(
            exe, "run", "--config", path, "--backend", "cuda", "--out", root / name, *extra
        )
        report["runs"][name] = {"wall": wall, "result": result}
        return result

    plain = run("baseline", preset)
    report["implementation"] = plain["build_revision"]
    # Compare full observation cadence with zero snapshots and the same physical width.
    config["observation"].update(checkpoint_every_generations=2, keep_last=2)
    for width in [1, 3] if args.machine == "desktop" else [1]:
        config["physical"]["batch_cap"] = width
        path = root / f"interval2-width{width}.json"
        save(path, config)
        name = f"periodic-{width}"
        periodic = run(name, path)
        assert periodic["worlds"] == plain["worlds"]
        name = f"split-{width}"
        pause = run(name, path, "--pause-after-generations", 2 * width)
        assert pause["status"] == "paused"
        dest = root / name
        result, wall = measure(
            exe,
            "resume",
            "--checkpoint",
            dest / "checkpoints/latest",
            "--backend",
            "cuda",
            "--batch-cap",
            "1",
            "--slice-work",
            "7",
        )
        assert result["worlds"] == plain["worlds"]
        save(
            root / f"inspection-{width}.json",
            json.loads(
                subprocess.check_output(
                    [exe, "inspect", "--run", dest, "--select", "0,7,30"], text=True
                )
            ),
        )
        report["runs"][f"resume-{width}"] = {
            "wall": wall,
            "result": result,
            "generation_sha256": compare(root / "baseline", dest, ids),
        }
    control = root / "factored"
    subprocess.run(
        [
            exe,
            "conform",
            "--vectors",
            ROOT / "docs/fixtures/platform-v1.json",
            "--backend",
            "cuda",
            "--out",
            control,
        ],
        stdout=subprocess.DEVNULL,
        check=True,
    )
    scripted = json.loads(subprocess.check_output([exe, "inspect", "--run", control]))
    archived = read(ROOT / "docs/results/checkpoint-3/factored-replay.json")
    assert scripted["selected"]["episodes"] == archived["episodes"]
    assert scripted["selected"]["sha256"] == archived["sha256"]
    save(root / "inspection-factored.json", scripted)
    for name, folder in [("empty", root / "baseline"), ("factored", control)]:
        (root / f"view-{name}.txt").write_text(
            subprocess.check_output(
                [exe, "inspect", "--run", folder, "--format", "text"], text=True
            )
        )
    report["logical_sha256"] = plain["logical_sha256"]
    save(root / "measurements.json", report)
    print(root / "measurements.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--machine", choices=["laptop", "desktop"], required=True)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--image-id", required=True)
    review(parser.parse_args())
