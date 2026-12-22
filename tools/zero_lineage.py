"""Seal first hits before confirmation. Reduce from persisted evidence without a VM."""

from collections import Counter
from contextlib import nullcontext
import json
import zlib

from bank_store import release_material
from checkpoint5_summary import check, sha
import discovery_eval as ev
import discovery_lineage as dl
from discovery_store import STRIDE, task_for
from engine_pool import paired_blocks
from history_store import decode
from opportunity import ROW
from replacement_plan import material
import zero_eval as ze
import zero_write as zw

ROLES = zw.DESIGN["assessment"]["slots"]
ORDINARY, PARTIAL, FULL, TERMINAL = ROLES
CLAIMS = {ORDINARY: (0, 7), PARTIAL: (1, 3), FULL: (1, 7)}


def serves(bits, role, claims=CLAIMS):
    index, mask = claims[role]
    return bits[index] & mask == mask


def nominate(banks, edges, flags, claims=CLAIMS):
    check(len(edges) == (len(banks) - 1) * STRIDE * 64, "edge coverage")
    founders = list(range(64))
    chosen = {}
    for age in range(1, len(banks)):
        for g in range((age - 1) * STRIDE, age * STRIDE):
            founders = [founders[v & 63] for v in edges[g * 64 : g * 64 + 64]]
        for s, bits in enumerate(flags[age]):
            for role in claims:
                if (
                    role not in chosen
                    and serves(bits, role, claims)
                    and not serves(flags[0][founders[s]], role, claims)
                ):
                    chosen[role] = (age, s)
    chosen[TERMINAL] = (len(banks) - 1, 0)
    result = {}
    for role, (age, slot) in chosen.items():
        lineage = dl.nomination_path(banks, edges, age, slot)
        bits = [list(flags[j][s]) for j, s in enumerate(lineage["samples"])]
        check(
            role == TERMINAL
            or (not serves(bits[0], role, claims) and serves(bits[-1], role, claims)),
            "wrong founder or endpoint",
        )
        result[role] = dict(age=age, slot=slot, **lineage, bits=bits)
    return result


def trajectory(bits):
    gains, losses = [], []
    last_prior = None
    old = False
    for j, item in enumerate(bits):
        passed = serves(item, PARTIAL)
        if j and old and not passed:
            losses.append(
                dict(bank=j * STRIDE, reason="zero_only" if item[0] & 3 == 3 else "ordinary")
            )
        if j and passed and not old:
            gains.append(j * STRIDE)
        if passed and j < len(bits) - 1:
            last_prior = j * STRIDE
        old = passed
    return dict(
        founder=serves(bits[0], PARTIAL),
        gains=gains,
        losses=losses,
        recoveries=gains if serves(bits[0], PARTIAL) else gains[1:],
        last_prior=last_prior,
    )


def screen_plan(store, i, banks, engine=None, pools=None, width=1, admit=lambda: None):
    screen = ev.lookup(
        store, "screen", (r for b in banks for r in b), engine, pools, width, admit, version=2
    )
    flags = [[ze.flags(screen[v]) for v in bank] for bank in banks]
    return nominate(banks, store.edges(i), flags), flags, screen


def batch_checks(
    cpu, pending, banks, plans, pools, screen, confirmed, shifted, admit, *, version=2
):
    """Gather at most 16 islands after nominations. Keep each role and its founder separate."""
    requests = []
    for i in pending:
        for role, item in plans[i].items():
            path = dl.materials(banks[i], item)
            requests.append((i, role, path[0], path[-1]))
    check(len(requests) <= 16 * len(ROLES), "reference batch size")
    checked = {i: {} for i in pending}
    for i, role, _, _ in requests:
        checked[i][role] = ({}, {})
    for name, expected in (("screen", screen), ("confirmation", confirmed), ("transfer", shifted)):
        work = [(raw, expected[raw]) for _, _, _, raw in requests]
        targets = [checked[i][role][0] for i, role, _, _ in requests]
        if name == "confirmation":
            work.extend((raw, expected[raw]) for _, _, raw, _ in requests)
            targets.extend(checked[i][role][1] for i, role, _, _ in requests)
        results = ev.scalar_batch(cpu, name, work, pools, version=version, admit=admit)
        for target, row in zip(targets, results, strict=True):
            target[name] = row
    return checked


