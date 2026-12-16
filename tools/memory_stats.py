"""Frozen whole-block timing contrasts. Secondary descriptions never gate the primary result."""

from collections import Counter, defaultdict
from fractions import Fraction
from math import sqrt
from random import Random
from statistics import mean, stdev

from checkpoint5_summary import check
from memory_cost import BANKS, BOOT, CELLS, SCHEDULES, TIMES
from opportunity import ODDS
from opportunity_stats import DRAWS, quantiles

PRIMARY = "FF-WW"
PATHS = (
    (PRIMARY, "FF", "WW"),
    ("opening_full_later", "FF", "WF"),
    ("later_work_open", "WF", "WW"),
    ("later_full_open", "FF", "FW"),
    ("opening_work_later", "FW", "WW"),
)


def contrasts(block):
    d = {
        s: block[f"consumer_only/late/{s}"]["counts"][0]
        - block[f"consumer_only/early/{s}"]["counts"][0]
        for s in SCHEDULES
    }
    result = {label: d[x] - d[y] for label, x, y in PATHS}
    check(
        result[PRIMARY]
        == result["opening_full_later"] + result["later_work_open"]
        == result["later_full_open"] + result["opening_work_later"],
        "contrast paths",
    )
    return {**d, **result}


def discoveries(blocks):
    # Common random streams can produce the same origin in several schedules.
    # Collapse to one origin per block, founder material and physical root slot.
    hits = []
    for b, block in enumerate(blocks):
        for key, row in block.items():
            for kind, c in row["choices"].items():
                if c["founder"] or not c["outcome"]["gate"]:
                    continue
                origin = key.split("/")[0] if c["source"] == "seeded" else "start"
                hits.append(
                    dict(
                        block=b,
                        cell=key,
                        kind=kind,
                        source=c["source"],
                        origin=[b, origin, c["root_slot"]],
                        sha256=c["sha256"],
                        confirmed=c["outcome"]["confirmed"],
                        reverted=c["reversion"]["confirmed"],
                        intervened=c["intervention"]["outcome"]["confirmed"],
                    )
                )
    summary = {}
    for gate in ("original", "confirmed"):
        passing = [r for r in hits if gate == "original" or r["confirmed"]]
        sources = defaultdict(set)
        for r in passing:
            sources[r["source"]].add(tuple(r["origin"]))
        summary[gate] = dict(
            choices=len(passing),
            blocks=len({r["block"] for r in passing}),
            materials=len({r["sha256"] for r in passing}),
            origins=len({tuple(r["origin"]) for r in passing}),
            by_source={k: len(v) for k, v in sources.items()},
        )
    return dict(**summary, passes=hits)


def analyze(blocks):
    n = len(blocks)
    rng = Random(BOOT)
    draws = [[rng.randrange(n) for _ in range(n)] for _ in range(DRAWS)]

    def estimate(x):
        means = (sum(x[i] for i in ix) / n for ix in draws)
        return dict(
            mean=mean(x),
            paired_se=stdev(x) / sqrt(n) if n > 1 else None,
            interval=quantiles(means, (0.025, 0.975)),
        )

    values = list(map(contrasts, blocks))
    effects = {}
    for key in values[0]:
        x = [v[key] for v in values]
        effects[key] = dict(
            **estimate(x),
            positive=sum(a > 0 for a in x),
            negative=sum(a < 0 for a in x),
            zero=x.count(0),
            quantiles=quantiles(x, (0, 0.1, 0.25, 0.5, 0.75, 0.9, 1)),
            by_block=x,
        )
    cells, switches, weighted = {}, {}, {}
    conditional = {}
    for name, t, s in CELLS:
        key = "/".join((name, t, s))
        group = [b[key] for b in blocks]
        per = []
        for g in range(16):
            total = Counter()
            for row in group:
                total.update(row["per_generation"][g])
                total["exact"] += row["curve"][g]
                for tag, value in (
                    ("exact", row["curve"][g]),
                    ("main", row["per_generation"][g]["main"]),
                    ("family", row["per_generation"][g]["family"]),
                ):
                    total[tag + "_extinct"] += int(name != "start" and value == 0)
            total["touch"] = total["bill"] - total["work"]
            per.append(total)
        cell = cells[key] = dict(
            primary=mean(r["counts"][0] for r in group),
            per_generation=per,
            family_lost_at_open=per[1]["family_extinct"],
            marked_elites=sum(r["opening"]["elite"] == 63 for r in group) if name != "start" else 0,
            direct_hits=sum(r["counts"][2] for r in group),
            other_arrivals=sum(r["counts"][3] for r in group),
        )
        if name != "start":
            p, q = map(Fraction, ODDS["14", name])
            ts = [r["counts"][1] for r in group]
            cell.update(
                p=str(p),
                q=str(q),
                mean_T=mean(ts),
                conditional=estimate([float(q * v) for v in ts]),
            )
            conditional[name, t, s] = [float(p * q * v) for v in ts]
        for kind in ("first", "final"):
            candidates = [r["choices"][kind] for r in group if kind in r["choices"]]
            cell[kind] = dict(
                sealed=len(candidates),
                supplied=sum(c["founder"] for c in candidates),
                original=sum(c["outcome"]["gate"] for c in candidates),
                confirmed=sum(c["outcome"]["confirmed"] for c in candidates),
                deletion=sum(c["outcome"].get("delete") == 16 for c in candidates),
                second=sum(c["outcome"].get("second") == 16 for c in candidates),
            )
    for t in TIMES:
        for s in SCHEDULES:
            orders = [conditional[name, t, s] for name in BANKS[1:]]
            weighted[t + "/" + s] = estimate([x + y for x, y in zip(*orders)])
        for name in BANKS:
            k = name + "/" + t + "/"
            switch = switches[name + "/" + t] = Counter()
            for b in blocks:
                f, w = b[k + "FF"]["opening"], b[k + "WF"]["opening"]
                switch["elite"] += f["elite"] != w["elite"]
                switch["tournaments"] += sum(
                    i != j for i, j in zip(f["parents"][1:], w["parents"][1:])
                )
                switch["identical_opening"] += f["parents"] == w["parents"]
                for label, o, mode in (("full", f, "FF"), ("work", w, "WF")):
                    switch[label + "_win"] += o["elite"] == 63 and name != "start"
                    switch[label + "_loss_on_switch"] += (
                        f["elite"] != w["elite"] and not b[k + mode]["per_generation"][1]["family"]
                    )
                    for role in ("founder", "resident"):
                        comparison, _, _, work, bill = o[role][3:]
                        switch[label + "_" + role + "_work"] += work
                        switch[label + "_" + role + "_touch"] += bill - work
                        switch[label + "_" + role + "_comparison"] += comparison
    return dict(
        effects=effects,
        blocks=n,
        cells=cells,
        weighted=weighted,
        opening=switches,
        draws=DRAWS,
        bootstrap_seed=BOOT,
        lower_above_zero=effects[PRIMARY]["interval"][0] > 0,
        discoveries=discoveries(blocks),
    )
