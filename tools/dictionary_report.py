"""Verify every recorded pair, project the frozen job and render a small review packet."""

import gzip
import math
from statistics import median

from checkpoint5_summary import GIB, check, inventory, publish, read, save, sha
from dictionary_cases import LOADS, panel_id
from dictionary_run import ARMS, manifest, u64
from dictionary_summary import analyze_pair

CAP = u64(
    sum(
        s["search_work_cap"] + s["transfer"]["work_cap"]
        for s in (manifest("pilot", a) for a in ARMS)
    )
)


def sample(folder, scope):
    record = read(folder / "timing.json")
    data = analyze_pair(folder, scope)
    check(
        panel_id(data)
        == record["analysis"]
        == sha(gzip.decompress((folder / "analysis.json.gz").read_bytes())),
        "analysis differs from worker",
    )
    phases = record["phases"]
    for arm, stats in data["arms"].items():
        last = phases[arm][-1]
        check(
            last["history"] == stats["history"]
            and last["work"] == stats["costs"]["work"]
            and last["status"] == "complete",
            "timing history",
        )
    work = u64(
        sum(d["costs"]["work"] for d in data["arms"].values())
        + sum(data["transfer"]["work"].values())
    )
    return data, metrics(folder, record, work, ARMS)


def metrics(folder, record, work, arms):
    phases = record["phases"]
    plans = [p for logs in phases.values() for log in logs for p in log["plans"]]
    peak = {
        k: max(p[k] for p in plans)
        for k in (
            "live_payload_bytes",
            "peak_reserved_bytes",
            "estimated_attributable_peak_bytes",
            "pool_used_high_bytes",
            "arena_request_bytes",
            "batch",
            "active_episode_lanes",
        )
    }
    peak["free_min_bytes"] = min(p["free_after_allocation_bytes"] for p in plans)
    peak["largest_host_copy_batch_bytes"] = max(
        p["upload_bytes"] + p["download_bytes"] for p in plans
    )
    peak["nvcc"] = plans[0]["build_nvcc"]
    check(
        all(
            p["build_nvcc"] == peak["nvcc"]
            and p["estimated_attributable_peak_bytes"] <= p["ceiling_bytes"]
            and p["free_after_allocation_bytes"] >= p["external_headroom_bytes"]
            for p in plans
        ),
        "GPU headroom",
    )
    parts = [item for a in arms for item in phases[a]]
    timing = {
        key: sum(row[key] for row in parts) / 1e9
        for key in ("elapsed_ns", "evidence_ns", "engine_ns", "restore_ns")
    }
    compute = sum(p["measurement"]["compute_and_breed_ns"] for p in plans) / 1e9
    copies = sum(p["blocking_copy_ns"] for p in plans) / 1e9
    transfers = phases["transfer"][0]
    seconds = record["elapsed_ns"] / 1e9
    times = dict(
        compute=compute,
        copies=copies,
        evidence=timing["evidence_ns"],
        restore=timing["restore_ns"],
        report=record["analysis_ns"] / 1e9,
        backend_and_protocol=timing["engine_ns"] + transfers["engine_ns"] / 1e9 - compute - copies,
    )
    times["other_host"] = seconds - sum(times.values())
    check(min(times.values()) >= 0, "timing overlap")
    return dict(
        analysis=record["analysis"],
        work=work,
        seconds=seconds,
        work_per_second=int(work / seconds),
        seconds_by_stage=times,
        transfer_wall_s=transfers["elapsed_ns"] / 1e9,
        copy_bytes=sum(p["upload_bytes"] + p["download_bytes"] for p in plans),
        peak=peak,
        evidence_bytes=inventory(folder)["bytes"],
    )


def projection(samples, setup_s):
    check(
        len(samples) == 5
        and len({s["analysis"] for s in samples}) == len({s["work"] for s in samples}) == 1,
        "calibration mismatch",
    )
    check(
        all(s["peak"]["batch"] == 8 and s["peak"]["active_episode_lanes"] == 8192 for s in samples),
        "calibration shape",
    )
    rate = min(s["work_per_second"] for s in samples)
    # Scale the whole slowest batch including dummy transfer, restore and analysis.
    # Also cover host costs if most of the population quickly stops executing.
    duration = math.ceil(
        setup_s + 1.25 * max(CAP / rate, 8 * max(s["seconds"] for s in samples)) + 180
    )
    return dict(
        work_cap=CAP,
        slowest_work_per_second=rate,
        median_work_per_second=median(s["work_per_second"] for s in samples),
        full_seconds=duration,
        disk_bytes=max(GIB, 32 * max(s["evidence_bytes"] for s in samples)),
        limit_seconds=2700,
        passed=duration <= 2700,
    )


def compact(data):
    arms = {}
    for arm, d in data["arms"].items():
        reps = d["replicates"]
        arms[arm] = dict(
            history=d["history"],
            costs=d["costs"],
            totals=d["totals"],
            signals=d["signals"],
            improved=[x["improved"] for x in reps.values()],
            first_binding=[ev.get("binding", {}).get("id") for ev in d["events"].values()],
            winners=[{k: w[k] for k in ("id", "sha256", "rank")} for w in d["winners"]],
        )
    return dict(
        shared=data["arms"]["baseline"]["shared"],
        arms=arms,
        paired=data["paired"],
        first=data["first"],
        transfer=data["transfer"],
    )


