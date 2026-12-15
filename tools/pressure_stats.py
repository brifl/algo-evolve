"""Streaming full-evidence audit for the four-arm value pressure experiment."""

from collections import Counter, defaultdict
from statistics import mean, stdev

from checkpoint5_summary import check, read
from dictionary_cases import diagnostic, panel_id, training
from dictionary_engine import order, winner
from dictionary_run import births, history, u64, verify_panel
from dictionary_summary import answers, behavior, classify, observe, verify_trial
import pressure
from pressure import ARMS, exposure, paths, readout, sensitivity, verify_local
from pressure_archive import champions, matched_inputs, name, verify_transfer


def estimate(values):
    return dict(mean=mean(values), se=stdev(values) / len(values) ** 0.5)


def effects(blocks, arms=ARMS):
    samples = defaultdict(list)
    rows = []
    for rep, block in sorted(blocks.items()):
        check(set(block) == set(arms), "missing arm")
        if arms == "DP":
            diff = block["P"] - block["D"]
            rows.append(dict(replicate=rep, **block, **{"P-D": diff}))
            samples["P-D"].append(diff)
            continue
        a, b, c, d = (int(block[x]) for x in ARMS)
        values = {
            "B-A": b - a,
            "D-C": d - c,
            "C-A": c - a,
            "D-B": d - b,
            "interaction": d - c - b + a,
            "local": (b - a + d - c) / 2,
            "deferral": (c - a + d - b) / 2,
        }
        rows.append(dict(replicate=rep, **block, **values))
        for key, v in values.items():
            samples[key].append(v)
    results = {
        k: dict(
            **estimate(v),
            positive=sum(x > 0 for x in v),
            negative=sum(x < 0 for x in v),
            zero=v.count(0),
        )
        for k, v in samples.items()
    }
    counts = {}
    if arms == "DP":
        from math import comb

        e = results["P-D"]
        n = e["positive"] + e["negative"]
        tail = min(e["positive"], e["negative"])
        e["exact_two_sided_p"] = min(1.0, 2 * sum(comb(n, k) for k in range(tail + 1)) / 2**n)
    for a in arms:
        series = [int(r[a]) for r in rows]
        n = sum(series)
        counts[a] = dict(success=n, total=len(series), **estimate(series))
        if n == 0:
            counts[a]["upper95"] = 1 - 0.05 ** (1 / len(series))
    return dict(rows=rows, arms=counts, estimates=results)


def reasons(rows, children, deferred, counts, priority=None):
    keys = [order(row, deferred) for row in rows]
    labels = ["minimum", "total", "completed", "expense", "size"]
    for child in children[1:]:
        r = child["receipt"]
        i, j = r["pair"]
        check(
            r["parent"] == min((i, j), key=lambda k: (keys[k], priority[k] if priority else k)),
            "wrong tournament winner",
        )
        reason = next(
            (k for k, x, y in zip(labels, keys[i], keys[j]) if x != y), "self" if i == j else "slot"
        )
        counts["decided_" + reason] += 1
        counts["equal_contestants"] += int(rows[i]["sha256"] == rows[j]["sha256"])
        counts["identical_child"] += int(child["sha256"] == child["parent_hash"])
        if r.get("local", {}).get("chosen"):
            counts["local"] += 1
            counts["noop"] += int(r["local"]["noop"])


def validate_world(w, spec, old, g, run):
    rep = w["id"]
    n = spec["population"]
    rows = w["slots"]
    priority = w.get("priority", {}).get("by_slot")
    check(
        len(rows) == len(w["bank"]) == n
        and winner(rows, spec["deferred"], priority) == w["winner"],
        "population or rank",
    )
    check(
        w["selection"] == training(spec["seed"], rep, g, spec["loads"][g])
        and w["probe"] == diagnostic(spec["seed"], rep)
        and panel_id(w["selection"]) == w["selection_hash"]
        and panel_id(w["probe"]) == w["probe_hash"],
        "case identity",
    )
    verify_panel(rows, w["selection"]["cases"])
    if g:
        for s, (b, row) in enumerate(zip(old["children"], rows, strict=True)):
            check(
                b["id"] == [rep, g, s]
                and b["run"] == run
                and b["panel"] == w["probe_hash"]
                and b["sha256"] == row["sha256"]
                and b["material"] == w["bank"][s],
                "birth mismatch",
            )
    if g + 1 < len(spec["loads"]):
        children = w["children"]
        inputs = [
            dict(row, child=dict(material=b["material"], sha256=b["sha256"], receipt=b["receipt"]))
            for row, b in zip(rows, children, strict=True)
        ]
        check(
            children == births(inputs, spec, rep, g, run, w["probe_hash"], priority),
            "altered parent link",
        )
        for b in children:
            verify_local(spec, w["bank"][b["receipt"]["parent"]], b)
    check(w["paths"] == paths(w, g, old), "ancestry mismatch")