def replay(
    store,
    i,
    cpu,
    engine,
    banks,
    plan,
    pools,
    screen,
    confirmed,
    shifted,
    admit,
    *,
    checked=None,
    version=2,
    diagnose=ze.probes,
):
    checks = {}
    for role, item in plan.items():
        admit()
        samples = dl.materials(banks, item)
        raw = samples[-1]
        records, receipt = store.path_records(i, item["slots"])
        result = cpu.request("replay_path", founder=decode(samples[0]), records=records)
        check(
            result["samples"] == list(map(sha, samples)) and material(result["program"]) == raw,
            "lineage replay",
        )
        edits = Counter()
        for r in ROW.iter_unpack(bytes.fromhex(records)):
            if r[19] == 0 and not r[13] & 32:
                edits["factors"] += r[14] == 4
                edits["inlines"] += r[14] == 5
                edits["definition_edits"] += r[15] != 0xFFFFFFFF
        if checked is not None:
            scalar, founder = checked[role]
        else:
            scalar = ev.scalar_check(
                cpu,
                raw,
                pools,
                dict(screen=screen[raw], confirmation=confirmed[raw], transfer=shifted[raw]),
                version=version,
            )
            founder = ev.scalar_check(
                cpu, samples[0], pools, dict(confirmation=confirmed[samples[0]]), version=version
            )
        probes = diagnose(cpu, raw, pools["diagnostic"], engine)
        checks[role] = dict(
            samples=result["samples"],
            **receipt,
            structure_edits=dict(edits),
            probes=probes,
            scalar=scalar,
            founder=founder["confirmation"],
        )
        if role == FULL and "boundary" in pools["diagnostic"]:
            checks[role]["boundary"] = ze.boundary_trials(cpu, raw, pools["diagnostic"], engine)
    return checks


def assess(
    store, engine, cpu, pins, pools, width, progress, admit, *, grouped=False, parallel_screen=False
):
    search = store.get("search")
    check(
        search and {k: zw.cm.key(v) for k, v in pools.items()} == pins["pools"], "unsealed inputs"
    )
    version = pins.get("channel_version", 2)
    select, diagnose, controls = screen_plan, ze.probes, ze.compare_controls
    scopes = [("", pools)]
    if version == 3:
        import association_eval as ae
        import association_lineage as al

        task = task_for(version, pins["design"])
        select, diagnose, controls = al.screen_plan, ae.probes, ae.controls
        scopes = [(arm + ".", pools[arm]) for arm in task.ARMS]
    store.bind("cache_identity", zw.cm.key([store.get("freeze"), pins["pools"], version]))
    n = 2 * pins["pairs"]
    plans = []
    check(not parallel_screen or version == 3, "parallel screening needs scoped association pools")
    with paired_blocks(engine) if parallel_screen else nullcontext():
        for i in range(n):
            admit()
            banks = store.observations(i, pins["rounds"])
            plan, _, _ = select(store, i, banks, engine, pools, width, admit)
            store.bind("choice", plan, i)
            plans.append(plan)
            progress("screen", i + 1, n)
        store.bind("nominations", zw.cm.key([search, plans]))
    progress("confirmation", 0, n)
    done = 0
    for start in range(0, n, 16 * len(scopes)):
        for offset, (scope, cases) in enumerate(scopes):
            batch = range(start + offset, min(n, start + 16 * len(scopes)), len(scopes))
            for _ in confirm_batch(
                store,
                engine,
                cpu,
                pins,
                cases,
                width,
                admit,
                grouped,
                batch,
                plans,
                scope,
                version,
                diagnose,
            ):
                done += 1
                progress("confirmation", done, n)
            release_material()
    if store.get("controls") is None:
        store.bind("controls", controls(cpu, engine, pools))


def confirm_batch(
    store, engine, cpu, pins, pools, width, admit, grouped, batch, plans, scope, version, diagnose
):
    # Bound both live materials and detailed results. Include every terminal champion.
    banks = {i: store.observations(i, pins["rounds"]) for i in batch}
    confirm, transfer = [], []
    for i in batch:
        c, t = dl.requested(banks[i], plans[i])
        confirm.extend(c)
        transfer.extend(t)
    confirmed = ev.lookup(
        store, "confirmation", confirm, engine, pools, width, admit, version=version, scope=scope
    )
    shifted = ev.lookup(
        store, "transfer", transfer, engine, pools, width, admit, version=version, scope=scope
    )
    screen = ev.lookup(store, "screen", transfer, version=version, scope=scope)
    pending = [i for i in batch if store.get("replay", i) is None]
    checked = (
        batch_checks(
            cpu, pending, banks, plans, pools, screen, confirmed, shifted, admit, version=version
        )
        if grouped
        else {}
    )
    for i in batch:
        if i in pending:
            checks = replay(
                store,
                i,
                cpu,
                engine,
                banks[i],
                plans[i],
                pools,
                screen,
                confirmed,
                shifted,
                admit,
                checked=checked.get(i),
                version=version,
                diagnose=diagnose,
            )
            store.bind("replay", checks, i)
        yield i


def qualify(role, origin, endpoint, transfer, probes):
    if role == TERMINAL:
        return False
    if serves(origin, role) or not serves(endpoint, role) or not serves(transfer, role):
        return False
    tasks = {ORDINARY: "", PARTIAL: "B", FULL: "BC"}[role]
    return all(probes[t]["operation"] and probes[t]["state"] for t in tasks)


