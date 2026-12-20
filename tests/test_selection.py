"""Checkpoint 29.1 — Algorithm Discovery. Independent selection oracle on engineering keys."""

from fractions import Fraction
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import association as a
from association_cycle import readers
import association_selection as seq
from association_lineage import accounting
from checkpoint5_summary import canonical, read, save, sha
from dictionary_cases import Stream
from dictionary_engine import Engine, ROOT, program
from discovery_store import window
from opportunity import rows
import selection_metrics as metrics
from test_association import closing_archive, recovery
from test_discovery import noop, rejects

SEED = a.SEEDS["engineering"]
RATE, TOTAL = seq.POLICIES


def verify(bank, panel, g, rule):
    answers = [y for t in panel for y in t["answers"] if y is not None]
    P, Z = 48 - answers.count(0), answers.count(0)
    assert len(answers) == 48 and P and Z

    def order(slot):
        p, z, n, cost, size, priority = bank[slot][2:8]
        covered = bool(p and z)
        first = {None: min(p, z), RATE: min(Fraction(p, P), Fraction(z, Z)), TOTAL: p + z}[rule]
        return (
            -first,
            -p - z,
            -n,
            not covered,
            cost if covered else 0,
            size if covered else 0,
            priority,
        )

    assert sorted(r[7] for r in bank) == list(range(64))
    assert bank[0][10] == min(range(64), key=order)
    for slot, r in enumerate(bank[1:], 1):
        rng = Stream(SEED, 0, g, slot, 3)
        draw = [rng.uniform(64) for _ in range(4)]
        assert list(r[11:13]) == draw[:2] and r[27] == draw[2] + 64 * draw[3] + 4096 * min(
            draw[:2], key=order
        )
        assert r[10] == min(draw, key=order)


def directed(cpu, vm):
    retained, *rivals = [v["program"] for v in readers(metrics.BASE)]
    zero = program(["OUT", 0])
    expensive = program(["IMM", 1, 0], ["OUT", 0])
    fault = program(["IMM", 1, 16], ["LD", 0, 1])
    partial = program(
        ["IN", 0, 1], ["LD", 2, 7], ["IN", 3, 2], ["ST", 7, 3], ["JNZ", 0, 6], ["OUT", 2], ["END"]
    )
    # Only emit for key zero on a panel with exactly nine nonzero and three zero hits.
    fixtures = [
        (1, 0, [retained, rivals[0]] * 32),
        (1, 1, [retained, rivals[0], zero, fault] * 16),
        (1, 25, [retained, rivals[0], zero, fault] * 16),
        (0, 20, [partial, zero] * 32),
        (0, 2, [expensive, zero] * 32),
    ]
    for arm, g, programs in fixtures:
        panel = a.panel(SEED, 0, arm, g)
        world = dict(id=0, arm=arm, panels=[panel], programs=programs)
        for rule in (None, RATE, TOTAL):

            def turn(engine):
                return window(engine, SEED, g, [world], version=3, selection=rule)["worlds"][0]

            result = turn(cpu)
            assert result == turn(vm)
            bank = rows(result["history"], 0)
            verify(bank, panel, g, rule)
            winner = bank[0][10]
            if g == 0:
                assert bank[0][2:5] == (36, 10, 12) and bank[1][2:5] == (29, 11, 12)
                assert winner % 2 == int(rule is None)
            if g % 2:
                assert bank[3][4] == 0 and result["opaque_faults"] == 16 * 12
                assert bank[2][2] == 0 and bank[2][3] in (19, 20)
            if g == 20:
                assert bank[0][2:5] == (9, 3, 12) and bank[1][2:5] == (0, 12, 12)
                assert winner % 2 == 0 and bank[0][5] > bank[1][5]
            if g == 2:
                assert bank[0][5] > bank[1][5] and bank[winner][7] == 0


