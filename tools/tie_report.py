"""Re-rank fixed slots without the VM. Only join held-out verdicts after all choices."""

from collections import Counter
from fractions import Fraction

from bank_report import ARMS
from checkpoint5_summary import check
from opportunity import rank

RULES = ("full", "expense", "priority")
CONTRASTS = (("full", "priority"), ("full", "expense"), ("expense", "priority"))
STEPS = ("service", "expense", "size", "priority")
COST = ("work", "bill", "expense", "bytes")


def choose(scores, priorities):
    """Return survivors at each filter and winners. Scores never include validation."""
    check(sorted(priorities) == list(range(len(scores))), "slot priorities")
    keys = [rank([0, 0, *s[:5], p]) for s, p in zip(scores, priorities, strict=True)]
    tied = list(range(len(keys)))
    stages = {}
    for name, length in zip(STEPS, (3, 4, 5, 6), strict=True):
        best = min(keys[i][:length] for i in tied)
        tied = stages[name] = [i for i in tied if keys[i][:length] == best]
    groups = dict(full=stages["size"], expense=stages["expense"], priority=stages["service"])
    winners = {rule: min(group, key=priorities.__getitem__) for rule, group in groups.items()}
    return winners, groups, stages


def diagnose(scores, priorities, passed):
    winners, groups, stages = choose(scores, priorities)
    check(len(passed) == len(scores) and any(passed), "unavailable bank")
    removed = next(
        (step for step, slots in stages.items() if not any(passed[i] for i in slots)), None
    )
    expected = {k: Fraction(sum(passed[i] for i in g), len(g)) for k, g in groups.items()}
    return winners, removed, expected


def costs(row):
    return [row[i] for i in (5, 6, 3, 4)]


def election(data, arm, panel):
    bank = data["banks"][arm]
    slots, priorities = bank["slots"], bank["priority"]
    j = 1 + ARMS.index(panel)
    programs = data["programs"]
    rows = [programs[h][j] for h in slots]
    passed = [programs[h][0] for h in slots]
    winners, removed, expected = diagnose(rows, priorities, passed)
    full = winners["full"]
    check(
        len(slots) == 64
        and full == bank["winners"][j]
        and slots[full] == bank["winner_ids"][j]
        and (removed is None) == bool(passed[full]),
        f"archived Full mismatch at {data['pair']} {arm} {panel}",
    )
    return rows, passed, winners, removed, expected


def describe(data):
    result = {}
    for arm in ARMS:
        if arm not in data["banks"]:
            result[arm] = None
            continue
        bank = data["banks"][arm]
        result[arm] = {}
        for panel in ARMS:
            rows, passed, wins, miss, expected = election(data, arm, panel)
            best = min(
                (i for i, v in enumerate(passed) if v),
                key=lambda i: rank([0, 0, *rows[i][:5], bank["priority"][i]]),
            )
            result[arm][panel] = dict(
                miss=miss,
                passing_slots=sum(passed),
                expected={k: str(v) for k, v in expected.items()},
                choices={
                    k: dict(
                        slot=i,
                        sha256=bank["slots"][i],
                        priority=bank["priority"][i],
                        passed=passed[i],
                        hits_and_completions=rows[i][:3],
                        **dict(zip(COST, costs(rows[i]), strict=True)),
                    )
                    for k, i in dict(**wins, best_passing=best).items()
                },
            )
    return dict(pair=data["pair"], arms=result)


def comparison(n):
    # Skipped banks remain in neither. They never contribute an observed cost.
    return dict(
        both=0,
        neither=n,
        rescue=0,
        loss=0,
        costs={
            group: dict(n=0, before=[0] * 4, after=[0] * 4, delta=[0] * 4)
            for group in ("available", "rescue", "loss", "both")
        },
    )


def observe(c, a, b, rows, passed):
    group = (("neither", "rescue"), ("loss", "both"))[passed[a]][passed[b]]
    c["neither"] -= 1
    c[group] += 1
    for key in ("available", group):
        if key == "neither":
            continue
        sums = c["costs"][key]
        sums["n"] += 1
        for i, (x, y) in enumerate(zip(costs(rows[a]), costs(rows[b]), strict=True)):
            sums["before"][i] += x
            sums["after"][i] += y
            sums["delta"][i] += y - x


def cell(n):
    return dict(
        available=0,
        wins=dict.fromkeys(RULES, 0),
        misses=dict.fromkeys(STEPS, 0),
        expected=dict.fromkeys(RULES, Fraction()),
        changes={f"{a}_{b}": comparison(n) for a, b in CONTRASTS},
    )


