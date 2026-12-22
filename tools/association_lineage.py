"""Seal a single ABF nominee per island. Reduce verified evidence with no VM."""

from collections import Counter
from time import perf_counter

from bank_store import release_material
import association as a
import association_eval as ae
import channel_memory as cm
from checkpoint5_summary import check, sha
import discovery_eval as ev
import discovery_lineage as dl
from discovery_store import STRIDE
import zero_eval as ze
import zero_lineage as zl
from zero_spacing import performance


def screen_plan(store, i, banks, engine=None, pools=None, width=1, admit=lambda: None):
    arm = a.ARMS[i % 2]
    screen = ev.lookup(
        store,
        "screen",
        (r for b in banks for r in b),
        engine,
        pools[arm] if pools else None,
        width,
        admit,
        version=3,
        scope=arm + ".",
    )
    masks = {v: ze.flags(row, ae.TASKS) for v, row in screen.items()}
    flags = [[masks[v] for v in bank] for bank in banks]
    edges = store.edges(i)
    plan = zl.nominate(banks, edges, flags, {a.PRIMARY: (1, 7)})
    # Only use screen data. Never promote the descriptive near miss or a terminal.
    scores = {
        raw: (
            joint.bit_count(),
            ordinary.bit_count(),
            sum(t["passes"].bit_count() for t in screen[raw].values()),
        )
        for raw, (ordinary, joint) in masks.items()
        if joint != 7
    }
    best = max(
        (
            (scores[v], -age, -slot)
            for age, bank in enumerate(banks)
            if age
            for slot, v in enumerate(bank)
            if v in scores
        ),
        default=None,
    )
    if best:
        _, age, s = best
        lineage = dl.nomination_path(banks, edges, -age, -s)
        plan[a.NEAR] = dict(
            age=-age,
            slot=-s,
            **lineage,
            bits=[list(flags[j][k]) for j, k in enumerate(lineage["samples"])],
        )
    return plan, flags, screen


def task_row(r):
    return {
        k: r[k]
        for k in (
            "traces",
            "complete",
            "hits",
            "offered",
            "work",
            "bill",
            "touches",
            "failure",
            *ev.ERRORS,
        )
    } | {"passed": r["passes"].bit_count()}


def lead(role, item, banks, receipt, confirmed, transfer, screen, diagnostic):
    raw, scalar = zl.validate_replay(item, banks, receipt, confirmed, transfer, screen)
    probes = ae.probe_result(receipt["probes"], diagnostic)
    origin, verified, shifted = [
        list(ze.flags(rows, ae.TASKS))
        for rows in (receipt["founder"], scalar["confirmation"], scalar["transfer"])
    ]
    gates = dict(
        founder=origin[1] != 7,
        confirmation=verified[1] == 7,
        transfer=shifted[1] == 7,
        **{k: v["verified"] for k, v in probes.items()},
    )
    stretch = all(scalar["transfer"][k]["failure"] is None for k in ("C", "zero_C"))
    return dict(
        generation=item["age"] * STRIDE,
        slot=item["slot"],
        founder_slot=item["origin"],
        sha256=sha(raw),
        evidence_sha256=cm.key(receipt),
        structure=dl.structure(raw),
        edits=item["edits"],
        structure_edits=receipt["structure_edits"],
        path_cost=receipt["path_cost"],
        joint_AB=zl.trajectory(item["bits"]),
        sampled_joint_ABF=[j * STRIDE for j, b in enumerate(item["bits"]) if b[1] == 7],
        founder_flags=origin,
        confirmation_flags=verified,
        transfer_flags=shifted,
        gates=gates,
        probes=probes,
        fault_pairs=ae.fault_result(receipt["probes"]),
        verified=role == a.PRIMARY and all(gates.values()),
        stretch_C=stretch,
        confirmation={k: task_row(r) for k, r in scalar["confirmation"].items()},
        transfer={k: task_row(r) for k, r in scalar["transfer"].items()},
    )


