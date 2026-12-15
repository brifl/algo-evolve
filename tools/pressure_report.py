"""Offline reconstruction and paired statistics for Checkpoint 7. No device access."""

from collections import Counter
import gzip
import math
from statistics import median

from checkpoint5_summary import GIB, check, inventory, publish, read, save, sha
from dictionary_cases import LOADS, panel_id
from dictionary_report import metrics
from dictionary_run import load_generation
import pressure
from pressure import ARMS, design, exposure
from pressure_stats import analyze

CAP = exposure(design("experiment"))


def sample(root, scope, protocol=pressure):
    record = read(root / "timing.json")
    data = analyze(root, scope, protocol)
    check(
        panel_id(data)
        == record["analysis"]
        == sha(gzip.decompress((root / "analysis.json.gz").read_bytes())),
        "offline analysis mismatch",
    )
    for k, state in data["batches"].items():
        last = record["phases"][k][-1]
        check(
            last["history"] == state["history"]
            and last["status"] == "complete"
            and last["work"] == state["totals"]["work"],
            "incomplete timing",
        )
    stats = metrics(root, record, data["work"], data["batches"])
    count = exposure(protocol.design(scope))
    return data, dict(
        stats,
        exposure=count,
        attempts_per_s=count["attempts"] / stats["seconds"],
        bytes_per_attempt=stats["evidence_bytes"] / count["attempts"],
    )


def project(short, long, setup):
    check(
        len(long) == 5
        and len({s["analysis"] for s in long}) == len({s["work"] for s in long}) == 1,
        "unequal calibration batches",
    )
    samples = [short] + long
    check(
        all(s["peak"]["batch"] == 8 and s["peak"]["active_episode_lanes"] == 8192 for s in samples),
        "calibration width",
    )
    # Charge all measured wall time including restore and dummy transfer per
    # scored slot, then add another full analysis and long-program GPU cost.
    slots = CAP["slots"]
    shape = max(s["seconds"] * slots / s["exposure"]["slots"] for s in samples)
    verify = max(s["seconds_by_stage"]["report"] * slots / s["exposure"]["slots"] for s in samples)
    gpu = max(s["seconds_by_stage"]["compute"] / s["work"] for s in long) * CAP["work"]
    disk = math.ceil(max(s["bytes_per_attempt"] for s in samples) * CAP["attempts"] * 3)
    projected = math.ceil(setup + 1.25 * (shape + gpu + verify) + 180)
    return dict(
        exposure=CAP,
        seconds_by_shape=shape,
        verification_s=verify,
        extra_gpu_s=gpu,
        median_attempts_per_s=median(s["attempts_per_s"] for s in long),
        setup_s=setup,
        disk_bytes=max(GIB, disk),
        limit_seconds=2700,
        full_seconds=projected,
        passed=projected <= 2700,
    )


def example(folder, data):
    candidates = []
    for k, b in data["batches"].items():
        for r, x in b["replicates"].items():
            for priority, key in enumerate(("first", "binding", "present")):
                if x[key]:
                    _, g, s = x[key]
                    candidates.append((priority, g, r, s, k, key))
    if not candidates:
        k = next(iter(data["batches"]))
        r, g, s = data["batches"][k]["winners"][0]["id"]
        kind = "champion"
    else:
        _, g, r, s, k, kind = min(candidates)
    f = folder / k
    idx = read(f / "manifest.json")["replicates"].index(r)
    records = read(f / "latest.json")["records"]
    path = []
    for t in range(g, -1, -1):
        w = load_generation(f, t, records[t])["worlds"][idx]
        if t == g:
            start = s
            material = w["bank"][s]
        else:
            s = w["children"][s]["receipt"]["parent"]
        path.append(
            dict(id=[r, t, s], sha256=w["slots"][s]["sha256"], event=w["paths"][s]["event"])
        )
    return dict(kind=kind, batch=k, id=[r, g, start], path=path[::-1], material=material)


