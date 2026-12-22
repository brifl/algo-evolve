"""Checkpoint 29 — Algorithm Discovery. Engineering fixtures and invented receipts only."""

from collections import Counter
from contextlib import closing, contextmanager
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import association as a
import association_eval as ae
import association_lineage as al
from checkpoint5_summary import canonical, read, save
from dictionary_engine import Engine, ROOT
import discovery_eval as ev
import discovery_report as report
from discovery_store import Archive, bank_bytes, search, window
from opportunity import ROW, TURN, fingerprint
from replacement_plan import material, encoded
from test_discovery import noop, rejects
import zero_lineage as zl
import zero_spacing as zs

SEED = a.SEEDS["engineering"]


def check_pair(left, right, deck=None):
    assert left["answers"] == right["answers"] and left["wallet"] == right["wallet"]
    keys = {}
    for row, r in zip(left["ports"], right["ports"], strict=True):
        op, k, x, p = row
        h = r[1]
        assert 0 <= k < 16 <= h <= 65535 and r == [op, h, x, p]
        if deck is not None:
            assert h in deck and (not x or x in deck)
        assert keys.setdefault(k, h) == h
    assert len(set(keys.values())) == len(keys) <= 2
    assert all((k < b) == (keys[k] < keys[b]) for k in keys for b in keys)
    # Recompute expected reads by looking backwards, independently of the generator.
    for i, (op, key, x, _) in enumerate(right["ports"]):
        last = next((v for w, k, v, _ in right["ports"][:i][::-1] if w and k == key), 0)
        assert right["answers"][i] == (None if op else last)


def recipe():
    assert not set(a.SEEDS.values()) & (set(zs.SEEDS.values()) | set(a.zw.SEEDS.values()))
    assert a.DESIGN["checks"]["nonelite_proposals"] == 512 * 2 * 4096 * 63
    rejects(lambda: a.resolve(False, 1, 64, noop))
    rejects(lambda: a.panel(SEED, 512, 0, 0))
    rejects(lambda: a.check_founders(bank_bytes([a.control("keyed")] * 64)))
    decks = {name: set(xs) for name, xs in a.partition(True).items()}
    assert len(set.union(*decks.values())) == sum(map(len, decks.values()))
    for pair in (0, 511):
        exposure = Counter()
        for g in range(96):
            panels = a.panels(SEED, pair, g)
            assert len(panels[0]) == len(panels[1]) == 12
            count = Counter()
            for i, (left, right) in enumerate(zip(*panels, strict=True)):
                check_pair(left, right, decks["search"])
                ports = left["ports"]
                cell = i // 2
                assert (ports[0][3], left["wallet"]) == a.cm.CELLS[cell]
                assert all(p[1] < 4 for p in ports)
                zero = any(op and not x for op, _, x, _ in ports)
                if ports[0][0]:
                    keys = [k for op, k, _, _ in ports if not op]
                    k = ports[0][1]
                    assert keys.count(k) == 3
                    miss = next(j for j, v in enumerate(keys) if v != k)
                    exposure[cell, zero, miss, k > keys[miss]] += 1
                    count["F"] += 1
                else:
                    count["A" if len(ports) == 7 else "B"] += 1
                count["zero"] += zero
            assert count == dict(A=6, B=4, F=2, zero=6 * ((pair + g) % 2))
        assert len(exposure) == 96 and set(exposure.values()) == {1, 3}
    pins, seals, pools = a.resolve(True, 1, 64, noop)
    assert pins["schedules"] == "6efca57f4915aa61781fd9db66086d41abd91271c703c3afd2ca9b6ac3f75d1a"
    assert (
        a.cm.key(pins["pools"])
        == "c75fafbbe9ae74b44a0c4b9bc76300b208e3f5723af857dd34a598d86f0152ac"
    )
    assert (pins, seals, pools) == a.resolve(True, 1, 64, noop, workers=2)
    for pool, counts in a.COUNTS.items():
        for task, n in counts.items():
            for k in (task, "zero_" + task):
                small, large = (pools[name][pool][k] for name in a.ARMS)
                assert len(small) == len(large) == n
                for u, v in zip(small, large, strict=True):
                    check_pair(u, v, decks[pool])
                    assert all(4 <= p[1] < 16 for p in u["ports"])
    for arm in a.ARMS:
        bank = pools[arm]
        assert "C" not in bank["screen"] and "C" not in bank["confirmation"]
        for label, (frame, port) in dict(
            written_key=(1, 1), query_key=(2, 1), payload=(1, 2), operation=(3, 0)
        ).items():
            rows = bank["diagnostic"][label]
            for x, y in zip(rows[::2], rows[1::2], strict=True):
                diff = [
                    (i, j)
                    for i, (u, v) in enumerate(zip(x["ports"], y["ports"], strict=True))
                    for j, (m, n) in enumerate(zip(u, v, strict=True))
                    if m != n
                ]
                assert diff == [(frame, port)]
    return pins, seals, pools


