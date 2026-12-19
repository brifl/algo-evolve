"""Sampled descent, deterministic nominations and evidence-only reduction."""

from collections import Counter
from itertools import permutations
import json
import zlib

from bank_store import release_material
import channel_memory as cm
from checkpoint5_summary import check, sha
import discovery_eval as ev
from discovery_store import STRIDE
from history_store import decode
from paired_stats import paired
from replacement_plan import material


def prefix(bits):
    return next((k for k in range(3) if not bits & (1 << k)), 3)


def _trace_path(edges, age, slot):
    slots = [slot]
    edits = 0
    for g in reversed(range(age * STRIDE)):
        # The destination byte names both the parent and whether this child changed.
        edge = edges[g * 64 + slot]
        edits += edge >> 6
        slot = edge & 63
        slots.append(slot)
    slots.reverse()
    return slots, edits


def path(edges, age, slot):
    """Return the slot at every generation, from founder to sampled endpoint."""
    return _trace_path(edges, age, slot)[0]


def nomination_path(banks, edges, age, slot):
    """Evidence shared by both discovery protocols after they select an endpoint."""
    slots, edits = _trace_path(edges, age, slot)
    return dict(
        origin=slots[0],
        slots=bytes(slots).hex(),
        samples=slots[::STRIDE],
        edits=edits,
        proposals=63 * (len(slots) - 1),
        sha256=sha(banks[age][slot]),
    )


def gain(bits, start, d, finish):
    levels = list(map(prefix, bits))
    return (
        bits[0] == 0
        and 0 < start < len(bits) - 1
        and levels[start] == d
        and levels[-1] >= finish > d
        and all(not x & (1 << d) for x in bits[:-1])
        and min(levels[start:]) >= d
    )


def nominate(banks, edges, flags):
    """Carry each sampled ancestry forward. Recheck winners independently backward."""
    check(len(edges) == (len(banks) - 1) * STRIDE * 64, "edge coverage")
    paths = [[s] for s in range(64)]
    chosen = {}
    for age in range(1, len(banks)):
        for g in range((age - 1) * STRIDE, age * STRIDE):
            paths = [paths[x & 63] for x in edges[g * 64 : (g + 1) * 64]]
        paths = [p + [s] for s, p in enumerate(paths)]
        for slot, p in enumerate(paths):
            level = prefix(flags[age][slot])
            origin = prefix(flags[0][p[0]])
            for d in range(origin + 1, level + 1):
                chosen.setdefault("ABC"[:d], dict(age=age, slot=slot, claim=d))
        if "chain" not in chosen:
            for s in sorted(range(64), key=lambda s: (-prefix(flags[age][s]), s)):
                level = prefix(flags[age][s])
                if level < 2:
                    break
                p = paths[s]
                bits = [flags[j][k] for j, k in enumerate(p)]
                for start in range(1, age):
                    d = prefix(bits[start])
                    if (
                        d in (1, 2)
                        and gain(bits, start, d, level)
                        and banks[start][p[start]] != banks[age][s]
                    ):
                        chosen["chain"] = dict(age=age, slot=s, claim=level, start=start, d=d)
                        break
                if "chain" in chosen:
                    break
    chosen["champion"] = dict(age=len(banks) - 1, slot=0, claim=prefix(flags[-1][0]))
    for item in chosen.values():
        item.update(nomination_path(banks, edges, item["age"], item["slot"]))
        bits = [flags[g][k] for g, k in enumerate(item["samples"])]
        if "d" in item:
            check(gain(bits, item["start"], item["d"], item["claim"]), "wrong sampled ancestry")
        item["bits"] = bits
    return chosen


def materials(banks, item):
    return [banks[j][s] for j, s in enumerate(item["samples"])]


def flags(banks, screen):
    return [[ev.bits(screen[v]) for v in bank] for bank in banks]


