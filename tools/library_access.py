"""Offline checks of the two recorded operation reads. No extended lineages."""

import argparse
import csv
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random

from checkpoint5_summary import check, read, sha
from dictionary_engine import Engine, ROOT
from memory_cost import BOOT, CELLS, MEASURED, challenge_cases, worlds
from memory_run import assess
from opportunity import MEASURED as PREVIOUS, founders, panel
from opportunity_run import score
from replacement_plan import apply, material

RESULTS = ROOT / "docs/results/checkpoint-12"


def weight(kinds, sites, opcodes):
    # Two distinct insertions of the same row. Include the copy gate.
    return Fraction(6 * 2, 7 * kinds * sites * opcodes * 8 * 4)


def input_edits(engine, parent, cases):
    # Only main IN insertions and replacements. Do not count other one-edit routes.
    passed, near = [], []
    for kind, extra in (("INSERT", 1), ("REPLACE", 0)):
        edits = [
            (kind, i, ("IN", d, port))
            for i, d, port in product(range(len(parent["main"]) + extra), range(8), range(4))
        ]
        for j in range(0, len(edits), 48):
            batch = edits[j : j + 48]
            trials = score(engine, [apply(parent, [edit]) for edit in batch], cases, 4)
            for edit, log in zip(batch, trials, strict=True):
                result = assess(cases, log)
                if result["confirmed"]:
                    passed.append(edit)
                if (result.get("original"), result.get("confirmation")) == (84, 48):
                    near.append(edit)
    for items, port in ((passed, 0), (near, 2)):
        check(items == [("INSERT", i, ("IN", 4, port)) for i in (8, 9)], "input neighbors")
    print("1,248 IN edits, confirmed", passed, "84 + 48", near)


def replay(engine, cases, variants, seed, block, g, slot, saved):
    # Duplicate the same parent in all slots to hold parentage fixed. Policy P's
    # edit stream depends only on seed, block, transition, destination and domain.
    parents = [p for label, p, expected in variants]
    logs = score(engine, parents, cases, 4, 7)
    check(all(log == logs[0] for log in logs), "parent behavior, work or bill changed")
    kids = []
    for label, p, expected in variants:
        sites = engine.request("sites", program=p)
        n = len(sites["INSERT"])
        k = sum(bool(x) for x in sites.values())
        check((k, n) == (5, expected) and p["definitions"], "eligibility")
        world = dict(id=block, programs=[p] * 64, panel=panel(seed, block, g, False))
        rows = engine.evaluate([world], seed=seed, generation=g, policy="P", breed=True)["worlds"][0]
        child = rows[slot]["child"]
        r = child["receipt"]
        check(r["kind"] == "INSERT" and r["result"] == "APPLIED", "fixed edit")
        print(block, label, n, weight(k, n, 11), r["body"], r["pos"], r["row"])
        kids.append(child["material"])
    check(material(kids[-1]) == material(saved["program"]), "recorded first passer")
    check(sha(material(kids[-1])) == saved["sha256"], "child digest")
    scores = [assess(cases, log) for log in score(engine, kids, cases, 4, 7)]
    hits = [(r["original"], r["confirmation"]) for r in scores]
    print("original and confirmation", hits)
    return hits


def witnesses(engine, parent, cases):
    first11 = read(RESULTS.parent / "checkpoint-11/reader-132.json")["choices"]["first"]
    prior11 = deepcopy(parent)
    del prior11["definitions"]["0"]
    start = ("supplied", parent, 35)
    passed, missed = (96, 64), (20, 4)
    variants = [start, ("drop 0", prior11, 32)]
    hits = replay(engine, cases, variants, PREVIOUS, 132, 2, 8, first11)
    check(hits == [missed, passed], "block 132")

    first12 = read(RESULTS / "reader-229.json")["choices"]["first"]
    p1 = deepcopy(parent)
    del p1["definitions"]["3"]
    p2 = deepcopy(p1)
    del p2["definitions"]["1"]
    p3 = deepcopy(p2)
    p3["definitions"]["4"].append(["ADD", 0, 0, 1])
    check(sha(material(p3)) == first12["prior"], "block 229 parent")
    control = deepcopy(p3)
    control["definitions"]["4"][-1] = ["MUL", 0, 0, 1]
    variants = [
        start,
        ("drop 3", p1, 32),
        ("also drop 1", p2, 29),
        ("same size MUL control", control, 30),
        ("recorded ADD", p3, 30),
    ]
    hits = replay(engine, cases, variants, MEASURED, 229, 4, 39, first12)
    check(hits == [missed] * 3 + [passed] * 2, "block 229")


