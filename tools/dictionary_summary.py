"""Reconstruct diagnostic comparisons from immutable archives without a VM or GPU."""

from collections import Counter, defaultdict
import gzip
import json
from statistics import mean, stdev

from checkpoint5_summary import check, read, sha
from dictionary_cases import LOADS, diagnostic, panel_id, training
from dictionary_engine import winner
from dictionary_run import ARMS, history, manifest, u64, verify_panel

SIGNALS = (
    "key_store",
    "value_store",
    "key_use",
    "value_use",
    "key_correct",
    "value_correct",
    "binding",
)
FUNNEL = (
    "attempts",
    "copy",
    "fallback",
    "impossible",
    "invalid",
    "unchanged",
    "changed",
    "faulted",
    "viable",
    "behavior",
    "answers",
    "delivered_change",
    "status",
    "completion_gain",
    "completion_only",
    "both_complete",
    "improved",
    "savings",
    "perfect_savings",
)


def answers(c):
    return [a for a in c["answers"] if a is not None]


def verify_trial(t, case):
    values = answers(case)
    hits = [k for k, v in zip(values, t["outputs"], strict=True) if k == v]
    check(
        t["present"] == len(hits) - hits.count(0) and t["absent"] == hits.count(0),
        "wrong answer count",
    )
    check(
        0 <= t["work"] <= 4096
        and t["bill"] + t["wallet"] == case["wallet"]
        and 0 <= t["wallet"] <= case["wallet"]
        and sum(t["op_bill"]) == t["bill"]
        and sum(t["op_work"]) == t["work"],
        "ledger mismatch",
    )


def observe(trials, panel, counts):
    """Only compare matched, normally written prefixes and pairs of delivered responses."""
    check(len(trials) == 4, "missing diagnostics")
    values = [answers(c) for c in panel]
    finished = sum(t["status"] == "COMPLETE" for t in trials)
    point = dict(
        present=sum(t["present"] for t in trials),
        absent=sum(t["absent"] for t in trials),
        complete=finished,
        bill=sum(t["bill"] for t in trials),
    )
    point["binding"] = finished == 4 and point["present"] == point["absent"] == 8
    for name, pairs in (
        ("key", ((0, 1), (2, 3))),
        ("value", ((0, 2), (1, 3))),
        ("joint", ((0, 3), (1, 2))),
    ):
        if name != "joint":
            point[name + "_store"] = point[name + "_use"] = point[name + "_correct"] = False
        for i, j in pairs:
            a, b = trials[i], trials[j]
            if name != "joint":
                earlier = False
                for k in range(4):
                    tag = f"{name}.put{k + 1}."
                    if min(len(t["after_put"]) for t in (a, b)) <= k:
                        counts[tag + "unavailable"] += 1
                        continue
                    x, y = a["after_put"][k], b["after_put"][k]
                    check(len(x) == len(y) == 16, "prefix size")
                    counts[tag + ("different" if x != y else "same")] += 1
                    if k == 3:
                        point[name + "_store"] |= x != y
                        counts[name + ".transient"] += int(earlier and x == y)
                    earlier |= x != y
            for k, (x, y) in enumerate(zip(a["outputs"], b["outputs"], strict=True)):
                u, v = values[i][k], values[j][k]
                tag = name + (".present." if u else ".absent.")
                if x is None or y is None:
                    counts[tag + "unavailable"] += 1
                    continue
                good = x == u and y == v
                counts[tag + ("changed" if x != y else "equal")] += 1
                if good:
                    counts[tag + ("correct_change" if x != y else "correct_equal")] += 1
                if name != "joint" and x != y:
                    point[name + "_use"] = True
                    point[name + "_correct"] |= good
    # A stopped or silent pair is missing evidence of sensitivity. Only record
    # a definite loss when every comparison is available and none changed.
    for name in ("key", "value"):
        if not point[name + "_store"] and any(len(t["after_put"]) < 4 for t in trials):
            point[name + "_store"] = None
        if any(None in t["outputs"] for t in trials):
            for suffix in ("_use", "_correct"):
                if not point[name + suffix]:
                    point[name + suffix] = None
    return point


def behavior(trials):
    return tuple((t["status"], tuple(t["outputs"])) for t in trials)


