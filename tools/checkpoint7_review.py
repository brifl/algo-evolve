"""Independent, read-only checks on the sealed value-pressure experiment.
Use the recorded binary only for CPU checks of archived development panels.
"""

import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
from statistics import mean, stdev

from checkpoint5_summary import canonical, check, inventory, publish, read, sha
from dictionary_engine import Engine, ROOT
from dictionary_run import history, load_generation


def digest(obj):
    return sha(canonical(obj))


def value(trials, k):
    if any(len(t["after_put"]) <= k for t in trials):
        return None
    words = [t["after_put"][k] for t in trials]
    check(all(len(row) == 16 for row in words), "private memory shape")
    return words[0] != words[2] or words[1] != words[3]


def last_write_only(ts, cases):
    """At every differing index, did both words equal the second PUT's raw value?"""
    for i, j in ((0, 2), (1, 3)):
        for x, y in zip(ts[i]["after_put"][1], ts[j]["after_put"][1], strict=True):
            if x != y and (x, y) != (cases[i]["ports"][1][2], cases[j]["ports"][1][2]):
                return False
    return True


def effects(path, blocks, record):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    check([int(r["replicate"]) for r in rows] == list(range(32)), "block order")
    deltas = []
    for i, row in enumerate(rows):
        a, b, c, d = bits = [int(row[k]) for k in "ABCD"]
        check(bits == [int(bool(blocks[i, k]["origins"])) for k in "ABCD"], "binary outcome")
        contrasts = {
            "B-A": b - a,
            "D-C": d - c,
            "C-A": c - a,
            "D-B": d - b,
            "local": (b + d - a - c) / 2,
            "deferral": (c + d - a - b) / 2,
            "interaction": a + d - b - c,
        }
        check(all(float(row[k]) == v for k, v in contrasts.items()), "block contrasts")
        deltas.append(contrasts)
    for k in deltas[0]:
        x = [r[k] for r in deltas]
        check(
            record["estimates"][k]
            == dict(
                mean=mean(x),
                se=stdev(x) / 32**0.5,
                positive=sum(v > 0 for v in x),
                negative=sum(v < 0 for v in x),
                zero=x.count(0),
            ),
            "effect",
        )
    for a in "ABCD":
        hits = sum(int(row[a]) for row in rows)
        check(hits == record["arms"][a]["success"], "arm count")
        if not hits:
            check(record["arms"][a]["upper95"] == 1 - 0.05 ** (1 / 32), "upper bound")


def rank(row, slot, late):
    p, a = [sum(t[c] for t in row["trials"][:12]) for c in ("present", "absent")]
    weak, total, done, cost, size = row["rank"]
    check((weak, total) == (min(p, a), p + a), "rank")
    if late and not weak:
        cost = size = 0
    return -weak, -total, -done, cost, size, slot


def replay(engine, arm, world, slot):
    ref = world["slots"][slot]
    result = engine.evaluate(
        [
            dict(
                id=world["id"],
                programs=[world["bank"][slot]],
                panel=world["selection"]["cases"] + world["probe"]["cases"],
            )
        ],
        policy=arm,
        slice=7,
    )
    row = result["worlds"][0][0]
    check(row == ref, "CPU replay differs from archive")
    return row


