"""Offline verification and statistics. This module needs only the Python standard library."""

import hashlib
import json
import os
from pathlib import Path
from statistics import mean, median, stdev

MIB = 1 << 20
GIB = 1 << 30


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def publish(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def save(path, obj):
    publish(path, json.dumps(obj, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n")


def inventory(folder):
    digest = hashlib.sha256()
    size = 0
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            with path.open("rb") as f:
                digest.update(
                    canonical(
                        [
                            path.relative_to(folder).as_posix(),
                            hashlib.file_digest(f, "sha256").hexdigest(),
                        ]
                    )
                )
            size += path.stat().st_size
    return {"sha256": digest.hexdigest(), "bytes": size}


def control_rows(report, schedules, count):
    fingerprint = sha(canonical(schedules))
    check(
        report["known_answer"]
        and report["failures"] == 0
        and report["replicates"] == count
        and report["schedule_sha256"] == fingerprint,
        "wrong control identity or schedule hash",
    )
    check(
        [schedules[k] for k in ("seed", "generation", "domain")] == [1, 0, 2]
        and len(schedules["schedules"]) == count * 16,
        "development keys",
    )
    rows = {}
    for row in report["rows"]:
        key = row["replicate"], row["arm"]
        check(
            key not in rows and row["schedule_sha256"] == fingerprint,
            "duplicate arm or hash mismatch",
        )
        check(
            row["total"] == 512 and row["work"] == 43520 and len(row["lifetimes"]) == 16,
            "wrong denominator or work",
        )
        check(
            all(t["cleared"] == 16 for t in row["lifetimes"])
            and sum(t["correct"] for t in row["lifetimes"]) == row["correct"],
            "inconsistent score",
        )
        # The smoke document contains just replicate 0. Compare that exact
        # slice (including the generator and fixture), after checking both
        # original whole-document hashes above.
        start = 16 * key[0]
        subset = {**schedules, "schedules": schedules["schedules"][start : start + 16]}
        rows[key] = {**row, "schedule_sha256": sha(canonical(subset))}
    check(
        set(rows) == {(i, a) for i in range(count) for a in ("true", "zero")},
        "missing or extra arm",
    )
    return rows


def paired(rows, schedules):
    """Exploratory bias-only intervention uses exactly the same signed decision rule."""
    counts = []
    helped = hurt = 0
    bins = {name: [0, 0, 0] for name in ("origin", "within_one", "farther")}
    for r in range(len(rows) // 2):
        real, zero = [rows[r, a] for a in ("true", "zero")]
        counts.append([r, real["correct"], zero["correct"], real["correct"] - zero["correct"]])
        for e in range(16):
            spec = schedules["schedules"][16 * r + e]
            check(
                [spec["replicate"], spec["entity"]] == [r, e]
                and sha(canonical({k: v for k, v in spec.items() if k != "sha256"}))
                == spec["sha256"],
                "bad lifetime key or digest",
            )
            u, v, k, _ = spec["line"]
            group = bins[
                "origin" if not k else "within_one" if k * k <= u * u + v * v else "farther"
            ]
            for row in (real, zero):
                t = row["lifetimes"][e]
                a, b, bias = t["weights"]
                query = spec["points"][32:]
                predictions = "".join(str(int(a * x + b * y + bias >= 0)) for x, y, _ in query)
                check(
                    e == t["entity"]
                    and predictions == t["predictions"][32:]
                    and sum(int(p) == y for p, (_, _, y) in zip(predictions, query, strict=True))
                    == t["correct"],
                    "offline query replay differs",
                )
                if row is real:
                    group[0] += 32
                    group[1] += t["correct"]
                    group[2] += sum((a * x + b * y >= 0) == c for x, y, c in query)
                    for x, y, c in query:
                        z = a * x + b * y
                        if (z >= 0) != (z + bias >= 0):
                            helped += (z + bias >= 0) == c
                            hurt += (z >= 0) == c
    cols = list(zip(*counts))[1:]
    return {
        "replicate_true_zero_delta": counts,
        "intact_bias_helped_hurt": [helped, hurt],
        "total_per_arm": 512 * len(counts),
        "correct": [sum(c) for c in cols[:2]],
        "means": [round(mean(c) / 512, 6) for c in cols],
        "replicate_sd": [round(stdev(c) / 512, 6) for c in cols] if len(counts) > 1 else None,
        "positive_pairs": sum(d > 0 for d in cols[2]),
        "cleared_per_lifetime": 16,
        "work_per_arm": 43520 * len(counts),
        "failures": 0,
        "bias_probe_total_intact_no_bias": bins,
        "schedule_sha256": sha(canonical(schedules)),
    }


def spread(xs):
    return [round(v, 3) for v in (median(xs), min(xs), max(xs))]


def distribution(samples):
    check(len(samples) == 5, "five samples required")
    first = samples[0]
    row = {k: first[k] for k in ("completed", "faults", "work")}
    check(all(all(s[k] == v for k, v in row.items()) for s in samples), "unequal work")
    for k in ("elapsed_us", "event_ns"):
        row[k] = spread([s[k] for s in samples])
        unit = 1e6 if k == "elapsed_us" else 1e9
        for metric in ("completed", "work"):
            name = ("wall_" if k == "elapsed_us" else "event_") + metric + "_s"
            row[name] = spread([s[metric] * unit / s[k] for s in samples])
    row["proposed_floor_work_s"] = int(0.8 * row["wall_work_s"][0])
    if "evidence_us" in first:
        phases = ["founders_and_upload_us", "compute_us", "breed_us", "collect_us", "evidence_us"]
        row["median_us"] = {
            k: median(s[k] for s in samples)
            for k in phases
            + ["required_record_us", "checkpoint_write_us", "progress_offer_us", "other_us"]
        }
        row["dominant"] = max(phases + ["other_us"], key=row["median_us"].get)
        row["episodes"] = first["episodes"]
        row["misses"] = first["misses"]
    return row


def lab_sample(result, wall):
    check(result["recovery"]["observation"]["cadence"] == 1, "reporting disabled")
    times = [p["measurement"] for p in result["device_plans"]]
    s = {k: sum(t[k] for t in times) for k in times[0]}
    s.update({k: result[k] for k in ("episodes", "misses", "work")})
    s["elapsed_us"] = wall["elapsed_us"]
    s["event_ns"] = s["compute_event_ns"] + s["breed_event_ns"]
    s["other_us"] = s["elapsed_us"] - sum(
        s[k]
        for k in ("founders_and_upload_us", "compute_us", "breed_us", "collect_us", "evidence_us")
    )
    for k in ("required_record_us", "checkpoint_write_us", "progress_offer_us"):
        s[k] = result["recovery"][k]
    return s


def resources(plans):
    keys = [
        "live_payload_bytes",
        "arena_request_bytes",
        "pool_used_high_bytes",
        "peak_reserved_bytes",
        "estimated_attributable_peak_bytes",
        "context_allowance_bytes",
        "warmup_free_delta_bytes",
    ]
    out = {k: max(p[k] for p in plans) for k in keys}
    out["free_min_bytes"] = min(
        min(p["free_after_allocation_bytes"], p["free_at_sample_bytes"]) for p in plans
    )
    for k in ("upload_bytes", "download_bytes", "blocking_copy_ns"):
        out[k] = sum(p[k] for p in plans)
    return out


def analyze(root, summary):
    status = (
        read(root / "status.json")
        if (root / "status.json").exists()
        else dict(status="incomplete", error="interrupted, missing exit status", elapsed_s=None)
    )
    summary.update(
        status=status["status"],
        error=status.get("error"),
        last_good=status.get("last_good"),
        elapsed_s=status["elapsed_s"],
    )
    if not (root / "index.json").exists():
        for name in ("launch", "preflight"):
            if (root / f"{name}.json").exists():
                summary[name] = read(root / f"{name}.json")
        raise ValueError(summary["error"] or "missing measurement index")
    index = read(root / "index.json")
    fingerprint = sha(canonical(index))
    if "index_sha256" in status:
        check(fingerprint == status["index_sha256"], "index checksum mismatch")
    else:
        check(status["status"] == "incomplete", "missing index digest")
        summary["last_good"] = index.get("last_good")
    plan = read(root / "matrix.json")
    check(sha(canonical(plan)) == index["matrix_sha256"], "matrix checksum mismatch")
    summary.update(
        identity=plan["identity"],
        budget_s=plan["budget_s"],
        capacity=plan["capacity"],
        projection=plan["projection"],
        tests=plan["tests"],
        timings={},
        resources={},
        matrix_sha256=index["matrix_sha256"],
        index_sha256=fingerprint,
    )
    records = index["records"]
    expected = plan["jobs"]
    missing = [k for k in expected if k not in records]
    summary.update(
        passed=len(records),
        expected=len(expected),
        incomplete=missing,
        evidence_bytes=sum(r["bytes"] for r in records.values()),
    )
    check(set(records) <= set(expected), "unplanned result")
    lab = {}
    logical = {}
    controls = {}
    peaks = []
    rss = 0
    for name, job in expected.items():
        if name in missing:
            continue
        path = root / "data" / name
        check(inventory(path) == records[name], f"{name} checksum mismatch")
        wall = read(path / "wall.json")
        rss = max(rss, wall["peak_host_rss_bytes"])
        dest = path / "out"
        kind = job["kind"]
        if kind == "control":
            report = read(dest / "control.json")
            pins = read(dest / "schedules.json")
            rows = control_rows(report, pins, job["replicates"])
            controls[name] = rows
            if name == "cuda":
                summary["paired"] = paired(rows, pins)
            plans = report.get("plans", [])
        else:
            report = read(dest / "result.json")
            if kind == "kernel":
                spec = report["spec"]
                check(
                    spec["provenance"]["build_revision"] == plan["identity"]["revision"]
                    and spec["workload"] == job["workload"]
                    and len(spec["replicate_ids"]) == job["width"],
                    f"{name} benchmark identity mismatch",
                )
                plans = [report["plan"]]
                summary["timings"][name] = distribution(report["samples"])
            else:
                check(report["build_revision"] == plan["identity"]["revision"], "mixed revision")
                key = job["group"]
                proof = [
                    report[k] for k in ("logical_sha256", "worlds", "episodes", "work", "correct")
                ]
                check(logical.setdefault(key, proof) == proof, f"{name} logical history differs")
                plans = report["device_plans"]
                check(
                    report["recovery"]["application_pinned_bytes"] == 0, "unexpected pinned staging"
                )
                if kind == "lab":
                    check(max(p["batch"] for p in plans) == job["width"], "partial batch")
                    lab.setdefault(key + ("-on" if job["interval"] else "-off"), []).append(
                        lab_sample(report, wall)
                    )
                else:
                    check(report["recovery"]["source_checkpoint"], "restart not verified")
                    summary["verified_resume"] = name
                    summary["history_digests"] = read(path / "digests.json")
        if plans:
            check(
                all(
                    p["gpu"] == plan["identity"]["gpu"]
                    and p["estimated_attributable_peak_bytes"] <= p["ceiling_bytes"]
                    and min(p["free_after_allocation_bytes"], p["free_at_sample_bytes"])
                    >= p["external_headroom_bytes"]
                    for p in plans
                ),
                "device identity or resource limit",
            )
            peaks.extend(plans)
            if kind == "kernel" or (kind == "lab" and job["repeat"] == 0):
                summary["resources"][name] = resources(plans)
    if peaks:
        summary["peak"] = resources(peaks)
    summary["peak_child_rss_bytes"] = rss
    summary["application_pinned_bytes"] = 0
    if "cuda" in controls and "reference" in controls:
        check(controls["cuda"] == controls["reference"], "CUDA vs reference arm mismatch")
        for key, row in controls.get("slice7", {}).items():
            check(row == controls["cuda"][key], "width/slice parity")
    for key, samples in lab.items():
        if len(samples) == 5:
            summary["timings"][key] = distribution(samples)
    for key in logical:
        on, off = [summary["timings"].get(key + "-" + arm) for arm in ("on", "off")]
        if on and off:
            on["paired_delta_us"] = spread(
                [
                    a["elapsed_us"] - b["elapsed_us"]
                    for a, b in zip(lab[key + "-on"], lab[key + "-off"], strict=True)
                ]
            )
    if missing or summary["status"] != "complete":
        raise ValueError(summary["error"] or "incomplete measurements")
    check(
        "verified_resume" in summary and {"reference", "cuda", "slice7"} <= controls.keys(),
        "missing controls",
    )


def render(s):
    lines = [f"# Checkpoint 5 · {s['status']}", ""]
    if s.get("error"):
        lines.append(f"**{s['error']}**  Last complete job `{s.get('last_good') or 'none'}`.")
    if "preflight" in s:
        i = s["preflight"]
        lines.append(
            f"{i['gpu']} · driver {i['driver']} · {i['free_bytes'] / MIB:.0f} MiB free. See `worker.log` and `launch.json`."
        )
        return "\n".join(lines) + "\n"
    if "identity" in s:
        i = s["identity"]
        lines += [
            f"{i['host']} · {i['gpu']} · driver {i['driver']} · nvcc {i['nvcc']} · {i['mode']}",
            f"Revision `{i['revision']}`  ",
            f"Image `{i['image_id']}`",
            "",
            f"{s['passed']}/{s['expected']} jobs · {s['tests']} tests · {s['elapsed_s']} s. "
            f"Incomplete jobs {len(s['incomplete'])}.",
        ]
    if "paired" in s:
        p = s["paired"]
        a, b = p["correct"]
        lines += [
            "",
            f"True {a} and zero {b} correct out of {p['total_per_arm']} each. "
            f"Paired benefit {p['means'][2]:+.2%} (replicate SD {p['replicate_sd'][2]:.2%}). "
            f"{p['positive_pairs']}/16 positive. Clearing three words gives 16/32. "
            f"{p['work_per_arm']:,} primitives per arm, {p['failures']} parity failures.",
        ]
    if s.get("timings"):
        lines += [
            "",
            "| Workload | Completed / faults | Median trials/s | Wall work/s (range) | Event work/s |",
            "|---|---:|---:|---:|---:|",
        ]
        for name, row in s["timings"].items():
            m, lo, hi = row["wall_work_s"]
            lines.append(
                f"| {name} | {row['completed']} / {row['faults']} | {row['wall_completed_s'][0]:,.0f} | "
                f"{m:,.0f} ({lo:,.0f}–{hi:,.0f}) | {row['event_work_s'][0]:,.0f} |"
            )
            if name.endswith("-on") and "paired_delta_us" in row:
                lines.append(
                    f"| Periodic cost | {row['paired_delta_us'][0] / 1000:+.2f} ms | Largest phase | {row['dominant']} | |"
                )
        lines += [
            "",
            "Rings count cell updates. VM rates count primitives. Lab wall includes process and evidence. "
            "Event spans overlap wall time. Kernel rates exclude setup.",
        ]
    if s.get("peak"):
        p = s["peak"]
        lines += [
            "",
            f"Max live / pool / estimated peak {p['live_payload_bytes'] / MIB:.1f} / "
            f"{p['peak_reserved_bytes'] / MIB:.1f} / {p['estimated_attributable_peak_bytes'] / MIB:.1f} MiB. "
            f"Child RSS {s['peak_child_rss_bytes'] / MIB:.1f} MiB. Raw data {s['evidence_bytes'] / MIB:.1f} MiB. "
            f"Capacity limited by {s['capacity']['limit']}. Resume {s.get('verified_resume', 'pending')}.",
        ]
    lines += [
        "",
        "See `summary.json` for distributions and paired counts, `matrix.json` for the plan, "
        "`data/<job>/` for inputs and measurements, `data/cuda/out/` for teaching traces and schedules, "
        "and `worker.log` for diagnostics.",
    ]
    return "\n".join(lines) + "\n"


def summarize(root: Path):
    summary = {"status": "incomplete"}
    try:
        analyze(root, summary)
    except Exception as exc:
        summary.update(status="incomplete", error=str(exc))
    save(root / "summary.json", summary)
    publish(root / "summary.md", render(summary).encode())
    publish(
        root / "summary.sha256",
        (sha((root / "summary.json").read_bytes()) + "  summary.json\n").encode(),
    )
    return summary