def tally(root):
    with closing_archive(root / "charges.sqlite") as store:
        blob = zlib.compress(
            canonical(
                {
                    "A": {
                        k: 0
                        for k in (
                            "traces",
                            "complete",
                            "present",
                            "absent",
                            "touches",
                            "work",
                            "bill",
                        )
                    }
                }
            )
        )

        def row(i):
            raw = str(i).encode()
            pool = "Opaque.screen"
            return pool, str(i), raw, blob, sha(pool.encode() + raw + blob)

        store.db.executemany("INSERT INTO cache VALUES (?,?,?,?,?)", (row(i) for i in range(4097)))
        pulses = []

        def progress(stage, done, n):
            assert stage == "accounting" and n == 4097
            pulses.append(done)

        assert accounting(store, progress, noop)["Opaque"]["screen"]["unique"] == 4097
        assert pulses == [0, 4096, 4097]
        store.db.execute("UPDATE cache SET proof='damaged' WHERE h='4096'")
        pulses.clear()
        rejects(lambda: accounting(store, progress, noop))
        assert pulses[0] == 0 and pulses[-1] < 4097


def comparisons():
    base = seq.baseline()
    assert base["rows"][377][2:6] == [1984, 0, None, 0]
    for arm, expected in zip(a.ARMS, (337, 339), strict=True):
        summary, _ = metrics.summarize(base, arm)
        assert summary["no_nonzero"] == expected and summary["screen"]["ABF"]["never"] == 512
        assert (
            summary["false_hits"]
            == metrics.BASE["arms"][arm]["terminal_confirmation"]["false_hits"]
        )
    for m in seq.MEMBERS:
        pins = dict(
            metrics.BASE["pins"]["science"], title=seq.TITLE, design=m.KEY, selection=m.selection
        )
        m.validate(pins)
        rejects(lambda: m.validate(dict(pins, schedules="changed")))
        rejects(lambda: m.validate_origins(pins, ["other"]))
    f = metrics.observations([[(0, 0)], [(3, 3), (4, 4)], [(1, 1)]])
    assert f == {"A": [64, 1], "AB": [64, 0], "ABF": [None, 0]}
    yes = [64, 1, 64, 1, 64, 1, 1, 1, 1, 22, 24, 1, 0]
    no = [None, 0, None, 0, None, 0, 0, 0, 0, 0, 24, 0, 2]

    def group(rows):
        return dict(rows=rows, origins_sha256="test", effort={k: {} for k in a.ARMS})

    groups = {RATE: group([yes, no, no, no]), TOTAL: group([no, yes, no, no])}
    x = metrics.comparison(groups)
    assert x["Opaque"]["contrasts"][0]["outcomes"]["verified"] == dict(
        gained=1, lost=0, both=0, neither=1
    )
    assert x["Addressed"]["contrasts"][0]["outcomes"]["verified"]["lost"] == 1
    groups[TOTAL]["origins_sha256"] = "wrong"
    rejects(lambda: metrics.comparison(groups))


def main(exe, backend):
    assert seq.d.destination("engineering", "desktop", seq).name == "cp29-1-d-v1-engineering"
    assert all(seq.d.grouped_confirmation(m) for m in seq.MEMBERS)
    comparisons()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        tally(root)
        cfg = read(ROOT / "configs/empty-laptop.json")
        cfg["physical"]["batch_cap"] = 2
        preset = root / "preset.json"
        save(preset, cfg)
        with Engine(exe, preset, "reference") as cpu, Engine(exe, preset, backend) as vm:
            directed(cpu, vm)
            designs = [member.resolve(True, 1, 64, noop) for member in seq.MEMBERS]
            assert designs[0][1:] == designs[1][1:]
            for j, (pins, seals, pools) in enumerate(designs):
                folder = root / pins["selection"]
                folder.mkdir()
                value = recovery(folder, cpu, vm, pins, seals, pools, alternate=designs[1 - j][0])
                print(seq.TITLE, backend, pins["selection"], value)


if __name__ == "__main__":
    main(*sys.argv[1:])