def classify(receipt, parent, child, before, after):
    a, b = behavior(parent["trials"][12:]), behavior(child["trials"][12:])
    changed = parent["sha256"] != child["sha256"]
    faulted = any(t["status"] == "FAULT" for t in child["trials"])
    status = any(x[0] != y[0] for x, y in zip(a, b))
    different = any(x[1] != y[1] for x, y in zip(a, b))
    delivered = any(
        i is not None and j is not None and i != j for x, y in zip(a, b) for i, j in zip(x[1], y[1])
    )
    complete = before["complete"] == after["complete"] == 4
    delta = [after[k] - before[k] for k in ("present", "absent")]
    savings = complete and not different and after["bill"] < before["bill"]
    copy = receipt["u7"] == 0
    impossible = not copy and not receipt["structural"]
    invalid = receipt["structural"] and receipt["result"] != "APPLIED"
    gain = after["complete"] > before["complete"]
    check(not changed or receipt["result"] == "APPLIED", "rejected edit changed bytes")
    return Counter(
        dict(
            attempts=1,
            copy=int(copy),
            fallback=int(receipt["fallback"]),
            impossible=int(impossible),
            invalid=int(invalid),
            unchanged=int(not changed),
            changed=int(changed),
            faulted=int(faulted),
            viable=int(changed and after["complete"] == 4 and not faulted),
            behavior=int(a != b),
            answers=int(different),
            delivered_change=int(delivered),
            status=int(status),
            completion_gain=int(gain),
            completion_only=int(gain and not delivered),
            both_complete=int(complete),
            improved=int(complete and min(delta) >= 0 and max(delta) > 0),
            savings=int(savings),
            perfect_savings=int(savings and after["binding"]),
        )
    )


def selection(cells, panel, trials):
    for c, t in zip(panel, trials, strict=True):
        key = f"{c['load']}/{c['ports'][0][3]}/{c['pattern']}/{c['wallet']}"
        row = cells[key]
        row.update(traces=1, per_class=2, complete=int(t["status"] == "COMPLETE"))
        row.update({k: t[k] for k in ("present", "absent", "work", "bill")})
        row["rank_bill"] += t["bill"] if t["status"] == "COMPLETE" else c["wallet"]
        for n, op in enumerate(("GET", "PUT", "DELETE")):
            row[op + "_work"] += t["op_work"][n]
            row[op + "_bill"] += t["op_bill"][n]


def ancestry(rep, g, s, links):
    path = []
    while True:
        path.append([rep, g, s])
        if not g:
            return path[::-1]
        s = links[rep][g - 1][s]
        g -= 1