def finish(row, n):
    available, wins = row["available"], row["wins"]
    check(sum(row["misses"].values()) == available - wins["full"], "miss attribution")
    row["capture"] = {k: v / available if available else None for k, v in wins.items()}
    row["expected_exact"] = {k: str(v) for k, v in row["expected"].items()}
    row["expected"] = {k: float(v) for k, v in row["expected"].items()}
    for a, b in CONTRASTS:
        c = row["changes"][f"{a}_{b}"]
        net = c["rescue"] - c["loss"]
        check(
            c["both"] + c["neither"] + c["rescue"] + c["loss"] == n
            and c["both"] + c["loss"] == wins[a]
            and c["both"] + c["rescue"] == wins[b]
            and net == wins[b] - wins[a]
            and all(
                s["n"] == (available if k == "available" else c[k]) for k, s in c["costs"].items()
            ),
            "switch accounting",
        )
        c.update(net=net, per_1000=net * 1000 / n)
    direct, size, expense = row["changes"].values()
    check(direct["net"] == size["net"] + expense["net"], "net decomposition")


def summarize(records, n, checks=None):
    cells = {arm: {p: cell(n) for p in ARMS} for arm in ARMS}
    logical, unique, seen = Counter(), Counter(), set()
    count = 0
    for data in records:
        count += 1
        for h, (_, *scores) in data["programs"].items():
            for tag, score in zip(data["panels"], scores, strict=True):
                if (tag, h) not in seen:
                    seen.add((tag, h))
                    unique.update(traces=12, work=score[5], bill=score[6])
        for arm in data["banks"]:
            for panel, row in cells[arm].items():
                rows, passed, wins, miss, expected = election(data, arm, panel)
                row["available"] += 1
                if miss:
                    row["misses"][miss] += 1
                for rule, i in wins.items():
                    row["wins"][rule] += passed[i]
                    row["expected"][rule] += expected[rule]
                for a, b in CONTRASTS:
                    observe(row["changes"][f"{a}_{b}"], wins[a], wins[b], rows, passed)
                logical.update(
                    traces=len(rows) * 12,
                    work=sum(r[5] for r in rows),
                    bill=sum(r[6] for r in rows),
                )
    for arm in ARMS:
        for panel, row in cells[arm].items():
            finish(row, n)
            if checks:
                check(
                    row["available"] == checks["available"][arm]
                    and row["wins"]["full"] == checks["full"][arm][panel],
                    "frozen Full totals",
                )
    if checks:
        check(
            count == checks["available_pair_ids"]
            and logical["traces"] == checks["max_logical_traces"],
            "frozen coverage",
        )
    return dict(
        pairs=n,
        available_pairs=count,
        logical=dict(logical),
        unique=dict(unique),
        cost_sum_fields=list(COST),
        cells=cells,
    )


def brief(report):
    t = report["study"]
    lines = [
        f"# Service ties · {report['freeze']['launch']['mode']} · {t['pairs']:,} pairs",
        "",
        "Full → Priority on each fixed bank. Net per 1,000 includes banks without a repair.",
        "",
        "Panel | Training | Available | Both | Neither | Rescues | Losses | Net/1,000",
        "---|---|---:|---:|---:|---:|---:|---:",
    ]
    for panel in ARMS:
        for arm in ARMS:
            row = t["cells"][arm][panel]
            c = row["changes"]["full_priority"]
            lines.append(
                f"{panel} | {arm} | {row['available']} | {c['both']} | {c['neither']} | "
                f"{c['rescue']} | {c['loss']} | {c['per_1000']:+.5f}"
            )
    lines.extend(
        [
            "",
            "Wins and uniform slot expectations in Full, Expense, Priority order. "
            "First loss of the last repair in service, expense, size, priority order.",
            "",
        ]
    )
    for panel in ARMS:
        for arm in ARMS:
            row = t["cells"][arm][panel]
            wins = "/".join(str(row["wins"][k]) for k in RULES)
            means = "/".join(f"{row['expected'][k]:.2f}" for k in RULES)
            miss = "/".join(str(row["misses"][k]) for k in STEPS)
            lines.append(
                f"- {panel} on {arm} training. Wins {wins}, expected {means}, misses {miss}."
            )
    lines.extend(
        [
            "",
            "Descriptive only. Charges cover the same 12 election traces in available banks. "
            "See report.json for both steps, paired cost sums and denominators.",
            f"Executed {report['executed']['traces']:,} of {t['logical']['traces']:,} logical traces "
            f"in {report['resources']['elapsed_s']:.1f} s through worker exit.",
        ]
    )
    return "\n".join(lines) + "\n"