def tally(slot, program, panel, counts, hist):
    trials = slot["trials"]
    observed = [0] * 4
    for case, t in zip(panel, trials, strict=True):
        verify_trial(t, case)
        counts[t["status"]] += 1
        counts["traces"] += 1
        counts["work"] += t["work"]
        counts["bill"] += t["bill"]
        hist["paid_words"][t["touched"].bit_count()] += 1
        queries = sum(p[0] == 0 for p in case["ports"][: t["frames"]])
        counts["silent"] += t["outputs"][:queries].count(None)
        counts["unreached"] += len(t["outputs"]) - queries
        counts["partial"] += int(t["status"] != "COMPLETE" and t["frames"] > 0)
        for k, x in enumerate(t["executed"]):
            observed[k] += x
    code = program["main"] + [r for body in program["definitions"].values() for r in body]
    hist["rows"][len(code)] += 1
    hist["writes"][observed[1]] += 1
    counts["slots"] += 1
    counts["one_out"] += int(len(code) == 1 and code[0][0] == "OUT")
    for op, num in zip(("IN", "ST", "LD", "OUT"), observed):
        counts["has_" + op] += int(any(r[0] == op for r in code))
        counts["ran_" + op] += int(num > 0)
        counts["count_" + op] += num


def analyze_arm(folder, spec):
    check(read(folder / "manifest.json") == spec, "different manifest")
    front = read(folder / "latest.json")
    check(front["diagnostics"] and len(front["records"]) == len(spec["loads"]), "incomplete arm")
    ids = spec["replicates"]
    prior = {}
    totals = Counter()
    generations = []
    events = []
    origins = {}
    seen = {r: set() for r in ids}
    reps = {
        r: dict(
            first=None,
            unknown=0,
            ambiguous=0,
            founder=0,
            restored=0,
            present=None,
            binding=None,
            origins=0,
            readouts=0,
            through=len(spec["loads"]) - 1,
        )
        for r in ids
    }
    shared = []
    ancestry = {}
    for rec in history(folder):
        g = rec["generation"]
        counts = Counter()
        hist = defaultdict(Counter)
        check([w["id"] for w in rec["worlds"]] == ids, "bad blocks")
        for w in rec["worlds"]:
            r = w["id"]
            result = reps[r]
            old, points = prior.get(r, (None, None))
            validate_world(w, spec, old, g, front["run"])
            children = w.get("children", [])
            shared.append(matched_inputs(w, g))
            if "priority_rule" in spec:
                from priority_stats import observe_bank

                ancestry[r] = observe_bank(spec, g, w, old, ancestry.get(r), counts, result)
            if children:
                reasons(
                    w["slots"],
                    children,
                    spec["deferred"],
                    counts,
                    w.get("priority", {}).get("by_slot"),
                )
            parents = {b["receipt"]["parent"] for b in children}
            panel = w["selection"]["cases"] + w["probe"]["cases"]
            target = [answers(c) for c in panel[12:]]
            current = []
            for s, (row, path) in enumerate(zip(w["slots"], w["paths"], strict=True)):
                birth = [r, g, s]
                trials = row["trials"]
                ts = trials[12:]
                tally(row, w["bank"][s], panel, counts, hist)
                seen[r].add(behavior(ts))
                pt = observe(ts, panel[12:], counts)
                current.append(pt)
                counts["key_store"] += int(sensitivity(ts, 1) is True)
                counts["value_store"] += int(path["current"] is True)
                counts["key_readout"] += int(readout(ts, target, 1))
                counts["binding"] += int(pt["binding"])
                counts["early_value"] += int(any(sensitivity(ts, 2, i) is True for i in (1, 2)))
                counts["value_overwritten"] += int(
                    path["current"] is False and any(sensitivity(ts, 2, i) is True for i in (1, 2))
                )
                if pt["binding"]:
                    result["binding"] = result["binding"] or birth
                load = spec["loads"][g]
                for t in trials[:12]:
                    counts[f"load{load}_present"] += t["present"]
                    counts[f"load{load}_absent"] += t["absent"]
                    counts[f"load{load}_per_class"] += 2
                b = old["children"][s] if old else None
                p = b["receipt"]["parent"] if b else None
                past = old["paths"][p] if old else {}
                if path["present"]:
                    result["present"] = result["present"] or birth
                    counts["repeat_present" if past.get("ever_present") else "first_present"] += 1
                if g and s:
                    changes = classify(b["receipt"], old["slots"][p], row, points[p], pt)
                    counts.update(changes)
                    if changes["improved"]:
                        counts[
                            "restored_gain"
                            if past["best"][pt["present"]] >= pt["absent"]
                            else "new_gain"
                        ] += 1
                        counts[
                            "restored_absence"
                            if past["ever_absent_all"]
                            and path["absent_all"]
                            and points[p]["absent"] < 8
                            else "other_gain"
                        ] += 1
                    if pt["complete"] == points[p]["complete"] == 4:
                        deltas = [pt[k] - points[p][k] for k in ("present", "absent")]
                        counts["regressions"] += int(max(deltas) <= 0 and min(deltas) < 0)
                    mat = old["bank"][p]
                    if (
                        b["receipt"].get("local", {}).get("chosen")
                        and len(mat["main"]) == 1
                        and mat["main"][0][0] == "OUT"
                        and not mat["definitions"]
                    ):
                        counts["local_one_out"] += 1
                        counts["zero_register_only"] += int(
                            changes["changed"]
                            and not changes["behavior"]
                            and all(all(v == 0 for v in t["outputs"]) for t in ts)
                        )
                event = path["event"]
                if event:
                    counts["state_" + event] += 1
                if event in ("founder", "ambiguous", "unknown", "restored"):
                    result[event] += 1
                if event == "origin":
                    result["first"] = result["first"] or birth
                    result["origins"] += 1
                    origins[tuple(birth)] = dict(
                        id=birth, first_use=None, lag=None, first_loss=None, positive_final=0
                    )
                item = origins.get(tuple(path["origin"] or ()))
                used = readout(ts, target, 2)
                counts["value_readout"] += int(used)
                if item:
                    if used and item["first_use"] is None:
                        item.update(first_use=birth, lag=g - item["id"][1])
                        result["readouts"] += 1
                    if event == "lost" and not item["first_loss"]:
                        item["first_loss"] = birth
                    if not children and path["current"]:
                        item["positive_final"] += 1
                extinct = bool(children and path["current"] and s not in parents)
                counts["extinct"] += int(extinct)
                if (
                    event in ("origin", "lost", "restored", "ambiguous", "founder")
                    or used
                    or extinct
                    or pt["binding"]
                ):
                    events.append(
                        dict(
                            id=birth,
                            event=event,
                            origin=path["origin"],
                            parent=b["parent_id"] if b else None,
                            sha256=row["sha256"],
                            readout=used,
                            extinct=extinct,
                            binding=pt["binding"],
                        )
                    )
            prior[r] = (w, current)
        check(
            rec["work"] == counts["work"] and rec["traces"] == counts["traces"], "generation totals"
        )
        totals.update(counts)
        generations.append(dict(generation=g, counts=counts, histograms=hist))
    for r in ids:
        reps[r]["behaviors"] = len(seen[r])
    check(
        totals["attempts"] == spec["proposal_cap"]
        and totals["traces"] == front["traces"] == spec["trace_cap"]
        and u64(totals["work"]) == front["work"] <= spec["search_work_cap"],
        "work cap",
    )
    return dict(
        shared=panel_id(shared),
        history=panel_id(front),
        replicates=reps,
        totals=totals,
        generations=generations,
        events=events,
        origins=list(origins.values()),
        winners=champions(rec["worlds"], spec),
    )