def compare_rows(cache, scalar):
    check(
        cache.keys() == scalar.keys()
        and all({**r, "calls": scalar[t]["calls"]} == scalar[t] for t, r in cache.items()),
        "persisted scalar mismatch",
    )


def compact(rows):
    return {
        t: {
            k: r[k]
            for k in (
                "traces",
                "complete",
                "passes",
                "hits",
                "offered",
                "work",
                "bill",
                "touches",
                "calls",
                "failure",
            )
        }
        for t, r in rows.items()
    }


def validate_replay(item, banks, receipt, verified, shifted, screen):
    samples = dl.materials(banks, item)
    raw = samples[-1]
    check(
        receipt["samples"] == list(map(sha, samples)) and receipt["edges"] == item["age"] * STRIDE,
        "sample identity",
    )
    scalar = receipt["scalar"]
    compare_rows(screen[raw], scalar["screen"])
    compare_rows(verified[samples[0]], receipt["founder"])
    compare_rows(verified[raw], scalar["confirmation"])
    compare_rows(shifted[raw], scalar["transfer"])
    return raw, scalar


def lead(role, item, banks, receipt, verified, shifted, screen, diagnostics):
    raw, scalar = validate_replay(item, banks, receipt, verified, shifted, screen)
    probes = {}
    for task, r in receipt["probes"].items():
        cases = diagnostics["twins"][task]
        pair = diagnostics["memory"][task]
        passed = [
            ze.correct(trial, case) for trial, case in zip(r["trials"], cases + pair, strict=True)
        ]
        check(
            r["operation"] == all(passed[:-2])
            and r["state"] == (all(passed[-2:]) and ze.state_pass(r["controls"], pair))
            and r["passed_pairs"]
            == sum(a and b for a, b in zip(passed[:-2:2], passed[1:-2:2], strict=True)),
            "diagnostic evidence",
        )
        probes[task] = {k: r[k] for k in ("operation", "state", "passed_pairs")}
    origin, endpoint, transfer = map(
        ze.flags, (receipt["founder"], scalar["confirmation"], scalar["transfer"])
    )
    extra = {}
    if role == FULL and "boundary" in diagnostics:
        good = [
            ze.correct(trial, trace)
            for trial, trace in zip(receipt["boundary"], diagnostics["boundary"], strict=True)
        ]
        extra["boundary_misses"] = [j for j, ok in enumerate(good) if not ok]
    return dict(
        **extra,
        generation=item["age"] * STRIDE,
        slot=item["slot"],
        founder_slot=item["origin"],
        sha256=sha(raw),
        evidence_sha256=zw.cm.key(receipt),
        structure=dl.structure(raw),
        edits=item["edits"],
        structure_edits=receipt["structure_edits"],
        path_cost=receipt["path_cost"],
        joint_AB=trajectory(item["bits"]),
        probes=probes,
        founder_flags=origin,
        confirmation_flags=endpoint,
        transfer_flags=transfer,
        confirmed_gain=role != TERMINAL and not serves(origin, role) and serves(endpoint, role),
        verified=qualify(role, origin, endpoint, transfer, probes),
        founder=compact(receipt["founder"]),
        confirmation=compact(scalar["confirmation"]),
        transfer=compact(scalar["transfer"]),
    )


def charges(store, admit, scope="", coverage=zw.COUNTS, *, verified=None):
    costs = {}
    for pool, tasks in coverage.items():
        counts = Counter()
        for j, (raw, data, proof) in enumerate(
            store.db.execute("SELECT raw,result,proof FROM cache WHERE pool=?", (scope + pool,))
        ):
            if j % 4096 == 0:
                admit()
            check(sha((scope + pool).encode() + raw + data) == proof, "damaged verdict")
            row = json.loads(zlib.decompress(data))
            counts.update(ev.costs([row]))
            counts["unique"] += 1
            counts["zero_tasks_skipped"] += 2 * len(tasks) - len(row)
            if verified and counts["unique"] % 4096 == 0:
                verified(4096)
        if verified and counts["unique"] % 4096:
            verified(counts["unique"] % 4096)
        costs[pool] = dict(counts)
    return costs