def requested(banks, choices):
    confirm, transfer = [], []
    for name, item in choices.items():
        samples = materials(banks, item)
        confirm.extend(samples if name == "chain" else [samples[0], samples[-1]])
        transfer.append(samples[-1])
    return confirm, transfer


def qualifies(item, bits):
    if "d" in item:
        return gain(bits, item["start"], item["d"], item["claim"])
    return prefix(bits[0]) < item["claim"] <= prefix(bits[-1])


def assess(store, engine, cpu, pins, pools, width, progress, admit):
    seal = store.get("search")
    check(
        seal and all(cm.key(v) == pins["pools"][k] for k, v in pools.items()),
        "unsealed search or pools",
    )
    n = pins["pairs"] * 2
    choices = []
    for i in range(n):
        admit()
        banks = store.observations(i, pins["rounds"])
        screen = ev.lookup(
            store, "screen", (v for bank in banks for v in bank), engine, pools, width, admit
        )
        plan = nominate(banks, store.edges(i), flags(banks, screen))
        store.bind("choice", plan, i)
        choices.append(plan)
        progress("screen", i + 1, n)
    store.bind("nominations", cm.key([seal, choices]))
    for i, plan in enumerate(choices):
        admit()
        banks = store.observations(i, pins["rounds"])
        confirm, transfer = requested(banks, plan)
        confirmed = ev.lookup(store, "confirmation", confirm, engine, pools, width, admit)
        ev.lookup(store, "transfer", transfer, engine, pools, width, admit)
        if store.get("replay", i) is None:
            checks = {}
            for name, item in plan.items():
                samples = materials(banks, item)
                records, receipt = store.path_records(i, item["slots"])
                replay = cpu.request(
                    "replay_path",
                    founder=decode(samples[0]),
                    records=records,
                )
                check(
                    replay["samples"] == list(map(sha, samples))
                    and material(replay["program"]) == samples[-1],
                    "path replay mismatch",
                )
                checks[name] = dict(samples=replay["samples"], **receipt)
                if name != "chain":
                    checks[name]["replay"] = ev.scalar_check(
                        cpu, samples[-1], pools, dict(confirmation=confirmed[samples[-1]])
                    )
                    continue
                evidence = []
                for age, t in ((item["start"], item["d"]), (item["age"], item["claim"])):
                    raw = samples[age]
                    expected = dict(
                        screen=ev.lookup(store, "screen", [raw])[raw], confirmation=confirmed[raw]
                    )
                    evidence.append(
                        dict(
                            age=age,
                            sha256=sha(raw),
                            replay=ev.scalar_check(cpu, raw, pools, expected),
                            intervention=ev.intervention(cpu, raw, pools, cm.TASKS[t - 1]),
                        )
                    )
                checks[name]["witnesses"] = evidence
            store.bind("replay", checks, i)
        progress("confirmation", i + 1, n)
    if store.get("controls") is None:
        store.bind("controls", ev.compare_controls(cpu, pools))


def table(left, right):
    pairs = list(zip(left, right, strict=True))
    return paired(
        *(pairs.count(x) for x in [(False, False), (True, True), (True, False), (False, True)])
    )


def structure(raw):
    p = decode(raw)
    defs = list(p["definitions"].values())
    refs = [r[1] for body in [p["main"], *defs] for r in body if r[0] == "CALL"]
    return dict(
        bytes=len(raw),
        definitions=len(defs),
        unique_bodies=len({cm.key(x) for x in defs}),
        static_calls=len(refs),
        referenced=len(set(refs)),
    )


def signature(row):
    return tuple(tuple(row[t]["probe"]) for t in cm.TASKS)


