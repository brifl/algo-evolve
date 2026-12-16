"""Engineering-only parity, fixed-bank checks, archive faults and exact inference."""

from copy import deepcopy
from math import isclose
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from access_archive import profile
from checkpoint5_summary import read, sha
from dictionary_cases import Stream
from dictionary_engine import Engine, ROOT, program
from memory_cost import ENGINEERING as OLD
from opportunity import fingerprint, founders, rows, ROW, TURN
from opportunity_run import archive, load_block, save_block
from tournament import (
    BOOT,
    ENGINEERING,
    KEYS,
    check_pair,
    contest,
    diagnostics,
    panels,
    streams,
    worlds,
)
from tournament_run import execute, limits, manifest, verify
from tournament_stats import analyze, bootstrap, paired, outcome


exe, backend = sys.argv[1:]
preset = ROOT / "configs/empty-desktop.json"
bank = founders()


def batch(seed, b):
    return list(worlds(bank, seed, b, panels(seed, b)))


def run(engine, inputs, begin=0, end=16, width=3, slice=64, seed=ENGINEERING):
    return [
        r
        for i in range(0, len(inputs), width)
        for r in engine.request(
            "contest",
            pricing=True,
            worlds=inputs[i : i + width],
            seed=seed,
            begin=begin,
            end=end,
            slice=slice,
        )["worlds"]
    ]


def reject(fn, reason):
    try:
        fn()
    except ValueError as err:
        assert reason in str(err), err
    else:
        raise AssertionError(f"accepted {reason}")


def inference():
    empty = paired(4, 1, 0, 0)
    assert empty["p"] == 1 and empty["interval"] is empty["t4_share"] is None
    assert paired(0, 0, 0, 5)["favors"] is None
    for x, y, winner in [(6, 0, "T2"), (0, 6, "T4")]:
        t = paired(1, 3, x, y)
        assert t["p"] == 1 / 32 and t["favors"] == winner
        assert isclose(
            t["interval"][0 if y else 1],
            0.025 ** (1 / 6) if y else 1 - 0.025 ** (1 / 6),
        )
    t = paired(0, 0, 7, 3)
    assert t["p"] == 352 / 1024 and t["per_1000"] == -400
    assert isclose(t["interval"][0], 0.06673951117773447)
    assert isclose(t["interval"][1], 0.6524528500599972)
    assert paired(0, 0, 2560, 2560)["p"] == 1
    x = [-5, 2, 0, 9, 3]
    rng = Random(BOOT)
    ref = sorted(sum(x[rng.randrange(5)] for _ in range(5)) / 5 for _ in range(4096))
    got = bootstrap([dict(a=a, b=-a) for a in x])
    assert got["a"]["interval"] == [ref[102], ref[3993]]
    assert got["b"]["interval"] == [-ref[3993], -ref[102]]
    good = dict(founder=False, outcome=dict(confirmed=True))
    fake = {k: dict(choices=dict(first=good, final=good)) for k in KEYS}
    assert outcome([fake], ("first", "final"))["both"] == 1
    fake[KEYS[0]]["choices"]["final"] = dict(good, founder=True)
    assert outcome([fake], ("final",))["t4_only"] == 1


def directed(engine):
    draws, _ = streams(ENGINEERING, 0)
    for s, draw in enumerate(draws[0], 1):
        rng = Stream(ENGINEERING, 0, 0, s, 3)
        assert draw == tuple(rng.uniform(64) for _ in range(4))
    assert any(len(set(d)) < 4 for d in draws[0])
    assert any(s in d for s, d in enumerate(draws[0], 1))
    # Equal bills and unequal deferred bills both reduce to shuffled priority.
    for extra in ([], [["OUT", 1]]):
        w = dict(inputs[1], start=program(["OUT", 0]), marked=program(["OUT", 1], *extra))
        result = run(engine, [w], end=1)[0]
        r = rows(bytes.fromhex(result["history"]), 0)
        assert r[0][2:5] == r[63][2:5] == (0, 24, 12)
        assert (r[0][5] != r[63][5]) == bool(extra)
        assert r[0][10] == min(range(64), key=lambda i: r[i][7])
        assert all(e[10] == min(d, key=lambda i: r[i][7]) for e, d in zip(r[1:], draws[0]))
        assert any(e[10] not in d[:2] for e, d in zip(r[1:], draws[0]))
        stats = contest(r, draws[0], set(), 4)
        assert stats["extinct"] == 63 and not stats["won"]


