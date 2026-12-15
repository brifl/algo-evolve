"""One-step counterfactuals and within-lineage prefix histories for Checkpoint 8."""

from collections import Counter

from checkpoint5_summary import check
from dictionary_engine import order
from pressure import inherit, sensitivity
from priority_flow import observe_reads
from slot_priority import choices, permutation


def shadow(spec, g, w):
    """Hold this bank and these drawn pairs fixed. Never generate a counterfactual child."""
    rows = w["slots"]
    keys = [order(row, True) for row in rows]
    hashes = [row["sha256"] for row in rows]
    p = permutation(spec["seed"], w["id"], g, len(rows))["by_slot"]
    counts = Counter()
    for b in w.get("children", [])[1:]:
        receipt = b["receipt"]
        i, j = receipt["pair"]
        if i == j:
            counts["self"] += 1
        elif keys[i] != keys[j]:
            counts["unequal"] += 1
        else:
            counts["tied_slots"] += 1
            counts["tied_genomes"] += int(hashes[i] != hashes[j])
        d = min((i, j), key=lambda k: (keys[k], k))
        alt = min((i, j), key=lambda k: (keys[k], p[k]))
        check(receipt["parent"] == (d if spec["arm"] == "D" else alt), "shadow disagreement")
        counts["changed_parent_id"] += int(d != alt)
        counts["changed_parent_bytes"] += int(hashes[d] != hashes[alt])
    pick = choices(w, spec, g)
    check(pick[spec["arm"]] == w["winner"], "shadow winner")
    label = "elite" if "children" in w else "champion"
    counts[label + "_id_change"] += int(pick["D"] != pick["P"])
    counts[label + "_bytes_change"] += int(hashes[pick["D"]] != hashes[pick["P"]])
    return counts


def observe_bank(spec, g, w, old, prior, counts, result):
    """Track founder identity separately from material equality and from writer survival."""
    rows = w["slots"]
    elite = rows[w["winner"]]["sha256"]
    if g == 0:
        result.update(
            initial=elite,
            transitions=0,
            founder_shares=[],
            flow={},
            contests=Counter(),
            prefixes=[dict(events=Counter(), longest=0, first=None, origin=None) for _ in range(4)],
        )
    else:
        changed = elite != old["slots"][old["winner"]]["sha256"]
        result["transitions"] += changed
        counts["elite_transitions"] += changed
    result["matches_initial"] = elite == result["initial"]
    counts["winner_matches_initial"] += result["matches_initial"]
    counts["banks"] += 1
    counts["slots_matching_initial"] += sum(row["sha256"] == result["initial"] for row in rows)
    contests = shadow(spec, g, w)
    counts.update(contests)
    result["contests"].update(contests)
    states = []
    for s, row in enumerate(rows):
        parent = prior[old["children"][s]["receipt"]["parent"]] if g else None
        founder = parent[0] if g else s
        birth = [w["id"], g, s]
        ts = row["trials"][12:]
        points = []
        for i, stats in enumerate(result["prefixes"]):
            past = parent[1][i] if g else None
            now = sensitivity(ts, 2, i + 1)
            point = inherit(past, now, birth)
            event = point["event"]
            point["span"] = (past["span"] if g else 0) + 1 if now else 0
            points.append(point)
            stats["longest"] = max(stats["longest"], point["span"])
            if now:
                stats["first"] = stats["first"] or birth
            if event == "origin":
                stats["origin"] = stats["origin"] or birth
            for label in (["positive"] if now else []) + ([event] if event else []):
                stats["events"][label] += 1
                counts[f"put{i + 1}_{label}"] += 1
        check(
            points[3]["event"] == w["paths"][s]["event"]
            and points[3]["origin"] == w["paths"][s]["origin"],
            "fourth PUT path",
        )
        if points[1]["current"]:
            third = points[2]["current"]
            counts[
                "put3_erased" if third is False else "put3_retained" if third else "put3_unassessed"
            ] += 1
        states.append((founder, points))
        observe_reads(w["bank"][s], w["probe"]["cases"], ts, birth, counts, result["flow"])
    shares = Counter(x[0] for x in states)
    result["founder_shares"].append({str(k): v for k, v in shares.items()})
    counts["surviving_founders"] += len(shares)
    counts["largest_founder_family"] += max(shares.values())
    return states


def aggregate(reps):
    n = len(reps)
    return dict(
        initial_fraction=sum(x["matches_initial"] for x in reps.values()) / n,
        founder_max_mean_share=sum(
            max(x["founder_shares"][-1].values()) / sum(x["founder_shares"][-1].values())
            for x in reps.values()
        )
        / n,
        by_put=[
            dict(
                blocks=sum(x["prefixes"][i]["first"] is not None for x in reps.values()),
                origin_blocks=sum(x["prefixes"][i]["origin"] is not None for x in reps.values()),
                longest=max(x["prefixes"][i]["longest"] for x in reps.values()),
            )
            for i in range(4)
        ],
    )


def findings(data):
    p = data["effects"]["estimates"]["P-D"]["exact_two_sided_p"]
    lines = [
        "",
        f"Exact two-sided paired discordance p = {p:.6g}.",
        "",
        "The shadow comparisons hold each observed bank and pair fixed.",
        "",
        "|Arm|Self / unequal|Tied slots / distinct genomes|Changed parent IDs / bytes|Elite transitions|Final matches initial|Final choice changes (IDs / bytes)|",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for a, x in data["arms"].items():
        c = x["counts"]
        lines.append(
            f"|{a}|{c['self']} / {c['unequal']}|{c['tied_slots']} / {c['tied_genomes']}|"
            f"{c['changed_parent_id']} / {c['changed_parent_bytes']}|{c['elite_transitions']}|"
            f"{x['mechanism']['initial_fraction']:.1%}|{c['champion_id_change']} / {c['champion_bytes_change']}|"
        )
    for a, x in data["arms"].items():
        c = x["counts"]
        puts = x["mechanism"]["by_put"]
        lines += [
            "",
            f"{a} · Blocks with sensitivity after PUTs 1–4 {[s['blocks'] for s in puts]}. "
            f"Blocks with a verified origin at each prefix {[s['origin_blocks'] for s in puts]}. "
            f"PUT three erased {c['put3_erased']} of {c['put2_positive']} second-write differences "
            f"({c['put3_unassessed']} unassessed). Diagnostic GETs loaded original words "
            f"{c['before_overwrite']} times. {c['answers_from_memory']} delivered answers had a data path from memory. "
            f"One-key present hits {c['load1_present']}/{c['load1_per_class']}.",
        ]
    return lines