def compact(data):
    results = {}
    for a in data["transfer"]:
        states = [b for k, b in data["batches"].items() if k.endswith(a)]
        counts = Counter()
        for state in states:
            counts.update(state["totals"])
        reps = {r: x.copy() for state in states for r, x in state["replicates"].items()}
        tests = data["transfer"][a]
        results[a] = dict(
            counts=counts,
            replicates=reps,
            behaviors=sum(x["behaviors"] for x in reps.values()),
            first_use=sum(x["readouts"] for x in reps.values()),
            transfer=dict(
                passes=sum(t["passed"] for t in tests),
                directed=sum(t["directed"] for t in tests),
                work=sum(t["work"] for t in tests),
                bill=sum(t["bill"] for t in tests),
                loads={
                    k: {
                        field: sum(t["loads"][k][field] for t in tests)
                        for field in ("present", "absent", "complete", "passed")
                    }
                    for k in LOADS
                },
            ),
        )
        if "P" in data["transfer"]:
            from priority_stats import aggregate

            results[a]["mechanism"] = aggregate(reps)
            results[a]["choices"] = {w["id"][0]: w["choices"] for b in states for w in b["winners"]}
            # The full time series remains in analysis.json.gz.
            for x in reps.values():
                x["final_founders"] = x.pop("founder_shares")[-1]
    return dict(
        arms=results,
        effects=data["effects"],
        histories={k: b["history"] for k, b in data["batches"].items()},
    )


def table(rows):
    keys = ["replicate", *ARMS, "B-A", "D-C", "C-A", "D-B", "interaction", "local", "deferral"]
    if "P" in rows[0]:
        keys = ["replicate", "D", "P", "P-D"]
    return "\n".join([",".join(keys)] + [",".join(str(r[k]) for k in keys) for r in rows]) + "\n"


