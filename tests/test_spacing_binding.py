"""Checkpoint 28 — Controlled Research. Post hoc transcription and local edit checks."""

from collections import Counter
from contextlib import closing
from copy import deepcopy
from itertools import product
from pathlib import Path
from struct import unpack
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import read
from dictionary_engine import Engine, ROOT, order
from discovery_store import Archive, bank_bytes, pack, window
from opportunity import ROW, fingerprint, rows
from replacement_plan import encoded, material
import reread_edits as edits
import spacing_ancestry as a
import spacing_contest as contest
from test_discovery import rejects
import zero_eval as ze
from zero_loss_results import batch

DATA = read(ROOT / "docs/results/checkpoint-28/operator.json")
OPS = ("ADD", "MUL", "SLT")


def apply(vm, p, event):
    """Check a transcribed structural edit with the VM. These records are synthetic."""
    birth, kind, *args = event
    r = [0] * 28
    r[14], r[15] = edits.KINDS.index(kind), 0xFFFFFFFF
    if kind == "drop":
        r[15] = args[0]
        out = deepcopy(p)
        del out["definitions"][str(r[15])]
    elif kind == "insert":
        key, pos, row = args
        if key != "main":
            r[15] = int(key)
        r[16] = pos
        r[17], r[18] = unpack("<II", encoded(tuple(row)))
        out = edits.splice(p, key, pos, 0, [row])
    else:
        pos, key = args
        r[16] = pos
        if kind == "inline":
            op, callee, *actual = p["main"][pos]
            assert (op, callee) == ("CALL", key)
            rows = [[op, *(actual[i] for i in regs)] for op, *regs in p["definitions"][str(key)]]
            out = edits.splice(p, "main", pos, 1, rows)
        else:
            assert kind == "factor"
            rows = p["main"][pos:pos+2]
            assert all(row[0] in (*OPS, "LD", "ST") for row in rows)
            regs = list(dict.fromkeys(v for row in rows for v in row[1:]))
            actual = regs + [regs[0]] * (4 - len(regs))
            out = edits.splice(p, "main", pos, 2, [["CALL", key, *actual]])
            out["definitions"][str(key)] = [[op, *(regs.index(v) for v in values)]
                                            for op, *values in rows]
    r[1] = fingerprint(out)
    assert vm.request("replay_path", founder=p, records=ROW.pack(*r).hex())["program"] == out, birth
    return out


def pairs(vm, p, panel):
    trials = ze.detailed(vm, p, panel)
    ok = [ze.correct(t, c) for t, c in zip(trials, panel, strict=True)]
    passed = {(panel[j]["ports"][0][1], panel[j]["ports"][1][1])
              for j in range(0, len(panel), 2) if ok[j] and ok[j+1]}
    return passed, trials


def path(vm, panel):
    p = a.ANCHOR["prior"]
    programs = {a.START: p}
    events = DATA["events"]
    assert len(events) == DATA["changes"] and [e[0] for e in events] == sorted(set(e[0] for e in events))
    for event in events:
        p = apply(vm, p, event)
        programs[event[0]] = p
    assert p == a.ANCHOR["nominee"]
    assert len(set(map(material, programs.values()))) == DATA["distinct"]
    assert Counter(e[1] for e in events) == dict(inline=11, factor=10, drop=11, insert=3)
    expected, prior, cache = 0, None, {}
    changes = {birth: n for birth, _, _, n in DATA["score_changes"]}
    for g, program in programs.items():
        raw = material(program)
        if raw not in cache:
            cache[raw] = pairs(vm, program, panel)
        passed, trials = cache[raw]
        expected = changes.get(g, expected)
        assert len(passed) == expected, g
        if g not in changes:
            assert trials == prior, g
        prior = trials
    return programs


def rebind(p, reg):
    out = deepcopy(p)
    call = out["main"][3]
    assert call == ["CALL", 0, 1, 0, 4, 1]
    call[-1] = reg
    return out


def census(vm, panel, parent, flat):
    # Condition on one arithmetic insertion immediately after the store.
    key, pos, n = ("main", 5, 8) if flat else ("0", 2, 4)
    candidates = [(op, edits.splice(parent, key, pos, 0, [[op, *regs]]))
                  for op in OPS for regs in product(range(n), repeat=3)]
    total = len(candidates)
    for j in range(0, len(panel), 16):
        part = panel[j:j+16]
        rows = batch(vm, [p for _, p in candidates], part)
        candidates = [c for c, row in zip(candidates, rows, strict=True)
                      if all(ze.correct(t, trace) for t, trace in zip(row["trials"], part, strict=True))]
        if not candidates:
            break
    counts = Counter(op for op, _ in candidates)
    return [counts[op] for op in OPS], total


def rank_comparison(vm, ps, terminal):
    ids = [2916, 2917, 2925, 2927, 2928, 2943, 4096]
    bank = [ps[g] for g in ids[:-1]] + [terminal]
    wins = Counter()
    for g in range(a.START, a.END):
        cases = a.z.panel(a.z.SEEDS["search"], 153, 1, g)
        scored = batch(vm, bank, cases)
        ranks = [order(row, deferred=True) for row in scored]
        for i, birth in enumerate(ids[1:]):
            if birth == 2927:
                assert ranks[i+1][:-1] == ranks[i][:-1] and ranks[i+1][-1] - ranks[i][-1] == 12
            assert ranks[i+1] != ranks[i]
            wins[birth] += ranks[i+1] < ranks[i]
            if birth == g:
                print(f"Panel {g}: {scored[i]['rank']} -> {scored[i+1]['rank']}")
    assert wins == {2917: 64, 2925: 46, 2927: 0, 2928: 63, 2943: 64, 4096: 64}
    print("Adjacent variants winning per 64 training panels", dict(wins))


