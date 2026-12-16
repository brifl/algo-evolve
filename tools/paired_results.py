"""Small read-only reports from one ordered row per pair. No VM or GPU required."""

import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
import re
import sys

from checkpoint5_summary import canonical, check, read
from paired_stats import paired

SCHEMA = "algo-evolve.paired/1"
ENDPOINTS = ("first", "final", "either")
FIELDS = ("first", "final")


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
        return h.hexdigest()


def valid_label(s):
    return isinstance(s, str) and bool(re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,23}", s))


def labels(names):
    check(isinstance(names, list) and len(names) == 2, "expected two arms")
    check(
        all(valid_label(s) and s != "block" for s in names) and names[0] != names[1],
        "invalid arm labels",
    )
    return names


def fields(arms):
    return ["block"] + [f"{a}_{k}" for a in arms for k in FIELDS]


def metadata(path):
    # New runs issue this record only after the last batch has been checked.
    if (path / "study.json").exists():
        m = read(path / "study.json")
        check(m["schema"] == SCHEMA and m["status"] == "complete", "incomplete study")
        check(m["primary"] in ENDPOINTS, "unknown endpoint")
        labels(m["arms"])
        check(type(m["pairs"]) is int and m["pairs"] > 0, "invalid pair count")
        check(m["file"] in ("pairs.csv", "pairs.csv.gz"), "unknown pair file")
        check(digest(path / m["file"]) == m["sha256"], "pair file checksum mismatch")
        return m, None
    # Read the existing compact Checkpoint 14 export without touching its raw archive.
    audit = read(path / "audit.json")
    a = audit["analysis"]
    check(a["primary"]["pairs"] == audit["evidence"]["blocks"], "audit size")
    return (
        dict(
            arms=["T2", "T4"],
            primary="either",
            pairs=a["primary"]["pairs"],
            file="pairs.csv",
            sha256=digest(path / "pairs.csv"),
        ),
        audit,
    )


