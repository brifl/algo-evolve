"""Outcome-blind input check. No archive, database, executable or GPU is needed."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from multiprocessing import get_context

from checkpoint5_summary import canonical, check, read, sha
from dictionary_engine import ROOT
from memory_cost import challenge_cases
from paired_protocol import recipe_digest
from tournament import panels

V1 = ROOT / "configs/analyses/final-banks-v1.json"
V1_KEY = "c41b14ac753f1871f44cff615c029fb876582562fe7487abdf0637f2f93d8e84"
LIMIT = 16


def key(obj):
    return sha(canonical(obj))


def history(c):
    # Equality is on all four input ports in order, independent of wallet and labels.
    return tuple(map(tuple, c["ports"]))


def validation(seed):
    return [c for c in challenge_cases(seed) if c["group"] not in ("delete", "second")]


def elections(seed, block, recipe):
    g = (block // 16 - block) % 16
    return [series[g] for series in panels(seed, block, recipe)]


def scan_range(ids, *, recipe, seed, panel_seed, targets):
    digests = []
    collisions = []
    for b in ids:
        original = panels(seed, b, recipe)
        fresh = elections(panel_seed, b, recipe)
        digests.append((key(original), list(map(key, fresh))))
        # Spread is a permutation within each economic cell, so the Repeat
        # sequence covers both training histories. Check both fresh elections.
        for name, series in (("selection", original[0]), ("election", fresh)):
            for g, group in enumerate(series):
                for i, c in enumerate(group):
                    for family, index in targets.get(history(c), ()):
                        collisions.append((family, name, index, b, g, i))
    return digests, collisions


def scan(recipe, seed, panel_seed, n, seeds, *, workers=1, progress=None):
    targets = defaultdict(list)
    families = []
    collisions = []
    for family, s in enumerate(seeds):
        cases = validation(s)
        check(
            len(cases) == 160 and sum(c["group"] == "confirmation" for c in cases) == 64,
            "required case geometry",
        )
        unique = set()
        for i, c in enumerate(cases):
            ports = history(c)
            if ports in unique:
                collisions.append((family, "duplicate", i))
            unique.add(ports)
            targets[ports].append((family, i))
        families.append(dict(challenge_seed=s, required_cases_sha256=key(cases)))
    previous = challenge_cases(seed)
    for i, c in enumerate(previous):
        for family, index in targets.get(history(c), ()):
            collisions.append((family, "previous", index, i))

    groups = [range(b, min(b + 128, n)) for b in range(0, n, 128)]
    part = partial(
        scan_range, recipe=recipe, seed=seed, panel_seed=panel_seed, targets=dict(targets)
    )
    training, fresh = [], []

    def collect(results):
        for digests, hits in results:
            for old, new in digests:
                training.append(old)
                fresh.append(new)
            collisions.extend(hits)
            if progress:
                progress(len(training), n)

    if workers == 1:
        collect(map(part, groups))
    else:
        with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("spawn")) as pool:
            collect(pool.map(part, groups))
    check(len(training) == len(fresh) == n, "input coverage")
    proof = dict(
        recipe_sha256=recipe_digest(recipe),
        pairs=n,
        selection_seed=seed,
        panel_seed=panel_seed,
        previous_sha256=key(previous),
        previous_cases=len(previous),
        selection_panels_sha256=key(training),
        election_panels_sha256=key(fresh),
        selection_occurrences=n * 2 * 16 * 12,
        election_inputs=n * 2 * 12,
        rejected=[],
    )
    for i, settings in enumerate(families):
        bad = [hit[1:] for hit in collisions if hit[0] == i]
        if not bad:
            return dict(**proof, **settings), training, fresh
        proof["rejected"].append(
            dict(
                **settings,
                counts=dict(Counter(v[0] for v in bad)),
                case_indices=sorted({v[1] for v in bad}),
                first=list(bad[0]),
            )
        )
    raise ValueError(f"no disjoint family among {len(seeds)} candidates")


def corrected(workers=4, progress=None):
    v1 = read(V1)
    check(key(v1) == V1_KEY, "changed original protocol")
    source, analysis = v1["source"], v1["analysis"]
    recipe = read(ROOT / "configs/studies" / (source["campaign"] + ".json"))
    check(
        recipe_digest(recipe) == source["recipe_sha256"]
        and recipe["target_pairs"] == source["pairs"],
        "changed training inputs",
    )
    # Each challenge generator uses seed+1 and seed+2. Never share those streams.
    seeds = [analysis["challenge_seed"] + 3 * i for i in range(LIMIT + 1)]
    check(key(validation(seeds[0])) == analysis["required_cases_sha256"], "original case identity")
    return scan(
        recipe,
        recipe["measurement_seed"],
        analysis["panel_seed"],
        source["pairs"],
        seeds,
        workers=workers,
        progress=progress,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    print(canonical(corrected(parser.parse_args().workers)[0]).decode())
