"""Checkpoint 23 — Algorithm Discovery. Read the verified report and selected sampled paths."""

import argparse
from collections import Counter
from contextlib import closing
from itertools import takewhile
from pathlib import Path

import campaign
import channel_memory as cm
from checkpoint5_summary import canonical, check, publish, read, sha
from discovery import current, destination
from discovery_lineage import table
from discovery_store import Archive, STRIDE
from history_store import decode
from paired_results import digest
import zero_lineage as zl
import zero_write as zw

# Bound to the output of the pinned campaign's offline verifier.
STUDY = "6e77b22a29af9573ac1b28e9969d977a105f2032117f56cc81605f9a4f8bd6ca"
REPORT = "999409453f31dc720455fd7ae8d166a0b18d74f31ce2a37c2b88312b36c7d705"


def service(tasks, prefix="ABC"):
    rows = [v for k, v in tasks.items() if k[-1] in prefix]
    return dict(
        passed=sum(r["passes"].bit_count() for r in rows),
        **{
            k: sum(r[k] for r in rows)
            for k in ("traces", "complete", "work", "bill", "touches", "calls")
        },
        **{k: [sum(r[k][j] for r in rows) for j in range(3)] for k in ("hits", "offered")},
    )


def shared(a, b):
    # Only the common prefix of a single island's paths represents the same birth.
    slots = zip(bytes.fromhex(a["slots"]), bytes.fromhex(b["slots"]))
    return len(list(takewhile(lambda p: p[0] == p[1], slots))) - 1


def sampled(banks, item, j):
    slot = item["samples"][j]
    raw = banks[j][slot]
    return dict(bank=j * STRIDE, slot=slot, sha256=sha(raw), program=decode(raw))


