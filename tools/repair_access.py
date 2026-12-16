"""Post-Checkpoint 10 proposal weights and fixed-panel rank checks. No breeding."""

import argparse
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path

from checkpoint5_summary import check, read
from checkpoint10 import LOCK
from dictionary_cases import PRICES, WALLETS, trace
from dictionary_engine import Engine, ROOT, order
from replacement_plan import DEV, apply, material, roles
from replacement_review import variants


def predecessors(program):
    # Undo each possible main insertion, including rebasing. Discard impossible
    # incoming jump targets by requiring a byte-exact forward reconstruction.
    for i, row in enumerate(program["main"]):
        prior = apply(program, [("DELETE", i, ())])
        if material(apply(prior, [("INSERT", i, row)])) == material(program):
            yield i, tuple(row), prior


def instructions(program, op):
    # Main has 10 primitive opcodes and CALL for these occupied libraries.
    check(program["definitions"], "expected a nonempty library")
    widths = {"IN": 8 * 4, "SLT": 8**3, "JNZ": 8 * (len(program["main"]) + 2)}
    return 11 * widths[op]


def probabilities(engine, bank, seal, block):
    start = bank[block + "/start"]
    winner = material(bank[block + "/pair"])
    cache = {}

    def probability(program, index, row):
        key = material(program)
        if key not in cache:
            cache[key] = engine.request("sites", program=program)
        sites = cache[key]
        check([-1, index] in sites["INSERT"], "ineligible site")
        kinds = sum(bool(v) for v in sites.values())
        count = len(sites["INSERT"])
        return Fraction(6, 7 * kinds * count * instructions(program, row[0]))

    selected, all_development = Fraction(), Fraction()
    counts = Counter()
    for record in seal["families"][block + "/pair"]["passers"]:
        target = apply(start, record["edits"])
        for j, second, middle in predecessors(target):
            for i, first, prior in predecessors(middle):
                if material(prior) != material(start):
                    continue
                p = probability(start, i, first)
                q = probability(middle, j, second)
                counts[record["sha256"]] += 1
                all_development += p * q
                if material(target) == winner:
                    kind = "input_only" if first[0] == "IN" else "consumer_only"
                    check(material(bank[block + "/" + kind]) == material(middle), "route")
                    print(block, (i, first), p, (j, second), q)
                    selected += p * q
    expected = {
        "14": (11, Fraction(9, 361242112000), Fraction(9, 32840192000)),
        "56": (24, Fraction(5, 64513591296), Fraction(3853, 2322489286656)),
    }
    check(set(counts.values()) == {2}, "unexpected number of orders")
    check((len(counts), selected, all_development) == expected[block], "probability mismatch")
    print(block, "selected", selected, "all development passers", all_development)


def panel(i, early):
    a, b, x, y, _, u, v, _, _ = roles(DEV, i)
    gets = [[0, k, 0] for k in (a, x, a, y)]
    split = int(early)
    return [
        trace([[1, a, u]] + gets[:split] + [[1, k, v]] + gets[split:], price, wallet)
        for price, wallet, k in product(PRICES, WALLETS, (b, a))
    ]


def timing(engine, bank, block):
    labels = ("start", "consumer_only", "input_only", "pair")
    programs = [bank[block + "/" + label] for label in labels]
    for early in (False, True):
        counts = Counter()
        for i in range(16):
            world = dict(id=i, programs=programs, panel=panel(i, early))
            rows = engine.evaluate([world], policy="P", slice=7, breed=False)["worlds"][0]
            check(all(row["rank"][2] == 12 for row in rows), "incomplete panel")
            ranks = [order(row, deferred=True) for row in rows]
            for label, score in zip(labels[1:], ranks[1:], strict=True):
                check(score != ranks[0], "unexpected tie")
                counts[label] += score < ranks[0]
            check(rows[-1]["rank"][:3] == [24, 48, 12], "repair failed")
        first = (2 if early else 13) if block == "14" else 0
        check(list(counts.values()) == [first, 0, 14], "unexpected comparison")
        print(block, "early" if early else "late", "better than start / 16", dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    seal = read(LOCK)
    bank = variants(seal)
    with Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference") as engine:
        for block in ("14", "56"):
            probabilities(engine, bank, seal, block)
            timing(engine, bank, block)