def shortcuts(engine, bank, cases):
    # Reconstruct only the reported worlds containing the 84/96, 48/64 choices.
    # These are sealed originals. Change one operand on a separate copy.
    found = read(RESULTS / "audit.json")["first_materials"]
    pairs = []
    for h, info in found.items():
        if (info["original"], info["confirmation"]) != (84, 48):
            continue
        block = info["block"]
        inputs = [
            w
            for cell, w in zip(CELLS, worlds(bank, MEASURED, block), strict=True)
            if "/".join(cell) in info["cells"]
        ]
        results = engine.request(
            "contest", worlds=inputs, pricing=True, seed=MEASURED, begin=0, end=16, slice=7
        )["worlds"]
        check(len(results) == len(info["cells"]) == 2, "paired choices")
        for result in results:
            first = result["first"]
            p = first["program"]
            check(sha(material(p)) == h and first["origin"] == 63, "shortcut hash")
        patched = deepcopy(p)
        i = p["main"].index(["IN", 4, 2])
        patched["main"][i][-1] = 0
        sites = engine.request("sites", program=p)
        check([-1, i] in sites["REPLACE"] and p["definitions"], "replace site")
        k, n = sum(bool(x) for x in sites.values()), len(sites["REPLACE"])
        # REPLACE uses either one field (two fields, three other ports) or a fresh row.
        q = Fraction(6, 7 * k * n) * (Fraction(1, 2 * 2 * 3) + Fraction(1, 2 * 11 * 32))
        before, after = score(engine, [p, patched], cases, 4, 7)
        a, b = assess(cases, before), assess(cases, after)
        check((a["original"], a["confirmation"]) == (84, 48) and b["confirmed"], "port")
        check([r[:3] for r in before] == [r[:3] for r in after], "work or charge changed")
        print("post-hoc port change", block, first["g"], i, k, n, q, b["work"], b["bill"])
        pairs.append(block)
    check(sorted(pairs) == [94, 268, 346], "shortcut set")


def diagnostics():
    with (RESULTS / "blocks.csv").open() as f:
        rows = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(f)]
    check([r["block"] for r in rows] == list(range(512)), "block order")
    for r in rows:
        for s in ("FF", "WF", "FW", "WW"):
            check(r[s] == r["late_" + s] - r["early_" + s], "timing")
    joint = [r["FF"] - r["WF"] - r["FW"] + r["WW"] for r in rows]
    rng = Random(BOOT)
    draws = sorted(sum(joint[rng.randrange(512)] for _ in rows) / 512 for _ in range(4096))
    print("post-hoc interaction", sum(joint) / 512, draws[102], draws[3993])

    # Generations 1..14 only, as in the frozen opportunity count. Exact parents
    # have known odds. Bound remaining main-identical parents by the VM limits.
    counts = {s: Counter() for s in ("FF", "WW")}
    with (RESULTS / "generations.csv").open() as f:
        for r in csv.DictReader(f):
            if r["start"] != "consumer_only" or r["timing"] != "late":
                continue
            s = r["schedule"]
            if s in counts and 1 <= int(r["generation"]) <= 14:
                for k in ("main", "exact"):
                    counts[s][k] += int(r[k + "_attempts"])
    bounds = {}
    for s, count in counts.items():
        check(count["exact"] == sum(r["late_" + s] for r in rows), "proposal count")
        bounds[s] = [
            count["exact"] * weight(5, 35, 11) + (count["main"] - count["exact"]) * w
            for w in (weight(6, 84, 11), weight(4, 20, 10))
        ]
        print(s, count, "sum of conditional probabilities", *map(float, bounds[s]))
    print("lower bound on late FF/WW", float(bounds["FF"][0] / bounds["WW"][1]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    diagnostics()
    bank = founders()
    parent = bank["14/consumer_only"]
    cases = challenge_cases(MEASURED)
    with Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference") as engine:
        witnesses(engine, parent, cases)
        input_edits(engine, parent, cases)
        shortcuts(engine, bank, cases)
