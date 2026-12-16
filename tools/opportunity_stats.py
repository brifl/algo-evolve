"""Whole-block inference, including extinct populations and both insertion orders."""

from fractions import Fraction
from itertools import product
import math
from random import Random
from statistics import mean, stdev

from opportunity import ARMS, BANKS, BOOT, CELLS, ODDS, READERS, TIMES

DRAWS = 4096


def quantiles(sample, levels):
    ordered = sorted(sample)
    return [ordered[round(p * (len(ordered) - 1))] for p in levels]


def analyze(blocks):
    n = len(blocks)
    rng = Random(BOOT)
    indices = [[rng.randrange(n) for _ in range(n)] for _ in range(DRAWS)]

    def estimate(x):
        draws = (sum(x[j] for j in ix) / n for ix in indices)
        return dict(
            mean=mean(x),
            paired_se=stdev(x) / math.sqrt(n) if n > 1 else None,
            interval=quantiles(draws, (0.025, 0.975)),
        )

    cells, effects, weighted, conditional = {}, {}, {}, {}
    for reader, bank, timing, arm in CELLS:
        key = "/".join((reader, bank, timing, arm))
        group = [b[key] for b in blocks]
        counts = list(zip(*(r["counts"] for r in group)))
        result = cells[key] = dict(
            primary=mean(counts[0]),
            mean_T=mean(counts[1]),
            direct_hits=sum(counts[2]),
            populations_hit=sum(x > 0 for x in counts[2]),
            other_arrivals=sum(counts[3]),
            extinct=[sum(x == 0 for x in v) for v in zip(*(r["curve"] for r in group))],
            marked=[sum(v) for v in zip(*(r["curve"] for r in group))],
            changed_line=[sum(v) for v in zip(*(r["changed"] for r in group))],
        )
        for kind in ("first", "final"):
            sealed = [r["choices"][kind] for r in group if kind in r["choices"]]
            passed = [c for c in sealed if c["passed"]]
            result[kind] = dict(
                sealed=len(sealed),
                passed=len(passed),
                distinct_passes=len({c["sha256"] for c in passed}),
                known_passes=sum(c["known"] for c in passed),
                supplied_line_passes=sum(c["supplied_line"] for c in passed),
                lost_on_reversion=sum(not c["reverted"] for c in passed),
                delete=sum(c["delete"] for c in sealed),
                second=sum(c["second"] for c in sealed),
            )
        if bank != "start":
            p, q = ODDS[reader, bank]
            probability = [float(Fraction(q) * t) for t in counts[1]]
            result.update(p=p, q=q, conditional=estimate(probability))
            conditional[reader, bank, timing, arm] = [float(Fraction(p)) * x for x in probability]
    for reader, bank in product(READERS, BANKS[1:]):

        def contrast(b):
            def gap(a):
                return (
                    b[f"{reader}/{bank}/late/{a}"]["counts"][0]
                    - b[f"{reader}/{bank}/early/{a}"]["counts"][0]
                )

            return gap("P") - gap("neutral")

        x = list(map(contrast, blocks))
        effects[reader + "/" + bank] = dict(
            **estimate(x),
            positive=sum(v > 0 for v in x),
            zero=x.count(0),
            negative=sum(v < 0 for v in x),
            quantiles=quantiles(x, (0, 0.1, 0.25, 0.5, 0.75, 0.9, 1)),
            by_block=x,
        )
    for reader, timing, arm in product(READERS, TIMES, ARMS):
        orders = [conditional[reader, b, timing, arm] for b in BANKS[1:]]
        weighted[f"{reader}/{timing}/{arm}"] = estimate([x + y for x, y in zip(*orders)])
    return dict(
        cells=cells,
        effects=effects,
        weighted=weighted,
        blocks=n,
        bootstrap_seed=BOOT,
        draws=DRAWS,
        lower_above_zero=effects["14/consumer_only"]["interval"][0] > 0,
    )