def analyze(folder, spec):
    """Keep two scored generations resident. Full per-birth evidence stays beside its frontier."""
    check(read(folder / "manifest.json") == spec, "manifest differs from protocol")
    latest = read(folder / "latest.json")
    check(latest["diagnostics"], "diagnostics disabled")
    ids = spec["replicates"]
    n = spec["population"]
    reps = {r: Counter(dict.fromkeys(FUNNEL, 0)) for r in ids}
    seen = {r: set() for r in ids}
    programs = {r: set() for r in ids}
    links = defaultdict(list)
    events = {r: {} for r in ids}
    cells = defaultdict(Counter)
    kinds = defaultdict(Counter)
    counts = Counter()
    signals = Counter()
    costs = Counter()
    previous = {}
    shared = []
    selected = []
    for rec in history(folder):
        g = rec["generation"]
        check([w["id"] for w in rec["worlds"]] == ids, "replicate order")
        work = traces = 0
        for w in rec["worlds"]:
            r = w["id"]
            rows = w["slots"]
            probe = w["probe"]["cases"]
            check(
                w["selection"] == training(spec["seed"], r, g, spec["loads"][g])
                and w["probe"] == diagnostic(spec["seed"], r)
                and panel_id(w["selection"]) == w["selection_hash"]
                and panel_id(w["probe"]) == w["probe_hash"],
                "panel drift",
            )
            check(
                len(rows) == len(w["bank"]) == n and w["winner"] == winner(rows),
                "population or winner",
            )
            verify_panel(rows, w["selection"]["cases"])
            old, points, paths = previous.get(r, (None, [], []))
            births = old["children"] if old else []
            shared.append(
                [
                    r,
                    g,
                    w["selection_hash"],
                    w["probe_hash"],
                    panel_id(w["bank"])
                    if not g
                    else [[c["receipt"]["pair"], c["receipt"]["u7"]] for c in births],
                ]
            )
            if g:
                check(len(births) == n, "offspring count")
                parents = [c["receipt"]["parent"] for c in births]
                links[r].append(parents)
                for j, pt in enumerate(points):
                    if j not in parents:
                        for key in SIGNALS:
                            if pt[key]:
                                signals[key + ".extinct"] += 1
                                events[r].setdefault(
                                    key + ".extinct",
                                    dict(
                                        id=[r, g - 1, j], point=pt, sha256=old["slots"][j]["sha256"]
                                    ),
                                )
            new_points = []
            new_paths = []
            for s, row in enumerate(rows):
                trials = row["trials"]
                for c, t in zip(w["selection"]["cases"] + probe, trials, strict=True):
                    verify_trial(t, c)
                    work += t["work"]
                    traces += 1
                    costs["bill"] += t["bill"]
                    costs[t["status"]] += 1
                selection(cells, w["selection"]["cases"], trials[:12])
                pt = observe(trials[12:], probe, counts)
                seen[r].add(behavior(trials[12:]))
                programs[r].add(row["sha256"])
                new_points.append(pt)
                info = dict(id=[r, g, s], point=pt, sha256=row["sha256"])
                path = {}
                before = {}
                if g:
                    b = births[s]
                    p = parents[s]
                    parent = old["slots"][p]
                    before = points[p]
                    check(
                        b["id"] == [r, g, s]
                        and b["parent_id"] == [r, g - 1, p]
                        and b["run"] == latest["run"]
                        and b["panel"] == w["probe_hash"]
                        and b["parent_hash"] == parent["sha256"]
                        and b["sha256"] == row["sha256"]
                        and b["material"] == w["bank"][s],
                        "parent join",
                    )
                    info.update(
                        parent_id=b["parent_id"],
                        parent_hash=b["parent_hash"],
                        parent=before,
                        edit=b["receipt"],
                    )
                    path = paths[p].copy()
                    if s:
                        result = classify(b["receipt"], parent, row, before, pt)
                        reps[r].update(result)
                        kinds[b["receipt"]["kind"]].update(result)
                        counts["edit." + b["receipt"]["result"]] += 1
                        if result["improved"]:
                            events[r].setdefault("improved", info)
                for key in SIGNALS:
                    if pt[key] is None:
                        signals[key + ".unavailable"] += 1
                        path.pop(key, None)
                    elif pt[key]:
                        signals[key] += 1
                        if before.get(key):
                            signals[key + ".retained"] += 1
                        path.setdefault(key, g)
                        events[r].setdefault(key, info)
                    elif before.get(key):
                        signals[key + ".lost"] += 1
                        events[r].setdefault(key + ".lost", info)
                        path.pop(key, None)
                for name in ("key", "value"):
                    if pt[name + "_use"] and name + "_store" in path:
                        delay = g - path[name + "_store"]
                        signals[f"{name}.delay.{delay}"] += 1
                        events[r].setdefault(name + ".delay", dict(info, delay=delay))
                new_paths.append(path)
            previous[r] = (w, new_points, new_paths)
            if g + 1 == len(spec["loads"]):
                j = w["winner"]
                selected.append(
                    dict(
                        id=[r, g, j],
                        sha256=rows[j]["sha256"],
                        material=w["bank"][j],
                        rank=rows[j]["rank"],
                    )
                )
                events[r]["winner"] = dict(id=[r, g, j], point=new_points[j], origins=new_paths[j])
        check((work, traces) == (rec["work"], rec["traces"]), "generation counters")
        costs.update(work=work, traces=traces)
    for r, ev in events.items():
        for item in ev.values():
            item["ancestry"] = ancestry(*item["id"], links)
        reps[r].update(behaviors=len(seen[r]), genomes=len(programs[r]))
        check(reps[r]["attempts"] == (n - 1) * (len(spec["loads"]) - 1), "short pair")
    check(
        costs["traces"] == latest["traces"] == spec["trace_cap"]
        and costs["work"] == latest["work"] <= spec["search_work_cap"],
        "exposure",
    )
    totals = Counter()
    for row in reps.values():
        totals.update(row)
    return dict(
        shared=panel_id(shared),
        history=panel_id(latest),
        replicates=reps,
        totals=totals,
        events=events,
        signals=signals,
        counts=counts,
        selection=cells,
        operators=kinds,
        costs=costs,
        winners=selected,
    )