def hit_accounting():
    # Synthetic edges exercise rare events without searching for a lucky key.
    # Two opening hits, a zero-update panel and an actual later port change.
    w = batch(ENGINEERING, 9)[0]
    p = w["marked"]
    tag = fingerprint(p)
    log = bytearray(16 * TURN)
    draws, generations = [], []
    for g in range(16):
        n = 2 if g == 0 else 0
        generations.append(dict(family=n, main_attempts=n, exact_attempts=n, family_attempts=n))
        group = []
        for s in range(64):
            r = [0] * 28
            r[0] = tag if g == 0 and s == 63 else 1
            if g == 0 and s in (1, 2):
                r[10] = 63
                r[14:20] = (2, 0xFFFFFFFF, 8, 1030, 2 if s == 1 else 0, 0)
            elif g == 1 and s == 1:
                r[10] = 1
                r[14:20] = (1, 0xFFFFFFFF, 8, 1030, 0, 0)
            if s:
                group.append((r[10],) * 4)
            ROW.pack_into(log, g * TURN + s * ROW.size, *r)
        draws.append(group)
    record = dict(
        history=log.hex(),
        profiles={str(tag): dict(program=p, sites=[29, 35, 19, 8, 0, 5])},
        first=dict(edits=[dict(g=2, slot=1)]),
    )
    data = dict(
        choices=dict(first=dict(g=2, slot=1)),
        curve=[1] + [0] * 15,
        per_generation=generations,
        work=0,
        bill=0,
        complete=0,
    )
    result = diagnostics(w, record, data, draws)
    assert result["generations"][1]["exposed"] == 1
    shortcut, operation, correction = result["hits"]
    assert shortcut["event"] == "payload" and shortcut["descendants"] == ["first"]
    assert operation["event"] == "operation" and not operation["descendants"]
    assert correction["shortcut"] == [1, 1] and correction["captured"] == ["first"]


hit_accounting()
inference()
assert limits(5120)["selection_work"] == 193273528320
assert limits(5120)["proposals"] == 9676800 and limits(5120)["batches"] == 512
inputs = batch(ENGINEERING, 0) + batch(ENGINEERING, 1)
with Engine(exe, preset, "reference") as e:
    ref = run(e, inputs)
    for r in ref:
        for info in r["profiles"].values():
            k, n, o = profile(e, info["program"], True)[:3]
            assert (k, n) == (sum(bool(x) for x in info["sites"]), info["sites"][1])
with Engine(exe, preset, backend) as e:
    # Checkpoint 12 pinned smoke, block 0 cell 16. Match both ledgers.
    legacy = run(e, batch(OLD, 0)[:1], seed=OLD)[0]
    assert legacy["digest"] == "f02f42d48daec9c77a5747360bdee9890e7043bbf54062c24ce72925adf11333"
    assert (
        sha(bytes.fromhex(legacy["ledger"]))
        == "69086440a40a97a84231599c22ec2fe5bdf8523b5b65bfd2ef99eb161b9ead51"
    )
    directed(e)
    assert run(e, inputs[::-1], width=1, slice=7) == ref[::-1]
    prefix = run(e, inputs, end=1, width=2)
with Engine(exe, preset, backend) as e:
    saved = run(
        e,
        [dict(w, **r) for w, r in zip(inputs, prefix)],
        begin=1,
        end=8,
        width=1,
        slice=3,
    )
with Engine(exe, preset, backend) as e:
    assert run(e, [dict(w, **r) for w, r in zip(inputs, saved)], begin=8, slice=11) == ref


def resume(override):
    with Engine(exe, preset, backend) as e:
        run(e, [{**inputs[1], **prefix[1], **override}], begin=1)


for override in (dict(tournament=2), dict(id=1), dict(tournament=3)):
    reject(lambda: resume(override), "backend stopped")


def audit(pair):
    return check_pair(bank, ENGINEERING, 0, inputs[0]["panels"], pair)


audit(ref[:2])
reject(lambda: audit([ref[0], ref[3]]), "priority stream")
reject(lambda: audit(ref[:2][::-1]), "matched contestants")
for index, reason in [(27, "extra contestants"), (10, "parent choice")]:
    pair = deepcopy(ref[:2])
    raw = bytearray.fromhex(pair[1]["history"])
    raw[ROW.size + 16 + 4 * (index - 2)] ^= 1
    pair[1].update(history=raw.hex(), digest=sha(raw))
    reject(lambda: audit(pair), reason)

# Run unpadded jobs through the ordinary evaluation and independent re-reader.
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    spec = manifest(140005, 2)
    execute(root, exe, preset, spec, 3, backend=backend)
    blocks, stats = verify(root, spec)
    assert blocks == archive(root / "counts.gz") and len(read(root / "seal.json")) == 2
    assert stats["additional_traces"] < spec["bounds"]["additional_traces"]
    result = analyze(blocks)
    assert result["primary"]["pairs"] == 2
    assert result["paths"]["opening"]["history4"] == 0
    choices = load_block(root, "selection", 0)
    choices[0][0]["final"]["slot"] ^= 1
    save_block(root, "selection", 0, choices)
    reject(lambda: verify(root, spec), "broken selection seal")
