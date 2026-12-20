"""Independent controls, paired perturbations and state swaps for one-entry service."""

import association as a
import channel_memory as cm
from checkpoint5_summary import check, sha
import discovery_eval as ev
from history_store import decode
from replacement_plan import material
import zero_eval as ze

TASKS = "ABF"
SWAPS = a.SPEC["assessment"]["state_swaps"]


def directed(engine):
    # Repeat the published gate through the new oracle, including both extreme keys.
    evidence = {}
    for arm, name in enumerate(("addressed", "opaque")):
        cases = [
            a.example("F", cell, k, b, (41, 83), m, z)
            for pair in a.VECTORS[name]
            for k, b in (pair, pair[::-1])
            for m in range(4)
            for z in (False, True)
            for cell in (0, 3)
        ]
        for label, expected in a.VECTORS["passes_per_64"].items():
            p = a.control(label)
            trials = ze.detailed(engine, p, cases)
            passed = sum(ze.correct(t, c) for t, c in zip(trials, cases, strict=True))
            check(passed == expected[arm] * len(cases) // 64, "directed pass count")
            if arm and label == "direct":
                check(all(t["status"] == "FAULT" for t in trials), "raw-key control")
            evidence[name + label] = cm.key(trials)
    return cm.key(evidence)


def probes(cpu, raw, diagnostics, engine=None):
    program = decode(raw)
    result = {}
    for name, cases in diagnostics.items():
        trials = ze.detailed(cpu, program, cases)
        if engine is not None:
            check(trials == ze.detailed(engine, program, cases), "diagnostic backend mismatch")
        controls = []
        if name in SWAPS:
            for i in range(0, len(cases), 2):
                controls.append(
                    cpu.request(
                        "intervene",
                        program=program,
                        pair=cases[i : i + 2],
                        frame=2,
                        channel_version=a.VERSION,
                    )
                )
        result[name] = dict(trials=trials, controls=controls)
    return result


def probe_result(record, diagnostics):
    gates = a.SPEC["assessment"]["diagnostic_pairs"]
    check(
        record.keys() == diagnostics.keys() == gates.keys() | {"fault_pairs"},
        "probe coverage",
    )
    out = {}
    for name, n in gates.items():
        rows = record[name]
        cases = diagnostics[name]
        ok = [ze.correct(t, c) for t, c in zip(rows["trials"], cases, strict=True)]
        check(
            len(ok) == 2 * n and len(rows["controls"]) == (n if name in SWAPS else 0),
            "diagnostic count",
        )
        passed = [x and y for x, y in zip(ok[::2], ok[1::2], strict=True)]
        state = 0
        for j, control in enumerate(rows["controls"]):
            left, right = cases[2 * j : 2 * j + 2]
            expected = [left["answers"][2], right["answers"][2]]
            check(
                expected[0] != expected[1] and left["ports"][2] == right["ports"][2],
                "state contrast",
            )
            directions = control.get("directions", [])
            state += len(directions) == 2 and all(
                [t["answer"] for t in trials] == [expected[i], 0, expected[1 - i]]
                and all(t["status"] == "COMPLETE" for t in trials)
                for i, trials in enumerate(directions)
            )
        out[name] = dict(
            pairs=n,
            passed=sum(passed),
            swaps=state,
            first_failure=None if all(ok) else ok.index(False),
            verified=all(ok) and state == len(rows["controls"]),
        )
    return out


def fault_result(record):
    trials = record["fault_pairs"]["trials"]
    check(len(trials) == 2 * a.SPEC["assessment"]["descriptive_fault_pairs"], "fault coverage")
    flags = [t["status"] == "FAULT" for t in trials]
    pairs = list(zip(flags[::2], flags[1::2], strict=True))
    return dict(
        addressed_only=pairs.count((True, False)),
        opaque_only=pairs.count((False, True)),
        both=pairs.count((True, True)),
        neither=pairs.count((False, False)),
    )


def controls(cpu, engine, pools):
    result = {}
    for j, arm in enumerate(a.ARMS):
        bank = pools[arm]
        result[arm] = {}
        for label in a.VECTORS["controls"]:
            raw = material(a.control(label))
            record = probes(cpu, raw, bank["diagnostic"], engine)
            summary = probe_result(record, bank["diagnostic"])
            item = dict(sha256=sha(raw), probes=summary, fault_pairs=fault_result(record))
            if label == "direct":
                check(item["fault_pairs"]["opaque_only"] == 12, "direct fault attribution")
            for name in ("confirmation", "transfer"):
                expected = ev.classify(engine, [raw], bank[name], 1, version=3, exhaustive=True)[0]
                row = ev.scalar_check(cpu, raw, bank, {name: expected}, version=3)[name]
                flags = ze.flags(row, TASKS)
                check(
                    (flags[1] == 7) == (label == "keyed" or (label == "direct" and j == 0)),
                    "unexpected control service",
                )
                if label == "direct" and j:
                    check(
                        all(r["faults"] == r["traces"] for r in row.values()),
                        "raw label failed to fault",
                    )
                item[name] = dict(flags=list(flags), tasks=row)
            check(
                all(t["verified"] for t in summary.values())
                == (label == "keyed" or (label == "direct" and not j)),
                "control diagnostics",
            )
            result[arm][label] = item
    return result
