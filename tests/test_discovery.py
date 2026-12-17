"""Engineering keys only. Compare whole receipts across backends and restart points."""

from collections import Counter
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import channel_memory as cm
from checkpoint5_summary import read, save
from dictionary_engine import Engine, ROOT
import discovery
import discovery_eval as ev
import discovery_lineage as dl
from discovery_store import Archive, search, window
from opportunity import rank, rows
from replacement_plan import material


def noop(*args):
    pass


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("bad evidence accepted")


def synthetic():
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


def restart(root, cpu, vm):
    pins, seals, pools = cm.resolve(True, 1, 128, noop)
    a = Archive(root / "a.sqlite")
    with closing(a.db):
        search(a, cpu, pins, seals, 1, noop, noop, Counter())
        expected = a.get("search")
    path = root / "b.sqlite"
    b = Archive(path)
    with closing(b.db):

        def pause(phase, done, n):
            if phase == "search" and done >= 32:
                raise InterruptedError

        try:
            search(b, vm, pins, seals, 2, pause, noop, Counter())
        except InterruptedError:
            pass
        assert b.get("cursor")["windows"] == 2 and not b.get("search")
        b.db.execute("DELETE FROM banks")  # interrupted transaction rolls back
    b = Archive(path)
    with closing(b.db):
        search(b, vm, pins, seals, 2, noop, noop, Counter())
        assert b.get("search") == expected and b.bank(0, 0) == b.bank(1, 0)
        dl.assess(b, vm, cpu, pins, pools, 2, noop, noop)
        r = dl.reduction(b, pins, pools, noop, noop)
        dl.assess(b, None, None, pins, pools, 2, noop, noop)
        assert dl.reduction(b, pins, pools, noop, noop) == r
        b.db.execute("UPDATE turns SET log=x'00' WHERE island=0 AND g=16")
        rejects(lambda: b.verify(pins, noop))
        b.db.rollback()
        b.db.execute("UPDATE cache SET result=x'00' WHERE pool='screen'")
        rejects(lambda: dl.reduction(b, pins, pools, noop, noop))
    return expected["root"]


def main(exe, backend):
    synthetic()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        config = read(ROOT / "configs/empty-laptop.json")
        config["physical"]["batch_cap"] = 2
        preset = root / "preset.json"
        save(preset, config)
        with Engine(exe, preset, "reference") as cpu, Engine(exe, preset, backend) as vm:
            cases(cpu, vm)
            boundaries(cpu, vm)
            print(cm.TITLE, backend, restart(root, cpu, vm))


if __name__ == "__main__":
    main(*sys.argv[1:])
