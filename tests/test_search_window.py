"""Checkpoint 24 — Engineering and Optimization. Fixed engineering inputs only."""

from copy import deepcopy
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import read, save
from dictionary_engine import Engine, ROOT, cases
from discovery_store import window, TURN, LEDGER
import search_window as sw
from test_discovery import rejects


def gate():
    sw.inputs(sw.A["science"], 1024)
    for change in (dict(engineering=False), dict(seed=sw.task.SEEDS["search"]), dict(rounds=4096)):
        rejects(lambda: sw.inputs(dict(sw.A["science"], **change), 1024))
    rejects(lambda: sw.destination(Path.home() / "algo-evolve-runs/cp24-trial"))
    rejects(lambda: sw.destination(Path("/tmp/cp23-d-v1-campaign")))
    r = sw.REF["restart"]

    def trial(name, seconds):
        return dict(
            **sw.LABEL,
            implementation=name,
            mode="compare",
            revision=sw.A["revision"] if name == "baseline" else "B",
            binary=sw.A["binary"] if name == "baseline" else "b",
            resource_checks=True,
            detailed=False,
            physical=sw.A["physical"],
            device=dict(nvcc=sw.A["nvcc"]),
            search_workers=5,
            schedule_workers=6,
            gpu=sw.A["gpu"],
            driver=sw.A["driver"],
            image_id=sw.A["image_id"],
            seed=230001,
            phases=dict(search=seconds - 1, verify=1),
            pipeline_s=seconds + 10,
            parity=dict(root=r["search_sha256"], totals=deepcopy(sw.REF["effort"])),
            commitments={k: v for k, v in r.items() if k.endswith("sha256")},
            science=sw.cm.key(sw.A["science"]),
        )

    def decide(seconds, change=None):
        ts = [trial(n, s) for n, s in zip(sw.CONFIG["comparison"]["order"], seconds, strict=True)]
        if change:
            ts[1].update(change)
        resumed = dict(ts[2], mode="recovery", spent_s=10, remaining_at_start_s=590)
        return sw.decision(ts, resumed)

    good = (110, 100, 80, 90)
    assert decide(good)["adopt"] == "candidate" and decide(good)["pooled_speedup"] == 200 / 180
    assert decide((105, 100, 100, 105))["adopt"] == "candidate"
    assert decide((110, 110, 50, 100))["adopt"] == "baseline"
    assert decide((100, 99, 99, 100))["adopt"] == "baseline"
    assert decide(good, dict(pipeline_s=140))["adopt"] == "baseline"
    for change in (
        dict(resource_checks=False),
        dict(detailed=True),
        dict(commitments={}),
        dict(science="bad"),
        dict(parity=dict(totals={})),
        dict(implementation="baseline"),
    ):
        rejects(lambda: decide(good, change))


def receipts():
    source = ROOT / "docs/results/checkpoint-24"
    assert sw.audit(source)["adopt"] == "candidate"
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for path in source.glob("*.json"):
            save(folder / path.name, read(path))
        path = folder / "comparison.json"
        report = read(path)
        report["recovery"]["spent_s"] = 0
        save(path, report)
        rejects(lambda: sw.audit(folder))
        report = read(source / path.name)
        report["trials"][1]["parity"]["totals"]["rejected"] += 1
        save(path, report)
        rejects(lambda: sw.audit(folder))
        report = read(source / path.name)
        report["trials"][3]["phases"]["verify"] = 0
        save(path, report)
        rejects(lambda: sw.audit(folder))


def compare(expected, actual, base):
    for k, v in expected.items():
        if v == actual[k]:
            continue
        pos = (expected["id"], expected["arm"], base, k)
        if isinstance(v, bytes):
            byte = next(i for i, x in enumerate(v) if x != actual[k][i])
            turn, off = divmod(byte, dict(history=TURN, ledger=LEDGER, parents=64)[k])
            raise AssertionError((pos, base + turn, off, v[byte], actual[k][byte]))
        raise AssertionError(pos)
    assert expected.keys() == actual.keys()


def directed(exe, backend):
    seed = sw.CONFIG["engineering_seed"]
    with TemporaryDirectory() as tmp:
        preset = Path(tmp) / "preset.json"
        cfg = read(ROOT / "configs/empty-laptop.json")
        cfg["physical"]["batch_cap"] = 2
        save(preset, cfg)
        with Engine(exe, preset, "reference") as cpu:
            bank = cpu.founders(seed, 255, 64)
            bank[0] = cases("platform-v1")["genomes"]["nested"]
            base = 4081
            worlds = [
                dict(
                    id=255,
                    arm=1,
                    programs=bank,
                    panels=[sw.task.panel(seed, 255, 1, g) for g in range(base, 4096)],
                )
            ]
            expected = window(cpu, seed, base, worlds, version=2)["worlds"][0]
            for flag in ("0", "1"):
                with (
                    patch.dict(os.environ, AE_SEARCH_PROFILE=flag),
                    Engine(exe, preset, backend) as vm,
                ):
                    for n in (15, 2):
                        partial = [dict(worlds[0], panels=worlds[0]["panels"][:n])]
                        actual = window(vm, seed, base, partial, version=2)["worlds"][0]
                        ref = (
                            expected
                            if n == 15
                            else window(cpu, seed, base, partial, version=2)["worlds"][0]
                        )
                        compare(ref, actual, base)
                        if backend == "cuda":
                            spans = vm.plans[-1].get("stage_ns", [])
                            assert len(spans) == (n * 5 if flag == "1" else 0) and all(
                                x >= 0 for x in spans
                            )


if __name__ == "__main__":
    gate()
    receipts()
    directed(*sys.argv[1:])
    print(sw.LABEL["title"], sys.argv[2], "PASS")
