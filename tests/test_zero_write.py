"""Checkpoint 23 — Algorithm Discovery. Engineering coordinates and synthetic receipts only."""

from collections import Counter
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import canonical, read, save, sha
from dictionary_engine import Engine, ROOT
import discovery
import discovery_eval as ev
import discovery_lineage as dl
import discovery_report as report
from discovery_store import Archive, bank_bytes, window, search
from opportunity import ROW, TURN, rows, fingerprint
from replacement_plan import material, encoded
from test_discovery import noop, rejects
import zero_eval as ze
import zero_lineage as zl
import zero_write as z

SEED = z.SEEDS["engineering"]


def generated(pools):
    xs = z.partition(True)
    assert len(set().union(*xs.values())) == 65534 and all(41 not in x for x in xs.values())
    for name in z.COUNTS:
        used = set()
        for cases in pools[name].values():
            for t in cases:
                x = next(p[2] for p in t["ports"] if p[0])
                assert x in xs[name] and z.cm.history(t) not in used
                used.add(z.cm.history(t))
                assert z.oracle(t["ports"])[0] == t["answers"]
    transfer = pools["transfer"]["C"]
    assert (
        len(
            {
                (
                    t["ports"][0][1],
                    t["ports"][2][1],
                    t["ports"][3][1],
                    t["ports"][4][1],
                    t["ports"][5][1],
                )
                for t in transfer
            }
        )
        == 1056
    )
    for task, traces in pools["diagnostic"]["twins"].items():
        assert len(traces) == 24
        f = 3 if task == "B" else 4
        for i in range(0, 24, 2):
            a, b = traces[i : i + 2]
            assert a["wallet"] == b["wallet"] == 5120 and a["answers"][-1] == 0 and b["answers"][-1]
            assert [
                (j, k)
                for j, p in enumerate(a["ports"])
                for k, v in enumerate(p)
                if v != b["ports"][j][k]
            ] == [(f, 0)]
    for g in range(6):
        panels = z.panels(SEED, 255, g)
        for a, panel in enumerate(panels):
            counts = Counter(k for t in panel for k in z.oracle(t["ports"])[1])
            assert [counts[k] for k in range(3)] == ([29, 7, 12] if a else [36, 0, 12])
        changes = Counter()
        for i, (a, b) in enumerate(zip(*panels, strict=True)):
            if a == b:
                continue
            ports = b["ports"]
            f = next(j for j, p in enumerate(ports) if p[0] and not p[2])
            name = ("B" + str(f - 2)) if len(ports) == 6 else "C" if ports[0][0] else "A"
            changes[name] += 1
            assert z.replacement(a, name) == b
            assert (
                i % 2 == z.SCHEDULE["zero_arm_replacement_row_by_rotation"][(i // 2 + g + 255) % 6]
            )
        assert changes == dict(A=3, B1=1, B2=1, C=1)
    rejects(lambda: z.panels(SEED, 256, 0))
    for mode in ("engineering", "restart", "campaign"):
        assert discovery.destination(mode, "desktop", z) != discovery.destination(mode, "desktop")


def evaluation(cpu, vm, pools):
    assert ze.directed(cpu) == ze.directed(vm)
    controls = ze.control_programs()
    direct = controls["direct_index"]
    b1 = pools["screen"]["zero_B"][0]
    normal = pools["screen"]["B"][0]
    fixture = {"zero_B": [normal] * 16 + [b1]}
    pq = [
        direct,
        controls["zero"],
        dict(main=[["END"]], definitions={}),
        controls["payload_shortcut"],
    ]
    records = ev.classify(vm, list(map(material, pq)), fixture, 1, version=2, exhaustive=True)

    def last(i):
        return records[i]["zero_B"]

    assert last(0)["hits"] == last(0)["offered"] == [49, 2, 17]
    assert last(1)["hits"] == [0, 2, 17] and last(2)["hits"] == [0, 0, 0]
    assert last(3)["failure"][0] == 16 and last(3)["hits"] == [49, 0, 17]
    for arm in range(2):
        p = z.panel(SEED, 64, arm, 0)
        r = window(
            vm, SEED, 0, [dict(id=64, arm=arm, programs=[direct] * 64, panels=[p])], version=2
        )["worlds"][0]
        assert r["perfect"] == 64
        assert all(
            row[2:5] == ((29, 19, 12) if arm else (36, 12, 12)) for row in rows(r["history"], 0)
        )
    t = vm.evaluate([dict(id=0, programs=pq, panel=[b1])])["worlds"][0]
    assert [(r["trials"][0]["present"], r["trials"][0]["absent"]) for r in t] == [
        (1, 3),
        (0, 3),
        (0, 0),
        (1, 1),
    ]
    broken = deepcopy(t[0]["trials"][0])
    broken["outputs"][-1] = None
    assert not ze.correct(broken, b1)
    assert ze.probes(cpu, material(direct), pools["diagnostic"], vm)["C"]["state"]


def boundary(cpu, vm):
    first = set()
    for i in (63, 64, 255):
        founders = cpu.founders(SEED, i, 64)
        assert founders == vm.founders(SEED, i, 64)
        first.add(bank_bytes(founders))

        def run(e, g, n, banks, size):
            worlds = [
                dict(
                    id=i,
                    arm=a,
                    programs=banks[a],
                    panels=[z.panel(SEED, i, a, g + j) for j in range(n)],
                )
                for a in range(2)
            ]
            return window(e, SEED, g, worlds, size, version=2)["worlds"]

        start = [founders, founders]
        expected = run(cpu, 4080, 16, start, 64)
        assert expected == run(vm, 4080, 16, start, 64)
        left = run(vm, 4080, 7, start, 7)
        right = run(vm, 4087, 9, [q["programs"] for q in left], 1)
        for a, row in enumerate(expected):
            for key in (
                "ledger",
                "parents",
                "history",
                "changed",
                "rejected",
                "perfect",
                "work",
                "bill",
            ):
                assert left[a][key] + right[a][key] == row[key]
            assert row["programs"] == right[a]["programs"]
    assert len(first) == 3


def switching_lineage():
    # Slot 5 changes at birth 1. Birth 64 copies it into 11 and 65 edits it in 17.
    # The edit in slot 11 at the same birth belongs to a different child.
    banks = [[bytes([age, slot]) for slot in range(64)] for age in range(3)]
    edges = bytearray(range(64)) * 128
    edges[5] = 64 | 7
    edges[63 * 64 + 11] = 5
    edges[64 * 64 + 17] = 64 | 11
    edges[64 * 64 + 11] = 64 | 23
    edges[126 * 64 + 31] = 64 | 17
    edges[127 * 64] = 31  # The final elite copies the edited parent.
    expected = dict(
        age=2,
        slot=0,
        origin=7,
        slots=bytes([7] + [5] * 63 + [11] + [17] * 62 + [31, 0]).hex(),
        samples=[7, 11, 0],
        edits=3,
        proposals=128 * 63,
        sha256=sha(banks[2][0]),
    )
    assert bytes(dl.path(edges, 2, 0)).hex() == expected["slots"]
    flags = [[0] * 64 for _ in banks]
    flags[1][11], flags[2][0] = 1, 3
    v1 = dl.nominate(banks, edges, flags)
    assert v1["chain"] == dict(**expected, bits=[0, 1, 3], claim=2, start=1, d=1)
    joint = [[(x, x) for x in bank] for bank in flags]
    joint[1][11] = (1, 0)
    v2 = zl.nominate(banks, edges, joint)
    assert v2[zl.PARTIAL] == v2[zl.TERMINAL] == dict(**expected, bits=[[0, 0], [1, 0], [3, 3]])
    rejects(lambda: dl.nominate(banks, edges[:-1], flags))
    rejects(lambda: zl.nominate(banks, edges[:-1], joint))


def nominations():
    flags = [[(0, 0)] * 64 for _ in range(3)]
    flags[0][0] = (7, 7)
    flags[1][:3] = [(7, 7)] * 3
    flags[2][2] = (7, 7)
    plan = zl.nominate([[bytes([j])] * 64 for j in range(3)], bytes(range(64)) * 128, flags)
    assert all(plan[k]["slot"] == 1 and plan[k]["age"] == 1 for k in zl.CLAIMS)
    probes = {k: dict(operation=True, state=True) for k in "BC"}
    assert not zl.qualify(zl.FULL, (0, 0), (7, 3), (7, 7), probes)
    assert not zl.qualify(zl.FULL, (7, 7), (7, 7), (7, 7), probes)
    assert zl.qualify(zl.FULL, (0, 0), (7, 7), (7, 7), probes)
    assert plan[zl.FULL]["slot"] == 1
    assert zl.trajectory([(0, 0), (7, 7), (3, 1), (7, 7), (0, 0)]) == dict(
        founder=False,
        gains=[64, 192],
        losses=[dict(bank=128, reason="zero_only"), dict(bank=256, reason="ordinary")],
        recoveries=[192],
        last_prior=192,
    )
    assert zl.trajectory([(0, 0), (0, 0)])["last_prior"] is None
    assert zl.trajectory([(0, 0), (7, 7)])["last_prior"] is None


def restart(root, cpu, vm, pins, seals, pools):
    path = root / "data/history.sqlite"
    path.parent.mkdir()
    store = Archive(path)
    with closing(store.db):

        def interrupt(stage, done, total):
            if stage == "search":
                raise InterruptedError

        try:
            search(store, vm, pins, seals, 1, interrupt, noop, Counter())
        except InterruptedError:
            pass
        assert store.get("restart")["next_generation"] == [16, 0]
    store = Archive(path)
    with closing(store.db):
        freeze = dict(science=pins)
        for k, v in (("schedule", seals), ("pools", pools), ("freeze", freeze)):
            store.bind(k, v)
        search(store, vm, pins, seals, 1, noop, noop, Counter(), workers=2)
        other = Archive(root / "uninterrupted.sqlite")
        with closing(other.db):
            hidden = deepcopy(pools)
            hidden["confirmation"]["zero_A"][0]["answers"][4] = 12345
            other.bind("pools", hidden)
            alternate = dict(pins, pools={k: z.cm.key(v) for k, v in hidden.items()})
            search(other, cpu, alternate, seals, 2, noop, noop, Counter())
            assert other.get("search")["totals"] == store.get("search")["totals"]
            for table in ("turns", "banks"):
                sql = f"SELECT * FROM {table} ORDER BY island,g"
                assert store.db.execute(sql).fetchall() == other.db.execute(sql).fetchall()
        zl.assess(store, vm, cpu, pins, pools, 2, noop, noop)
        original = report.verify_store(store, freeze, noop, noop)
        assert not original["milestone"]
        zl.assess(store, None, None, pins, pools, 2, noop, noop)
        assert canonical(original) == canonical(report.verify_store(store, freeze, noop, noop))
        assert "Written zero" in report.brief(dict(study=original))
        out = root / "test.json"
        report.artifact(root, dict(freeze=dict(pins=freeze), study=original), 0, zl.TERMINAL, out)
        assert report.replay(out, cpu.exe)["births"] == 64
        store.db.execute("UPDATE cache SET result=x'00' WHERE pool='screen'")
        rejects(lambda: report.verify_store(store, freeze, noop, noop))
    return original["search"]["root"]


def positive(root, cpu, vm, pins, pools):
    # An artificial one-instruction improvement tests all gates without breeding supplied code.
    child = ze.control_programs()["direct_index"]
    parent = deepcopy(child)
    parent["main"][4] = ["OUT", 0]
    store = Archive(root / "positive.sqlite")
    with closing(store.db):
        store.bind("origins", ["fixture"])
        store.bind("search", dict(root="synthetic"))
        for i in range(2):
            for g, program in ((0, parent), (64, child if i else parent)):
                bank = bank_bytes([program] * 64)
                store.db.execute("INSERT INTO banks VALUES(?,?,?)", (i, g, zlib.compress(bank)))
            for g in range(0, 64, 16):
                log = bytearray(16 * TURN)
                edges = bytearray(range(64)) * 16
                for j in range(16):
                    r = [0] * 28
                    r[1] = fingerprint(child if i else parent)
                    r[13], r[14], r[15], r[19] = 32, 7, 0xFFFFFFFF, 2
                    if i and not g + j:
                        r[13], r[14], r[16], r[19] = 0, 1, 4, 0
                        r[17] = int.from_bytes(encoded(tuple(child["main"][4]))[:4], "little")
                        edges[0] |= 64
                    ROW.pack_into(log, j * TURN, *r)
                store.db.execute(
                    "INSERT INTO turns VALUES(?,?,?,?,?,?,?,?)",
                    (i, g, "", "", zlib.compress(log), edges, b"{}", ""),
                )
        zl.assess(store, vm, cpu, pins, pools, 2, noop, noop)
        result = zl.reduction(store, pins, pools, noop, noop)
        assert result["paired"]["right_only"] == result["pair_hits"] == 1
        assert result["paired"]["per_1000"] == 1000 and not result["milestone"]
        assert result["validation"]["screen"]["unique"] == 2
        assert result["validation"]["screen"]["zero_tasks_skipped"] == 3
        assert result["catalog"][1]["leads"][zl.FULL]["verified"]


def main(exe, backend):
    switching_lineage()
    nominations()
    pins, seals, pools = z.resolve(True, 1, 64, noop)
    assert (pins, seals, pools) == z.resolve(True, 1, 64, noop, workers=2)
    generated(pools)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        preset = root / "preset.json"
        cfg = read(ROOT / "configs/empty-laptop.json")
        cfg["physical"]["batch_cap"] = 2
        save(preset, cfg)
        with Engine(exe, preset, "reference") as cpu, Engine(exe, preset, backend) as vm:
            evaluation(cpu, vm, pools)
            boundary(cpu, vm)
            positive(root, cpu, vm, pins, pools)
            print(z.TITLE, backend, restart(root, cpu, vm, pins, seals, pools))


if __name__ == "__main__":
    main(*sys.argv[1:])