def parity(cpu, vm, pools):
    assert a.directed(cpu) == a.directed(vm)
    raw = [material(a.control(name)) for name in a.VECTORS["controls"]]
    for arm in a.ARMS:
        bank = pools[arm]
        wanted = ev.classify(vm, raw, bank["screen"], 1, version=3)
        work = list(zip(raw, wanted, strict=True)) * 17
        serial = [
            ev.scalar_check(cpu, r, bank, {"screen": w}, version=3)["screen"] for r, w in work[:4]
        ]
        assert ev.scalar_batch(cpu, "screen", work, bank, version=3) == serial * 17
        broken = deepcopy(wanted[0])
        broken["A"]["digest"] = "bad"
        rejects(lambda: ev.scalar_batch(cpu, "screen", [(raw[0], broken)], bank, version=3))
    pair = 511
    founders = cpu.founders(SEED, pair, 64)
    assert founders == vm.founders(SEED, pair, 64)

    def run(machine, g, n, banks, size):
        worlds = [
            dict(
                id=pair,
                arm=j,
                programs=banks[j],
                panels=[a.panel(SEED, pair, j, t) for t in range(g, g + n)],
            )
            for j in range(2)
        ]
        return window(machine, SEED, g, worlds, size, version=3)["worlds"]

    initial = [founders, founders]
    expected = run(cpu, 4080, 16, initial, 64)
    assert expected == run(vm, 4080, 16, initial, 64)
    left = run(vm, 4080, 7, initial, 7)
    right = run(vm, 4087, 9, [r["programs"] for r in left], 1)
    for i, row in enumerate(expected):
        assert row["programs"] == right[i]["programs"]
        for k in row.keys() - {"id", "arm", "programs"}:
            assert left[i][k] + right[i][k] == row[k]
    for malformed in ("answer", "key", "price", "schedule"):
        panel = a.panel(SEED, 0, 1, int(malformed == "schedule"))
        if malformed == "answer":
            panel[0]["answers"][0] = 3
        if malformed == "key":
            panel[0]["ports"][0][1] = 1
        if malformed == "price":
            for row in panel[0]["ports"]:
                row[3] = 64
        q = dict(
            action="window",
            seed=SEED,
            base=0,
            rounds=1,
            slice=64,
            channel_version=3,
            worlds=[dict(id=0, arm=1, programs=founders, panels=[panel])],
        )
        reply = subprocess.run(cpu.args, input=canonical(q) + b"\n", capture_output=True)
        assert reply.returncode and reply.stderr


def positive(root, cpu, vm, pins, pools):
    # Artificial archived edit. No founder generation or breeding with controls.
    child = a.control("keyed")
    parent = deepcopy(child)
    parent["main"][16] = ["OUT", 1]
    with closing_archive(root / "synthetic.sqlite") as store:
        store.bind("origins", ["artificial"])
        store.bind("search", {"root": "fixture"})
        for i in range(2):
            for g, p in ((0, parent), (64, child)):
                store.db.execute(
                    "INSERT INTO banks VALUES(?,?,?)", (i, g, zlib.compress(bank_bytes([p] * 64)))
                )
            for g in range(0, 64, 16):
                raw = bytearray(16 * TURN)
                edges = bytearray(range(64)) * 16
                for offset in range(16):
                    r = [0] * 28
                    r[1] = fingerprint(child)
                    r[13], r[14], r[15], r[19] = 32, 7, 0xFFFFFFFF, 2
                    if g + offset == 0:
                        r[13], r[14], r[16], r[19] = 0, 1, 16, 0
                        r[17] = int.from_bytes(encoded(tuple(child["main"][16]))[:4], "little")
                        edges[0] |= 64
                    ROW.pack_into(raw, offset * TURN, *r)
                store.db.execute(
                    "INSERT INTO turns VALUES(?,?,?,?,?,?,?,?)",
                    (i, g, "", "", zlib.compress(raw), edges, b"", ""),
                )
        zl.assess(store, vm, cpu, pins, pools, 2, noop, noop, grouped=True)
        study = al.reduction(store, pins, pools, noop, noop)
        assert (
            study["paired"]["both"] == 1 and study["opaque_origins"] == 1 and not study["milestone"]
        )
        for entry in study["catalog"]:
            lead = entry["leads"][a.PRIMARY]
            assert lead["slot"] == 0 and lead["verified"] and not lead["stretch_C"]
            assert not entry["leads"][a.TERMINAL]["verified"]
            assert a.NEAR not in entry["leads"]
        damaged = deepcopy(store.get("replay", 1)[a.PRIMARY]["probes"])
        damaged["written_key"]["controls"][0]["directions"][0][2]["answer"] = 123
        assert not ae.probe_result(damaged, pools["Opaque"]["diagnostic"])["written_key"][
            "verified"
        ]