def markdown(report):
    priority = report["schema"] == "algo-evolve.slot-priority-report/1"
    checkpoint = 8 if priority else 7
    lines = [
        f"# Checkpoint {checkpoint} {report['mode']} · {report['status']}",
        "",
        f"Revision `{report['revision']}`",
    ]
    if report["status"] != "complete":
        return "\n".join(
            lines
            + [
                "",
                report["error"],
                str(report["frontiers"]),
                "No paired estimate." if priority else "No four-arm estimate.",
            ]
        )
    ident = report["identity"]
    lines.append(
        f"{ident['gpu']} · driver {ident['driver']} · nvcc {report['samples'][0]['peak']['nvcc']} · {ident['tests']} tests"
    )
    if "projection" in report:
        p = report["projection"]
        lines += [
            "",
            f"Short smoke and five matched engineering batches. Projection {p['full_seconds']} s / 2700 s. Passed = {p['passed']}.",
        ]
    else:
        d = report["results"]
        effect = d["effects"]
        lines += [
            "",
            "D lower slot, P shuffled priority. The unit is the matched pair."
            if priority
            else "A eligible, B local, C deferred, D both. The unit is the matched block.",
            "",
            "|Arm|Origins / starts|Unknown slots|Origins with use|Bindings (slots)|Gains / restored|Regressions|Transfer passes|",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for a, x in d["arms"].items():
            c = x["counts"]
            q = effect["arms"][a]
            lines.append(
                f"|{a}|{q['success']}/{q['total']}|{c['state_unknown']}|{x['first_use']}|{c['binding']}|{c['improved']} / {c['restored_gain']}|{c['regressions']}|{x['transfer']['passes']}|"
            )
        lines += [
            "",
            "|Within-block contrast|Mean|SE|Positive / tied / negative|",
            "|---|---:|---:|---:|",
        ]
        for k, m in effect["estimates"].items():
            lines.append(
                f"|{k}|{m['mean']:.4f}|{m['se']:.4f}|{m['positive']} / {m['zero']} / {m['negative']}|"
            )
        if priority:
            from priority_stats import findings

            lines.extend(findings(d))
        n = len(effect["rows"])
        lines += [
            "",
            f"For zero origins in {n} independent starts the one-sided 95% upper bound is {100 * (1 - 0.05 ** (1 / n)):.2f}%. Equal observed counts do not establish equivalence.",
            "A retained word can be unused. Check readout on the same ancestry path and confirm independently.",
            "See blocks.csv, ancestry.json and raw/run/analysis.json.gz for complete events, missed searches, execution histograms and champion transfer by load.",
        ]
        ex = report["example"]
        r, g, s = ex["id"]
        lines += [
            "",
            f"Example {ex['kind']} · {ex['batch']} · {ex['id']}",
            "",
            "~~~sh",
            *[
                f"python3 -B tools/checkpoint{checkpoint}.py replay EVIDENCE --exe EXE --batch {ex['batch']} --replicate {r} --generation {g} --slot {s} --case {i}"
                for i in (12, 14)
            ],
            "~~~",
        ]
    t = report["samples"][0]
    lines += [
        "",
        f"First measured batch · {t['work']:,} primitives in {t['seconds']:.2f} s · {t['attempts_per_s']:.0f} attempts/s · {t['bytes_per_attempt']:.1f} bytes/attempt.",
        f"Largest interval {max(t['seconds_by_stage'], key=t['seconds_by_stage'].get)}. Raw evidence {report['raw']['bytes']:,} bytes. Worker exit after {report['elapsed_s']:.1f} s.",
    ]
    return "\n".join(lines)


def summarize(root, protocol=pressure):
    job = read(root / "launch.json")
    mode = job["mode"]
    report = dict(schema="algo-evolve.pressure-report/1", mode=mode, revision=job["revision"])
    if protocol.ARMS == "DP":
        report["schema"] = "algo-evolve.slot-priority-report/1"
    files = ["summary.md", "summary.json"]
    raw = root / "raw"
    try:
        status = read(root / "status.json")
        report.update(status)
        check(status["status"] == "complete", status.get("error") or "worker incomplete")
        check(
            panel_id(job) == status["launch_sha256"] and inventory(raw) == status["raw"],
            "raw evidence checksum",
        )
        identity = read(raw / "identity.json")
        check(
            identity["launch"] == job
            and identity["input_sha256"] == panel_id(read(raw / "inputs.json")),
            "provenance",
        )
        report["identity"] = identity
        if protocol.ARMS == "DP" and mode == "experiment":
            check(identity["binary_sha256"] == job["binary_sha256"], "executable pin")
        if mode == "calibrate":
            _, short = sample(raw / "short", "smoke", protocol)
            batches = [sample(raw / f"long-{i}", "calibration", protocol)[1] for i in range(5)]
            report.update(
                samples=[short] + batches, projection=project(short, batches, identity["setup_s"])
            )
        else:
            data, stats = sample(raw / "run", mode, protocol)
            ex = example(raw / "run", data)
            report.update(samples=[stats], results=compact(data), example=ex)
            save(root / "ancestry.json", ex)
            publish(root / "blocks.csv", table(data["effects"]["rows"]).encode())
            files += ["ancestry.json", "blocks.csv"]
    except Exception as error:
        report.update(status="incomplete", error=str(error), frontiers={})
        report.pop("results", None)
        for p in raw.glob("*/*/latest.json"):
            try:
                n = len(read(p)["records"])
            except (OSError, ValueError, KeyError):
                n = "unreadable"
            report["frontiers"][p.parent.relative_to(raw).as_posix()] = n
    publish(root / "summary.md", (markdown(report) + "\n").encode())
    save(root / "summary.json", report)
    publish(
        root / "summary.sha256",
        "".join(f"{sha((root / k).read_bytes())}  {k}\n" for k in files).encode(),
    )
    return report
