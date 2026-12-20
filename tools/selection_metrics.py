"""Checkpoint 29.1 — Algorithm Discovery. Match saved population screens and sealed endpoints."""

from collections import Counter
from contextlib import closing
from itertools import combinations
import json

import association as a
import campaign
from checkpoint5_summary import check, read
from dictionary_engine import ROOT
from discovery import current, destination
import discovery_eval as ev
from discovery_store import Archive, STRIDE, WINDOW
from paired_results import digest
from zero_eval import flags

TITLE = "Checkpoint 29.1 — Algorithm Discovery"
RAW = "raw-minimum-v1"
PREFIXES = {"A": 1, "AB": 3, "ABF": 7}
BASE = read(ROOT / "docs/results/checkpoint-29/review.json")


def observations(banks):
    """First sample and terminal count require all prefix bits in the same individual."""
    result = {}
    for name, mask in PREFIXES.items():
        counts = [sum(joint & mask == mask for _, joint in bank) for bank in banks]
        result[name] = [next((g * STRIDE for g, n in enumerate(counts) if n), None), counts[-1]]
    return result


def by_arm(store):
    efforts = [Counter(), Counter()]
    for i, cost in store.db.execute("SELECT island,cost FROM turns"):
        row = json.loads(cost)
        efforts[i % 2].update(work=row["work"], bill=row["bill"], nonelite_proposals=WINDOW * 63)
    return dict(zip(a.ARMS, efforts, strict=True))


def sample(entry, screen):
    primary = entry["leads"].get(a.PRIMARY)
    terminal = entry["leads"][a.TERMINAL]["confirmation"]
    return [
        *(v for k in PREFIXES for v in screen[k]),
        int(primary is not None),
        int(bool(primary and primary["verified"])),
        int(bool(primary and primary["verified"] and primary["stretch_C"])),
        sum(r["hits"][0] for r in terminal.values()),
        sum(r["offered"][0] for r in terminal.values()),
        sum(r["false_hits"] for r in terminal.values()),
        sum(r["lost_rereads"] for r in terminal.values()),
    ]


FIELDS = [f"{k}_{suffix}" for k in PREFIXES for suffix in ("first", "terminal_slots")] + [
    "nominated",
    "verified",
    "verified_C",
    "nonzero_hits",
    "nonzero_offered",
    "false_hits",
    "lost_rereads",
]


def extract(study, effort, get_screen):
    origins, rows = [], []
    for i, entry in enumerate(study["catalog"]):
        check(
            (entry["island"], entry["pair"], entry["arm"]) == (i, i // 2, a.ARMS[i % 2]),
            "island join",
        )
        if not i % 2:
            origins.append(entry["origin"])
        check(entry["origin"] == origins[-1], "founder mismatch")
        rows.append(sample(entry, get_screen(entry)))
    check(len(rows) == 2 * len(set(origins)) == 2 * study["pairs"], "matched starts")
    for k in ("work", "bill", "nonelite_proposals"):
        check(sum(x[k] for x in effort.values()) == study["search"]["totals"][k], "cost mismatch")
    return dict(origins_sha256=a.cm.key(origins), effort=effort, rows=rows)


def baseline():
    """Stream the pinned database digest and read saved screens. No breeding or evaluation."""
    root = destination("campaign", "desktop", a)
    out = current(root)
    campaign.receipt(out)
    db = root / "data/history.sqlite"
    r = read(out / "report.json")
    s = r["study"]
    check(
        digest(out / "report.json") == BASE["report_sha256"]
        and r["freeze"]["pins"] == BASE["pins"]
        and a.cm.key(s) == BASE["study_sha256"]
        and not any(db.parent.glob("history.sqlite-*"))
        and digest(db) == r["store_sha256"] == BASE["store_sha256"],
        "expected verified Checkpoint 29 archive",
    )
    store = Archive(db, readonly=True)
    with closing(store.db):
        check(
            store.get("freeze") == BASE["pins"] and store.get("search") == BASE["search"],
            "baseline pins",
        )
        check(
            a.cm.key(store.get("schedule")) == BASE["pins"]["science"]["schedules"],
            "baseline schedule",
        )
        origins = store.get("origins")

        def saved(e):
            i = e["island"]
            check(e["origin"] == origins[i // 2], "baseline origin")
            banks = store.observations(i, BASE["pins"]["science"]["rounds"])
            screen = ev.lookup(
                store, "screen", (v for b in banks for v in b), version=3, scope=e["arm"] + "."
            )
            masks = {v: flags(row, "ABF") for v, row in screen.items()}
            return observations([[masks[v] for v in bank] for bank in banks])

        return dict(
            title=TITLE,
            track=a.TRACK,
            policy=RAW,
            fields=FIELDS,
            source={k: BASE[k] for k in ("report_sha256", "store_sha256", "study_sha256")},
            **extract(s, by_arm(store), saved),
        )


def summarize(group, arm):
    rows = [dict(zip(FIELDS, v, strict=True)) for v in group["rows"][a.ARMS.index(arm) :: 2]]
    sizes, sets = {}, {}
    for name in PREFIXES:
        first = [r[name + "_first"] for r in rows]
        ages = Counter(g for g in first if g is not None)
        seen = {i for i, g in enumerate(first) if g is not None}
        final = {i for i, r in enumerate(rows) if r[name + "_terminal_slots"]}
        check(final <= seen, "terminal without appearance")
        sizes[name] = dict(
            first_histogram=sorted(ages.items()),
            ever=len(seen),
            never=len(rows) - len(seen),
            terminal=len(final),
            lost=len(seen - final),
        )
        sets[name] = seen
        sets[name + "_terminal"] = final
    for k in ("verified", "nominated", "verified_C"):
        sets[k] = {i for i, r in enumerate(rows) if r[k]}
    sets["no_nonzero"] = {i for i, r in enumerate(rows) if not r["nonzero_hits"]}
    sums = {k: sum(r[k] for r in rows) for k in FIELDS[6:]}
    return dict(
        starts=len(rows),
        screen=sizes,
        no_nonzero=len(sets["no_nonzero"]),
        **sums,
        **group["effort"][arm],
    ), sets


def comparison(groups):
    check(
        len({(g["origins_sha256"], len(g["rows"])) for g in groups.values()}) == 1,
        "unmatched origins",
    )
    results = {}
    for arm in a.ARMS:
        arms, sets = {}, {}
        for policy, group in groups.items():
            arms[policy], sets[policy] = summarize(group, arm)
        contrasts = []
        for left, right in combinations(groups, 2):
            outcomes = {}
            for name, a_set in sets[left].items():
                b_set = sets[right][name]
                outcomes[name] = dict(
                    gained=len(b_set - a_set),
                    lost=len(a_set - b_set),
                    both=len(a_set & b_set),
                    neither=arms[left]["starts"] - len(a_set | b_set),
                )
            contrasts.append(dict(before=left, after=right, outcomes=outcomes))
        results[arm] = dict(policies=arms, contrasts=contrasts)
    return results


if __name__ == "__main__":
    print(a.cm.canonical(baseline()).decode())