def rows(path, m):
    names = fields(m["arms"])
    opener = gzip.open if m["file"].endswith(".gz") else open
    with opener(path / m["file"], "rt", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        keys = reader.fieldnames or []
        check(len(keys) == len(set(keys)) and set(names) <= set(keys), "invalid pair header")
        n = 0
        for r in reader:
            check(None not in r and None not in r.values(), f"bad row at {n}")
            check(r["block"] == str(n) and n < m["pairs"], f"missing or duplicate block {n}")
            check(all(r[k] in ("0", "1") for k in names[1:]), f"bad outcome at {n}")
            yield n, tuple(tuple(int(r[f"{a}_{k}"]) for k in FIELDS) for a in m["arms"])
            n += 1
        check(n == m["pairs"], f"incomplete table, expected {m['pairs']} got {n}")


def reduce_pairs(path, event=None, limit=5):
    m, old = metadata(path)
    arms = m["arms"]
    counts = {k: Counter() for k in ENDPOINTS}
    transitions = [Counter(), Counter()]
    examples = []
    matched = 0
    for block, pair in rows(path, m):
        for i, (first, final) in enumerate(pair):
            transitions[i][first, final] += 1
        for k, result in zip(
            ENDPOINTS,
            (tuple(p[0] for p in pair), tuple(p[1] for p in pair), tuple(max(p) for p in pair)),
            strict=True,
        ):
            counts[k][result] += 1
            if k != m["primary"] or event is None:
                continue
            pattern = {(0, 1): "right", (1, 0): "left", (1, 1): "both", (0, 0): "neither"}
            if (
                event == pattern[result]
                or event == "lost"
                and (1, 0) in pair
                or event == "final-only"
                and (0, 1) in pair
            ):
                matched += 1
                if len(examples) < limit:
                    examples.append(dict(block=block, **dict(zip(arms, pair))))
    outcomes = {}
    for k, c in counts.items():
        table = [c[0, 0], c[1, 1], c[1, 0], c[0, 1]]
        if old:
            ref = old["analysis"]["primary" if k == "either" else k]
            check(
                table == [ref[x] for x in ("neither", "both", "t2_only", "t4_only")],
                "table disagrees with archived analysis",
            )
        if k == m["primary"]:
            primary = paired(*table)
        outcomes[k] = [c[1, 1] + c[1, 0], c[1, 1] + c[0, 1]]
    result = dict(
        arms=arms,
        pairs=m["pairs"],
        primary=m["primary"],
        confirmed=outcomes,
        first_only=[c[1, 0] for c in transitions],
        final_only=[c[0, 1] for c in transitions],
        comparison=primary,
        sha256=m["sha256"],
    )
    if old:
        result["scope"] = "checkpoint-14 archived tables"
        result["selection_perfect_final"] = [
            old["arms"][name]["final_perfect_panel"] for name in arms
        ]
        check(primary["p"] == old["analysis"]["primary"]["p"], "paired test mismatch")
    else:
        result["scope"] = m["scope"]
        for key in ("recipe_sha256", "manifest_sha256"):
            if key in m:
                result[key] = m[key]
        if "totals" in m:
            for key in (
                "perfect_final",
                "working_prior_failed_final",
                "selection_work",
                "selection_bill",
                "selection_completed",
                "operation",
                "payload",
                "correction",
                "shortcut_panels",
                "exposed",
            ):
                # The unversioned writer compared absent hits with total queries.
                if key == "perfect_final" and "panel_maxima" not in m:
                    continue
                out = "selection_perfect_final" if key == "perfect_final" else key
                result[out] = [m["totals"][a][key] for a in arms]
    if event:
        return dict(
            filter=event,
            primary=m["primary"],
            left=arms[0],
            right=arms[1],
            matched=matched,
            order=["first", "final"],
            examples=examples,
        )
    return result


def brief(r):
    a, b = r["arms"]
    t = r["comparison"]
    name = {"left": a, "right": b, None: "inconclusive"}[t["favors"]]
    p = f'{t["p"]:.4g}' if t["p"] else "below floating-point range"
    fmt = lambda v: " / ".join(str(x) for x in v)
    lines = [
        f'# {r["scope"]} · {r["pairs"]:,} pairs · {a} / {b}',
        "",
        f'Primary outcome is {r["primary"]}. Paired decision is {name} (two-sided p = {p}).',
        f'{b} minus {a} per 1,000 populations = {t["per_1000"]:+.3f}.',
        f'Only {a} {t["left_only"]}, only {b} {t["right_only"]}, both {t["both"]}, neither {t["neither"]}.',
        "",
        f'Confirmed first {fmt(r["confirmed"]["first"])}, final {fmt(r["confirmed"]["final"])}, '
        f'either {fmt(r["confirmed"]["either"])}.',
        f'First only {fmt(r["first_only"])}, final only {fmt(r["final_only"])}.',
    ]
    if "selection_perfect_final" in r:
        lines.append(f'Perfect on the final selection panel {fmt(r["selection_perfect_final"])}.')
    if "selection_work" in r:
        lines.append(
            f'Failed finals with a confirming prior {fmt(r["working_prior_failed_final"])}.'
        )
        lines.append(
            f'Selection primitives {fmt(r["selection_work"])}, bill {fmt(r["selection_bill"])}.'
        )
    lines += [
        "",
        "Counts refer to sealed choices. Other births may have gone unobserved.",
        f'Pair file SHA-256 `{r["sha256"]}`',
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--cases", choices=["left", "right", "both", "neither", "lost", "final-only"]
    )
    parser.add_argument("--limit", type=int, choices=range(1, 21), default=5)
    args = parser.parse_args()
    try:
        result = reduce_pairs(args.path, args.cases, args.limit)
        if args.json or args.cases:
            print(canonical(result).decode())
        else:
            sys.stdout.write(brief(result))
    except (OSError, ValueError, KeyError, TypeError, csv.Error, EOFError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
