"""Engineering keys only. Exercise the same entry point as the detached job."""

from fractions import Fraction
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from checkpoint5_summary import canonical, sha
from checkpoint10 import passed
from dictionary_engine import Engine, ROOT
from opportunity import (
    ENGINEERING,
    audit,
    contestants,
    fingerprint,
    founders,
    fresh,
    inherit,
    rows,
    worlds,
)

exe, backend = sys.argv[1:]
preset = ROOT / "configs/empty-desktop.json"
seed = ENGINEERING
bank = founders()
ws = list(worlds(bank, seed, 0))
pairs = contestants(seed, 0)


def enumerate_stopping():
    # At most two rounds of two draws. H hits, C continues the line, X loses it.
    totals = [0, 0]
    for draws in product("HCX", repeat=4):
        counts, events = [0] * 4, []
        mark = family = {1}
        for g in range(2):
            edges = [(0, True, False)] + [(1, c == "C", c == "H") for c in draws[g * 2 : g * 2 + 2]]
            mark, family = inherit(mark, family, counts, events, g, edges)
            if not mark:
                break
            mark = family = {1}
        totals[0] += counts[1]
        totals[1] += int(bool(counts[2]))
        if draws[:2] == ("H", "H"):
            assert counts == [0, 1, 2, 0] and events[0] == [0, 1, "direct"]
    assert Fraction(totals[0], 3) == totals[1] == 60
    counts, events = [0] * 4, []
    mark, family = inherit({1}, {1}, counts, events, 0, [(1, True, False), (1, False, False)])
    assert mark == {0} and family == {0, 1}
    mark, family = inherit(mark, family, counts, events, 1, [(1, True, False), (1, False, True)])
    assert not mark and counts == [0, 1, 0, 1]


def run(engine, batch, begin=0, end=16, slice=64):
    return engine.request("contest", worlds=batch, begin=begin, end=end, seed=seed, slice=slice)[
        "worlds"
    ]


def scripted(engine):
    # Use the ordinary single-generation interpreter to select a scripted test
    # target for each provenance. Changing the observer must leave births alone.
    w = ws[8]
    p = [w["start"]] * 63 + [w["marked"]]
    trial = dict(id=0, programs=p, panel=w["panels"][0])
    data = engine.evaluate([trial], policy="P", breed=True, seed=seed)["worlds"][0]
    normal = run(engine, [w], end=1)[0]
    for direct in (True, False):
        chosen = next(
            i
            for i, r in enumerate(data)
            if i
            and (r["child"]["receipt"]["parent"] == 63) == direct
            and r["child"]["receipt"]["result"] == "APPLIED"
            and r["child"]["sha256"] != data[r["child"]["receipt"]["parent"]]["sha256"]
        )
        child = data[chosen]["child"]
        modified = dict(w, target=fingerprint(child["material"]), target_sha256=child["sha256"])
        out = run(engine, [modified])[0]
        result = audit(modified, out, pairs)
        assert [0, chosen, "direct" if direct else "other"] in result["events"]
        for a, b in zip(
            rows(bytes.fromhex(normal["history"]), 0), rows(bytes.fromhex(out["history"]), 0)
        ):
            assert a[:13] == b[:13] and a[14:] == b[14:] and (a[13] ^ b[13]) in (0, 64)


enumerate_stopping()
cases = [ws[i] for i in (8, 9, 11, 20)]
with Engine(exe, preset, "reference") as cpu:
    original = run(cpu, cases)
with Engine(exe, preset, backend) as engine:
    for p in bank.values():
        assert engine.request("fingerprint", program=p) == fingerprint(p)
    assert original == run(engine, cases[:2]) + run(engine, cases[2:])
    first = run(engine, cases[:2], end=8, slice=7) + run(engine, cases[2:], end=8, slice=7)
    scripted(engine)
    for i in range(0, 128, 16):
        panel = fresh(seed)[i : i + 16]
        w = dict(id=0, programs=[bank["14/pair"], bank["56/pair"]], panel=panel)
        for r in engine.evaluate([w], policy="P")["worlds"][0]:
            assert all(
                passed(t, c)
                for t, c in zip(r["trials"], panel)
                if c["group"] not in ("delete", "second")
            )
with Engine(exe, preset, backend) as engine:
    stats = []
    for w, checkpoint, full in zip(cases, first, original, strict=True):
        replay = run(engine, [dict(w, **checkpoint)], begin=8, slice=3)[0]
        assert replay == full
        stats.append(audit(w, replay, pairs))
    assert stats[1]["neutral"] == stats[2]["neutral"]
    assert any(not s["curve"][-1] for s in stats)
    assert min(sum(s[k] for s in stats) for k in ("copies", "rejected")) > 0
    for index in (0, 3):
        r = rows(bytes.fromhex(original[index]["history"]), 0)
        from opportunity import rank

        winners = [min((i, j), key=lambda s: rank(r[s])) for i, j in product(range(64), repeat=2)]
        assert winners.count(63) == (127 if index == 0 else 1)
        assert sum(i == 63 for i, j in product(range(64), repeat=2)) == 64
try:
    with Engine(exe, preset, backend) as engine:
        corrupt = dict(cases[0], **first[0])
        corrupt["digest"] = sha(canonical("corrupt"))
        run(engine, [corrupt], begin=8)
except ValueError as e:
    assert "backend stopped" in str(e)
else:
    raise AssertionError("accepted corrupt checkpoint")
