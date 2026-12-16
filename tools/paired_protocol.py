"""Configurable two-arm experiments on the late, full-price reader-14 task."""

from checkpoint5_summary import canonical, check, sha
from paired_results import ENDPOINTS, labels, valid_label

SCHEMA = "algo-evolve.dictionary-pair/1"


def validate(recipe):
    check(
        set(recipe)
        == {
            "schema",
            "name",
            "arms",
            "primary",
            "target_pairs",
            "engineering_seed",
            "measurement_seed",
        },
        "unexpected recipe settings",
    )
    check(recipe["schema"] == SCHEMA and recipe["primary"] in ENDPOINTS, "protocol or endpoint")
    arms = recipe["arms"]
    names = labels([a["name"] for a in arms])
    check(valid_label(recipe["name"]), "invalid recipe name")
    for a in arms:
        check(set(a) == {"name", "width", "offsets"}, "unexpected arm settings")
        check(type(a["width"]) is int and a["width"] in (2, 4), "tournament width")
        offsets = a["offsets"]
        check(
            isinstance(offsets, list)
            and len(offsets) == 6
            and offsets[0] == 0
            and all(type(i) is int and 0 <= i < 16 for i in offsets),
            "six phase offsets",
        )
    changed = [k for k in ("width", "offsets") if arms[0][k] != arms[1][k]]
    check(len(changed) == 1, "change exactly one factor")
    n = recipe["target_pairs"]
    check(type(n) is int and 0 < n <= 32000 and n % 160 == 0, "target geometry")
    seeds = [recipe["engineering_seed"], recipe["measurement_seed"]]
    check(
        all(type(s) is int and 0 < s < 2**32 - 2 for s in seeds) and abs(seeds[0] - seeds[1]) > 2,
        "separate seed families",
    )
    return [["consumer_only", "late", name] for name in names]


def assign(base, recipe):
    # Move the retention/update pair together. Every price x wallet cell sees the
    # same 16 histories in each arm, in a different order. No new RNG calls.
    return [
        [
            [
                base[(g + shift) % 16][2 * j + i]
                for j, shift in enumerate(arm["offsets"])
                for i in (0, 1)
            ]
            for g in range(16)
        ]
        for arm in recipe["arms"]
    ]


def recipe_digest(recipe):
    validate(recipe)
    return sha(canonical(recipe))
