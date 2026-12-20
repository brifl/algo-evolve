"""Checkpoint 29 — Algorithm Discovery. Compact the verified campaign and inspect stored draws."""

from collections import Counter
from contextlib import closing
import json
from math import ceil
import zlib

import association as task
import campaign
from checkpoint5_summary import check, inventory, read, sha
from discovery import current, destination
import discovery_eval as ev
from discovery_store import Archive, STRIDE, WINDOW
from history_store import decode
from opportunity import fingerprint, rank, rows
from paired_results import digest
from replacement_plan import material
from spacing_contest import verify as verify_draws

REPORT = "c8f44aab6d38b7d156897e6bf4603c0b1d3bb9f7b4133ee67b8f05d690b374ba"


def outcomes(entries, role):
    leads = [e["leads"][role] for e in entries if role in e["leads"]]
    groups = Counter()
    for lead in leads:
        tasks = lead["confirmation"]
        hits = tuple(sum(t["hits"][k] for t in tasks.values()) for k in range(3))
        groups[(*lead["confirmation_flags"], *hits)] += 1
    return dict(
        islands=len(leads),
        confirmation=[
            dict(ordinary=o, joint=j, hits=hits, count=count)
            for (o, j, *hits), count in sorted(groups.items())
        ],
        gates=dict(Counter(k for lead in leads for k, ok in lead["gates"].items() if ok)),
        opaque_only_faults=dict(Counter(lead["fault_pairs"]["opaque_only"] for lead in leads)),
    )


def example(store, island, generation, slot):
    check(generation % STRIDE == 0, "not a sampled bank")
    raw = bytes.fromhex(json.loads(store.bank(island, generation))[slot])
    return dict(
        island=island, generation=generation, slot=slot, sha256=sha(raw), program=decode(raw)
    )