def terminal_counts(plan, flags, edges):
    carriers = [s for s, b in enumerate(flags[-1]) if b[1] == 7]
    descendants = []
    if a.PRIMARY in plan:
        item = plan[a.PRIMARY]
        for slot in carriers:
            if dl.path(edges, len(flags) - 1, slot)[item["age"] * STRIDE] == item["slot"]:
                descendants.append(slot)
    return dict(joint_slots=carriers, nominee_descendants=descendants)


def summary(entries):
    selected = [e["leads"][a.PRIMARY] for e in entries if a.PRIMARY in e["leads"]]
    winners = [x for x in selected if x["verified"]]
    near = []
    faults = Counter()
    matched = Counter()
    for entry in entries:
        leads = entry["leads"]
        matched.update(leads[a.TERMINAL]["fault_pairs"])
        for row in leads[a.TERMINAL]["confirmation"].values():
            faults.update({k: row[k] for k in ("traces", "complete", *ev.ERRORS)})
        if a.NEAR in leads:
            m = leads[a.NEAR]
            near.append(
                dict(
                    island=entry["island"],
                    generation=m["generation"],
                    passed=sum(r["passed"] for r in m["confirmation"].values()),
                )
            )
    return dict(
        nominated=len(selected),
        without_nomination=len(entries) - len(selected),
        failures=dict(Counter(k for x in selected for k, v in x["gates"].items() if not v)),
        verified=len(winners),
        stretch_pass=sum(x["stretch_C"] for x in winners),
        stretch_tested=len(winners),
        terminal_islands=sum(bool(e["terminal"]["joint_slots"]) for e in entries),
        terminal_descendants=sum(bool(e["terminal"]["nominee_descendants"]) for e in entries),
        terminal_confirmation=dict(faults),
        terminal_fault_pairs=dict(matched),
        best_near=sorted(near, key=lambda x: (-x["passed"], x["island"]))[:3],
    )


def accounting(store, progress, admit):
    # Progress only after proof verification, decompression and charging. Never
    # report the completed island count as the denominator of this separate pass.
    start = perf_counter()
    admit()
    total = store.db.execute("SELECT count(*) FROM cache").fetchone()[0]
    admit()
    done = 0

    def advance(batch):
        nonlocal done
        done += batch
        check(done <= total, "verdict count")
        progress("accounting", done, total)

    progress("accounting", 0, total)
    result = {
        arm: zl.charges(store, admit, arm + ".", a.COUNTS, verified=advance) for arm in a.ARMS
    }
    check(done == total, "unaccounted verdicts")
    admit()
    store.accounting_s = perf_counter() - start
    return result


