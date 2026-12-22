"""Checkpoint 30 — Engineering and Optimization. Exact outputs and durable block order."""

from contextlib import closing
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import association as a
from checkpoint5_summary import read, save
from dictionary_engine import Engine, ROOT, program
import discovery_eval as ev
from discovery_store import Archive
from replacement_plan import material
import screen_benchmark as bench
from engine_pool import paired_blocks
from paired_results import digest
from test_discovery import rejects


def decisions():
    published = bench.PROFILE.with_name("result.json")
    assert digest(published) == "3ff1e82f1b22aa7103330b449241d09d639d2010ee6654ddc1425d09df8fbbb2"
    r = read(published)
    assert bench.decision(r["job"], r["trials"], r["fixtures"]) == r["decision"]
    assert r["decision"]["passed"] and len(r["ledger"]) == 12
    for policy in bench.task.POLICIES:
        pause = r["pauses"][policy]
        assert 0 < pause["done"] < pause["total"]
        assert pause["cursor"] == r["fixtures"][policy]["expected"]["cursor"]
    assert all(t["device"]["calls"] == 0 for t in r["trials"] if t["name"] == "resume")

    profile = read(bench.PROFILE)
    job = bench.recipe(False)
    rows = [
        dict(x, name=n, post_s=20, phases_s={"screen": 9 if n.startswith("candidate") else 10})
        for n in (*bench.ORDER, "resume")
        for x in profile["trials"]
    ]
    assert bench.decision(job, rows, profile["fixtures"])["passed"]
    rejects(lambda: bench.timing(rows[2:]))
    assert not bench.timing(
        [dict(r, post_s=21) if r["name"] == "candidate-2" else r for r in rows[:8]]
    )["passed"]
    rows[2]["phases_s"]["screen"] = 9.01
    assert not bench.timing(rows[:8])["passed"]
    for i in (2, 3):
        rows[i]["phases_s"]["screen"] = 10
    for i in (4, 5):
        rows[i]["phases_s"]["screen"] = 6
    assert not bench.timing(rows[:8])["passed"]
    damaged = deepcopy(rows)
    damaged[-1]["parity"]["replay"] = "damaged"
    rejects(lambda: bench.decision(job, damaged, profile["fixtures"]))


def delayed_restart(root):
    # The supervisor samples immediately, before the new process has run.
    save(root / "pulse.json", dict(updated=0, phase="accounting", completed=4096))

    def inspect_opening(*args, **kwargs):
        pulse = read(root / "pulse.json")
        assert pulse["updated"] > 0 and pulse["completed"] == 0
        assert pulse["phase"] == "opening" and pulse["trial"] == "resume"
        raise InterruptedError

    with patch.object(bench, "OUT", root), patch.object(bench.subprocess, "Popen", inspect_opening):
        try:
            bench.step({}, "resume", bench.task.POLICIES[0], None, {})
        except InterruptedError:
            return
        raise AssertionError("missing process launch")


def check_blocks(root, vm):
    pools, _ = a.assessment(True)
    raws = [material(program(["IMM", 2, i], ["OUT", 2])) for i in range(1025)]
    raws[511:514] = [
        material(a.control("direct")),
        material(a.control("keyed")),
        material(program(["IMM", 1, 16], ["LD", 0, 1])),
    ]
    raws += raws[:10]
    baseline = Archive(root / "normal.sqlite")
    candidate = Archive(root / "paired.sqlite")

    def screen(store, arm):
        return ev.lookup(store, "screen", raws, vm, pools[arm], 2, version=3, scope=arm + ".")

    with closing(baseline.db), closing(candidate.db):
        expected = {arm: screen(baseline, arm) for arm in a.ARMS}
        assert expected["Opaque"][raws[513]]["A"]["faults"] == 16
        assert "zero_A" not in expected["Opaque"][raws[513]]
        assert len(expected["Opaque"][raws[512]]) == 6
        original = ev.classify

        def fail_peer(engine, *args, **kwargs):
            if engine is not vm:
                raise ValueError("peer failed")
            return original(engine, *args, **kwargs)

        with patch.object(ev, "classify", fail_peer), paired_blocks(vm):
            rejects(lambda: screen(candidate, "Addressed"))
        assert candidate.db.execute("SELECT count(*) FROM cache").fetchone() == (512,)
        with paired_blocks(vm):
            for arm in a.ARMS:
                assert screen(candidate, arm) == expected[arm]
        query = "SELECT * FROM cache ORDER BY rowid"
        assert candidate.db.execute(query).fetchall() == baseline.db.execute(query).fetchall()
        assert not hasattr(vm, "screen_blocks")


if __name__ == "__main__":
    decisions()
    with TemporaryDirectory() as tmp:
        delayed_restart(Path(tmp))
        preset = Path(tmp) / "preset.json"
        cfg = read(ROOT / "configs/empty-laptop.json")
        cfg["physical"]["batch_cap"] = 2
        save(preset, cfg)
        with Engine(sys.argv[1], preset, sys.argv[2]) as vm:
            check_blocks(Path(tmp), vm)
    print(bench.TAG["title"], "screen receipts and timing gates PASS")
