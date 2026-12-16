"""Population-level exact paired decision and descriptive whole-pair contrasts."""

from collections import Counter
from math import exp, fsum, lgamma, log, log1p, sqrt
from random import Random
from statistics import mean, stdev

from checkpoint5_summary import check
from memory_stats import discoveries
from opportunity_stats import DRAWS, quantiles
from tournament import BOOT, KEYS, decompose


def lower(k, n):
    """Invert P_p(X >= k) = .025 for the Clopper-Pearson lower limit."""
    if not k:
        return 0.0
    logs = [lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) for i in range(k, n + 1)]
    lo, hi = 0.0, 1.0
    for _ in range(52):
        p = (lo + hi) / 2
        a, b = log(p), log1p(-p)
        tail = fsum(exp(c + i * a + (n - i) * b) for i, c in enumerate(logs, k))
        if tail < 0.025:
            lo = p
        else:
            hi = p
    return (lo + hi) / 2


def paired(neither, both, t2_only, t4_only):
    check(min(neither, both, t2_only, t4_only) >= 0, "negative table")
    n = t2_only + t4_only
    pairs = n + neither + both
    check(pairs > 0, "no pairs")
    term = tail = 1
    for j in range(1, min(t2_only, t4_only) + 1):
        term = term * (n + 1 - j) // j
        tail += term
    denominator = 1 << n
    numerator = min(denominator, 2 * tail)
    favors = None
    if 20 * numerator <= denominator:
        favors = "T4" if t4_only > t2_only else "T2"
    return dict(
        neither=neither,
        both=both,
        t2_only=t2_only,
        t4_only=t4_only,
        pairs=pairs,
        discordant=n,
        t2_rate=(both + t2_only) / pairs,
        t4_rate=(both + t4_only) / pairs,
        per_1000=1000 * (t4_only - t2_only) / pairs,
        p=numerator / denominator,
        t4_share=t4_only / n if n else None,
        interval=[lower(t4_only, n), 1 - lower(t2_only, n)] if n else None,
        favors=favors,
    )


def outcome(blocks, kinds):
    table = Counter()
    for block in blocks:
        hits = tuple(
            any(
                not c["founder"] and c["outcome"]["confirmed"]
                for k, c in block[arm]["choices"].items()
                if k in kinds
            )
            for arm in KEYS
        )
        table[hits] += 1
    return paired(table[False, False], table[True, True], table[True, False], table[False, True])


METRICS = (
    "won",
    "S",
    "S0",
    "exact_attempts",
    "family_attempts",
    "promoted",
    "displaced",
    "slots",
    "programs",
    "extinct",
    "undrawn",
    "lost",
    "operation",
    "payload",
    "correction",
    "shortcut_attempts",
    "exposed",
)


def diagnostics(block):
    result = {}
    for phase, window in (("opening", slice(0, 1)), ("later", slice(1, 15))):
        left, right = (
            sum(map(Counter, block[arm]["generations"][window]), Counter()) for arm in KEYS
        )
        change = decompose(left, right)
        for name in ("total", "immediate2", "immediate4", "history2", "history4"):
            result[phase + "/" + name] = change[name]
        for name in METRICS:
            result[phase + "/" + name] = right[name] - left[name]
    return result


def bootstrap(rows):
    n = len(rows)
    rng = Random(BOOT)
    values = {key: [r[key] for r in rows] for key in rows[0]}
    draws = {k: [] for k in values}
    varying = {k: v for k, v in values.items() if min(v) != max(v)}
    # A single shared vector of indices per iteration. Never resample arms separately.
    for _ in range(DRAWS):
        ix = [rng.randrange(n) for _ in range(n)]
        for k, v in varying.items():
            draws[k].append(sum(map(v.__getitem__, ix)) / n)
    return {
        k: dict(
            mean=mean(v),
            paired_se=stdev(v) / sqrt(n) if n > 1 else None,
            interval=quantiles(draws[k] or [v[0]], (0.025, 0.975)),
        )
        for k, v in values.items()
    }


def analyze(blocks):
    primary = outcome(blocks, ("first", "final"))
    totals = {}
    access = {}
    events = []
    for arm in KEYS:
        generations = [Counter() for _ in range(16)]
        aggregate = Counter()
        for b, block in enumerate(blocks):
            data = block[arm]
            aggregate.update(data["access"])
            for row, counts in zip(generations, data["generations"], strict=True):
                row.update(counts)
                row["extinct_banks"] += not counts["main"]
            events.extend(dict(block=b, arm=arm, **h) for h in data["hits"])
        totals[arm] = [dict(g) for g in generations]
        access[arm] = dict(aggregate)
    paths = {}
    for name, window in (("opening", slice(0, 1)), ("later", slice(1, 15))):
        paths[name] = decompose(*(sum(map(Counter, totals[k][window]), Counter()) for k in KEYS))
    return dict(
        primary=primary,
        first=outcome(blocks, ("first",)),
        final=outcome(blocks, ("final",)),
        inventory=discoveries(blocks),
        totals=totals,
        access=access,
        events=events,
        paths=paths,
        effects=bootstrap(list(map(diagnostics, blocks))),
    )


def summary(analysis):
    t = analysis["primary"]
    return (
        f"Confirmed in neither {t['neither']}, both {t['both']}, "
        f"T2 only {t['t2_only']}, T4 only {t['t4_only']}. "
        f"T4 minus T2 per 1,000 populations {t['per_1000']:.3f}. "
        f"Exact paired p = {t['p']:.6g}. "
        f"Favored width {t['favors'] or 'undetermined, retain T2'}."
    )
