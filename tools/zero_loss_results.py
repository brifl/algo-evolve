"""Checkpoint 25 — Controlled Research. Measure once after commit, reduce without a VM."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from checkpoint5_summary import canonical, check, publish, read, save, sha
from dictionary_engine import Engine, order
from history_store import decode
from opportunity import ROW
from paired_results import digest
import reread
import reread_edits as edits
from replacement_plan import material
import zero_loss as protocol
from zero_loss import ARMS, FIRST, TEST, LIMITS, LABEL, PLAN, SOURCE


def batch(cpu, programs, panel, size=64):
    """General scalar evaluator accepts the five-read twins and returns nullable outputs."""
    rows = []
    for j in range(0, len(programs), 64):
        part = programs[j : j + 64]
        results = cpu.evaluate(
            [dict(id=0, programs=part, panel=panel)], policy="P", breed=False, slice=size
        )
        for p, r in zip(part, results["worlds"][0], strict=True):
            check(
                r["sha256"] == sha(material(p))
                and r["rank"][-1] == len(material(p))
                and len(r["trials"]) == len(panel),
                "evaluator identity",
            )
            rows.append(r)
    return rows


def equivalent(programs, rows):
    for a, b in (
        ("child", "sham_child"),
        ("parent", "reverted_child"),
        ("child", "restored_child"),
    ):
        check(
            material(programs[a]) == material(programs[b]) and rows[a] == rows[b],
            "intervention mismatch",
        )


def observe(cpu, paths, inputs, event):
    programs = event["programs"]
    names = TEST["variants"]
    checks = {}
    for name, traces in inputs["tests"].items():
        rows = {k: [] for k in names}
        for i in range(0, len(traces), 16):
            results = batch(cpu, [programs[k] for k in names], traces[i : i + 16])
            for k, r in zip(names, results, strict=True):
                rows[k].extend(r["trials"])
        equivalent(programs, rows)
        checks[name] = rows
    # The panel outcomes may be shared only between byte-identical materials.
    keys = list(dict.fromkeys(raw for path in paths for raw in path["materials"]))
    bank = [decode(bytes.fromhex(raw)) for raw in keys]
    check([material(p).hex() for p in bank] == keys, "material identity")
    for p in programs.values():
        check(material(p).hex() in keys, "variant missing from panel bank")
    panels = {arm: [] for arm in ARMS}
    for arm in ARMS:
        for cases in inputs["panels"][arm]:
            panels[arm].append(batch(cpu, bank, cases))
    return dict(**LABEL, materials=keys, panels=panels, checks=checks)


def complete(case, t):
    return t["status"] == "COMPLETE" and t["frames"] == len(case["ports"])


def errors(case, t):
    """Classify only reached reads. Keep stops separate from silence."""
    memory, prior = {}, {}
    query = 0
    issues = []
    for frame, (op, k, v, _) in enumerate(case["ports"][: t["frames"]]):
        if op:
            prior[k] = memory.get(k)
            memory[k] = v
            continue
        value = t["outputs"][query]
        expected = case["answers"][frame]
        zero = memory.get(k) == 0
        if value != expected:
            reason = (
                "silence" if value is None else "old" if zero and value == prior[k] else "other"
            )
            issues.append(
                dict(
                    query=query,
                    frame=frame,
                    kind=reason,
                    expected=expected,
                    actual=value,
                    last_write_zero=zero,
                )
            )
        query += 1
    return issues


def task_summary(cases, trials):
    counts = Counter(passed=0, old=0, other=0, silence=0, stops=0, outside_zero=0)
    first = None
    for i, (case, t) in enumerate(zip(cases, trials, strict=True)):
        faults = errors(case, t)
        stopped = not complete(case, t)
        counts["stops"] += stopped
        counts["passed"] += not faults and not stopped
        for fault in faults:
            counts[fault["kind"]] += 1
            counts["outside_zero"] += not fault["last_write_zero"]
        if first is None and (faults or stopped):
            first = dict(index=i, status=t["status"], errors=faults)
    return dict(traces=len(cases), **counts, first_failure=first)


def twins(cases, trials):
    zero = read_ok = stale = 0
    failures = []
    for i in range(0, len(cases), 2):
        a, b = cases[i : i + 2]
        x = a["ports"][1][2]
        write, read_side = trials[i : i + 2]
        left, right = errors(a, write), errors(b, read_side)
        passed = not left and complete(a, write)
        retained = not right and complete(b, read_side)
        witness = bool(complete(a, write) and left and left[0]["kind"] == "old" and retained)
        zero += passed
        read_ok += retained
        stale += witness
        if not (passed and retained):
            failures.append(
                dict(
                    pair=i // 2,
                    address=a["ports"][1][1],
                    x=x,
                    zero=write["outputs"],
                    read=read_side["outputs"],
                    status=[write["status"], read_side["status"]],
                    stale=witness,
                )
            )
    return dict(pairs=len(cases) // 2, zero=zero, read=read_ok, stale=stale, discordances=failures)


def confirm(inputs, checks, programs):
    for name, rows in checks.items():
        equivalent(programs, rows)
        check(all(len(ts) == len(inputs[name]) for ts in rows.values()), "test coverage")
    result = {}
    for role in ("parent", "child"):
        result[role] = {k: task_summary(inputs[k], checks[k][role]) for k in TEST["confirmation"]}
        for key in ("operation", "boundary"):
            result[role][key] = twins(inputs[key], checks[key][role])

    def passed(role, keys):
        return all(result[role][k]["passed"] == 192 for k in keys)

    parent, child = (result[k]["operation"] for k in ("parent", "child"))
    check(
        all(result[r][k]["traces"] == 192 for r in result for k in TEST["confirmation"]),
        "confirmation coverage",
    )
    ordinary = all(passed(r, ("A", "B")) for r in result)
    loss = (
        passed("parent", TEST["confirmation"])
        and ordinary
        and not passed("child", ("zero_A", "zero_B"))
    )
    selective = loss and all(
        not (result["child"][k]["outside_zero"] or result["child"][k]["stops"])
        for k in TEST["confirmation"]
    )
    mechanism = parent["read"] == parent["zero"] == child["read"] == 12 and child["stale"] > 0
    return dict(
        **result,
        ordinary=ordinary,
        confirmed=loss,
        selective=selective,
        operation_supported=mechanism,
    )


def panel_result(row, cases):
    trials = row["trials"]
    check(len(trials) == len(cases) == 12, "training coverage")
    totals = Counter()
    nonzero = zero = finished = expense = 0
    for t, c in zip(trials, cases, strict=True):
        good = complete(c, t)
        finished += good
        expense += t["bill"] if good else c["wallet"]
        expected = [v for v in c["answers"] if v is not None]
        check(len(expected) == len(t["outputs"]) == 4, "query vector")
        for v, want in zip(t["outputs"], expected, strict=True):
            if v == want:
                nonzero += v != 0
                zero += v == 0
        rw, ww, other = t["op_work"]
        rb, wb, extra = t["op_bill"]
        touched = t["touched"].bit_count()
        check(
            not other
            and not extra
            and rw + ww == t["work"]
            and rb + wb == t["bill"] == c["wallet"] - t["wallet"]
            and t["bill"] - t["work"] == touched * c["ports"][0][3],
            "primitive ledger",
        )
        totals.update(
            read=rw, write=ww, touches=touched, touch_bill=t["bill"] - t["work"], bill=t["bill"]
        )
    check(
        row["rank"][:4] == [min(nonzero, zero), nonzero + zero, finished, expense],
        "priority-free rank",
    )
    return dict(
        **totals,
        bytes=row["rank"][4],
        expense=expense,
        rank=row["rank"],
        outputs=[t["outputs"] for t in trials],
        complete=finished == 12,
    )


def panel_bank(observations, inputs):
    keys = observations["materials"]
    check(len(set(keys)) == len(keys), "duplicate material")
    result = {}
    for arm in ARMS:
        panels = inputs["panels"][arm]
        check(len(panels) == LIMITS["matched_panel_pairs"], "panel coverage")
        bank = result[arm] = {h: [] for h in keys}
        for cases, rows in zip(panels, observations["panels"][arm], strict=True):
            for h, r in zip(keys, rows, strict=True):
                raw = bytes.fromhex(h)
                check(r["sha256"] == sha(raw) and r["rank"][-1] == len(raw), "panel identity")
                bank[h].append(panel_result(r, cases))
    return result


def signed(values):
    return dict(
        total=sum(values),
        mean=sum(values) / len(values),
        minimum=min(values),
        maximum=max(values),
        cheaper=sum(v > 0 for v in values),
        equal=values.count(0),
        dearer=sum(v < 0 for v in values),
    )


def delta(before, after):
    return [p["bill"] - c["bill"] for p, c in zip(before, after, strict=True)]


def contrast(before, after):
    costs = signed(delta(before, after))
    mismatch = stops = better = worse = 0
    for a, b in zip(before, after, strict=True):
        stops += not (a["complete"] and b["complete"])
        mismatch += a["outputs"] != b["outputs"]
        left, right = [order(x, deferred=True) for x in (a, b)]
        better += right < left
        worse += right > left
    return dict(
        **costs,
        savings={
            k: sum(p[k] - c[k] for p, c in zip(before, after, strict=True))
            for k in ("read", "write", "touch_bill", "expense")
        },
        changed_panels=mismatch,
        stopped_panels=stops,
        rank=[better, len(before) - better - worse, worse],
    )


def interpretation(confirmation, comparison):
    if not confirmation["selective"]:
        return "selective_loss_unconfirmed"
    if comparison["changed_panels"] or comparison["stopped_panels"] or not confirmation["ordinary"]:
        return "ordinary_service_changed"
    if comparison["dearer"]:
        return "mixed" if comparison["cheaper"] else "penalty"
    return "immediate_saving" if comparison["cheaper"] else "no_immediate_saving"


def summary(panels):
    return dict(
        **{
            k: sum(p[k] for p in panels)
            for k in ("bill", "read", "write", "touches", "touch_bill", "expense")
        },
        bytes=panels[0]["bytes"],
        rank_range=[[min(c), max(c)] for c in zip(*(p["rank"] for p in panels), strict=True)],
    )


def ledger(path, bank, birth, island):
    keys = path["materials"]
    j = birth - FIRST
    rows = []
    for k, r in enumerate(ROW.iter_unpack(bytes.fromhex(path["records"])), 1):
        action = path["edits"][k]
        a, b = keys[k - 1 : k + 1]
        check((a == b) == (action is None) and r[10] == path["slots"][k - 1], "chronology")
        if action is None:
            change = dict(
                kind="rejected" if r[19] > 2 else "unchanged",
                proposal=edits.KINDS[r[14]],
                result=r[19],
            )
        else:
            change = protocol.mutation(
                protocol.assembly(bytes.fromhex(a)), protocol.assembly(bytes.fromhex(b)), action
            )
        rows.append(
            dict(
                birth=FIRST + k,
                masks=path["bits"][k],
                slots=path["slots"][k - 1 : k + 1],
                edit=change,
                bytes=(len(a) - len(b)) // 2,
                **{arm: contrast(p[a], p[b]) for arm, p in bank.items()},
            )
        )
    check(len(rows) == 64, "ledger coverage")
    totals = {}
    for arm, panels in bank.items():
        diffs = [delta(panels[a], panels[b]) for a, b in zip(keys, keys[1:])]
        expected = delta(panels[keys[0]], panels[keys[-1]])
        check(
            [sum(col) for col in zip(*diffs, strict=True)] == expected, "per-panel reconciliation"
        )
        totals[arm] = signed(expected)
        if island == 240 and arm == "Nonzero":
            check(expected == [32] * 64 and sum(expected) == 2048, "endpoint difference")
    size = sum(r["bytes"] for r in rows)
    check(
        size == (len(keys[0]) - len(keys[-1])) // 2 and (island != 240 or size == 52),
        "size reconciliation",
    )
    split = {}
    for name, part in (("before", rows[: j - 1]), ("at", [rows[j - 1]]), ("after", rows[j:])):
        split[name] = dict(
            bytes=sum(r["bytes"] for r in part),
            **{arm: sum(r[arm]["total"] for r in part) for arm in bank},
        )
    snapshots = {
        str(FIRST + k): dict(
            masks=path["bits"][k],
            sha256=sha(bytes.fromhex(keys[k])),
            **{arm: summary(p[keys[k]]) for arm, p in bank.items()},
        )
        for k in (0, j - 1, j, 64)
    }
    return dict(
        island=island,
        interval=totals,
        bytes=size,
        split=split,
        snapshots=snapshots,
        adjacent=rows[j - 1],
        ledger=rows,
    )


def analyze(plan, data, obs):
    event = plan["event"]
    paths = data["paths"]
    check(
        obs["materials"] == list(dict.fromkeys(h for p in paths for h in p["materials"]))
        and len(obs["materials"]) == plan["unique"],
        "outcome coverage",
    )
    checks = confirm(data["inputs"]["tests"], obs["checks"], event["programs"])
    bank = panel_bank(obs, data["inputs"])
    branches = [
        ledger(p, bank, event["birth"], t["island"])
        for p, t in zip(paths, SOURCE["paths"], strict=True)
    ]
    primary = branches[0]["adjacent"]
    check(primary["edit"] == event["edit"], "event drift")
    return dict(
        birth=event["birth"],
        checks=checks,
        branches=branches,
        decision=interpretation(checks, primary["Nonzero"]),
    )


def measure(root, work):
    plan, data = protocol.frozen(work)
    protocol.readonly(root)
    info = protocol.identity()
    check(
        not (work / "observations.gz").exists() and not (work / "receipt.json").exists(),
        "already measured",
    )
    with (
        TemporaryDirectory() as tmp,
        Engine(reread.engine(root, tmp, SOURCE["binary"]), reread.PRESET, "reference") as cpu,
    ):
        obs = observe(cpu, data["paths"], data["inputs"], plan["event"])
    reread.save_compressed(work / "observations.gz", obs)
    save(
        work / "receipt.json",
        dict(
            **info, plan_sha256=digest(PLAN), observations_sha256=digest(work / "observations.gz")
        ),
    )
    print("Measured", len(obs["materials"]), "unique programs")


def reduce(work, out):
    plan, data = protocol.frozen(work)
    meta = read(work / "receipt.json")
    check(
        meta["plan_sha256"] == digest(PLAN)
        and meta["tools"] == plan["tools"]
        and meta["observations_sha256"] == digest(work / "observations.gz"),
        "changed measurement",
    )
    obs = json.loads(gzip.decompress((work / "observations.gz").read_bytes()))
    result = analyze(plan, data, obs)
    check(not out.exists(), "fresh output required")
    publish(out, canonical(dict(**meta, **result)) + b"\n")
    print(result["decision"], digest(out))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    m = commands.add_parser("measure")
    m.add_argument("archive", type=Path)
    m.add_argument("work", type=Path)
    r = commands.add_parser("reduce")
    r.add_argument("work", type=Path)
    r.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.command == "measure":
        measure(args.archive.resolve(), args.work.resolve())
    else:
        reduce(args.work.resolve(), args.out.resolve())