def detail(entry, store, rounds):
    i = entry["island"]
    banks = store.observations(i, rounds)
    plan = store.get("choice", i)
    evidence = store.get("replay", i)
    leads = {}
    for role, item in plan.items():
        lead = entry["leads"][role]
        proof = evidence[role]
        samples = [sha(banks[j][s]) for j, s in enumerate(item["samples"])]
        check(
            samples == proof["samples"]
            and samples[-1] == lead["sha256"] == item["sha256"]
            and lead["evidence_sha256"] == cm.key(proof)
            and lead["joint_AB"] == zl.trajectory(item["bits"]),
            "changed path or probes",
        )
        keep = {k: v for k, v in lead.items() if k not in ("founder", "confirmation", "transfer")}
        changes = [
            [j * STRIDE, *bits]
            for j, bits in enumerate(item["bits"])
            if j == 0 or bits != item["bits"][j - 1]
        ]
        keep.update(
            program=decode(banks[item["age"]][item["slot"]]),
            records_sha256=proof["records_sha256"],
            screen_changes=changes,
            terminal_shared_through=shared(item, plan[zl.TERMINAL]),
            confirmation=service(lead["confirmation"]),
            transfer=service(lead["transfer"]),
            matched_AB=service(lead["confirmation"], "AB"),
        )
        if role in (zl.ORDINARY, zl.FULL) and zl.PARTIAL in plan:
            early = plan[zl.PARTIAL]
            keep["AB_shared_through"] = shared(item, early)
            ages = {early["age"], *(g // STRIDE for g in lead["joint_AB"]["gains"])}
            for loss in lead["joint_AB"]["losses"]:
                j = loss["bank"] // STRIDE
                ages.update([j - 1, j])
            keep["on_path"] = [sampled(banks, item, j) for j in sorted(ages) if j <= item["age"]]
        if role == zl.FULL:
            keep["forks"] = {t: p["controls"]["directions"] for t, p in proof["probes"].items()}
        if role == zl.TERMINAL and lead["confirmation_flags"] != lead["transfer_flags"]:
            keep["confirmation_passes"] = {
                t: row["passes"].bit_count() for t, row in lead["confirmation"].items()
            }
        leads[role] = keep
    return dict(island=i, pair=entry["pair"], arm=entry["arm"], origin=entry["origin"], leads=leads)


def terminal(entries):
    outcomes = Counter()
    for row in entries:
        end = row["leads"][zl.TERMINAL]
        key = (*end["confirmation_flags"], *end["transfer_flags"])
        outcomes[key] += 1
    return [
        dict(confirmation=k[:2], transfer=k[2:], islands=n) for k, n in sorted(outcomes.items())
    ]


def reduce(root, out):
    folder = current(root)
    brief = campaign.receipt(folder)
    check(digest(folder / "report.json") == REPORT, "wrong fixed report")
    r = read(folder / "report.json")
    s = r["study"]
    archive = root / "data/history.sqlite"
    pins = r["freeze"]["pins"]
    check(
        cm.key(s) == STUDY
        and not s["engineering"]
        and pins["science"]["design"] == zw.KEY
        and pins["science"]["seed"] == zw.SEEDS["search"]
        and pins["mode"] == "campaign"
        and not archive.with_suffix(".sqlite-wal").exists()
        and digest(archive) == r["store_sha256"],
        "unverified study or archive",
    )
    catalog = s["catalog"]
    check(
        len(catalog) == 512
        and all(
            (v["island"], v["pair"], v["arm"]) == (i, i // 2, zw.ARMS[i % 2])
            for i, v in enumerate(catalog)
        ),
        "island coverage",
    )
    check(
        all(a["origin"] == b["origin"] for a, b in zip(catalog[::2], catalog[1::2], strict=True))
        and len({v["origin"] for v in catalog}) == 256,
        "starting pairs",
    )
    check(all(s["search"]["totals"][k] == v for k, v in zw.DESIGN["checks"].items()), "effort")
    verified = {}
    for role in zl.CLAIMS:
        hits = [v["leads"].get(role, {}).get("verified", False) for v in catalog]
        check(table(hits[::2], hits[1::2]) == s["contrasts"][role], "paired orientation")
        verified[role] = [i for i, v in enumerate(hits) if v]
    check(
        s["transfer_C_order"] == [list(v) for v in zw.templates("transfer", "C")], "transfer order"
    )
    store = Archive(archive, True)
    rounds = pins["science"]["rounds"]
    with closing(store.db):
        check(
            store.get("freeze") == pins and store.get("nominations") == s["nominations"],
            "input pins",
        )
        selected = [detail(row, store, rounds) for row in catalog if len(row["leads"]) > 1]
        # The comparison against 2 in island 16's export motivates this post hoc coverage check.
        pools = store.get("pools")
        check(
            {k: cm.key(v) for k, v in pools.items()} == pins["science"]["pools"], "assessment pins"
        )
        writes_of_one = {
            name: sum(
                op == 1 and v == 1
                for cases in pools[name].values()
                for case in cases
                for op, _, v, _ in case["ports"]
            )
            for name in zw.COUNTS
        }
    compare = {
        name: dict(
            bytes=v["bytes"],
            confirmation=service(v["confirmation"]),
            matched_AB=service(v["confirmation"], "AB"),
            transfer=service(v["transfer"]),
            probes=v["diagnostics"],
        )
        for name, v in s["controls"].items()
    }
    summary = dict(
        title=zw.TITLE,
        track=zw.TRACK,
        study_sha256=STUDY,
        report_sha256=REPORT,
        **{
            k: r[k]
            for k in (
                "store_sha256",
                "store_bytes",
                "freeze",
                "phases",
                "profile",
                "device",
                "resources",
            )
        },
        **{
            k: s[k]
            for k in (
                "search",
                "nominations",
                "semantic_classes",
                "read_counts",
                "validation",
                "contrasts",
                "orientation",
                "pairs",
                "pair_hits",
                "milestone",
            )
        },
        transfer_C_combinations=len(s["transfer_C_order"]),
        writes_of_one=writes_of_one,
        verified=verified,
        lucky_founder_claims=sum(len(y) for row in catalog for y in row["lucky"].values()),
        terminal={arm: terminal(catalog[j::2]) for j, arm in enumerate(zw.ARMS)},
        controls=compare,
        selected=selected,
    )
    out.mkdir()
    publish(out / "summary.md", brief.encode())
    publish(out / "review.json", canonical(summary) + b"\n")
    return dict(
        review_sha256=digest(out / "review.json"), study_sha256=STUDY, selected=len(selected)
    )


def case(review, island):
    data = read(review)
    check(data["study_sha256"] == STUDY, "wrong study")
    row = next((x for x in data["selected"] if x["island"] == island), None)
    check(row is not None, "no first-hit nomination for this island")
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("reduce").add_argument("output", type=Path)
    c = sub.add_parser("case")
    c.add_argument("review", type=Path)
    c.add_argument("island", type=int)
    args = parser.parse_args()
    result = (
        reduce(destination("campaign", "desktop", zw), args.output)
        if args.cmd == "reduce"
        else case(args.review, args.island)
    )
    print(canonical(result).decode())
