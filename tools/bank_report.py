"""One availability test per matched population pair, descriptive election contrasts."""

from collections import Counter
import csv
import gzip

from checkpoint5_summary import canonical, check, sha
from paired_stats import paired

ARMS = ("Repeat", "Spread")
RULES = ("original", "Repeat", "Spread")


def flags(bank, verdicts):
    slots = bank["slots"]
    winners = bank["winners"]
    check(
        len(slots) == 64
        and sorted(bank["priority"]) == list(range(64))
        and len(winners) == 3
        and all(0 <= i < 64 for i in winners)
        and bank["winner_ids"] == [slots[i] for i in winners],
        "bank map",
    )
    passed = [h for h in slots if verdicts[h][0]]
    win = [int(verdicts[slots[i]][0]) for i in winners]
    check(not any(win) or passed, "winner without availability")
    return [int(bool(passed)), *win, len(passed), len(set(passed))]


def contrast(table):
    return dict(
        neither=table[0, 0],
        both=table[1, 1],
        left_only=table[1, 0],
        right_only=table[0, 1],
        delta=table[0, 1] - table[1, 0],
    )


def summarize(pairs):
    rows = {
        a: dict(available=0, winners=dict.fromkeys(RULES, 0), slots=[0] * 65, distinct=[0] * 65)
        for a in ARMS
    }
    within = {arm: Counter() for arm in ARMS}
    between = {k: Counter() for k in ("availability", *RULES)}
    n = 0
    for b, left, right in pairs:
        check(b == n, "unordered pair")
        n += 1
        for arm, (available, *rest) in zip(ARMS, (left, right), strict=True):
            original, r, s, slots, distinct = rest
            check(
                0 <= distinct <= slots <= 64
                and bool(distinct) == bool(slots) == bool(available)
                and max(original, r, s) <= available,
                "bank outcomes",
            )
            row = rows[arm]
            row["available"] += available
            row["slots"][slots] += 1
            row["distinct"][distinct] += 1
            for k, hit in zip(RULES, [original, r, s], strict=True):
                row["winners"][k] += hit
            within[arm][r, s] += 1
        for i, k in enumerate(between):
            between[k][left[i], right[i]] += 1
    for a, row in rows.items():
        row["misses"] = {k: row["available"] - v for k, v in row["winners"].items()}
        row["switch"] = contrast(within[a])
    a = contrast(between.pop("availability"))
    test = paired(a["neither"], a["both"], a["left_only"], a["right_only"])
    between = {k: contrast(t) for k, t in between.items()}
    left, right = rows.values()
    for k in RULES:
        check(
            between[k]["delta"] == a["delta"] + left["misses"][k] - right["misses"][k],
            "miss decomposition",
        )
    interaction = right["switch"]["delta"] - left["switch"]["delta"]
    check(interaction == between["Spread"]["delta"] - between["Repeat"]["delta"], "interaction")
    return dict(pairs=n, primary=test, rows=rows, between=between, interaction=interaction)


def case(item, verdicts):
    result = {}
    for name, bank in zip(ARMS, item["banks"], strict=True):
        result[name] = dict(
            flags=flags(bank, verdicts), slots=bank["winners"], winner_ids=bank["winner_ids"]
        )
    return dict(pair=item["pair"], panels=item["panels"], arms=result)


def reduce(store, path, progress, admit):
    usage = Counter()
    n = store.get("seal")["pairs"]

    def entries(writer):
        for start, end, items, _, _ in store.batches("election"):
            admit()
            for item in items:
                verdicts = store.outcomes(item)
                record = case(item, verdicts)
                proofs.write(bytes.fromhex(sha(canonical(record))))
                result = [record["arms"][name]["flags"] for name in ARMS]
                for bank in item["banks"]:
                    for h in bank["slots"]:
                        _, traces, work, bill = verdicts[h]
                        if traces:
                            usage["eligible_slots"] += 1
                            usage["traces"] += traces
                            usage["work"] += work
                            usage["bill"] += bill
                writer.writerow([item["pair"], *result[0], *result[1]])
                yield item["pair"], *result
            if start % 100 == 0 or end == n:
                progress("reduction", end, n)

    with (
        gzip.open(path, "wt", newline="") as f,
        (path.parent / "cases.sha256").open("wb") as proofs,
    ):
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["pair"] + [a + "_" + k for a in ARMS for k in ("any", *RULES, "slots", "distinct")]
        )
        report = summarize(entries(writer))
    check(report["pairs"] == n, "missing pairs")
    usage["maximum_traces"] = usage["eligible_slots"] * 160
    return dict(**report, logical_validation=usage)


def brief(report):
    t = report["primary"]
    n = report["pairs"]
    rows = report["rows"]
    scope = "Engineering fixture" if report["engineering"] else "Exploratory archive analysis"
    text = [
        f"# Final banks · {scope} · {n:,} pairs",
        "",
        "Training | Any pass | Original | Fresh Repeat | Fresh Spread",
        "---|---:|---:|---:|---:",
    ]
    for a in ARMS:
        r = rows[a]
        text.append(" | ".join(map(str, [a, r["available"], *[r["winners"][k] for k in RULES]])))
    favored = {"right": "Spread", "left": "Repeat", None: "inconclusive"}[t["favors"]]
    text.extend(
        [
            "",
            f"Availability Repeat {t['left_rate']:.4%}, Spread {t['right_rate']:.4%}. "
            f"Spread minus Repeat {t['per_1000']:+.4f} per 1,000.",
            f"Neither {t['neither']}, both {t['both']}, Repeat alone {t['left_only']}, Spread alone {t['right_only']}.",
            f"Exact two-sided paired p = {t['p']:.6g} at 0.05. Decision {favored}.",
        ]
    )
    if t["interval"]:
        lo, hi = t["interval"]
        text.append(
            f"Spread share of discordances {t['right_share']:.3%} (exact 95% interval {lo:.3%}–{hi:.3%})."
        )
    else:
        text.append("No discordances. The share is undefined.")
    text.extend(["", "Descriptive comparisons on the same 160 new cases."])
    for a in ARMS:
        r = rows[a]
        c = r["switch"]
        misses = ", ".join(str(r["misses"][k]) for k in RULES)
        text.append(
            f"{a} banks missed {misses} (original, Repeat, Spread). "
            f"Changing Repeat to Spread gained {c['right_only']} and lost {c['left_only']}."
        )
    for k in RULES:
        c = report["between"][k]
        text.append(
            f"{k} winner gap {c['delta']:+d} (Spread alone {c['right_only']}, Repeat alone {c['left_only']})."
        )
    text.append(
        f"Difference in election effects across training schedules {report['interaction']:+d}."
    )
    if not report["engineering"]:
        text.append(
            "The earlier 457 and 919 used the original test. Availability measures survival to generation 15. An inconclusive test cannot establish equality."
        )
    text.append(
        "See report.json for slot and distinct-program histograms, coverage, costs and pins."
    )
    return "\n".join(text) + "\n"