def contest(store, case):
    i, g, slot = (case[k] for k in ("island", "generation", "slot"))
    # Both the pre-birth scores and the destinations' incoming edges are in this turn.
    (log,) = store.db.execute("SELECT log FROM turns WHERE island=? AND g=?", (i, g)).fetchone()
    bank = rows(zlib.decompress(log), 0)
    draws = verify_draws(bank, g, task.SEEDS["search"], i // 2)
    check(fingerprint(case["program"]) == bank[slot][0], "parent material")
    meetings = []
    for k, draw in draws.items():
        if slot in draw:
            winner = bank[k][10]
            rival = example(store, i, g, winner)
            check(fingerprint(rival["program"]) == bank[winner][0], "winner material")
            meetings.append(dict(destination=k, draw=draw, winner=rival, score=bank[winner][2:8]))
    return dict(
        island=i,
        generation=g,
        slot=slot,
        score=bank[slot][2:8],
        rank=1 + sum(rank(r) < rank(bank[slot]) for r in bank),
        elite_parent=bank[0][10],
        offspring=[k for k, r in enumerate(bank) if r[10] == slot],
        contests=meetings,
    )


def perfect_panels(store, expected):
    # Use the verified window counts to locate rare perfect rows. No VM or new screens.
    records = []
    for i, base, cost in store.db.execute("SELECT island,g,cost FROM turns ORDER BY g,island"):
        n = json.loads(cost)["perfect"]
        if not n:
            continue
        start = len(records)
        (log,) = store.db.execute(
            "SELECT log FROM turns WHERE island=? AND g=?", (i, base)
        ).fetchone()
        data = zlib.decompress(log)
        for offset in range(WINDOW):
            g = base + offset
            for slot, row in enumerate(rows(data, offset)):
                if row[2] + row[3] != 48 or row[4] != 12:
                    continue
                item = dict(
                    island=i, generation=g, slot=slot, hits=row[2:4], mixed=bool((i // 2 + g) % 2)
                )
                if g % STRIDE == 0:
                    item.update(example(store, i, g, slot))
                    check(fingerprint(item["program"]) == row[0], "scored material")
                    raw = material(item["program"])
                    screen = ev.lookup(
                        store, "screen", [raw], version=3, scope=task.ARMS[i % 2] + "."
                    )[raw]
                    item["screen_passed_tested"] = {
                        k: [v["passes"].bit_count(), v["traces"]] for k, v in screen.items()
                    }
                records.append(item)
        check(len(records) - start == n, "perfect row count")
    check(len(records) == expected, "perfect panel coverage")
    return records


def inspect(store, study):
    cases = {}
    for i in (377, 620, 750):
        lead = study["catalog"][i]["leads"][task.NEAR]
        case = example(store, i, lead["generation"], lead["slot"])
        check(case["sha256"] == lead["sha256"], "near miss material")
        case.update(
            probes=lead["probes"],
            confirmation={
                k: {f: t[f] for f in ("passed", "traces", "hits", "offered", *ev.ERRORS)}
                for k, t in lead["confirmation"].items()
            },
            transfer_flags=lead["transfer_flags"],
        )
        cases[str(i)] = case
    return dict(
        near_misses=cases,
        score_fields=["nonzero", "zero", "completed", "expense", "bytes", "priority"],
        contest=contest(store, cases["377"]),
        perfect_panels=perfect_panels(store, study["search"]["totals"]["perfect"]),
    )


def compact(root):
    out = current(root)
    campaign.receipt(out)
    check(digest(out / "report.json") == REPORT, "expected verified publication")
    r = read(out / "report.json")
    study = r["study"]
    job = r["freeze"]["launch"]
    pins = r["freeze"]["pins"]
    first = root / "attempt-0001"
    status, progress = read(first / "status.json"), read(first / "progress.json")
    cursor = read(first / "cursor.json")
    check(
        status["launch_sha256"] == task.cm.key(read(first / "launch.json"))
        and status["raw"] == inventory(first / "raw")
        and job["spent"] == ceil(status["elapsed_s"])
        and job["spent"] + job["seconds"] == job["approved"]
        and cursor["durable_rounds"] == study["search"]["totals"]["island_rounds"],
        "attempt accounting",
    )
    db = root / "data/history.sqlite"
    check(
        pins["science"]["design"] == task.KEY
        and digest(root / "data/engine") == pins["binary"]
        and not any(db.parent.glob("history.sqlite-*"))
        and digest(db) == r["store_sha256"],
        "expected sealed archive",
    )
    store = Archive(db, readonly=True)
    with closing(store.db):
        details = inspect(store, study)
    roles = {}
    controls = {}
    for j, arm in enumerate(task.ARMS):
        entries = study["catalog"][j::2]
        roles[arm] = {name: outcomes(entries, name) for name in (task.NEAR, task.TERMINAL)}
        roles[arm]["passing_founders"] = sum(len(e["lucky"]) for e in entries)
        controls[arm] = {
            name: dict(
                confirmation=c["confirmation"]["flags"],
                transfer=c["transfer"]["flags"],
                confirmation_faults=sum(t["faults"] for t in c["confirmation"]["tasks"].values()),
                joint_C=all(c["transfer"]["tasks"][k]["failure"] is None for k in ("C", "zero_C")),
            )
            for name, c in study["controls"][arm].items()
        }
    return dict(
        **{k: v for k, v in study.items() if k not in ("catalog", "controls")},
        controls=controls,
        roles=roles,
        diagnostic=details,
        study_sha256=task.cm.key(study),
        report_sha256=REPORT,
        store_sha256=r["store_sha256"],
        store_bytes=r["store_bytes"],
        pins=pins,
        approved_s=job["approved"],
        spent_s=job["spent"],
        first=dict(
            error=status["error"],
            elapsed_s=status["elapsed_s"],
            cursor=cursor,
            phase=progress["phase"],
            completed=progress["completed"],
            pulse_age_s=progress["sampled"] - progress["updated"],
            bounds=progress["device_peaks"],
            monitor=status["monitor"],
        ),
        resumed=dict(
            elapsed_s=r["resources"]["elapsed_s"],
            monitor=r["resources"]["monitor"],
            phase_s={k: v["wall_s"] for k, v in r["phases"].items()},
        ),
    )


if __name__ == "__main__":
    print(json.dumps(compact(destination("campaign", "desktop", task)), sort_keys=True, indent=2))
