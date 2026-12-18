"""Checkpoint 20 — Algorithm Discovery. Compact the verified operator archive."""

from collections import Counter
from contextlib import closing
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import campaign
import channel_memory as cm
from checkpoint5_summary import canonical, check, publish, read
from discovery import current, destination
import discovery_eval as ev
import discovery_lineage as dl
import discovery_report as report
from discovery_store import Archive, STRIDE
from paired_results import digest
from replacement_plan import material

# Output of the pinned offline verifier, before any post-campaign analysis.
STUDY = "95567c68cd40da647e985da2c016dbcae0bd7fe6911a145270223a79dd171b5c"


def service(tasks):
    return dict(mask=ev.bits(tasks), **ev.costs([tasks]))


def intervention(w):
    probe = w["intervention"]
    trials = probe["controls"]["directions"]
    check(len(trials) == 2 and probe["clean"], "unverified intervention")
    answers = []
    for i, (original, zero, swapped) in enumerate(trials):
        expected = probe["expected"]
        check(
            original["answer"] == expected[i]
            and zero["answer"] != expected[i]
            and swapped["answer"] == expected[1 - i]
            and all(x["status"] == "COMPLETE" for x in trials[i]),
            "private word swap",
        )
        answers.append([x["answer"] for x in trials[i]])
    return dict(
        task=probe["task"],
        generation=w["age"] * STRIDE,
        sha256=w["sha256"],
        original_zero_swap=answers,
        fork_work=sum(x["work"] for row in trials for x in row),
        fork_bill=sum(x["bill"] for row in trials for x in row),
    )


def transitions(bits):
    return [[j * STRIDE, v] for j, v in enumerate(bits) if not j or v != bits[j - 1]]


def replay_lead(root, result, entry, name, scratch, engine):
    i = entry["island"]
    lead = entry["leads"][name]
    path = scratch / f"{i}-{name}.json"
    report.artifact(root, result, i, name, path)
    replay = report.replay(path, engine)
    p = read(path)["artifact"]
    item = p["choice"]
    check(
        replay == dict(verified=lead["sha256"], births=lead["generation"])
        and p["lead"] == name
        and p["island"] == i,
        "standalone replay",
    )
    checks = p["checks"]
    check(
        ev.bits(checks["confirmation"]) == lead["confirmation"][-1]
        and ev.bits(checks["transfer"]) == lead["transfer"],
        "endpoint checks",
    )
    compact = dict(
        island=i,
        pair=entry["pair"],
        arm=entry["arm"],
        origin=entry["origin"],
        material=p["program"],
        screen_changes=transitions(item["bits"]),
        confirmation_changes=transitions(lead["confirmation"]) if name == "chain" else None,
        service={k: service(v) for k, v in checks.items()},
        **{k: v for k, v in lead.items() if k != "confirmation"},
    )
    if name == "chain":
        check(
            dl.qualifies(item, lead["confirmation"])
            and dl.qualifies(item, item["bits"])
            and material(p["earlier"]) != material(p["program"]),
            "fixed path claim",
        )
        compact.update(
            earlier=p["earlier"], witnesses=[intervention(w) for w in p["evidence"]["witnesses"]]
        )
    return compact


def extract(root, result, scratch):
    study = result["study"]
    pins = result["freeze"]["pins"]
    check(
        cm.key(study) == STUDY and not study["engineering"] and pins["science"]["design"] == cm.KEY,
        "verified campaign",
    )
    check(digest(root / "data/history.sqlite") == result["store_sha256"], "operator archive")
    engine = scratch / "engine"
    publish(engine, (root / "data/engine").read_bytes())
    engine.chmod(0o755)
    check(digest(engine) == pins["binary"], "campaign VM")
    leads = {name: [] for name in ("chain", "ABC", "champion")}
    outcomes = {}
    catalog = study["catalog"]
    for name in ("A", "AB", "ABC", "chain", "champion"):
        counts = Counter()
        for e in catalog:
            if name not in e["leads"]:
                continue
            x = e["leads"][name]
            counts[(x["prefix"], x["confirmation"][-1], x["transfer"], x["confirmed_gain"])] += 1
            if name in leads and (name != "champion" or x["prefix"] == 3):
                leads[name].append(replay_lead(root, result, e, name, scratch, engine))
        outcomes[name] = [
            dict(screen_prefix=d, confirmation_mask=c, transfer_mask=t, confirmed_gain=g, count=n)
            for (d, c, t, g), n in sorted(counts.items())
        ]
    chains = leads["chain"]
    check(
        len({x["origin"] for x in chains})
        == len({x["pair"] for x in chains})
        == study["pair_hits"],
        "origins",
    )
    store = Archive((root / "data/history.sqlite").resolve(), True)
    with closing(store.db):
        # Compare slots on the actual path. A match on program bytes could be a copy.
        for lead in leads["ABC"]:
            choices = store.get("choice", lead["island"])
            c, abc, end = (bytes.fromhex(choices[k]["slots"]) for k in ("chain", "ABC", "champion"))
            lead["descends_from_nominated_finish"] = abc.startswith(c)
            lead["ancestor_of_champion"] = end.startswith(abc)
            lead["champion_descends_from_nominated_finish"] = end.startswith(c)
            for label, other in (("chain", c), ("champion", end)):
                lead["last_shared_birth_with_" + label] = max(
                    (j for j, (x, y) in enumerate(zip(abc, other)) if x == y), default=None
                )
    cohorts = study["cohorts"]
    columns = sorted({k for rows in cohorts.values() for r in rows for k in r})
    return dict(
        title=cm.TITLE,
        track=cm.TRACK,
        study_sha256=STUDY,
        **{
            k: result[k]
            for k in ("freeze", "phases", "device", "profile", "store_sha256", "store_bytes")
        },
        **{
            k: study[k]
            for k in (
                "pairs",
                "pair_hits",
                "milestone",
                "paired",
                "orientation",
                "search",
                "nominations",
                "endpoints",
                "entry",
                "validation",
                "failures",
                "transfer_tested",
                "transfer_uncovered",
                "control_charges",
                "replay_charges",
            )
        },
        controls={
            p: {
                name: dict(bytes=row["bytes"], **service(row["tasks"]))
                for name, row in items.items()
            }
            for p, items in study["controls"].items()
        },
        resources=result["resources"],
        outcomes=outcomes,
        standalone=leads,
        cohorts={
            arm: {k: [row.get(k, 0) for row in rows] for k in columns}
            for arm, rows in cohorts.items()
        },
    )


def main(directory):
    root = destination("campaign", "desktop")
    out = current(root)
    brief = campaign.receipt(out)
    result = read(out / "report.json")
    check(report.brief(result) == brief, "brief")
    with TemporaryDirectory() as tmp:
        compact = extract(root, result, Path(tmp))
    compact["report_sha256"] = digest(out / "report.json")
    directory.mkdir()
    publish(directory / "summary.md", brief.encode())
    publish(directory / "review.json", canonical(compact) + b"\n")
    print(compact["study_sha256"], digest(directory / "review.json"))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
