"""Paired diagnostics and evidence-only reduction for the reread reuse analysis."""

from collections import Counter
from copy import deepcopy

import channel_memory as cm
from checkpoint5_summary import check, sha
from replacement_plan import material

PAIRED = ("repeated", "overwritten")


def panels(confirmation):
    cases = {**confirmation, "repeated": [], "overwritten": []}
    for trace in confirmation["C"]:
        ports = trace["ports"]
        a, b, u = (ports[i][1] for i in (0, 2, 4))
        check(a != b and u in (a, b) and {ports[i][1] for i in (5, 6)} == {a, b}, "C template")
        for name, channel in zip(PAIRED, (a if u == b else b, u), strict=True):
            twin = deepcopy(trace)
            twin["ports"][3][1] = channel
            twin["answers"] = cm.oracle(twin["ports"])
            cases[name].append(twin)
        check(sum(trace == cases[k][-1] for k in PAIRED) == 1, "original C member")
    return cases


def evaluate(cpu, program, cases):
    # The detailed scalar interface accepts up to sixteen trials at once.
    key = sha(material(program))
    out = {}
    for task, panel in cases.items():
        trials = []
        for start in range(0, len(panel), 16):
            world = dict(id=0, programs=[program], panel=panel[start : start + 16])
            row = cpu.evaluate([world])["worlds"][0][0]
            check(row["sha256"] == key, "evaluated material")
            trials.extend(row["trials"])
        out[task] = trials
    return out


def expected(trace):
    return [v for v in trace["answers"] if v is not None]


def complete(trial, trace):
    return trial["status"] == "COMPLETE" and trial["frames"] == len(trace["ports"])


def correct(trial, trace):
    return complete(trial, trace) and trial["outputs"] == expected(trace)


def summarize(trials, panel):
    totals = Counter()
    stops = Counter()
    first = None
    for i, (trial, t) in enumerate(zip(trials, panel, strict=True)):
        done = complete(trial, t)
        ok = correct(trial, t)
        stops[trial["status"]] += 1
        totals.update(
            traces=1,
            passed=int(ok),
            complete=int(done),
            wrong_complete=int(done and not ok),
            faults=int(trial["status"] == "FAULT"),
            present=trial["present"],
            absent=trial["absent"],
            work=trial["work"],
            bill=trial["bill"],
            touches=trial["touched"].bit_count(),
        )
        if not ok and first is None:
            first = dict(
                index=i,
                ports=t["ports"],
                wallet=t["wallet"],
                work=trial["work"],
                bill=trial["bill"],
                status=trial["status"],
                frames=trial["frames"],
                expected=expected(t),
                outputs=trial["outputs"],
            )
    return dict(**totals, stops=dict(stops), first_failure=first)


def failure(trial, t):
    if not complete(trial, t):
        return "stop"
    wrong = [
        i for i, (x, y) in enumerate(zip(trial["outputs"], expected(t), strict=True)) if x != y
    ]
    if not wrong:
        return "pass"
    if wrong[0] < 2:
        return "early"
    if len(wrong) > 1:
        return "both_final"
    final_frame = 5 if wrong[0] == 2 else 6
    return "replacement" if t["ports"][final_frame][1] == t["ports"][4][1] else "untouched"


def discordances(results, cases):
    counts = Counter(
        forward=0,
        reverse=0,
        selective=0,
        reverse_selective=0,
        untouched_forward=0,
        untouched_reverse=0,
        both_pass=0,
        both_fail=0,
    )
    reasons = Counter()
    witness = None
    for j, (x, y) in enumerate(zip(*(results[k] for k in PAIRED), strict=True)):
        r, o = (cases[k][j] for k in PAIRED)
        a, b = failure(x, r), failure(y, o)
        reasons[a + "/" + b] += 1
        if a == b == "pass":
            counts["both_pass"] += 1
        elif a == "pass":
            counts["reverse"] += 1
            counts["reverse_selective"] += int(b == "untouched")
        elif b == "pass":
            counts["forward"] += 1
            if a == "untouched":
                counts["selective"] += 1
                if witness is None:
                    witness = dict(
                        index=j,
                        repeated=x["outputs"],
                        overwritten=y["outputs"],
                        expected_repeated=expected(r),
                        expected_overwritten=expected(o),
                    )
        else:
            counts["both_fail"] += 1
        if complete(x, r) and complete(y, o):
            index = 2 + int(r["ports"][5][1] == r["ports"][4][1])
            v = expected(r)[index]
            counts["untouched_forward"] += int(x["outputs"][index] != v == y["outputs"][index])
            counts["untouched_reverse"] += int(x["outputs"][index] == v != y["outputs"][index])
    return dict(**counts, failure_pairs=dict(reasons), first_selective=witness)


def passed(summary, task):
    r = summary["tasks"][task]
    return r["passed"] == r["traces"] > 0


def classify(event, verified, undo):
    if not verified:
        return "unconfirmed_transition"
    if event["simultaneous"]:
        return "simultaneous"
    if undo is None:
        return "unresolved"
    if not passed(undo, "A"):
        return "broad_A_regression"
    b, c = passed(undo, "B"), passed(undo, "C")
    if not b and c:
        return "B_only_loss"
    if b:
        return "C_only_loss" if not c else "dispensable"
    d = undo["paired"]
    if d["selective"] and not d["reverse"] and not d["untouched_reverse"]:
        return "specific_reuse"
    return "B_C_loss_without_specificity"


def reduce_event(event, programs, observations, cases):
    check(set(programs) == set(observations), "variant coverage")
    check({"parent", "gain", "original", "sham"} <= programs.keys(), "missing controls")
    original = observations["original"]
    for k in ("sham", "restored"):
        if k in programs:
            check(
                material(programs[k]) == material(programs["original"])
                and observations[k] == original,
                "control mismatch",
            )
    check(
        ("restored" in programs)
        == ("reverted" in programs)
        == (event["mapping"]["status"] == "mapped"),
        "restoration coverage",
    )
    summaries = {}
    for k, trials in observations.items():
        tasks = {t: summarize(rows, cases[t]) for t, rows in trials.items()}
        check(
            set(tasks) == (set(cm.TASKS) if k in ("parent", "gain") else set(cases)),
            "task coverage",
        )
        raw = material(programs[k])
        summary = summaries[k] = dict(bytes=len(raw), sha256=sha(raw), tasks=tasks)
        if k not in ("parent", "gain"):
            summary["paired"] = discordances(trials, cases)
    check(all(passed(summaries["original"], t) for t in cm.TASKS), "anchor lost service")
    verified = not passed(summaries["parent"], "B") and passed(summaries["gain"], "B")
    return dict(
        confirmed=verified,
        classification=classify(event, verified, summaries.get("reverted")),
        controls_equal=True,
        variants=summaries,
    )