def reduction(store, pins, pools, progress, admit):
    """Read only persisted banks, choices, cache and checks. No VM or random draws."""
    search = store.get("search")
    n = pins["pairs"] * 2
    last = pins["rounds"] // STRIDE
    cohorts = [[Counter() for _ in range(last + 1)] for _ in cm.ARMS]
    availability = []
    catalog = []
    plans = []
    unusual = {}
    audit = Counter()
    samples = []
    for i in range(n):
        admit()
        banks = store.observations(i, pins["rounds"])
        screen = ev.lookup(store, "screen", (v for bank in banks for v in bank))
        bits = flags(banks, screen)
        plan = nominate(banks, store.edges(i), bits)
        check(plan == store.get("choice", i), "changed nomination")
        plans.append(plan)
        first = Counter()
        series = []
        seen = old = 0
        changes = [Counter() for _ in banks]
        for g, cost in store.db.execute("SELECT g,cost FROM turns WHERE island=? ORDER BY g", (i,)):
            c = json.loads(cost)
            changes[g // STRIDE + 1].update(
                {k: c[k] for k in ("changed", "rejected", "perfect", "work", "bill")}
            )
        for j, bank in enumerate(banks):
            c = cohorts[i % 2][j]
            c["generation"] = j * STRIDE
            c.update(changes[j])
            proposals = 63 * STRIDE if j else 0
            c.update(
                islands=1,
                distinct_within_islands=len(set(bank)),
                births=64 * STRIDE if j else 0,
                proposals=proposals,
                copies=proposals - changes[j]["changed"] - changes[j]["rejected"],
            )
            levels = list(map(prefix, bits[j]))
            level = max(levels)
            series.append(level)
            for d in range(1, 4):
                tag = cm.TASKS[:d]
                c[tag + "_slots"] += sum(v >= d for v in levels)
                c[tag + "_islands"] += level >= d
                c[tag + "_losses"] += old >= d > level
                c[tag + "_returns"] += old < d <= level and seen >= d
                if level >= d and d > seen:
                    first[tag] = j * STRIDE
                c[cm.TASKS[d - 1] + "_independent_slots"] += sum(
                    bool(x & (1 << (d - 1))) for x in bits[j]
                )
            seen, old = max(level, seen), level
            probes = set()
            for slot, raw in enumerate(bank):
                sig = signature(screen[raw])
                probes.add(sig)
                mask, where = unusual.get(sig, (0, (j, slot, i)))
                unusual[sig] = (mask | (1 << (i // 2)), min(where, (j, slot, i)))
            c["distinct_probes_within_islands"] += len(probes)
        availability.append(series)
        confirm, transfer = requested(banks, plan)
        verified = ev.lookup(store, "confirmation", confirm)
        shifted = ev.lookup(store, "transfer", transfer)
        replays = store.get("replay", i)
        leads = {}
        for name, item in plan.items():
            chain = name == "chain"
            raws = materials(banks, item)
            check(list(map(sha, raws)) == replays[name]["samples"], "path identity")
            tested = raws if chain else [raws[0], raws[-1]]
            verdicts = [ev.bits(verified[v]) for v in tested]
            confirmed = qualifies(item, verdicts)
            receipt = replays[name]
            audit["replayed_edges"] += receipt["edges"]
            if chain:
                witnesses = receipt["witnesses"]
                check(len(witnesses) == 2, "witness count")
                for w in witnesses:
                    check(w["sha256"] == sha(raws[w["age"]]), "witness identity")
                    audit.update(ev.costs(w["replay"].values()))
                    probe = w["intervention"]
                    audit.update(
                        prefix_work=probe["controls"]["prefix_work"],
                        prefix_bill=probe["controls"]["prefix_bill"],
                    )
                    for trial in probe["trials"]:
                        audit.update(
                            diagnostic_traces=1,
                            diagnostic_work=trial["work"],
                            diagnostic_bill=trial["bill"],
                        )
                    for direction in probe["controls"].get("directions", []):
                        for trial in direction:
                            audit.update(forks=1, fork_work=trial["work"], fork_bill=trial["bill"])
                scalar = witnesses[-1]["replay"]
            else:
                scalar = receipt["replay"]
                audit.update(ev.costs(scalar.values()))
            clean = chain and all(w["intervention"]["clean"] for w in witnesses)
            leads[name] = dict(
                sha256=item["sha256"],
                generation=item["age"] * STRIDE,
                slot=item["slot"],
                founder_slot=item["origin"],
                edits=item["edits"],
                proposals=item["proposals"],
                prefix=prefix(item["bits"][-1]),
                confirmed_gain=confirmed,
                confirmation=verdicts,
                transfer=ev.bits(shifted[raws[-1]]),
                state_dependence=clean,
                path_cost=receipt["path_cost"],
                evidence_sha256=cm.key(receipt),
                dynamic_calls=sum(t["calls"] for t in scalar["confirmation"].values()),
                structure=structure(raws[-1]),
                work=sum(r["work"] for r in verified[raws[-1]].values()),
                bill=sum(r["bill"] for r in verified[raws[-1]].values()),
            )
        catalog.append(
            dict(
                island=i,
                pair=i // 2,
                arm=cm.ARMS[i % 2],
                origin=store.get("origins")[i // 2],
                first_observed=dict(first),
                leads=leads,
            )
        )
        samples.append(
            bool(
                "chain" in leads
                and leads["chain"]["confirmed_gain"]
                and leads["chain"]["state_dependence"]
            )
        )
        release_material()
        progress("reduction", i + 1, n)
    check(store.get("nominations") == cm.key([search, plans]), "nomination seal")
    contrast = table(samples[1::2], samples[::2])
    hits = contrast["pairs"] - contrast["neither"]
    checks = cm.DESIGN["checks"]
    charges = {}
    failures = {}
    for pool in ("screen", "confirmation", "transfer"):
        total = Counter()
        stops = Counter()
        for index, (data,) in enumerate(
            store.db.execute("SELECT result FROM cache WHERE pool=?", (pool,))
        ):
            if index % 4096 == 0:
                admit()
            result = json.loads(zlib.decompress(data))
            total.update(ev.costs([result]))
            total["unique"] += 1
            for task, r in result.items():
                if r["failure"]:
                    stops[task + "_" + r["failure"][1]] += 1
        check(total["traces"] <= checks["max_" + pool + "_traces"], "validation bound")
        charges[pool] = dict(total)
        failures[pool] = dict(stops)
    entry = 3072 // STRIDE if last >= 64 else 0
    endpoints = {}
    for d in range(1, 4):
        events = [(s[entry] >= d, s[-1] >= d) for s in availability]
        endpoints[cm.TASKS[:d]] = {}
        for label, fn in (
            ("entry", lambda a, b: a),
            ("end", lambda a, b: b),
            ("gain", lambda a, b: b and not a),
            ("loss", lambda a, b: a and not b),
        ):
            values = [fn(*x) for x in events]
            endpoints[cm.TASKS[:d]][label] = table(values[1::2], values[::2])
    pairs = {(t["ports"][0][1], t["ports"][1][1]) for t in pools["transfer"]["C"]}
    all_pairs = set(permutations(cm.DESIGN["task"]["transfer_channels"], 2))
    rare = sorted((mask.bit_count(), *where, sig) for sig, (mask, where) in unusual.items())[:16]
    controls = store.get("controls")
    return dict(
        title=cm.TITLE,
        track=cm.TRACK,
        engineering=pins["engineering"],
        pairs=n // 2,
        search=search,
        nominations=store.get("nominations"),
        pair_hits=hits,
        milestone=bool(hits >= 2 and not pins["engineering"]),
        paired=contrast,
        orientation="Progressive minus Mixed",
        entry=entry * STRIDE,
        endpoints=endpoints,
        cohorts=dict(zip(cm.ARMS, cohorts, strict=True)),
        catalog=catalog,
        validation=charges,
        failures=failures,
        controls=controls,
        control_charges=ev.costs(v["tasks"] for pool in controls.values() for v in pool.values()),
        replay_charges=dict(audit),
        transfer_tested=sorted(pairs),
        transfer_uncovered=sorted(all_pairs - pairs),
        rare=rare,
    )
