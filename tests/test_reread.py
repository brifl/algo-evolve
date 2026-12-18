"""Engineering cases only. Trace identities, verify inverses and isolate destructive reads."""

from contextlib import closing
from copy import deepcopy
from pathlib import Path
from struct import unpack
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import channel_memory as cm
from checkpoint5_summary import sha
from dictionary_engine import Engine
import discovery_eval as ev
from discovery_store import Archive
from opportunity import ROW, fingerprint
from replacement_plan import encoded, material
import reread as run
import reread_cases as cases
import reread_edits as edits


def reject(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("accepted invalid evidence")


def change(pos, kind="replace", field=None):
    return dict(kind=kind, pos=pos, body="main", field=field)


def program(*rows):
    return dict(main=list(rows), definitions={})


def mapping():
    parent = program(["IN", 0, 0], ["JNZ", 0, 3], ["OUT", 1])
    child = edits.splice(parent, "main", 1, 1, [["JNZ", 0, 2]])
    shifted = edits.splice(child, "main", 0, 0, [["IMM", 4, 0]])
    other = edits.splice(shifted, "main", 2, 1, [["JNZ", 4, 3]])
    programs = [parent, child, shifted, other]
    actions = [None, change(1, field=1), change(0, "insert"), change(2, field=0)]
    plan = edits.endpoint(programs, actions, 1)
    assert plan["pos"] == 2 and plan["reverted"]["main"][2] == ["JNZ", 4, 4]
    edits.variants(other, plan, "main")
    broken = deepcopy(plan)
    broken["removed"][0][1] = 7
    reject(lambda: edits.variants(other, broken, "main"))
    reject(lambda: edits.exact_gain(parent, child, change(0)))
    assert edits.endpoint(programs, [*actions[:-1], change(2)], 1)["status"] == "overwritten"
    overwritten = edits.splice(child, "main", 1, 1, [["JNZ", 0, 3]])
    assert (
        edits.endpoint(
            [parent, child, overwritten, child], [None, actions[1], actions[1], actions[1]], 1
        )["status"]
        == "overwritten"
    )
    lost = edits.splice(child, "main", 1, 1, [])
    assert (
        edits.endpoint([parent, child, lost], [None, actions[1], change(1, "delete")], 1)["status"]
        == "deleted"
    )
    assert (
        edits.endpoint(
            [parent, child, edits.splice(child, "main", 2, 1, [])],
            [None, actions[1], change(2, "delete")],
            1,
        )["status"]
        == "deleted_jump_target"
    )

    # Undo an insertion across a shift. Recover the exact jump to the end.
    later = edits.splice(shifted, "main", 2, 0, [["IN", 2, 0]])
    proposal = edits.endpoint(
        [child, shifted, later], [None, change(0, "insert"), change(2, "insert")], 1
    )
    assert proposal["reverted"] == edits.splice(child, "main", 1, 0, [["IN", 2, 0]])
    jump = program(["JNZ", 1, 1], ["OUT", 1], ["END"])
    deleted = edits.splice(jump, "main", 1, 1, [])
    proposal = edits.endpoint([jump, deleted], [None, change(1, "delete")], 1)
    assert proposal["reverted"] == jump
    assert (
        edits.endpoint([jump, deleted, jump], [None, change(1, "delete"), change(1, "insert")], 1)[
            "status"
        ]
        == "ambiguous_gap"
    )
    short = program(["END"])
    assert (
        edits.endpoint(
            [short, program(["END"], ["OUT", 2]), program(["OUT", 2])],
            [None, change(1, "insert"), change(0, "delete")],
            1,
        )["status"]
        == "structurally_invalid"
    )
    assert edits.operand(["CALL", 0, 1, 2, 3, 4], 4) == 1
    assert edits.operand(["CALL", 0, 1, 2, 3, 4], 3) == 5
    factor = program(["CALL", 0, 1, 0, 1, 1], ["END"])
    factor["definitions"]["0"] = [["LD", 0, 1], ["ST", 1, 0]]
    assert (
        edits.endpoint(
            [program(["LD", 1, 0], ["ST", 0, 1], ["END"]), factor], [None, change(0, "factor")], 1
        )["status"]
        == "structural_factor"
    )


def trajectory():
    h, selected = run.select([0, 2, 1, 3, 0, 7])
    assert h["B"] == dict(first=1, gains=[1, 3, 5], losses=[2, 4], recoveries=[3, 5])
    assert h["AB"]["first"] == 3 and h["ABC"]["first"] == 5
    assert selected == [("primary", 1), ("secondary", 5)]
    assert run.select([2, 0, 7])[1] == [("secondary", 2)]
    assert run.select([7])[1] == []
    assert run.select([1, 7])[1] == [("primary", 1)]
    assert cases.classify(dict(simultaneous=True), True, None) == "simultaneous"


def package(parent, child, anchor):
    records = bytearray()
    for j in range(128):
        row = [0] * 28
        row[10] = 1
        row[15] = 0xFFFFFFFF
        p = child if j < 64 else anchor
        row[1] = fingerprint(p)
        if j in (0, 64):
            k = 5 if not j else 0
            row[14], row[16] = 1, k
            row[17:19] = unpack("<II", encoded(tuple(p["main"][k])))
        else:
            row[13], row[19] = 32, 1
        records.extend(ROW.pack(*row))
    return dict(
        founder=parent,
        program=anchor,
        choice=dict(slots="01" * 129, edits=2, origin=1, bits=[1, 3, 7]),
        records=records.hex(),
        evidence=dict(
            records_sha256=sha(records),
            edges=128,
            samples=[sha(material(p)) for p in (parent, child, anchor)],
        ),
    )


def diagnostic(cpu):
    pools, _ = cm.assessment(True, set())
    parent = program(
        ["IMM", 3, 0],
        ["IN", 1, 0],
        ["JNZ", 1, 7],
        ["LD", 2, 3],
        ["OUT", 2],
        ["ST", 3, 1],
        ["END"],
        ["IN", 2, 2],
        ["ST", 3, 2],
    )
    gain = edits.splice(parent, "main", 5, 1, [["END"]])
    anchor = edits.splice(gain, "main", 0, 1, [["IN", 3, 1]])
    p = package(parent, gain, anchor)
    p["origin"] = "synthetic"
    p["pools"] = pools
    with TemporaryDirectory() as tmp:
        archive = Archive(Path(tmp) / "fixture.sqlite")
        with closing(archive.db):
            ev.lookup(archive, "screen", [material(v) for v in (parent, gain, anchor)], cpu, pools)
            stats = dict(archived=0, evaluated=0, charges={})
            branch, path = run.branch(archive, cpu, p, {}, "fixture", {}, stats)
            assert stats["archived"] == 3 and path["bits"][::64] == [1, 3, 7]
            missing = program(["END"])
            assert run.cached_screen(
                archive, cpu, [anchor, missing, missing], pools["screen"], {}, stats
            ) == [7, 0, 0]
            assert (
                stats["evaluated"] == 1
                and archive.db.execute("SELECT COUNT(*) FROM cache").fetchone()[0] == 3
            )
    (event,) = branch["events"]
    assert event["birth"] == 1 and event["mapping"]["pos"] == 5 and event["parent_A"]
    bad = deepcopy(p)
    bad["choice"]["slots"] = "02" + bad["choice"]["slots"][2:]
    reject(lambda: edits.reconstruct(cpu, bad))
    tests = cases.panels(pools["confirmation"])
    assert len(tests["repeated"]) == len(tests["overwritten"]) == 192
    for a, b in zip(tests["repeated"], tests["overwritten"], strict=True):
        assert a["wallet"] == b["wallet"] and a["answers"][5:] == b["answers"][5:]
        assert [
            (i, j)
            for i, row in enumerate(a["ports"])
            for j, v in enumerate(row)
            if v != b["ports"][i][j]
        ] == [(3, 1)]
    programs = dict(parent=parent, gain=gain, **edits.variants(anchor, event["mapping"], "main"))
    obs = {
        k: cases.evaluate(cpu, v, pools["confirmation"] if k in ("parent", "gain") else tests)
        for k, v in programs.items()
    }
    report = cases.reduce_event(event, programs, obs, tests)
    assert report["classification"] == "specific_reuse"
    d = report["variants"]["reverted"]["paired"]
    assert d["selective"] == d["forward"] == 192 and d["reverse"] == 0
    reverse = deepcopy(report["variants"]["reverted"])
    reverse["paired"]["reverse"] = 1
    assert cases.classify(event, True, reverse) == "B_C_loss_without_specificity"
    assert cases.classify(event, False, reverse) == "unconfirmed_transition"
    broad = edits.splice(anchor, "main", 4, 1, [["OUT", 1]])
    programs["reverted"] = broad
    obs["reverted"] = cases.evaluate(cpu, broad, tests)
    assert cases.reduce_event(event, programs, obs, tests)["classification"] == "broad_A_regression"
    obs["restored"]["A"][0]["bill"] += 1
    reject(lambda: cases.reduce_event(event, programs, obs, tests))


if __name__ == "__main__":
    run.configuration()
    mapping()
    trajectory()
    with Engine(sys.argv[1], run.PRESET, "reference") as cpu:
        diagnostic(cpu)
    print(run.TITLE, "fixtures passed")