def archive_check(vm, ps):
    # Engineering key, known parent. Assemble a 16-turn SQLite window with a known ancestry.
    seed = a.z.SEEDS["engineering"]
    other = a.z.SEEDS["search"]
    start = [ps[2927]] * 64
    cases = [a.z.panel(seed, 153, 1, g) for g in range(contest.FIRST, contest.G + 1)]
    w = dict(id=153, arm=1, programs=start, panels=cases)
    result = window(vm, seed, contest.FIRST, [w], version=2, spacing=True)["worlds"][0]
    rec = rows(result["history"], 15)
    assert len(contest.verify(rec, contest.G, seed, 153)) == 63
    rejects(lambda: contest.verify(rec, contest.G, other, 153))
    with TemporaryDirectory() as temp:
        path = Path(temp) / "fixture.sqlite"
        db = Archive(path)
        record, bank = pack(307, contest.FIRST, bank_bytes(start), result.copy())
        with closing(db.db), db.db:
            db.record(record, bank)
        parent = rec[59][10]
        slots = bytes(contest.EVENT) + bytes([parent, 59])
        previous = rows(result["history"], 14)[parent]
        history = (bytes(ROW.size * (contest.EVENT - 1))
                   + ROW.pack(*previous) + ROW.pack(*rec[59]))
        package = dict(choice=dict(slots=slots.hex()), records=history.hex())
        db = Archive(path, readonly=True)
        with closing(db.db):
            r = contest.snapshot(db, package, seed=seed)
            assert r["parent"] == parent and 59 in r["winners"]
            assert "nonelite" in contest.brief(r)
            package["records"] = bytes(len(history)).hex()
            rejects(lambda: contest.snapshot(db, package, seed=seed))


def matched_draw(vm, ps, panel):
    # All 64 potential parents are the same. This isolates mutation from selection.
    seed, g = a.z.SEEDS["search"], 2927
    cases = [a.z.panel(seed, 153, 1, g)]
    for p, expected in ((ps[g], 240), (rebind(ps[g], 4), 16), (ps[2925], 0)):
        w = dict(id=153, arm=1, programs=[p] * 64, panels=cases)
        result = window(vm, seed, g, [w], version=2, spacing=True)["worlds"][0]
        kids = result["programs"]
        if expected == 240:
            assert [i for i, k in enumerate(kids) if k == ps[2928]] == [59]
        rec = rows(result["history"], 0)
        assert contest.verify(rec, g, seed, 153)[59] == (36, 33, 25, 26)
        r = rec[59]
        assert (*r[11:13], r[27] & 63, r[27] >> 6 & 63) == (36, 33, 25, 26)
        if expected:
            assert r[14:17] == (2, 0, 2) and kids[59]["definitions"]["0"][-1] == ["MUL", 3, 1, 3]
        else:
            assert r[14:17] == (3, 0xFFFFFFFF, 2) and p["main"][2] == ["LD", 7, 0]
        assert len(pairs(vm, kids[59], panel)[0]) == expected


def main(exe):
    panel = a.panel()
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as vm:
        ps = path(vm, panel)
        flat, parent, child = ps[2925], ps[2927], ps[2928]
        assert pairs(vm, flat, panel)[0] == {(x, 0) for x in range(1, 16)} | {(0, 1)}
        assert (len(material(flat)), len(material(parent))) == (76, 88)
        before = pairs(vm, parent, panel)[1]
        assert vm.request("sites", program=parent) == vm.request("sites", program=rebind(parent, 4))
        totals = []
        for reg in range(8):
            alternate = rebind(parent, reg)
            assert pairs(vm, alternate, panel)[1] == before
            passed = len(pairs(vm, rebind(child, reg), panel)[0])
            counts, size = census(vm, panel, alternate, False)
            totals.append((passed, counts))
            print(f"Fourth = R{reg}: recorded MUL {passed}/240, ADD/MUL/SLT {counts} of {size}")
        assert totals == [
            (16, [4, 4, 0]), (240, [4, 8, 0]), (16, [4, 2, 0]), (16, [4, 2, 0]),
            (16, [4, 2, 0]), (16, [4, 2, 0]), (16, [4, 2, 0]), (0, [2, 2, 0]),
        ]
        counts, size = census(vm, panel, flat, True)
        assert counts == [10, 2, 0] and size == 1536
        print(f"Flat ADD/MUL/SLT {counts} of {size}")
        terminal = DATA["terminal"]["307"]["program"]
        assert len(pairs(vm, terminal, panel)[0]) == 240
        assert DATA["terminal"]["699"]["program"] == next(
            e["nominee"] for e in read(ROOT / "docs/fixtures/spacing-paths-v1.json")["examples"]
            if e["island"] == 699)
        short = deepcopy(ps[2917])
        assert short["main"][-1] == ["ST", 1, 7]
        short["main"][-1][1] = 0
        assert short == terminal
        rank_comparison(vm, ps, terminal)
        matched_draw(vm, ps, panel)
        archive_check(vm, ps)
        print(a.TITLE, "binding reference PASS")


if __name__ == "__main__":
    main(sys.argv[1])