def analyze(root, scope, protocol=pressure):
    specs = protocol.design(scope)
    sealed = read(root / "winners.json")
    batches = {}
    blocks = defaultdict(dict)
    winners = {a: [] for a in protocol.ARMS}
    common = {}
    for spec in specs:
        k = name(spec)
        arm = spec["arm"]
        state = batches[k] = analyze_arm(root / k, spec)
        check(
            common.setdefault(spec["cohort"], state["shared"]) == state["shared"],
            "unmatched blocks",
        )
        winners[arm].extend(state["winners"])
        for r, rep in state["replicates"].items():
            blocks[r][arm] = int(rep["first"] is not None)
    check(
        sealed
        == dict(
            scope=scope, banks=winners, histories={k: v["history"] for k, v in batches.items()}
        ),
        "changed champions",
    )
    transfer = verify_transfer(root, scope, sealed, protocol)
    work = u64(
        sum(v["totals"]["work"] for v in batches.values())
        + sum(w["work"] for items in transfer.values() for w in items)
    )
    check(work <= exposure(specs)["work"], "work cap")
    check(
        len(blocks) == sum(len(s["replicates"]) for s in specs) // len(protocol.ARMS),
        "missing pairs",
    )
    return dict(
        batches=batches, effects=effects(blocks, protocol.ARMS), transfer=transfer, work=work
    )
