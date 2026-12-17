"""Reduce scored generations and outgoing child edges, without a VM or a verdict cache."""

from collections import Counter
from pathlib import Path

from bank_report import ARMS
from checkpoint5_summary import check, read
from paired_stats import paired
from tie_report import diagnose, STEPS

CONFIG = Path(__file__).resolve().parents[1] / "configs/analyses/repair-history-v1.json"
RULES = read(CONFIG)["analysis"]
OUTCOMES = RULES["terminal_partition"]
AGES = RULES["follow_up_generations"]
ROUTES = ("no_passing_parent", "passing_children_failed")
FIELDS = ("any", "family", "continuous", "unchanged", "outside")
SLOTS = range(64)
LAST = 15


def follow(record):
    """Each edge byte gives the selected parent of that child, plus bit 6 for identity."""
    masks = record["masks"]
    edges = bytes.fromhex(record["edges"])
    check(
        len(masks) == 16
        and not masks[0]
        and all(0 <= v < 1 << 64 for v in masks)
        and len(edges) == 64 * LAST
        and max(edges) < 128
        and all(edges[i] & 64 for i in range(0, len(edges), 64)),
        "invalid generation or edge",
    )
    first = next((g for g, m in enumerate(masks) if m), None)
    check(set(record["ranks"]) == {str(g) for g in range(LAST) if masks[g]}, "rank coverage")
    family = continuous = unchanged = 0
    events, counts = [], []
    for g, passing in enumerate(masks):
        if g == first:
            family = continuous = unchanged = passing
        check(
            not (unchanged & ~continuous or continuous & ~family or continuous & ~passing),
            "lineage nesting",
        )
        counts.append(
            [
                v.bit_count()
                for v in (passing, passing & family, continuous, unchanged, passing & ~family)
            ]
        )
        if g == LAST:
            break
        outgoing = edges[g * 64 : (g + 1) * 64]
        child = masks[g + 1]
        if not (child or passing or family):
            continue
        selected = descendants = intact = copied = 0
        for s, edge in enumerate(outgoing):
            parent, bit = 1 << (edge & 63), 1 << s
            if passing & parent:
                selected |= bit
            if family & parent:
                descendants |= bit
            if continuous & parent:
                intact |= bit
            if edge & 64:
                check(bool(passing & parent) == bool(child & bit), "copy changed verdict")
                if unchanged & parent:
                    copied |= bit
        family, continuous, unchanged = descendants, intact & child, copied
        if passing:
            rows = record["ranks"][str(g)]
            check(len(rows) == 64, "historical rank width")
            winners, stage, _ = diagnose(
                [r[:5] + r[6:] for r in rows],
                [r[5] for r in rows],
                [(passing >> s) & 1 for s in SLOTS],
            )
            check(winners["full"] == outgoing[0] & 63, "elite parent rank")
            if not child:
                check(not selected & 1 and stage is not None, "passing elite lost")
                events.append([g, stage, ROUTES[int(bool(selected >> 1))]])
    final = masks[LAST]
    if first is None:
        outcome = "never"
    elif first == LAST:
        outcome = "first_at_final"
    elif not final:
        outcome = "lost_all"
    elif unchanged:
        outcome = "unchanged_chain"
    elif continuous:
        outcome = "edited_passing_chain"
    elif family & final:
        outcome = "recovered_family"
    else:
        outcome = "outside_first_family"
    check(int(bool(final)) == int(first is not None) - int(outcome == "lost_all"), "F = E - L")
    return dict(first=first, terminal=outcome, counts=counts, losses=events)


def empty():
    return dict(
        ever=0,
        lost=0,
        final=0,
        terminal=dict.fromkeys(OUTCOMES, 0),
        generation=[
            dict(
                g=g,
                proposals=63 * g,
                searching=0,
                new=0,
                cumulative=0,
                occupied=0,
                complete_losses=0,
                returns=0,
                passing_slots=dict.fromkeys(FIELDS, 0),
            )
            for g in range(16)
        ],
        follow_up={
            str(k): {str(g): dict.fromkeys(("n", *FIELDS), 0) for g in range(1, 16 - k)}
            for k in AGES
        },
        loss_context=dict(
            occupied_transitions=0,
            populations=0,
            events=0,
            by_stage={
                step: {route: dict(events=0, populations=0) for route in ROUTES} for step in STEPS
            },
        ),
    )


def add(arm, result):
    first, counts, events = result["first"], result["counts"], result["losses"]
    arm["ever"] += first is not None
    arm["final"] += bool(counts[-1][0])
    arm["lost"] += result["terminal"] == "lost_all"
    arm["terminal"][result["terminal"]] += 1
    prev = False
    for g, (row, values) in enumerate(zip(arm["generation"], counts, strict=True)):
        any_pass = bool(values[0])
        row["searching"] += first is None or first >= g
        row["new"] += first == g
        row["cumulative"] += first is not None and first <= g
        row["occupied"] += any_pass
        row["complete_losses"] += prev and not any_pass
        row["returns"] += any_pass and not prev and first != g
        for k, v in zip(FIELDS, values, strict=True):
            row["passing_slots"][k] += v
        prev = any_pass
    if first is not None:
        for age in AGES:
            if first + age <= LAST:
                cohort = arm["follow_up"][str(age)][str(first)]
                cohort["n"] += 1
                for k, v in zip(FIELDS, counts[first + age], strict=True):
                    cohort[k] += bool(v)
    loss = arm["loss_context"]
    loss["occupied_transitions"] += sum(bool(v[0]) for v in counts[:-1])
    loss["events"] += len(events)
    loss["populations"] += bool(events)
    for (step, route), n in Counter((s, r) for _, s, r in events).items():
        cell = loss["by_stage"][step][route]
        cell["events"] += n
        cell["populations"] += 1