def markdown(report):
    out = [
        f"# Checkpoint 6 {report['mode']} · {report['status']}",
        "",
        f"Source `{report['revision']}` · {report['elapsed_s']:.1f} s through worker shutdown",
    ]
    if report["status"] != "complete":
        out.extend(
            [
                "",
                str(report["error"]),
                f"Committed generations by arm {report['frontiers']}. No paired estimate.",
            ]
        )
        return "\n".join(out)
    ident = report["identity"]
    out.extend(
        [
            f"{ident['gpu']} · driver {ident['driver']} · nvcc {report['samples'][0]['peak']['nvcc']} · {ident['tests']} tests passed",
            "",
        ]
    )
    if report["mode"] == "calibrate":
        p = report["projection"]
        out.extend(
            [
                f"Five identical engineering pairs. Median {p['median_work_per_second']:,} primitives/s.",
                f"Full projection {p['full_seconds']} s / 2700 s. Passed = {p['passed']}.",
            ]
        )
    else:
        d = report["results"]
        p = d["paired"]
        out.extend(
            [
                "Eligible minus baseline, service gains per 1,000 attempts",
                f"{[round(x, 3) for x in p['differences']]} · mean {p['mean']:.3f} · SE {p['se']:.3f} · W/T/L {p['wins']}/{p['ties']}/{p['losses']}",
                "",
                "| Policy | Attempts | Copy | Impossible | Invalid | Same bytes | Viable | Behavior | Delivered change | Completion gain | Service | Savings | Perfect savings |",
                "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for a, v in d["arms"].items():
            out.append(
                "| "
                + a
                + " | "
                + " | ".join(
                    str(v["totals"][k])
                    for k in (
                        "attempts",
                        "copy",
                        "impossible",
                        "invalid",
                        "unchanged",
                        "viable",
                        "behavior",
                        "delivered_change",
                        "completion_gain",
                        "improved",
                        "savings",
                        "perfect_savings",
                    )
                )
                + " |"
            )
        out += ["", "## Search and transfer", ""]
        for a, v in d["arms"].items():
            ts = d["transfer"]["winners"][a]
            n = len(ts)
            totals = v["totals"]
            costs = v["costs"]
            out.append(
                f"- {a} · {costs['work']:,} search primitives, {costs['bill']:,} credits, {totals['behaviors']} distinct behaviors summed over replicates. Binding leads in {sum(bool(x) for x in v['first_binding'])}/{n}, one-key passes {sum(t['one_key'] for t in ts)}/{n}, full passes {sum(t['passed'] for t in ts)}/{n}."
            )
            out.append(
                f"  Present/absent correct per {n * 256} at loads {LOADS} · "
                + ", ".join(
                    "/".join(
                        str(sum(t["loads"][load][k] for t in ts)) for k in ("present", "absent")
                    )
                    for load in LOADS
                )
            )
        out += ["", "Earliest events in generation, replicate, slot, policy order", ""]
        for name in (
            "key_store",
            "value_store",
            "key_use",
            "value_use",
            "key_correct",
            "value_correct",
            "binding",
            "key_store.lost",
            "value_store.lost",
        ):
            event = d["first"].get(name)
            out.append(
                f"- {name} · "
                + (
                    f"{event['order']} from {event.get('parent_id', 'founder')}"
                    if event
                    else "none"
                )
            )
        out += [
            "",
            "A constant zero can serve every absence. Key or value sensitivity alone can reflect a shortcut. Even a transfer pass requires causal replay.",
            "See summary.json for parents, misses and winners. analysis.json.gz in pair-0 contains paths, per-cell scores, delays and losses.",
            "Replay a recorded trial with `python3 tools/checkpoint6.py replay EVIDENCE --exe EXE --arm ARM --replicate R --generation G --slot S --case 12`.",
        ]
    s = report["samples"][0]
    out += [
        "",
        f"First pair · {s['work']:,} primitives in {s['seconds']:.3f} s, {s['work_per_second']:,}/s. Largest measured interval · {max(s['seconds_by_stage'], key=s['seconds_by_stage'].get)}.",
        f"Peak device estimate {s['peak']['estimated_attributable_peak_bytes']:,} bytes, host cgroup peak {report['host_peak_bytes']:,} bytes. Raw records {report['raw']['bytes']:,} bytes.",
    ]
    return "\n".join(out)


def summarize(root):
    launch = read(root / "launch.json")
    mode = launch["mode"]
    status = (
        read(root / "status.json")
        if (root / "status.json").is_file()
        else dict(status="incomplete", elapsed_s=0, error="no worker status")
    )
    report = dict(
        schema="algo-evolve.dictionary-report/1", mode=mode, revision=launch["revision"], **status
    )
    raw = root / "raw"
    try:
        check(status["status"] == "complete", status.get("error") or "unfinished worker")
        check(
            panel_id(launch) == status["launch_sha256"] and inventory(raw) == status["raw"],
            "raw evidence checksum",
        )
        identity = read(raw / "identity.json")
        check(identity["launch"] == launch, "launch identity")
        report["identity"] = identity
        scope = {"calibrate": "calibration", "smoke": "engineering", "pilot": "pilot"}[mode]
        samples = []
        for i in range(5 if mode == "calibrate" else 1):
            result, stats = sample(raw / f"pair-{i}", scope)
            samples.append(stats)
        report["samples"] = samples
        if mode == "calibrate":
            report["projection"] = projection(samples, identity["setup_s"])
        else:
            report["results"] = compact(result)
    except Exception as exc:
        report.update(status="incomplete", error=str(exc), frontiers={})
        for p in sorted(raw.glob("pair-*/*/latest.json")):
            try:
                count = len(read(p)["records"])
            except (OSError, ValueError, KeyError):
                count = "unreadable"
            report["frontiers"][p.parent.relative_to(raw).as_posix()] = count
    save(root / "summary.json", report)
    publish(root / "summary.md", (markdown(report) + "\n").encode())
    publish(
        root / "summary.sha256",
        "".join(
            f"{sha((root / name).read_bytes())}  {name}\n"
            for name in ("summary.json", "summary.md")
        ).encode(),
    )
    return report