def reduction(store, pins, pools, progress, admit):
    search = store.get("search")
    check(
        store.get("cache_identity") == zw.cm.key([store.get("freeze"), pins["pools"], 2]),
        "cache scope",
    )
    n = 2 * pins["pairs"]
    origins = store.get("origins")
    plans, catalog = [], []
    task = task_for(2, pins["design"])
    cohorts = {arm: [Counter() for _ in range(pins["rounds"] // STRIDE + 1)] for arm in task.ARMS}
    for i in range(n):
        admit()
        banks = store.observations(i, pins["rounds"])
        plan, flags, screen = screen_plan(store, i, banks)
        check(plan == store.get("choice", i), "changed nomination")
        plans.append(plan)
        arm = task.ARMS[i % 2]
        for j, bank in enumerate(flags):
            row = cohorts[arm][j]
            row["generation"] = j * STRIDE
            for role in CLAIMS:
                slots = sum(serves(bits, role) for bits in bank)
                row[role + "_slots"] += slots
                row[role + "_islands"] += bool(slots)
        lucky = {
            role: [s for s, bits in enumerate(flags[0]) if serves(bits, role)] for role in CLAIMS
        }
        confirm, transfer = dl.requested(banks, plan)
        verified = ev.lookup(store, "confirmation", confirm, version=2)
        shifted = ev.lookup(store, "transfer", transfer, version=2)
        replay = store.get("replay", i)
        leads = {
            role: lead(
                role, item, banks, replay[role], verified, shifted, screen, pools["diagnostic"]
            )
            for role, item in plan.items()
        }
        catalog.append(
            dict(island=i, pair=i // 2, arm=arm, origin=origins[i // 2], lucky=lucky, leads=leads)
        )
        if task is not zw:
            catalog[-1]["transitions"] = task.transitions(i // 2, i % 2, flags, store.edges(i))
        release_material()
        progress("reduction", i + 1, n)
    check(store.get("nominations") == zw.cm.key([search, plans]), "changed choices")
    contrasts = {}
    for role in CLAIMS:
        success = [r["leads"].get(role, {}).get("verified", False) for r in catalog]
        contrasts[role] = dl.table(success[::2], success[1::2])
    primary = contrasts[FULL]
    hits = primary["pairs"] - primary["neither"]
    return dict(
        title=task.TITLE,
        track=zw.TRACK,
        engineering=pins["engineering"],
        pairs=n // 2,
        search=search,
        nominations=store.get("nominations"),
        pair_hits=hits,
        milestone=hits >= zw.DESIGN["assessment"]["milestone_pair_ids"] and not pins["engineering"],
        paired=primary,
        orientation=" minus ".join(reversed(task.ARMS)),
        contrasts=contrasts,
        semantic_classes=zw.CLASSES,
        read_counts=task.SCHEDULE["read_counts_by_arm"],
        transfer_C_order=list(zw.templates("transfer", "C")),
        cohorts=cohorts,
        catalog=catalog,
        validation=charges(store, admit),
        controls=store.get("controls"),
    )


def brief(study):
    check(study["title"] == zw.TITLE, "zero-write report identity")
    primary = study["paired"]
    totals = study["search"]["totals"]
    mode = "Engineering fixture only" if study["engineering"] else "Fixed campaign"
    lines = [
        f"# {zw.TITLE} · {mode}",
        "",
        f"{study['pair_hits']} of {study['pairs']} independent starts verified joint ABC. Milestone met · {study['milestone']}.",
        f"Zero only {primary['right_only']}, Nonzero only {primary['left_only']}, both {primary['both']}, neither {primary['neither']}.",
        f"Zero minus Nonzero {primary['per_1000']:+.3f} per 1,000. Exact paired p = {primary['p']:.6g}.",
        f"95% interval for Zero's share of discordances · {primary['interval'] or 'no discordances'}.",
        "",
        "Role | Nominated | Verified Nonzero | Verified Zero",
        "---|---:|---:|---:",
    ]
    for role, t in study["contrasts"].items():
        count = sum(role in r["leads"] for r in study["catalog"])
        lines.append(
            f"{role} | {count} | {t['both'] + t['left_only']} | {t['both'] + t['right_only']}"
        )
    lines.extend(
        [
            "",
            "Training queries per panel | Written nonzero | Written zero | Unwritten",
            "---|---:|---:|---:",
        ]
    )
    for arm in zw.ARMS:
        lines.append(arm + " | " + " | ".join(map(str, study["read_counts"][arm])))
    lines.extend(
        [
            "",
            f"{totals['island_rounds']:,} scored island rounds, {totals['nonelite_proposals']:,} proposals, {totals['changed']:,} changes, {totals['copies']:,} copies and {totals['rejected']:,} rejected.",
            f"{totals['scheduled_queries']:,} offered queries, {totals['work']:,} work and {totals['bill']:,} credits.",
            "The rank groups all zero answers together. Arm differences include the change in answer frequencies.",
            "Each task lists semantic hits and denominators in the table's order. Transfer C pass bit j indexes transfer_C_order[j] in report.json.",
        ]
    )
    for role in (FULL, PARTIAL, ORDINARY):
        ids = [r["island"] for r in study["catalog"] if r["leads"].get(role, {}).get("verified")]
        if ids:
            lines.append(f"{role} example · island {ids[0]}")
    return "\n".join(lines) + "\n"
