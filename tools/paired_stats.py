"""One exact matched-pair test shared by the runner and the offline reports."""

from math import exp, fsum, lgamma, log, log1p

from checkpoint5_summary import check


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


def paired(neither, both, left_only, right_only):
    check(min(neither, both, left_only, right_only) >= 0, "negative table")
    n = left_only + right_only
    pairs = n + neither + both
    check(pairs > 0, "no pairs")
    term = tail = 1
    for j in range(1, min(left_only, right_only) + 1):
        term = term * (n + 1 - j) // j
        tail += term
    denominator = 1 << n
    numerator = min(denominator, 2 * tail)
    favors = None
    if 20 * numerator <= denominator:
        favors = "right" if right_only > left_only else "left"
    return dict(
        neither=neither,
        both=both,
        left_only=left_only,
        right_only=right_only,
        pairs=pairs,
        discordant=n,
        left_rate=(both + left_only) / pairs,
        right_rate=(both + right_only) / pairs,
        per_1000=1000 * (right_only - left_only) / pairs,
        p=numerator / denominator,
        right_share=right_only / n if n else None,
        interval=[lower(right_only, n), 1 - lower(left_only, n)] if n else None,
        favors=favors,
    )
