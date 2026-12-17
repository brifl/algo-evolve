"""Small, synthetic receipt stream. No scored populations or selection."""

from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from struct import pack
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from access_archive import Q0, direct_edge, fixtures, profile, weight
from checkpoint13 import SCHEDULES, TIMES, contrasts, summarize
from dictionary_engine import Engine, ROOT
from memory_cost import COST
from opportunity import ROW, STATE, fingerprint, founders
from replacement_plan import material


def archive(start, p):
    # At g0 slot 62 rejects a deletion in a two-row definition, and slot 63
    # deletes an entire definition. Change main at g1 and restore at g2.
    short = deepcopy(p)
    del short["definitions"]["3"]
    changed = deepcopy(short)
    changed["main"][0][-1] = 2
    history, ledger = bytearray(), bytearray()
    for g in range(16):
        before = p if not g else changed if g == 2 else short
        after = changed if g == 1 else short
        for s in range(64):
            parent = s
            current = before if s == 63 else p if s == 62 and g else start
            child = after if s == 63 else p if s == 62 else current
            kind, body, row, port, status = (0, 0xFFFFFFFF, 0, 0, 1)
            if s == 0:
                kind, status = 7, 2
            if g == 0 and s == 62:
                parent, kind, body, status = 63, 3, 0, 4
            if s == 63 and g == 0:
                kind, body, status = 6, 3, 0
            if s == 63 and g in (1, 2):
                kind, row, port, status = 1, 262, after["main"][0][2], 0
            same_main = not (s == 63 and g in (1, 2))
            r = [0] * 28
            r[0], r[6] = fingerprint(current), len(material(current))
            if g < 15:
                r[1], r[10] = fingerprint(child), parent
                r[13:20] = [32 if status else 0, kind, body, 0, row, port, status]
            history.extend(ROW.pack(*r))
            ledger.extend(COST.pack(*([0] * 13), int(g < 15 and same_main)))
        history.extend(STATE.pack(1 << 62, 3 << 62, 0, 0, 0, 0, 0, 0))
        ledger.extend(pack("<Q", (3 if not g else 1) << 62))
    return dict(
        history=history.hex(),
        ledger=ledger.hex(),
        final=dict(
            g=15,
            slot=63,
            program=short,
            prior=changed,
            edits=[dict(g=1, slot=63, program=short), dict(g=2, slot=63, program=changed)],
        ),
    )


def run(exe):
    bank = founders()
    start, p = bank["14/start"], bank["14/consumer_only"]
    rec = archive(start, p)
    preset = ROOT / "configs/empty-desktop.json"
    with Engine(exe, preset, "reference") as engine:
        fixtures(engine, p)
        assert profile(engine, p, True) == (5, 35, 11, 5, 10, 100)
        assert profile(engine, dict(p, definitions={}), True) == (4, 20, 10, 0, 0, 0)
        result = engine.request("replay_edits", record=rec, start=start, marked=p)
        restored = engine.request("replay_edits", record=rec, start=start, marked=p, final_bank=True)
        expected = [start] * 62 + [p, rec["final"]["program"]]
        assert "parents" not in restored
        assert list(map(material, restored["bank"])) == list(map(material, expected))
        assert result["rejected"] == 1 and result["verified_materials"] == 4
        parents = [x[:3] for x in result["parents"]]
        assert len(parents) == 17
        assert parents[:4] == [[0, 62, True], [0, 63, True], [1, 62, True], [1, 63, False]]
        assert parents[4:] == [[g, 62, True] for g in range(2, 15)]
    for field in ("ledger", "history", "prior"):
        bad = deepcopy(rec)
        if field == "prior":
            bad["final"]["prior"] = start
        else:
            offset = 0 if field == "history" else -1
            raw = bytearray.fromhex(bad[field])
            raw[offset] ^= 1
            bad[field] = raw.hex()
        try:
            with Engine(exe, preset, "reference") as engine:
                engine.request("replay_edits", record=bad, start=start, marked=p)
        except ValueError as error:
            assert "backend stopped" in str(error)
        else:
            raise AssertionError("accepted corrupt " + field)


def stats():
    base = (5, 35, 11)
    alt = (5, 30, 11)
    assert weight(*alt) == Fraction(1, 30800)
    v = summarize(
        [(0, 1, True, base, "payload"), (1, 1, False, alt, "operation"), (1, 3, True, base, "")]
    )
    assert v["C"] == 2 and v["opening_C"] == 1 and v["changed_C"] == 1 and v["exact_C"] == 1
    assert v["after_operation_C"] == 1 and v["after_either_C"] == v["after_payload_C"] == 2
    assert v["S0"] == 2 * Q0 and v["library"] == weight(*alt) - Q0
    rows = {(t, s): summarize([]) for t in TIMES for s in SCHEDULES}
    rows["early", "WW"] = v
    assert contrasts(rows)["FF-WW"]["S"] == v["S"]
    r = [0] * 28
    r[14:20] = [2, 0xFFFFFFFF, 9, 1030, 0, 0]
    assert direct_edge(r) == "operation"
    r[18] = 2
    assert direct_edge(r) == "payload"
    r[16] = 7
    assert not direct_edge(r)
    for g, d in ((15, 4), (3, 0)):
        try:
            summarize([(g, d, True, base, "")])
        except ValueError:
            continue
        raise AssertionError("accepted invalid proposal")


if __name__ == "__main__":
    stats()
    run(sys.argv[1])