def summarize(records, expected, checks=None):
    arms = {a: empty() for a in ARMS}
    tables = [Counter(), Counter()]
    first = [[0] * 16 for _ in range(16)]
    n = 0
    for b, pair in records:
        check(b == n and len(pair) == 2, "pair coverage")
        n += 1
        results = [follow(r) for r in pair]
        for arm, result in zip(arms.values(), results, strict=True):
            add(arm, result)
        i, j = [r["first"] or 0 for r in results]
        first[i][j] += 1
        tables[0][bool(i), bool(j)] += 1
        tables[1][bool(pair[0]["masks"][-1]), bool(pair[1]["masks"][-1])] += 1
    check(n == expected, "partial sample")
    for arm in arms.values():
        check(
            sum(arm["terminal"].values()) == n
            and arm["final"] == arm["ever"] - arm["lost"]
            and sum(g["complete_losses"] for g in arm["generation"])
            == arm["loss_context"]["events"],
            "terminal partition or losses",
        )
        for g in arm["generation"]:
            g["cumulative_rate"] = g["cumulative"] / n
    e, f = tables
    primary = paired(e[0, 0], e[1, 1], e[1, 0], e[0, 1])
    endpoint = dict(neither=f[0, 0], both=f[1, 1], Repeat_only=f[1, 0], Spread_only=f[0, 1])
    repeat, spread = arms.values()
    discovery = spread["ever"] - repeat["ever"]
    retention = repeat["lost"] - spread["lost"]
    gap = spread["final"] - repeat["final"]
    check(gap == discovery + retention and discovery == e[0, 1] - e[1, 0], "gap accounting")
    if checks:
        check(
            checks["final_pairs"] == endpoint
            and checks["final_available"] == {a: r["final"] for a, r in arms.items()}
            and gap == 324,
            "frozen endpoint",
        )
    return dict(
        pairs=n,
        primary=primary,
        final_pairs=endpoint,
        arms=arms,
        first_repeat_by_spread_zero_never=first,
        gap=dict(
            final=gap,
            ever=discovery,
            lost_repeat_minus_spread=retention,
            ever_per_1000=1000 * discovery / n,
            loss_term_per_1000=1000 * retention / n,
        ),
    )


def brief(report):
    study = report["study"]
    n = study["pairs"]
    p, gap = study["primary"], study["gap"]
    lines = [
        f"# Repair history · {report['freeze']['launch']['mode']} · {n:,} pairs",
        "",
        "Training | Ever | Lost by 15 | Final | Occupied transitions | Complete losses | Populations with loss",
        "---|---:|---:|---:|---:|---:|---:",
    ]
    for a in ARMS:
        r = study["arms"][a]
        loss = r["loss_context"]
        lines.append(
            f"{a} | {r['ever']} | {r['lost']} | {r['final']} | {loss['occupied_transitions']} | {loss['events']} | {loss['populations']}"
        )
    decision = {"right": "favors Spread", "left": "favors Repeat", None: "inconclusive"}[
        p["favors"]
    ]
    lines.extend(
        [
            "",
            f"Ever repaired. Repeat {p['left_rate']:.4%}, Spread {p['right_rate']:.4%}. "
            f"Difference {p['per_1000']:+.4f} per 1,000.",
            f"Neither {p['neither']}, both {p['both']}, Repeat only {p['left_only']}, Spread only {p['right_only']}.",
            f"Two-sided exact paired p = {p['p']:.6g} at 0.05, {decision}.",
        ]
    )
    if p["interval"]:
        lo, hi = p["interval"]
        lines.append(
            f"Spread share of discordances {p['right_share']:.3%} (exact 95% interval {lo:.3%}–{hi:.3%})."
        )
    lines.extend(
        [
            "",
            f"Final gap {gap['final']:+d} = ever difference {gap['ever']:+d} plus loss difference {gap['lost_repeat_minus_spread']:+d}.",
            "These terms share populations. The decomposition is descriptive.",
            "",
            "Terminal outcomes in order. Never, first at final, lost all, unchanged chain, edited passing chain, recovered family, outside first family.",
        ]
    )
    for a in ARMS:
        lines.append(f"- {a} " + ", ".join(str(study["arms"][a]["terminal"][k]) for k in OUTCOMES))
    lines.extend(
        [
            "",
            "See report.json for discovery timing, equal follow-up cohorts and historical elite losses. "
            "First success means passing the fixed 160 cases with eligible material in this population.",
            f"New verdicts {report['charges']['new']:,}. Executed {report['charges']['traces']:,} traces.",
        ]
    )
    return "\n".join(lines) + "\n"