def scan(folder, arm, spec, seals, blocks, engine, example, exceptions):
    frontier = read(folder / "latest.json")
    check(digest(frontier) == seals["histories"][folder.name], "frontier")
    founders = {}
    prev = {}
    totals = Counter()
    families = Counter()
    starts = []
    branches = {}
    for rec in history(folder):
        g = rec["generation"]
        check([w["id"] for w in rec["worlds"]] == spec["replicates"], "block identity")
        for w in rec["worlds"]:
            r = w["id"]
            rows = w["slots"]
            check(len(rows) == 64, "short population")
            keys = [rank(row, j, arm in "CD") for j, row in enumerate(rows)]
            win = keys.index(min(keys))
            check(win == w["winner"], "elite rank")
            if not g:
                founders[r] = [row["sha256"] for row in rows]
                blocks[r, arm] = dict(
                    origins=0,
                    unknown=0,
                    first=win,
                    elite_changes=0,
                    early=0,
                    at_two=0,
                    new_two=0,
                    founder_two=0,
                    final_two=0,
                )
            result = blocks[r, arm]
            old, prior = prev.get(r, (None, None))
            if g:
                check(old["children"][0]["receipt"]["parent"] == old["winner"], "elite link")
                result["elite_changes"] += int(
                    rows[win]["sha256"] != old["slots"][old["winner"]]["sha256"]
                )
            current = []
            contests = w.get("children", [])
            for b in contests[1:]:
                receipt = b["receipt"]
                check(receipt["parent"] == min(receipt["pair"], key=keys.__getitem__), "tournament")
            for j, row in enumerate(rows):
                idx = (r, g, j)
                b = old["children"][j] if g else None
                parent = b["receipt"]["parent"] if g else None
                if g:
                    check(
                        b["parent_id"] == [r, g - 1, parent]
                        and b["id"] == list(idx)
                        and b["parent_hash"] == old["slots"][parent]["sha256"]
                        and b["sha256"] == row["sha256"],
                        "parent identity",
                    )
                clean, branch, root, previous = prior[parent] if g else (True, None, j, None)
                ts = row["trials"][12:]
                one, two, three, four = [value(ts, k) for k in range(4)]
                is_origin = bool(g and clean and four)
                check((w["paths"][j]["event"] == "origin") == is_origin, "origin ancestry")
                result["origins"] += is_origin
                result["unknown"] += int(four is None)
                if one or two:
                    result["early"] += 1
                    totals["erased_at_three"] += int(three is False)
                    totals["incomplete_at_three"] += int(three is None)
                    totals["positive_at_three"] += int(three is True)
                if two:
                    result["at_two"] += 1
                    if last_write_only(ts, w["probe"]["cases"]):
                        totals["matches_last_write"] += 1
                    else:
                        exceptions.append(idx)
                    totals["ran_load_at_two"] += int(any(t["executed"][2] for t in ts))
                    totals["contains_op_input_at_two"] += int(
                        any(x[0] == "IN" and x[2] == 0 for x in w["bank"][j]["main"])
                    )
                    totals["two_erased_at_three"] += int(three is False)
                    if not branch:
                        branch = idx
                        branches[idx] = dict(
                            by_generation=Counter(), genomes=set(), edit=b["receipt"] if b else None
                        )
                        if g and previous is False:
                            result["new_two"] += 1
                            starts.append(idx)
                    branches[branch]["by_generation"][g] += 1
                    branches[branch]["genomes"].add(row["sha256"])
                    families[branch] += 1
                    result["founder_two"] += int(branch[1] == 0)
                    result["final_two"] += int(g == 31)
                else:
                    branch = None
                current.append((clean and four is False, branch, root, two))
                if example["batch"] == folder.name and r == example["id"][0]:
                    path = example["path"]
                    if j == path[g]["id"][2]:
                        check(
                            path[g]["id"] == list(idx)
                            and path[g]["sha256"] == row["sha256"]
                            and (not g or path[g - 1]["id"][2] == parent),
                            "example path",
                        )
            prev[r] = (w, current)
            if g == 31:
                champ = seals["banks"][arm][r]
                check(
                    champ["id"] == [r, g, win]
                    and champ["material"] == w["bank"][win]
                    and champ["rank"] == rows[win]["rank"]
                    and champ["sha256"] == rows[win]["sha256"],
                    "champion",
                )
                result["root"] = current[win][2]
                result["same_as_founder_winner"] = int(
                    champ["sha256"] == founders[r][result["first"]]
                )
                result["one_row_out"] = int(
                    len(champ["material"]["main"]) == 1 and champ["material"]["main"][0][0] == "OUT"
                )
                replay(engine, arm, w, win)
    return totals, families, starts, founders, branches