def paired(a, b):
    check(a.keys() == b.keys(), "missing pair")
    delta = []
    for r in a:
        n = a[r]["attempts"]
        check(n == b[r]["attempts"] and n > 0, "unbalanced exposure")
        delta.append(1000 * (b[r]["improved"] - a[r]["improved"]) / n)
    return dict(
        ids=list(a),
        differences=delta,
        mean=mean(delta),
        se=stdev(delta) / len(delta) ** 0.5,
        wins=sum(d > 0 for d in delta),
        ties=delta.count(0),
        losses=sum(d < 0 for d in delta),
    )


def transfer_stats(root, arms, mode):
    winners = read(root / "winners.json")
    for arm, d in arms.items():
        check(
            winners[arm] == dict(mode=mode, history=d["history"], winners=d["winners"]),
            "winner seal",
        )
    folder = root / "transfer"
    index = read(folder / "index.json")
    check(index["winners"] == panel_id(winners), "transfer seal")
    result = {a: [] for a in ARMS}
    work = Counter()
    spec = manifest(mode, ARMS[0])
    for j, r in enumerate(spec["replicates"]):
        raw = gzip.decompress((folder / f"{r}.json.gz").read_bytes())
        check(sha(raw) == index["files"][str(r)], "transfer checksum")
        record = json.loads(raw)
        check(record["replicate"] == r and len(record["cases"]) == 326, "transfer geometry")
        for arm in ARMS:
            trials = record["results"][arm]
            for t, c in zip(trials, record["cases"], strict=True):
                verify_trial(t, c)
                work[arm] = u64(work[arm] + t["work"])
            directed = sum(
                t["status"] == "COMPLETE" and t["outputs"] == answers(c)
                for t, c in zip(trials[:6], record["cases"][:6])
            )
            loads = {}
            for i, load in enumerate(LOADS):
                start = 6 + 64 * i
                chunk = trials[start : start + 64]
                for k, c in enumerate(record["cases"][start : start + 64]):
                    check(
                        c["load"] == load
                        and len(answers(c)) == 8
                        and answers(c).count(0) == 4
                        and c["stream"]["key"]
                        == [
                            6 if mode == "pilot" else 706,
                            r,
                            0,
                            64 * i + k,
                            spec["transfer"]["domain"],
                        ],
                        "bank identity",
                    )
                p, a = [sum(t[key] for t in chunk) for key in ("present", "absent")]
                done = sum(t["status"] == "COMPLETE" for t in chunk)
                loads[load] = dict(
                    present=p,
                    absent=a,
                    per_class=256,
                    complete=done,
                    passed=done == 64 and min(p, a) >= 244,
                )
            result[arm].append(
                dict(
                    id=arms[arm]["winners"][j]["id"],
                    directed=directed,
                    loads=loads,
                    passed=directed == 6 and all(x["passed"] for x in loads.values()),
                    one_key=loads[1]["passed"],
                )
            )
    check(
        work == index["work"] and max(work.values()) <= spec["transfer"]["work_cap"],
        "transfer budget",
    )
    return dict(work=work, winners=result)


def analyze_pair(root, mode):
    arms = {a: analyze(root / a, manifest(mode, a)) for a in ARMS}
    left, right = arms.values()
    check(left["shared"] == right["shared"], "unmatched panels, founders or draws")
    effect = paired(left["replicates"], right["replicates"])
    first = {}
    for arm, d in arms.items():
        for ev in d["events"].values():
            for name, item in ev.items():
                if name == "winner":
                    continue
                r, g, s = item["id"]
                if name not in first or (g, r, s, arm) < tuple(first[name]["order"]):
                    first[name] = dict(arm=arm, order=[g, r, s, arm], **item)
    result = dict(arms=arms, paired=effect, first=first)
    result["transfer"] = transfer_stats(root, arms, mode)
    return result