def reduction(store, pins, pools, progress, admit):
    search = store.get("search")
    check(
        store.get("cache_identity") == cm.key([store.get("freeze"), pins["pools"], 3]),
        "cache scope",
    )
    origins = store.get("origins")
    check(len(set(origins)) == len(origins) == pins["pairs"], "independent origins")
    plans, catalog = [], []
    for i in range(2 * pins["pairs"]):
        admit()
        arm = a.ARMS[i % 2]
        banks = store.observations(i, pins["rounds"])
        plan, flags, screen = screen_plan(store, i, banks)
        check(plan == store.get("choice", i), "changed nomination")
        plans.append(plan)
        confirm, shift = dl.requested(banks, plan)
        confirmed = ev.lookup(store, "confirmation", confirm, version=3, scope=arm + ".")
        shifted = ev.lookup(store, "transfer", shift, version=3, scope=arm + ".")
        evidence = store.get("replay", i)
        check(evidence.keys() == plan.keys(), "replay coverage")
        leads = {
            role: lead(
                role,
                item,
                banks,
                evidence[role],
                confirmed,
                shifted,
                screen,
                pools[arm]["diagnostic"],
            )
            for role, item in plan.items()
        }
        catalog.append(
            dict(
                island=i,
                pair=i // 2,
                arm=arm,
                origin=origins[i // 2],
                leads=leads,
                lucky=[s for s, b in enumerate(flags[0]) if b[1] == 7],
                terminal=terminal_counts(plan, flags, store.edges(i)),
            )
        )
        if "selection" in pins:
            from selection_metrics import observations

            catalog[-1]["screen"] = observations(flags)
        release_material()
        progress("reduction", i + 1, 2 * pins["pairs"])
    check(store.get("nominations") == cm.key([search, plans]), "changed choices")
    checks = [x["leads"].get(a.PRIMARY, {}).get("verified", False) for x in catalog]
    paired = dl.table(checks[::2], checks[1::2])
    counts = {arm: summary(catalog[j::2]) for j, arm in enumerate(a.ARMS)}
    hits = counts["Opaque"]["verified"]
    extra = {}
    if "selection" in pins:
        from selection_metrics import by_arm

        extra.update(selection=pins["selection"], effort=by_arm(store))
    return dict(
        title=pins["title"],
        track=a.TRACK,
        channel_version=3,
        engineering=pins["engineering"],
        pairs=pins["pairs"],
        origins=len(set(origins)),
        search=search,
        nominations=store.get("nominations"),
        paired=paired,
        orientation="Opaque minus Addressed",
        opaque_origins=hits,
        milestone=not pins["engineering"]
        and hits >= a.SPEC["assessment"]["milestone_opaque_origins"],
        arms=counts,
        catalog=catalog,
        controls=store.get("controls"),
        validation=accounting(store, progress, admit),
        **extra,
    )


def brief(report):
    s = report["study"]
    t = s["paired"]
    total = s["search"]["totals"]
    mode = "Engineering fixture only" if s["engineering"] else "Fixed campaign"
    lines = [
        f"# {s['title']} · {mode}",
        "",
        f"Opaque verified joint ABF in {s['opaque_origins']}/{s['origins']} independent starts. Recurrence milestone · {s['milestone']}.",
        f"Opaque only {t['right_only']}, Addressed only {t['left_only']}, both {t['both']}, neither {t['neither']}.",
        f"Opaque minus Addressed {t['per_1000']:+.3f} per 1,000. Exact paired p = {t['p']:.6g}.",
        f"95% interval for Opaque share of discordances · {t['interval'] or 'no discordances'}.",
        "",
        "Encoding | Nominated | None | Verified | Joint C among verified | Terminal carriers (islands) | Nominee descendants (islands)",
        "---|---:|---:|---:|---:|---:|---:",
    ]
    for arm, x in s["arms"].items():
        lines.append(
            f"{arm} | {x['nominated']} | {x['without_nomination']} | {x['verified']} | {x['stretch_pass']}/{x['stretch_tested']} | {x['terminal_islands']} | {x['terminal_descendants']}"
        )
    lines.append("")
    for arm, x in s["arms"].items():
        r = x["terminal_confirmation"]
        key = arm.lower()
        lines.extend(
            [
                f"{arm} selection · {total[key + '_completed']:,} complete, {total[key + '_faults']:,} address faults.",
                f"Terminal slot 0 · {r['complete']:,}/{r['traces']:,} complete, {r['faults']:,} faults, {r['false_hits']:,} decoy false hits, {r['lost_rereads']:,} lost rereads, {r['zero_substitutions']:,} nonzero answers after writing zero.",
                f"Faults for the same terminal programs on matched query twins · {x['terminal_fault_pairs']}.",
                f"Failed gates (overlap) · {x['failures']}.",
                "Verified islands · "
                + str(
                    [
                        e["island"]
                        for e in s["catalog"]
                        if e["arm"] == arm and e["leads"].get(a.PRIMARY, {}).get("verified")
                    ][:8]
                ),
                "Near misses by confirmation traces · " + str(x["best_near"]),
                "",
            ]
        )
    lines.append(
        f"{total['nonelite_proposals']:,} proposals, {total['changed']:,} changes, {total['copies']:,} copies, {total['rejected']:,} rejects."
    )
    lines.append(
        f"{total['selection_traces']:,} traces, {total['scheduled_queries']:,} offered queries, {total['work']:,} primitive work, {total['bill']:,} credits."
    )
    if "resources" in report:
        lines += performance(report)
    return "\n".join(lines) + "\n"
