"""Conditional access to the two recorded input insertions on the Checkpoint 12 archive."""

import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from io import StringIO
from math import sqrt
from pathlib import Path
from random import Random
from statistics import mean, stdev

from access_archive import Q0, RESULTS, extract, weight
from checkpoint5_summary import check, publish, save, sha
from dictionary_engine import Engine, ROOT
from memory_cost import SCHEDULES, TIMES

SEED, DRAWS, BLOCKS = 130013, 4096, 512
PAIRS = (("FF", "WW"), ("FF", "WF"), ("WF", "WW"), ("FF", "FW"), ("FW", "WW"))


def summarize(proposals):
    # Proposals in generation/destination order. A hit counts in its own risk set.
    result = Counter()
    seen = set()
    prev = (-1, 0)
    for g, d, exact, profile, hit in proposals:
        check((g, d) > prev and g < 15 and 1 <= d <= 63, "duplicate or unordered destination")
        prev = (g, d)
        q = weight(*profile[:3])
        check(not exact or q == Q0, "exact weight")
        if g == 0:
            result["opening_C"] += 1
            result["opening_S"] += q
            if hit:
                result["opening_" + hit] += 1
        else:
            group = "exact" if exact else "changed"
            result["C"] += 1
            result[group + "_C"] += 1
            result["S"] += q
            result[group + "_S"] += q
            result["S0"] += Q0
            result["library"] += q - Q0
            if hit:
                result[hit] += 1
            for route in ("operation", "payload", "either"):
                if route in seen:
                    result["after_" + route + "_C"] += 1
                    result["after_" + route + "_S"] += q
        if hit:
            seen.update((hit, "either"))
    check(
        result["S"] == result["S0"] + result["library"] == result["exact_S"] + result["changed_S"]
        and result["C"] == result["exact_C"] + result["changed_C"],
        "decomposition",
    )
    return result


def contrasts(rows):
    vs = {}
    for s in SCHEDULES:
        vs[s] = Counter(
            {
                key: rows["late", s][key] - rows["early", s][key]
                for key in ("C", "S", "S0", "library")
            }
        )
    for a, b in PAIRS:
        vs[a + "-" + b] = Counter({k: vs[a][k] - vs[b][k] for k in vs[a]})
    for v in vs.values():
        check(v["S"] == v["S0"] + v["library"] and v["S0"] == Q0 * v["C"], "paired decomposition")
    for k in vs["FF-WW"]:
        check(
            vs["FF-WW"][k] == vs["FF-WF"][k] + vs["WF-WW"][k] == vs["FF-FW"][k] + vs["FW-WW"][k],
            "paths",
        )
    return vs


def estimate(v, indices):
    values = list(map(float, v))
    draws = sorted(sum(values[i] for i in row) / len(v) for row in indices)
    return dict(
        sum=float(sum(v)),
        mean=float(mean(v)),
        paired_se=stdev(values) / sqrt(len(v)),
        interval=[draws[102], draws[3993]],
        positive=sum(x > 0 for x in v),
        negative=sum(x < 0 for x in v),
        zero=v.count(0),
    )


def effects(vectors, blocks):
    rng = Random(SEED)
    indices = [[rng.randrange(BLOCKS) for _ in range(BLOCKS)] for _ in range(DRAWS)]
    estimates = {
        name: {k: estimate([v[name][k] for v in vectors], indices) for k in metrics}
        for name, metrics in vectors[0].items()
    }
    # Ratio of sums per resample. A block with zero exposure stays in the draw.
    pooled = {}
    for schedule in ("FF", "WW"):
        rows = [b["late", schedule] for b in blocks]
        counts = [r["C"] for r in rows]
        weights = [float(r["S"]) for r in rows]
        pooled[schedule] = [
            sum(weights[i] for i in ix) / sum(counts[i] for i in ix) for ix in indices
        ]
    ratios = sorted(x / y for x, y in zip(pooled["FF"], pooled["WW"], strict=True))
    return estimates, [ratios[102], ratios[3993]]


def bounds(row):
    return [
        row["exact_C"] * Q0 + row["changed_C"] * w for w in (weight(6, 84, 11), weight(4, 20, 10))
    ]


def check_generation(generations):
    with (RESULTS / "generations.csv").open() as f:
        for r in csv.DictReader(f):
            if r["start"] != "consumer_only":
                continue
            g = int(r["generation"])
            n = generations[r["timing"], r["schedule"], g]
            for name in ("main", "exact"):
                check(n[name] == int(r[name + "_attempts"] or 0), "generation counts")
            if g == 15:
                check(not n, "no terminal proposals")


