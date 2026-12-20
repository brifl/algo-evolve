"""Engineering keys only. Compare whole receipts across backends and restart points."""

from collections import Counter
from contextlib import closing
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import channel_memory as cm
from checkpoint5_summary import read, save
from dictionary_engine import Engine, ROOT
import discovery
import discovery_eval as ev
import discovery_lineage as dl
import discovery_report as report
from discovery_store import Archive, bank_bytes, search, window
from opportunity import ROW, TURN, fingerprint, rank, rows
from replacement_plan import encoded, material


def noop(*args):
    pass


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("bad evidence accepted")


def paused_worker():
    def stop(job, live, base, store, log, task):
        store.bind("cursor", dict(windows=3))
        raise discovery.Pause()

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        save(root / "launch.json", {})
        with (
            patch.multiple(discovery, DATA=root, OUT=root, RAW=root, setup=noop, run=stop),
            patch.object(discovery.signal, "signal"),
        ):
            discovery.worker()
        assert read(root / "paused.json") == dict(title=cm.TITLE, track=cm.TRACK, rounds=48)
        assert not (root / "checked.json").exists()


def synthetic():
    paused_worker()
    physical = read(ROOT / "configs/empty-laptop.json")["physical"]
    plan = dict(
        batch=1,
        requested_replicates=1,
        allocation_retries=0,
        build_nvcc="test",
        measurement={},
        blocking_copy_ns=0,
        upload_bytes=1,
        download_bytes=1,
        live_payload_bytes=1,
        reserved_bytes=1,
        arena_request_bytes=1,
        peak_reserved_bytes=1,
        estimated_attributable_peak_bytes=512 * 1024**2,
        pool_used_high_bytes=1,
    )
    devices = discovery.PooledDeviceLog(physical, BytesIO(), 3)
    devices(plan)
    assert devices.bounds()["traffic_bytes"] == 6
    rejects(lambda: devices(dict(plan, upload_bytes=physical["pinned_staging_bytes"] // 2)))
    tight = dict(physical, vram_ceiling_bytes=1024**3)
    rejects(lambda: discovery.PooledDeviceLog(tight, BytesIO(), 3)(plan))
    monitor = discovery.Monitor(None, {}, measure_phase="search")
    monitor.record_phase("setup", 0, 0, 0)
    monitor.record_phase("search", 1, 0, 70)
    monitor.record_phase("search", 2, 3000000, None)
    monitor.record_phase("search", 3, 8000000, 90)
    monitor.record_phase("screen", 4, 9000000, 0)
    assert monitor.resources["search_mean"] == dict(cpu_cores=4, gpu_percent=80, gpu_samples=2)
    for name in ("engineering", "campaign", "restart"):
        assert discovery.destination(name, "desktop").name.endswith(name)
    job = dict(approved=3600, spent=500, started=200)
    assert discovery.allowance(job, 300.5, 0) == (3600, 601)
    assert discovery.allowance(job, 300.5, 60) == (3660, 601)
    rejects(lambda: discovery.allowance(job, 0, 0))

    def choices(bits, replace=False):
        flags = [[x] + [0] * 63 for x in bits]
        banks = [[str((j, k)).encode() for k in range(64)] for j in range(len(bits))]
        edges = bytearray(range(64)) * (64 * (len(bits) - 1))
        if replace:
            edges[-64] = 1
        return dl.nominate(banks, edges, flags)

    assert set(choices([0, 0, 0])) == {"champion"}
    assert "chain" not in choices([1, 1, 3])
    assert "chain" not in choices([0, 0, 7])
    assert "chain" not in choices([0, 1, 0, 3])
    assert "chain" not in choices([0, 1, 3], True)
    assert "chain" not in choices([0, 2, 1, 3])
    choice = choices([0, 1, 0, 1, 3])["chain"]
    assert choice["start"] == 3 and choice["origin"] == 0 and choice["edits"] == 0
    assert dl.qualifies(choice, [0, 1, 0, 1, 3]) and not dl.qualifies(choice, [0, 1, 0, 1, 1])
    assert not dl.qualifies(choice, [0, 1, 2, 1, 3])
    assert dl.table([True, False], [True, False])["both"] == 1
    assert dl.table([False], [False])["interval"] is None
    assert rank([0, 0, 0, 0, 12, 400, 600, 1]) < rank([0, 0, 0, 0, 12, 4, 12, 2])
    cm.balance()
    rejects(lambda: cm.oracle([[0, 16, 1, 0]]))
    used = set()
    a, _ = cm.assessment(True, used)
    first = a["screen"]["A"][0]
    altered = deepcopy(first)
    altered["ports"][0][3] = 64
    altered["answers"][0] = 999
    assert cm.history(first) == cm.history(altered)
    b, r = cm.assessment(True, {cm.history(altered)})
    assert r and b["screen"]["A"][0] != first
    assert len(used) == 3 * (48 + 192 + 48 + 2)
    for t in cm.TASKS:
        pair = a["confirmation"][t][:2]
        assert [r for r in pair[0]["ports"] if not r[0]] == [
            r for r in pair[1]["ports"] if not r[0]
        ]
        assert pair[0]["answers"] != pair[1]["answers"]


def cases(cpu, vm):
    assert ev.controls(cpu) == ev.controls(vm)
    v = read(cm.VECTORS)
    pools, _ = cm.assessment(True, set())
    direct = v["controls"]["direct_index"]["program"]
    for task in cm.TASKS:
        assert ev.intervention(cpu, material(direct), pools, task)["clean"]
    world = dict(id=0, programs=[direct], panel=[deepcopy(v["panel"][0])])
    t = world["panel"][0]
    t["wallet"] = 5
    a, b = [e.evaluate([world])["worlds"][0][0] for e in (cpu, vm)]
    assert a == b and a["trials"][0]["status"] == "CREDIT_LIMIT" and not a["trials"][0]["touched"]
    t["wallet"] = 475
    for row in t["ports"]:
        row[-1] = 1
    assert vm.evaluate([world])["worlds"][0][0]["trials"][0]["bill"] == 40
    raws = [material(v["controls"][k]["program"]) for k in v["controls"]]
    reference = ev.classify(cpu, raws, pools["screen"], 1, exhaustive=True)
    actual = ev.classify(vm, raws, pools["screen"], 1)
    assert list(map(ev.bits, reference)) == list(map(ev.bits, actual)) == [0, 1, 3, 7]
    for raw, row in zip(raws, actual, strict=True):
        ev.scalar_check(cpu, raw, pools, dict(screen=row))


def boundaries(cpu, vm):
    seed = 200001
    founders = cpu.founders(seed, 2, 64)
    assert founders == vm.founders(seed, 2, 64) and founders != vm.founders(seed, 3, 64)
    assert all(len(p["main"]) == 8 and not p["definitions"] for p in founders)
    mutated = 0
    for base in (8, 1016, 2040, 3064, 4080):
        bank = founders

        def query(e, bank, g, n, slice_work):
            p = [cm.panel(seed, 2, 0, g + i) for i in range(n)]
            return window(e, seed, g, [dict(id=2, arm=0, programs=bank, panels=p)], slice_work)[
                "worlds"
            ][0]

        whole = query(cpu, bank, base, 16, 64)
        assert whole == query(vm, bank, base, 16, 64)
        for e in (cpu, vm):
            left = bank
            parts = []
            for off, n in ((0, 7), (7, 1), (8, 1), (9, 7)):
                part = query(e, left, base + off, n, 7)
                parts.append(part)
                left = part["programs"]
                mutated += sum(bool(p["definitions"]) for p in left)
            for k in ("history", "ledger", "parents"):
                assert b"".join(p[k] for p in parts) == whole[k]
            assert left == whole["programs"]
        assert whole["rejected"] and len(whole["parents"]) == 1024
        assert all(
            rows(whole["history"], j)[0][10]
            == min(range(64), key=lambda s: rank(rows(whole["history"], j)[s]))
            for j in range(16)
        )
    assert mutated


def champion_export(root, study, pins, exe):
    """The engineering champion switches slots on 126 of its 128 births."""
    result = dict(study=study, freeze=dict(pins=dict(science=pins)))
    out = root / "champion.json"
    report.artifact(root, result, 0, "champion", out)
    package = read(out)["artifact"]
    evidence = package["evidence"]
    # Reference values from the original reader. Charging destination slots
    # instead would give 35,280 work and 43,860 credits.
    assert evidence["path_cost"] == dict(
        selection_work=21840, selection_bill=21840, adjusted_expense=21840
    )
    assert evidence["edges"] == 128
    assert (
        evidence["records_sha256"]
        == "a367edebeb4c5c19e6a5d8d917ee940448819f0b4d11dab6dbce07f218700cc8"
    )
    assert report.replay(out, exe) == dict(verified=package["choice"]["sha256"], births=128)

    # Re-sealing the outer package cannot legitimize a different receipt.
    package["records"] = package["records"][2 * ROW.size :]
    save(out, dict(artifact=package, sha256=cm.key(package)))
    try:
        report.replay(out, exe)
    except ValueError as error:
        assert str(error) == "receipt digest"
    else:
        raise AssertionError("accepted a truncated path")


def restart(root, cpu, vm):
    pins, seals, pools = cm.resolve(True, 1, 128, noop)
    assert cm.resolve(True, 1, 320, noop) == cm.resolve(True, 1, 320, noop, workers=2)
    a = Archive(root / "a.sqlite")
    with closing(a.db):
        rejects(lambda: search(a, cpu, pins, seals, 2, noop, noop, Counter(), workers=2))
        rejects(lambda: search(a, cpu, pins, seals, 1, noop, noop, Counter(), workers=0))
        assert a.get("origins") is None
        search(a, cpu, pins, seals, 1, noop, noop, Counter())
        expected = a.get("search")
        expected_banks = a.db.execute("SELECT * FROM banks ORDER BY island,g").fetchall()
    (root / "data").mkdir()
    path = root / "data/history.sqlite"
    b = Archive(path)
    with closing(b.db):

        def pause(phase, done, n):
            if phase == "search" and done >= 16:
                raise InterruptedError

        try:
            search(b, vm, pins, seals, 1, pause, noop, Counter(), workers=2)
        except InterruptedError:
            pass
        assert b.get("cursor")["windows"] == 1 and not b.get("search")
        assert b.get("restart")["next_generation"] == [16, 0]
        b.db.execute("DELETE FROM banks")  # interrupted transaction rolls back
    b = Archive(path)
    with closing(b.db):
        search(b, vm, pins, seals, 1, noop, noop, Counter(), workers=2)
        assert b.get("search") == expected and b.bank(0, 0) == b.bank(1, 0)
        assert b.db.execute("SELECT * FROM banks ORDER BY island,g").fetchall() == expected_banks
        b.bind("pools", pools)
        dl.assess(b, vm, cpu, pins, pools, 2, noop, noop)
        r = dl.reduction(b, pins, pools, noop, noop)
        champion_export(root, r, pins, cpu.exe)
        dl.assess(b, None, None, pins, pools, 2, noop, noop)
        assert dl.reduction(b, pins, pools, noop, noop) == r
        b.db.execute("UPDATE turns SET log=x'00' WHERE island=0 AND g=16")
        rejects(lambda: b.verify(pins, noop))
        b.db.rollback()
        b.db.execute("UPDATE cache SET result=x'00' WHERE pool='screen'")
        rejects(lambda: dl.reduction(b, pins, pools, noop, noop))
    c = Archive(root / "c.sqlite")
    with closing(c.db):
        bad = {**seals, "0": "0" * len(seals["0"])}
        rejects(
            lambda: search(
                c, vm, dict(pins, schedules=cm.key(bad)), bad, 1, noop, noop, Counter(), workers=2
            )
        )
        assert c.get("cursor") is None
        search(c, vm, pins, seals, 2, noop, noop, Counter())
        assert c.get("search") == expected
    return expected["root"]


def positive(root, cpu, vm):
    """Synthetic edit receipts only, never used as a search bank."""
    start = dict(
        main=[
            ["IN", 1, 0],
            ["JNZ", 1, 6],
            ["LD", 2, 0],
            ["OUT", 0],
            ["ST", 0, 0],
            ["END"],
            ["IN", 2, 2],
            ["ST", 0, 2],
        ],
        definitions={},
    )
    a = deepcopy(start)
    a["main"][3] = ["OUT", 2]
    ab = deepcopy(a)
    ab["main"][4] = ["END"]
    pins, _, pools = cm.resolve(True, 1, 128, noop)
    store = Archive(root / "positive.sqlite")
    with closing(store.db):
        store.bind("origins", ["synthetic"])
        for island in range(2):
            for age, p in enumerate((start, a, ab)):
                bank = bank_bytes([start, p] + [start] * 62)
                store.db.execute(
                    "INSERT INTO banks VALUES(?,?,?)", (island, 64 * age, zlib.compress(bank))
                )
            for g in range(0, 128, 16):
                log = bytearray(16 * TURN)
                edges = bytearray(range(64)) * 16
                for offset in range(16):
                    j = g + offset
                    for s in (0, 1):
                        row = [0] * 28
                        row[10] = s
                        row[15] = 0xFFFFFFFF
                        row[13] = 32
                        row[14], row[19] = (0, 1) if s else (7, 2)
                        child = (a if j < 64 else ab) if s else start
                        row[1] = fingerprint(child)
                        if s and j in (0, 64):
                            edges[offset * 64 + s] |= 64
                            row[13], row[14], row[19] = 0, 1, 0
                            row[16] = 3 if j == 0 else 4
                            row[17] = int.from_bytes(
                                encoded(tuple(child["main"][row[16]]))[:4], "little"
                            )
                        ROW.pack_into(log, offset * TURN + s * ROW.size, *row)
                store.db.execute(
                    "INSERT INTO turns VALUES(?,?,?,?,?,?,?,?)",
                    (
                        island,
                        g,
                        "",
                        "",
                        zlib.compress(log),
                        edges,
                        b'{"changed":1,"rejected":0,"perfect":0,"work":0,"bill":0}',
                        "",
                    ),
                )
        store.bind("search", dict(root="synthetic"))
        dl.assess(store, vm, cpu, pins, pools, 2, noop, noop)
        r = dl.reduction(store, pins, pools, noop, noop)
        assert r["pair_hits"] == r["paired"]["both"] == 1 and not r["milestone"]
        for e in r["catalog"]:
            lead = e["leads"]["chain"]
            assert (
                lead["edits"] == 2
                and lead["confirmation"] == [0, 1, 3]
                and lead["state_dependence"]
            )
        assert r["replay_charges"]["forks"] == 24


def main(exe, backend):
    synthetic()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        discovery.Live(root).step("search", 128, 256, {}, unit="island rounds")
        assert read(root / "pulse.json")["unit"] == "island rounds"
        config = read(ROOT / "configs/empty-laptop.json")
        config["physical"]["batch_cap"] = 2
        preset = root / "preset.json"
        save(preset, config)
        with Engine(exe, preset, "reference") as cpu, Engine(exe, preset, backend) as vm:
            cases(cpu, vm)
            boundaries(cpu, vm)
            positive(root, cpu, vm)
            print(cm.TITLE, backend, restart(root, cpu, vm))


if __name__ == "__main__":
    main(*sys.argv[1:])