@contextmanager
def closing_archive(path):
    store = Archive(path)
    with closing(store.db):
        yield store


def recovery(root, cpu, vm, pins, seals, pools, *, alternate=None):
    path = root / "data/history.sqlite"
    path.parent.mkdir()
    freeze = dict(science=pins)

    def interrupt(stage, done, n):
        if stage == "search" or (stage == "confirmation" and done == 1):
            raise InterruptedError

    with closing_archive(path) as store:
        for k, v in (("pools", pools), ("freeze", freeze), ("schedule", seals)):
            store.bind(k, v)
        try:
            search(store, vm, pins, seals, 1, interrupt, noop, Counter())
        except InterruptedError:
            pass
        assert store.get("restart")["next_generation"] == [16, 0]
    with closing_archive(path) as store, closing_archive(root / "serial.sqlite") as serial:
        if alternate is not None:
            rejects(lambda: search(store, vm, alternate, seals, 1, noop, noop, Counter()))
        search(store, vm, pins, seals, 1, noop, noop, Counter(), workers=2)
        for k in ("pools", "freeze", "schedule"):
            serial.bind(k, store.get(k))
        search(serial, cpu, pins, seals, 2, noop, noop, Counter())
        for table in ("banks", "turns"):
            query = f"SELECT * FROM {table} ORDER BY island,g"
            assert store.db.execute(query).fetchall() == serial.db.execute(query).fetchall()
        zl.assess(serial, vm, cpu, pins, pools, 2, noop, noop, grouped=False)
        original = report.verify_store(serial, freeze, noop, noop)
        try:
            zl.assess(
                store, vm, cpu, pins, pools, 2, interrupt, noop, grouped=True, parallel_screen=True
            )
        except InterruptedError:
            pass
        assert store.get("replay", 0) and store.get("replay", 1) is None
    with closing_archive(path) as store, Engine(vm.exe, vm.preset, vm.backend) as fresh:
        zl.assess(store, fresh, cpu, pins, pools, 2, noop, noop, grouped=True, parallel_screen=True)
        cursor = store.get("cursor")
        if alternate is not None:

            def pause_tally(stage, done, n):
                if stage == "accounting" and 0 < done < n:
                    raise InterruptedError

            try:
                report.verify_store(store, freeze, pause_tally, noop)
            except InterruptedError:
                pass
            else:
                raise AssertionError("accounting did not pause")
            assert store.get("cursor") == cursor and not (root / "summary.sha256").exists()
    if alternate is not None:
        # Resume verification alone, in a new interpreter without a breeding VM.
        subprocess.run(
            [
                sys.executable,
                "-B",
                Path(__file__).with_name("test_accounting.py"),
                path,
                a.cm.key(original),
                a.cm.key(cursor),
                a.cm.key(original["validation"]),
            ],
            check=True,
        )
    with closing_archive(path) as store:
        restored = report.verify_store(store, freeze, noop, noop)
        assert canonical(original) == canonical(restored)
        assert "Opaque" in report.brief(dict(study=restored))
        out = root / "case.json"
        report.artifact(root, dict(freeze=dict(pins=freeze), study=original), 1, a.NEAR, out)
        assert report.replay(out, cpu.exe, selection=pins.get("selection"))["births"] == 64
        if alternate is not None:
            rejects(lambda: report.replay(out, cpu.exe, selection=alternate["selection"]))
        store.db.execute("UPDATE cache SET result=x'00' WHERE pool='Opaque.screen'")
        rejects(lambda: report.verify_store(store, freeze, noop, noop))
        return a.cm.key(original)


def main(exe, backend):
    pins, seals, pools = recipe()
    with TemporaryDirectory() as d:
        root = Path(d)
        preset = root / "preset.json"
        config = read(ROOT / "configs/empty-laptop.json")
        config["physical"]["batch_cap"] = 2
        save(preset, config)
        with Engine(exe, preset, "reference") as cpu, Engine(exe, preset, backend) as vm:
            parity(cpu, vm, pools)
            positive(root, cpu, vm, pins, pools)
            print(a.TITLE, backend, recovery(root, cpu, vm, pins, seals, pools))


if __name__ == "__main__":
    main(*sys.argv[1:])