def output_csv(path, header, rows):
    buf = StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header.split())
    for row in rows:
        writer.writerow([float(x) if isinstance(x, Fraction) else x for x in row])
    publish(path, buf.getvalue().encode())


def numeric(row):
    return {k: float(v) if isinstance(v, Fraction) else v for k, v in row.items()}


def report(opportunities, audit, shortcuts, out):
    with (RESULTS / "blocks.csv").open() as f:
        blocks = list(csv.DictReader(f))
    check(len(blocks) == BLOCKS and len(opportunities) == BLOCKS * 8, "paired blocks")
    totals = defaultdict(Counter)
    generations = defaultdict(Counter)
    patterns = Counter()
    fields = (
        "C S S0 library exact_C exact_S changed_C changed_S operation payload "
        "opening_C opening_S opening_operation opening_payload "
        "after_operation_C after_operation_S after_payload_C after_payload_S after_either_C after_either_S"
    )
    records = []
    vectors, by_block = [], []
    for b, known in enumerate(blocks):
        check(int(known["block"]) == b, "block order")
        paired = {}
        for t in TIMES:
            for s in SCHEDULES:
                ps = opportunities[b, t, s]
                row = paired[t, s] = summarize(ps)
                check(row["exact_C"] == int(known[t + "_" + s]), "exact proposals")
                totals[t, s].update(row)
                for g, _, exact, profile, _ in ps:
                    generations[t, s, g].update(main=1, exact=int(exact))
                    patterns[t, s, "opening" if g == 0 else "later", *profile] += 1
                records.append([b, t, s, *(row[k] for k in fields.split())])
        vectors.append(contrasts(paired))
        by_block.append(paired)
    check_generation(generations)
    cells = {}
    for (t, s), row in totals.items():
        key = t + "/" + s
        destinations = audit["destinations"][key]
        check(
            sum(destinations.values()) == BLOCKS * 14 * 63 and row["C"] == destinations["selected"],
            "destination accounting",
        )
        low, high = bounds(row)
        check(low <= row["S"] <= high, "probe bounds")
        pooled = float(row["S"] / row["C"]) if row["C"] else None
        cells[key] = dict(
            **numeric({k: row[k] for k in fields.split()}),
            pooled=pooled,
            bounds=list(map(float, [low, high])),
        )
    check(bounds(totals["late", "FF"])[0] > bounds(totals["late", "WW"])[1], "late separation")
    unique = {}
    for c in shortcuts:
        for g, d in c["draws"]:
            key = (c["block"], g, d)
            value = (c["original"], Fraction(c["q"]))
            check(unique.setdefault(key, value) == value, "matched shortcut draw")
    sensitivity = {}
    for route in ("operation", "payload", "either"):
        sensitivity[route] = {}
        for key, row in totals.items():
            n = row["C"] - row["after_" + route + "_C"]
            total = row["S"] - row["after_" + route + "_S"]
            sensitivity[route]["/".join(key)] = dict(
                C=n, S=float(total), S0=float(n * Q0), library=float(total - n * Q0)
            )
    estimates, interval = effects(vectors, by_block)
    result = dict(
        seed=SEED,
        resamples=DRAWS,
        blocks=BLOCKS,
        original_q=str(Q0),
        cells=cells,
        effects=estimates,
        late_pooled_ratio=dict(
            FF_over_WW=cells["late/FF"]["pooled"] / cells["late/WW"]["pooled"], interval=interval
        ),
        through_first=sensitivity,
    )
    out.mkdir()
    output_csv(out / "blocks.csv", "block timing schedule " + fields, records)
    output_csv(
        out / "profiles.csv",
        "timing schedule phase K N O definitions library_rows library_bytes proposals",
        [(*k, v) for k, v in sorted(patterns.items())],
    )
    save(out / "analysis.json", result)
    save(out / "audit.json", audit)
    save(
        out / "shortcuts.json",
        dict(
            choices=shortcuts,
            distinct_draws=len(unique),
            distinct_weight=float(sum(v[1] for v in unique.values())),
        ),
    )
    for path in sorted(out.iterdir()):
        print(sha(path.read_bytes()), path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    folder = args.evidence.resolve()
    check(
        not out.is_relative_to(folder.parent) and not out.exists(),
        "use a fresh directory outside the experiment",
    )
    with Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference") as engine:
        data = extract(engine, folder)
    report(*data, out)


if __name__ == "__main__":
    main()
