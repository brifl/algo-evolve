"""Checkpoint 26 — Algorithm Discovery. Reorder whole panels within a matched start."""

from collections import Counter
from functools import partial
import sys

import channel_memory as cm
from checkpoint5_summary import check, read
from dictionary_engine import ROOT
import zero_write as zw

TITLE = "Checkpoint 26 — Algorithm Discovery"
TRACK = zw.TRACK
RECIPE = ROOT / "configs/discovery/zero-spacing-v1.json"
KEY = "c9a5b61e1412e73fccd8653631dff7b7cac73a27260bc103a840b70fc41b8a6f"
VECTOR_KEY = zw.VECTOR_KEY
ENGINEERING_TEST = "tests/test_zero_spacing.py"
ALLOW_RESUME_EXTENSION = True
GROUPED_CONFIRMATION = True
SPEC = read(RECIPE)
check(cm.key(SPEC) == KEY and SPEC["extends"] == zw.KEY, "changed spacing protocol")
ARMS = SPEC["arms"]
SEEDS = SPEC["seeds"]
ORDER = SPEC["ordering"]
HALF = ORDER["block"] // 2
SCHEDULE = dict(zw.SCHEDULE, read_counts_by_arm={a: ORDER["read_counts_per_block"] for a in ARMS})
DESIGN = {
    **zw.DESIGN,
    **SPEC,
    "schedule": SCHEDULE,
    "assessment": dict(zw.DESIGN["assessment"], paired_contrast=SPEC["paired_contrast"]),
    "checks": {k: v * SPEC["pairs"] // zw.DESIGN["pairs"] for k, v in zw.DESIGN["checks"].items()},
}
projection = partial(zw.projection, design=DESIGN)


def coordinate(pair, arm, g):
    """Return source generation and panel version. Genetics always uses the real generation."""
    check(0 <= pair < DESIGN["pairs"] and arm in (0, 1) and 0 <= g < 4096, "spacing coordinates")
    start = ORDER["first_kind_by_pair_mod_four"][pair % 4][arm]
    block, j = divmod(g, 2 * HALF)
    if arm == 0:
        kind, index = divmod(j, HALF)
    else:
        index, kind = divmod(j, 2)
    kind ^= start
    return (2 * block + kind) * HALF + index, kind


def panel(seed, pair, arm, g):
    check(seed in (SEEDS["engineering"], SEEDS["search"]), "spacing key")
    source, kind = coordinate(pair, arm, g)
    xs = zw.partition(seed == SEEDS["engineering"], SEEDS)["search"]
    return zw.draw_panels(seed, pair, source, xs)[kind]


def segment(args):
    seed, pair, start, stop = args
    hashes = [bytearray(), bytearray()]
    for g in range(start, stop, 2 * HALF):
        # Generate each source only once. At most one block lives in a worker.
        panels = {}
        for arm in range(2):
            ordered = []
            for j in range(g, min(g + 2 * HALF, stop)):
                source, _ = coordinate(pair, arm, j)
                if source not in panels:
                    panels[source] = panel(seed, pair, arm, j)
                ordered.append(panels[source])
            for k in range(0, len(ordered), 16):
                hashes[arm].extend(cm.panel_hash(ordered[k : k + 16]))
    return pair, stop, hashes


def boundary():
    # Evaluator only. Change one operation bit with payload zero while a second channel is live.
    traces = []
    for a in range(16):
        for v in SPEC["diagnostic_values"]:
            base = cm.example("C", 5, a, (a + 1) % 16, [v, 17, 29], 0)
            traces.extend(zw.modify(base, 4, op) for op in (1, 0))
    return traces


def resolve(engineering, pairs, rounds, progress, *, workers=1):
    return zw.resolve(
        engineering, pairs, rounds, progress, workers=workers, study=sys.modules[__name__]
    )


def transitions(pair, arm, flags, edges):
    """Follow only sampled AB carriers, allowing slot switches between two adjacent screens."""
    rows = {}
    previous = set()
    ever = False
    for j, bank in enumerate(flags):
        current = {s for s, (_, joint) in enumerate(bank) if joint & 3 == 3}
        if j:
            g = (j - 1) * HALF
            label = "mixed" if arm else ("zero" if coordinate(pair, arm, g)[1] else "ordinary")
            row = rows.setdefault(label, Counter())
            row["intervals"] += 1
            if previous:
                row["at_risk"] += 1
                if not current:
                    row["lost"] += 1
                else:
                    parents = current
                    for t in reversed(range(g, g + HALF)):
                        parents = {edges[t * 64 + s] & 63 for s in parents}
                    row["descendant" if parents & previous else "replacement"] += 1
            elif current:
                row["return" if ever else "first"] += 1
        ever |= bool(current)
        previous = current
    return rows


def brief(report):
    study = report["study"]
    check(study["title"] == TITLE, "spacing report identity")
    mode = "Engineering fixture only" if study["engineering"] else "Fixed campaign"
    main = study["paired"]
    totals = study["search"]["totals"]
    catalog = study["catalog"]
    lines = [
        f"# {TITLE} · {mode}",
        "",
        f"Verified joint ABC in {study['pair_hits']}/{study['pairs']} independent starts. "
        f"Two-origin milestone · {study['milestone']}.",
        f"Spaced only {main['right_only']}, Clustered only {main['left_only']}, "
        f"both {main['both']}, neither {main['neither']}.",
        f"Spaced minus Clustered {main['per_1000']:+.3f} per 1,000. Exact paired p = {main['p']:.6g}.",
        f"95% interval for Spaced share of discordances · {main['interval'] or 'no discordances'}.",
        "",
        "First screened nomination | Clustered verified / nominated | Spaced verified / nominated",
        "---|---:|---:",
    ]
    for role in DESIGN["assessment"]["slots"][:-1]:
        d = study["contrasts"][role]
        row = [role]
        for a, side in enumerate(("left_only", "right_only")):
            offered = sum(role in x["leads"] for x in catalog[a::2])
            row.append(f"{d['both'] + d[side]} / {offered}")
        lines.append(" | ".join(row))
    lines += [
        "",
        "Sampled joint AB over 64 births | First | Available at start | Lost | Descendant | Replacement | Return",
        "---|---:|---:|---:|---:|---:|---:",
    ]
    for label in ("ordinary", "zero", "mixed"):
        counts = Counter()
        for x in catalog:
            counts.update(x["transitions"].get(label, {}))
        keys = ("first", "at_risk", "lost", "descendant", "replacement", "return")
        lines.append(label + " | " + " | ".join(str(counts[k]) for k in keys))
    lines += [
        "Clustered has ordinary and zero intervals. Spaced has mixed intervals. "
        "Repeated intervals are descriptive. Intermediate losses can be missed.",
        "Written zero queries per 128 generations in either arm · 448.",
    ]
    for a, name in enumerate(ARMS):
        winners = [
            (x["island"], x["leads"]["first_joint_ABC"])
            for x in catalog[a::2]
            if x["leads"].get("first_joint_ABC", {}).get("verified")
        ]
        if not winners:
            continue
        clean = sum(not v["boundary_misses"] for _, v in winners)
        prior = sum(v["joint_AB"]["last_prior"] is not None for _, v in winners)
        lines.append(f"{name} verified ABC with earlier sampled AB on its path {prior}/{len(winners)}. "
                     f"All 128 boundary traces correct {clean}/{len(winners)}.")
        for island, lead in winners[:4]:
            lines.append(f"Island {island} at {lead['generation']} · {lead['structure']['bytes']} bytes · "
                         f"{len(lead['boundary_misses'])} boundary misses · {lead['sha256'][:16]}")
    lines.append(f"{totals['nonelite_proposals']:,} proposals, {totals['changed']:,} changes, "
                 f"{totals['rejected']:,} rejects, {totals['copies']:,} copies.")
    if "resources" in report:
        lines += performance(report)
    return "\n".join(lines) + "\n"


def performance(report):
    job, pins = report["freeze"]["launch"], report["freeze"]["pins"]
    phases = report["phases"]
    monitor = report["resources"]["monitor"]
    bounds = report["device"]["aggregate_bounds"]
    wall = report["resources"]["elapsed_s"]
    search = phases["search"]["wall_s"]
    proposals = report["study"]["search"]["totals"]["nonelite_proposals"]
    samples = monitor.get("search_mean", {})
    gpu = samples.get("gpu_percent")
    usage = f"{gpu:.1f}% over {samples['gpu_samples']} samples" if gpu is not None else "unavailable"
    mib = 2**20
    lines = [
        "",
        f"{pins['gpu']} · CUDA {pins['nvcc']} · driver {pins['driver']} · attempt {job['attempt']}.",
        f"Worker exit {wall:.1f} s this attempt. Earlier attempts charged {job['spent']} s.",
        "Phase seconds · " + ", ".join(f"{k} {phases[k]['wall_s']:.1f}" for k in
            ("resolve", "search", "screen", "confirmation", "verify", "reduction")) + ".",
        f"Search GPU activity {usage}. CPU {phases['search']['cpu_s'] / search:.2f} cores on average.",
        f"Aggregate VRAM upper bounds in MiB · live {bounds['live_payload_bytes']/mib:.1f}, "
        f"reserved {bounds['reserved_bytes']/mib:.1f}, peak reserved {bounds['peak_reserved_bytes']/mib:.1f}, "
        f"including context allowance {bounds['estimated_attributable_peak_bytes']/mib:.1f}.",
        f"Host peak {report['resources']['host_peak_bytes']/mib:.0f} MiB. "
        f"Archive {report['store_bytes']/2**30:.2f} GiB.",
    ]
    if job["attempt"] == 1:
        lines.append(f"{proposals/search:,.0f} proposals/s during search, "
                     f"{proposals/wall:,.0f} through worker exit.")
    lines.append(f"Source {pins['revision']} · archive {report['store_sha256']}")
    return lines