def transfer(root, seals, summary):
    index = read(root / "index.json")
    check(
        index["winners"] == digest(seals) and set(index["files"]) == set(map(str, range(32))),
        "seal",
    )
    counts = {a: Counter() for a in "ABCD"}
    for r in range(32):
        raw = gzip.decompress((root / f"{r}.json.gz").read_bytes())
        check(sha(raw) == index["files"][str(r)], "bank checksum")
        record = json.loads(raw)
        check(record["replicate"] == r and len(record["cases"]) == 326, "bank size")
        for a, ts in record["results"].items():
            check(len(ts) == 326, "missing winner trials")
        for j, c in enumerate(record["cases"]):
            label = "directed" if j < 6 else str([1, 2, 4, 5, 7][(j - 6) // 64])
            if j >= 6:
                check(
                    c["stream"]["key"] == [7, r, 0, j - 6, 6] and str(c["load"]) == label, "stream"
                )
            mapping = {}
            keys = []
            for op, k, v, price in c["ports"]:
                if op == 1:
                    mapping[k] = v + 1
                elif op == 2:
                    mapping.pop(k, None)
                else:
                    check(op == 0, "operation")
                    keys.append(mapping.get(k, 0))
            check(keys == [v for v in c["answers"] if v is not None], "answer key")
            if j >= 6:
                check(len(keys) == 8 and keys.count(0) == 4, "class balance")
            for a, tally in counts.items():
                t = record["results"][a][j]
                hits = [x for x, y in zip(keys, t["outputs"], strict=True) if x == y]
                check(
                    hits.count(0) == t["absent"] and len(hits) - hits.count(0) == t["present"],
                    "trial score",
                )
                tally.update(
                    work=t["work"],
                    bill=t["bill"],
                    queries=len(keys),
                    zero=t["outputs"].count(0),
                    complete=int(t["status"] == "COMPLETE"),
                    traces=1,
                )
                for key in ("present", "absent"):
                    tally[label + "_" + key] += t[key]
    for a, t in counts.items():
        dest = summary[a]["transfer"]
        check(t["work"] == dest["work"] and t["bill"] == dest["bill"], "cost")
        for k, data in dest["loads"].items():
            for field in ("present", "absent"):
                check(data[field] == t[k + "_" + field], "transfer by load")
    return counts


def inspect(root, engine, arm, idx):
    r, g, s = idx
    f = root / (str(r // 8) + arm)
    records = read(f / "latest.json")["records"]
    w = load_generation(f, g, records[g])["worlds"][r % 8]
    result = []
    for step in range(2 if g else 1):
        if step:
            w = load_generation(f, g - 1, records[g - 1])["worlds"][r % 8]
            s = w["children"][s]["receipt"]["parent"]
        row = replay(engine, arm, w, s)
        ts = row["trials"][12:]
        result.append(
            dict(
                id=[r, g - step, s],
                material=w["bank"][s],
                rank=row["rank"],
                sha256=row["sha256"],
                after_put=[
                    [[[i, x] for i, x in enumerate(words) if x] for words in t["after_put"]]
                    for t in ts
                ],
                outputs=[t["outputs"] for t in ts],
                executed=ts[0]["executed"],
                bill=sum(t["bill"] for t in ts),
                children=[x["id"] for x in w.get("children", []) if x["receipt"]["parent"] == s],
            )
        )
    return result


def exception_path(root, engine, arm, idx):
    """Characterize the exceptions without counting matched siblings as independent."""
    r, g, s = idx
    folder = root / (str(r // 8) + arm)
    records = read(folder / "latest.json")["records"]
    path = []
    edits = []
    for t in range(g, -1, -1):
        w = load_generation(folder, t, records[t])["worlds"][r % 8]
        if t == g:
            inputs = [c["ports"][1][2] for c in w["probe"]["cases"]]
        else:
            child = w["children"][s]
            if g - t <= 2:
                edits.append(child["receipt"])
            s = child["receipt"]["parent"]
        path.append([s, w["slots"][s]["sha256"]])
    pair = inspect(root, engine, arm, idx)
    return dict(
        example=pair, second_values=inputs, last_edits=edits, ancestry_sha256=digest(path[::-1])
    )


def verify(evidence, exe):
    s = read(evidence / "summary.json")
    check(s["mode"] == "experiment" and s["status"] == "complete", "incomplete job")
    check(sha(exe.read_bytes()) == s["identity"]["binary_sha256"], "different executable")
    check(inventory(evidence / "raw") == s["raw"], "raw inventory")
    root = evidence / "raw/run"
    seals = read(root / "winners.json")
    arms = s["results"]["arms"]
    audit = {}
    blocks = {}
    shared = {}
    groups = {a: Counter() for a in "ABCD"}
    new = {a: [] for a in "ABCD"}
    details = {a: {} for a in "ABCD"}
    exceptions = {a: [] for a in "ABCD"}
    freeze = read(ROOT / "configs/pressure-v1.json")
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as engine:
        for spec in freeze["manifests"]:
            a = spec["arm"]
            folder = root / (str(spec["cohort"]) + a)
            check(read(folder / "manifest.json") == spec, "manifest")
            totals, families, starts, founders, branches = scan(
                folder, a, spec, seals, blocks, engine, s["example"], exceptions[a]
            )
            check(shared.setdefault(spec["cohort"], founders) == founders, "unmatched founders")
            audit.setdefault(a, Counter()).update(totals)
            groups[a].update(families)
            new[a].extend(starts)
            details[a].update(branches)
        effects(evidence / "blocks.csv", blocks, s["results"]["effects"])
        examples = {}
        for a, counts in audit.items():
            for r in range(32):
                pop = blocks[r, a]
                counts.update(pop)
                counts["blocks_two"] += int(pop["at_two"] > 0)
                counts["blocks_new_two"] += int(pop["new_two"] > 0)
                counts["unchanged_elite"] += int(pop["elite_changes"] == 0)
                counts["first_slot_wins"] += int(pop["first"] == 0)
                counts["root_is_first"] += int(pop["root"] == pop["first"])
                counts["blocks_final_two"] += int(pop["final_two"] > 0)
            del counts["root"], counts["first"]
            check(
                counts["early"] == arms[a]["counts"]["early_value"]
                and counts["unknown"] == arms[a]["counts"]["state_unknown"],
                "prefix counts",
            )
            if groups[a]:
                idx, size = groups[a].most_common(1)[0]
                counts["largest_branch"] = size
                examples[a] = dict(largest=inspect(root, engine, a, idx))
                info = details[a][idx]
                examples[a]["branch"] = dict(
                    by_generation=info["by_generation"],
                    genomes=len(info["genomes"]),
                    edit=info["edit"],
                )
                if new[a]:
                    best = max(new[a], key=groups[a].get)
                    counts["largest_new_branch"] = groups[a][best]
                    examples[a]["new"] = inspect(root, engine, a, best)
        outliers = {
            a: [exception_path(root, engine, a, idx) for idx in ids]
            for a, ids in exceptions.items()
        }
    winners = seals["banks"]
    return dict(
        summary_sha256=sha((evidence / "summary.json").read_bytes()),
        arms=audit,
        same_champion={
            x + y: sum(
                u["sha256"] == v["sha256"] for u, v in zip(winners[x], winners[y], strict=True)
            )
            for x, y in ("AB", "CD")
        },
        transfer=transfer(root / "transfer", seals, arms),
        two_put_slots={a: [blocks[i, a]["at_two"] for i in range(32)] for a in "ABCD"},
        examples=examples,
        exceptions=outliers,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("exe", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    publish(args.out, canonical(verify(args.evidence, args.exe)) + b"\n")
