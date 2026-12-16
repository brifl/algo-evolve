"""Condition on the original late FF banks. Never breed from an alternative winner."""

import argparse
import csv
from collections import Counter
from math import isclose
from pathlib import Path
from struct import unpack_from

from access_archive import direct_edge, lost, profile
from checkpoint5_summary import check, read, sha
from checkpoint13 import summarize
from dictionary_engine import Engine, ROOT
from memory_cost import CELLS, LEDGER, MEASURED, worlds
from opportunity import founders, rank, rows
from replacement_plan import material

RESULTS = ROOT / "docs/results/checkpoint-13"
CELL = ("consumer_only", "late", "FF")
N = 64


def gains(bank, marked):
    # Keep the recorded pair. Among the 64^2 ordered extra pairs, exactly
    # (64-j)^2 - (63-j)^2 have best rank j (best slot has rank zero).
    order = sorted(range(N), key=lambda i: rank(bank[i]))
    check(sorted(r[7] for r in bank) == list(range(N)), "priority permutation")
    better = {}
    above = [0, 0]
    for j, slot in enumerate(order):
        better[slot] = tuple(above)
        above[(marked >> slot) & 1] += (N - j) ** 2 - (N - j - 1) ** 2
    result = Counter()
    for r in bank[1:]:
        p, left, right = r[10:13]
        check(p == min((left, right), key=lambda i: rank(bank[i])), "recorded tournament")
        other, eligible = better[p]
        if (marked >> p) & 1:
            result["selected"] += 1
            result["loss"] += other
        else:
            result["gain"] += eligible
    return result


def replay(engine, b, bank, profiles, losses):
    world = next(w for k, w in zip(CELLS, worlds(bank, MEASURED, b)) if k == CELL)
    rec = engine.request(
        "contest", pricing=True, seed=MEASURED, begin=0, end=16, slice=64, worlds=[world]
    )["worlds"][0]
    log, ledger = (bytes.fromhex(rec[k]) for k in ("history", "ledger"))
    check(sha(log) == rec["digest"], "history digest")
    lost(log, ledger, losses)
    reply = engine.request(
        "replay_edits", record=rec, start=world["start"], marked=world["marked"]
    )
    turns = [rows(log, g) for g in range(15)]
    proposals = []
    for g, d, exact, parent in reply["parents"]:
        key = material(parent)
        if key not in profiles:
            profiles[key] = profile(engine, parent)
        proposals.append((g, d, exact, profiles[key], direct_edge(turns[g][d])))
    summary = summarize(proposals)
    outcome = Counter()
    for g in range(1, 15):
        mask = unpack_from("<Q", ledger, g * LEDGER - 8)[0]
        if mask:
            one = gains(turns[g], mask)
            outcome.update(one)
            outcome["banks"] += 1
            outcome["negative"] += one["loss"] > one["gain"]
    check(outcome["selected"] == summary["C"], "nonelite opportunities")
    return summary, outcome


def probe(engine):
    bank = founders()
    with (RESULTS / "blocks.csv").open() as f:
        blocks = [r for r in csv.DictReader(f) if (r["timing"], r["schedule"]) == CELL[1:]]
    check([int(r["block"]) for r in blocks] == list(range(512)), "block set")
    total, losses, profiles = Counter(), Counter(), {}
    for b, r in enumerate(blocks):
        summary, row = replay(engine, b, bank, profiles, losses)
        for key, value in r.items():
            if key not in ("block", "timing", "schedule"):
                check(isclose(float(summary[key]), float(value), rel_tol=1e-12), (b, key))
        total.update(row)
    check(losses == read(RESULTS / "audit.json")["destinations"]["late/FF"], "loss counts")
    print("live banks", total["banks"], "with negative expected change", total["negative"])
    gain = total["gain"] / N**2
    loss = total["loss"] / N**2
    print("recorded", total["selected"], "expected gains", gain, "expected losses", loss)
    print("conditional total", total["selected"] + gain - loss)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    with Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference") as engine:
        probe(engine)
