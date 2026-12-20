"""Evaluator-only probes. No supplied material enters a search bank."""

from checkpoint5_summary import check, read, sha
import discovery_eval as ev
from dictionary_engine import ROOT
from history_store import decode
from replacement_plan import material
import zero_write as zw


def examples():
    fixture = read(zw.VECTORS)
    plan = ROOT / fixture["plan"]
    check(sha(plan.read_bytes()) == fixture["plan_sha256"], "pair 30 fixture source")
    controls = read(ROOT / fixture["direct"])["controls"]
    programs = {"direct": controls["direct_index"]["program"]}
    for branch in read(plan)["branches"]:
        prefix = str(branch["island"]) + "_"
        first = next(x for x in branch["events"] if x["role"] == "primary")
        programs[prefix + "parent"] = first["parent"]
        programs[prefix + "early"] = first["gain"]
        programs[prefix + "export"] = branch["anchor"]
    return fixture, programs, controls


def directed(engine):
    f, programs, _ = examples()
    check(all(zw.oracle(t["ports"])[0] == t["answers"] for t in f["panel"]), "fixture oracle")
    world = dict(id=0, programs=[programs[k] for k in f["programs"]], panel=f["panel"])
    previous = None
    for size in (1, 7, 64):
        rows = engine.evaluate([world], slice=size, breed=False)["worlds"][0]
        check(previous is None or rows == previous, "slice dependence")
        previous = rows
        for row, spec in zip(rows, f["programs"].values(), strict=True):
            check(row["sha256"] == spec["sha256"], "fixture material")
            for trial, expected in zip(row["trials"], spec["expected"], strict=True):
                check(
                    trial["status"] == f["status"]
                    and [trial[k] for k in f["expected_fields"]] == expected,
                    "fixture trial",
                )
    return zw.cm.key(previous)


def flags(row, tasks="ABC"):
    ordinary = ev.bits(row, tasks)
    joint = sum(
        1 << i
        for i, t in enumerate(tasks)
        if ordinary & (1 << i) and row["zero_" + t]["failure"] is None
    )
    return ordinary, joint


def correct(trial, trace):
    return (
        trial["status"] == "COMPLETE"
        and trial["frames"] == len(trace["ports"])
        and trial["outputs"] == [x for x in trace["answers"] if x is not None]
    )


def detailed(vm, program, traces):
    rows = []
    for start in range(0, len(traces), 16):
        world = dict(id=0, programs=[program], panel=traces[start : start + 16])
        row = vm.evaluate([world], breed=False)["worlds"][0][0]
        check(row["sha256"] == sha(material(program)), "diagnostic material")
        rows.extend(row["trials"])
    return rows


def boundary_trials(cpu, raw, diagnostic, engine=None):
    program = decode(raw)
    traces = diagnostic["boundary"]
    trials = detailed(cpu, program, traces)
    if engine is not None:
        check(trials == detailed(engine, program, traces), "boundary parity")
    return trials


def state_pass(control, pair):
    directions = control.get("directions", [])
    if len(directions) != 2:
        return False
    x = [t["answers"][-1] for t in pair]
    check(x[0] != x[1] and all(x), "memory contrast")
    return all(
        [v["answer"] for v in rows] == [x[i], 0, x[1 - i]]
        and all(v["status"] == "COMPLETE" for v in rows)
        for i, rows in enumerate(directions)
    )


def probes(cpu, raw, diagnostic, engine=None):
    program = decode(raw)
    out = {}
    for task in "BC":
        cases = diagnostic["twins"][task]
        pair = diagnostic["memory"][task]
        traces = cases + pair
        trials = detailed(cpu, program, traces)
        if engine is not None:
            check(trials == detailed(engine, program, traces), "diagnostic parity")
        good = [correct(v, t) for v, t in zip(trials, traces, strict=True)]
        control = cpu.request(
            "intervene",
            program=program,
            pair=pair,
            frame=len(pair[0]["ports"]) - 1,
            channel_version=2,
        )
        out[task] = dict(
            trials=trials,
            controls=control,
            passed_pairs=sum(a and b for a, b in zip(good[:-2:2], good[1:-2:2], strict=True)),
            operation=all(good[:-2]),
            state=all(good[-2:]) and state_pass(control, pair),
        )
    return out


def control_programs():
    _, examples_by_name, baseline = examples()
    programs = {k: v["program"] for k, v in baseline.items() if k != "previous_frame"}
    programs["payload_shortcut"] = examples_by_name["76_export"]
    return programs


def compare_controls(cpu, engine, pools):
    programs = control_programs()
    raws = [material(p) for p in programs.values()]
    out = {}
    for name, raw in zip(programs, raws, strict=True):
        checks = probes(cpu, raw, pools["diagnostic"], engine)
        out[name] = dict(
            bytes=len(raw),
            sha256=sha(raw),
            diagnostics={
                t: {k: r[k] for k in ("operation", "state", "passed_pairs")}
                for t, r in checks.items()
            },
        )
    for pool in ("confirmation", "transfer"):
        rows = ev.classify(engine, raws, pools[pool], 1, version=2, exhaustive=True)
        for name, raw, row in zip(programs, raws, rows, strict=True):
            out[name][pool] = ev.scalar_check(cpu, raw, pools, {pool: row}, version=2)[pool]
        check(
            flags(out["direct_index"][pool]) == (7, 7)
            and flags(out["payload_shortcut"][pool]) == (7, 0)
            and flags(out["zero"][pool]) == (0, 0),
            "control service",
        )
    check(
        all(r["operation"] and r["state"] for r in out["direct_index"]["diagnostics"].values())
        and not any(r["operation"] for r in out["payload_shortcut"]["diagnostics"].values()),
        "control intervention",
    )
    return out
