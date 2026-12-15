"""Checkpoint 8 manifests, bank order and independent host checks."""

from checkpoint5_summary import check
from dictionary_cases import Stream, panel_id
from dictionary_engine import order, winner
import pressure

ARMS = "DP"
RULES = {"D": "lower-slot/1", "P": "philox-fisher-yates/1"}


def manifest(scope, arm, cohort=0):
    full = scope == "experiment"
    check(arm in RULES and 0 <= cohort < (8 if full else 1), "priority arm or cohort")
    spec = pressure.manifest(scope, "D")
    spec.update(
        schema="algo-evolve.slot-priority/1",
        arm=arm,
        order="PD" if cohort % 2 else "DP",
        cohort=cohort,
        seed=8 if full else 808,
        priority_rule=RULES[arm],
        priority_domain=8,
    )
    if full:
        spec["replicates"] = list(range(8 * cohort, 8 * cohort + 8))
    spec["transfer"]["seed"] = 8 if full else 908
    return spec


def design(scope):
    return [
        manifest(scope, a, c)
        for c in range(8 if scope == "experiment" else 1)
        for a in ("PD" if c % 2 else "DP")
    ]


def validate(spec):
    check(spec == manifest(spec["mode"], spec["arm"], spec["cohort"]), "priority manifest mismatch")


def permutation(seed, rep, g, n):
    rng = Stream(seed, rep, g, 0, 8)
    inverse = [0] * n
    for index, slot in enumerate(rng.shuffled(range(n))):
        inverse[slot] = index
    return dict(by_slot=inverse, draws=rng.draw)


def record(spec, rep, g):
    n = spec["population"]
    values = (
        permutation(spec["seed"], rep, g, n)
        if spec["arm"] == "P"
        else dict(by_slot=list(range(n)), draws=0)
    )
    return dict(rule=spec["priority_rule"], sha256=panel_id(values["by_slot"]), **values)


def verify_bank(spec, world, g):
    expected = record(spec, world["id"], g)
    check(world["priority"] == expected, "priority checksum or cursor")
    rows = world["slots"]
    priority = expected["by_slot"]
    best = winner(rows, True, priority)
    check(best == world["winner"], "priority winner")
    children = world.get("children", [])
    n = spec["population"]
    check(
        len(rows) == n and len(children) == (n if g + 1 < len(spec["loads"]) else 0),
        "short priority bank",
    )
    for s, child in enumerate(children):
        r = child["receipt"]
        choice = min(r["pair"], key=lambda i: (order(rows[i], True), priority[i])) if s else best
        check(
            choice == r["parent"] and child["parent_id"] == [world["id"], g, choice],
            "priority parent",
        )


def choices(world, spec, g):
    """Both selections from the same final bank, recorded before transfer."""
    rows = world["slots"]
    p = permutation(spec["seed"], world["id"], g, len(rows))["by_slot"]
    d = winner(rows, True)
    return dict(
        D=d,
        P=winner(rows, True, p),
        tied=sum(order(row, True) == order(rows[d], True) for row in rows),
    )
