"""Read-only audit of the completed Checkpoint 8 run. Never breed or evaluate transfer."""

import argparse
from collections import Counter
from copy import deepcopy
import csv
import gzip
import json
from math import comb
from pathlib import Path
from statistics import mean, median, stdev

from checkpoint5_summary import canonical, check, inventory, publish, read, sha
from checkpoint7_review import digest, last_write_only, rank, replay, value
import checkpoint8
from dictionary_cases import philox
from dictionary_engine import Engine, ROOT
from dictionary_run import load_generation

ARMS = "DP"


def paired(path, cells, original):
    with path.open() as f:
        rows = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(f)]
    check([x["replicate"] for x in rows] == list(range(64)), "block order")
    for r, row in enumerate(rows):
        for a in ARMS:
            check(row[a] == int(bool(cells[r, a]["origins"])), "block outcome")
        check(row["P-D"] == row["P"] - row["D"], "contrast")
    v = [row["P-D"] for row in rows]
    wins, losses = v.count(1), v.count(-1)
    n = wins + losses
    # Sum both tails of the conditional fair-coin distribution.
    prob = sum(comb(n, i) for i in range(n + 1) if abs(2 * i - n) >= abs(wins - losses)) / 2**n
    effect = dict(
        mean=mean(v),
        se=stdev(v) / 8,
        positive=wins,
        negative=losses,
        zero=v.count(0),
        exact_two_sided_p=prob,
    )
    check(rows == original["rows"] and effect == original["estimates"]["P-D"], "paired estimates")
    for a in ARMS:
        hits = sum(row[a] for row in rows)
        check(hits == original["arms"][a]["success"], "arm count")
        if hits == 0:
            check(1 - 0.05 ** (1 / 64) == original["arms"][a]["upper95"], "bound")
    return effect


def priorities(w, g, arm):
    # Rebuild swaps directly from counter blocks, independently of Stream.shuffled.
    slots = list(range(64))
    pos = slots.copy()
    draw = 0
    for i in range(63, 0, -1):
        while True:
            if draw % 4 == 0:
                words = philox(8, (w["id"], g, 0, (8 << 24) + draw // 4))
            x = words[draw % 4]
            draw += 1
            if x < 2**32 - 2**32 % (i + 1):
                break
        j = x % (i + 1)
        pos[slots[i]], pos[slots[j]] = j, i
        slots[i], slots[j] = slots[j], slots[i]
    actual = pos if arm == "P" else list(range(64))
    rule = "philox-fisher-yates/1" if arm == "P" else "lower-slot/1"
    check(
        w["priority"]
        == dict(by_slot=actual, rule=rule, draws=draw if arm == "P" else 0, sha256=digest(actual)),
        "permutation",
    )
    return pos


def select(w, g, arm, counts):
    rows = w["slots"]
    p = priorities(w, g, arm)
    keys = [rank(row, i, True)[:-1] for i, row in enumerate(rows)]

    def choices(indices):
        best = min(keys[i] for i in indices)
        tied = [i for i in indices if keys[i] == best]
        return dict(D=min(tied), P=min(tied, key=p.__getitem__), tied=len(tied))

    chosen = choices(range(64))
    check(w["winner"] == chosen[arm], "winner")
    if g == 31:
        return chosen
    check(w["children"][0]["receipt"]["parent"] == chosen[arm], "elite")
    for b in w["children"][1:]:
        rec = b["receipt"]
        i, j = pair = rec["pair"]
        pick = choices(pair)
        check(pick[arm] == rec["parent"], "tournament")
        if i == j:
            counts["self"] += 1
        elif keys[i] != keys[j]:
            counts["unequal"] += 1
        else:
            counts["tied_slots"] += 1
            counts["tied_genomes"] += int(w["bank"][i] != w["bank"][j])
        if pick["D"] != pick["P"]:
            counts["changed_parent_id"] += 1
            counts["changed_parent_bytes"] += int(w["bank"][i] != w["bank"][j])
    return chosen


def scan(folder, spec, seals, engine, shared, cells, counts, branches, positives):
    a = spec["arm"]
    check(read(folder / "manifest.json") == spec, "manifest")
    front = read(folder / "latest.json")
    check(
        len(front["records"]) == 32 and digest(front) == seals["histories"][folder.name], "history"
    )
    prior = {}
    for g, checksum in enumerate(front["records"]):
        rec = load_generation(folder, g, checksum)
        check([w["id"] for w in rec["worlds"]] == spec["replicates"], "bank IDs")
        for w in rec["worlds"]:
            r = w["id"]
            choice = select(w, g, a, counts)
            draws = [(b["receipt"]["pair"], b["receipt"]["u7"]) for b in w.get("children", [])]
            common = digest([w["bank"] if not g else None, w["selection"], w["probe"], draws])
            check(shared.setdefault((r, g), common) == common, "unpaired inputs")
            rows = w["slots"]
            win = w["winner"]
            champ = rows[win]
            old, paths = prior.get(r, (None, None))
            if not g:
                check(w["bank"] == engine.founders(8, r, 64), "founder bank")
                cells[r, a] = dict(
                    origins=0,
                    unknown=0,
                    initial=champ["sha256"],
                    first=win,
                    turnover=0,
                    two=0,
                    new_two=0,
                    positive=0,
                )
            block = cells[r, a]
            if g:
                block["turnover"] += int(champ["sha256"] != old["slots"][old["winner"]]["sha256"])
            current = []
            for j, row in enumerate(rows):
                idx = (r, g, j)
                if g:
                    birth = old["children"][j]
                    parent = birth["receipt"]["parent"]
                    check(
                        birth["parent_id"] == [r, g - 1, parent]
                        and birth["id"] == list(idx)
                        and birth["sha256"] == row["sha256"]
                        and birth["material"] == w["bank"][j]
                        and birth["parent_hash"] == old["slots"][parent]["sha256"],
                        "birth",
                    )
                    founder, clean, clean_two, branch, origin = paths[parent]
                else:
                    founder, clean, clean_two, branch, origin = j, True, True, None, None
                ts = row["trials"][12:]
                program = w["bank"][j]
                counts["stored_rows"] += len(program["main"]) + sum(
                    map(len, program["definitions"].values())
                )
                counts["diagnostic_hits"] += sum(t["present"] for t in ts)
                counts["selection_hits"] += sum(t["present"] for t in row["trials"][:12])
                two, three, four = [value(ts, k) for k in (1, 2, 3)]
                fresh = bool(g and clean and four)
                if fresh:
                    block["origins"] += 1
                    origin = list(idx)
                path = w["paths"][j]
                check(
                    path["current"] is four
                    and (path["event"] == "origin") == fresh
                    and path["origin"] == origin,
                    "origin or ancestry",
                )
                block["unknown"] += int(four is None)
                if four:
                    block["positive"] += 1
                    positives.append((a, idx))
                if two:
                    block["two"] += 1
                    block["new_two"] += int(g and clean_two)
                    counts["raw_second"] += int(last_write_only(ts, w["probe"]["cases"]))
                    counts["erased"] += int(three is False)
                    if not branch:
                        branch = idx
                    family = branches.setdefault(branch, dict(generations=Counter(), genomes=set()))
                    family["generations"][g] += 1
                    family["genomes"].add(row["sha256"])
                else:
                    branch = None
                current.append(
                    (founder, clean and four is False, clean_two and two is False, branch, origin)
                )
            prior[r] = (w, current)
            if g == 31:
                sealed = seals["banks"][a][r]
                check(
                    sealed
                    == dict(
                        id=[r, g, win],
                        material=w["bank"][win],
                        rank=champ["rank"],
                        sha256=champ["sha256"],
                        choices=choice,
                    ),
                    "champion seal",
                )
                roots = Counter(t[0] for t in current)
                block.update(
                    same=champ["sha256"] == block["initial"],
                    founders=len(roots),
                    largest=max(roots.values()),
                    root_is_initial=current[win][0] == block["first"],
                    matches_initial=sum(x["sha256"] == block["initial"] for x in rows),
                    tied=choice["tied"],
                    different=choice["D"] != choice["P"],
                    changed=w["bank"][choice["D"]] != w["bank"][choice["P"]],
                )
                replay(engine, a, w, win)


def transfer(folder, seals, report):
    index = read(folder / "index.json")
    check(
        index["winners"] == digest(seals) and set(index["files"]) == set(map(str, range(64))),
        "seal",
    )
    counts = {a: Counter() for a in ARMS}
    for r in range(64):
        raw = gzip.decompress((folder / f"{r}.json.gz").read_bytes())
        check(sha(raw) == index["files"][str(r)], "transfer checksum")
        bank = json.loads(raw)
        check(bank["replicate"] == r and len(bank["cases"]) == 326, "transfer size")
        for j, c in enumerate(bank["cases"]):
            label = "directed" if j < 6 else str([1, 2, 4, 5, 7][(j - 6) // 64])
            if j >= 6:
                check(
                    c["stream"]["key"] == [8, r, 0, j - 6, 6] and str(c["load"]) == label,
                    "transfer stream",
                )
            live = {}
            answers = []
            for op, key, v, _ in c["ports"]:
                if op == 1:
                    live[key] = v + 1
                elif op == 2:
                    live.pop(key, None)
                else:
                    check(op == 0, "operation")
                    answers.append(live.get(key, 0))
            check(answers == [v for v in c["answers"] if v is not None], "answer key")
            for a, tally in counts.items():
                t = bank["results"][a][j]
                hits = [x for x, y in zip(answers, t["outputs"], strict=True) if x == y]
                check(
                    t["absent"] == hits.count(0) and t["present"] == len(hits) - hits.count(0),
                    "hits",
                )
                tally.update(
                    traces=1,
                    work=t["work"],
                    bill=t["bill"],
                    queries=len(answers),
                    zero=t["outputs"].count(0),
                    complete=int(t["status"] == "COMPLETE"),
                )
                for k in ("present", "absent"):
                    tally[label + "_" + k] += t[k]
    for a, t in counts.items():
        dest = report[a]["transfer"]
        check(t["work"] == dest["work"] and t["bill"] == dest["bill"], "transfer cost")
        for load, z in dest["loads"].items():
            check(all(z[k] == t[load + "_" + k] for k in ("present", "absent")), "transfer by load")
    return counts


def bank(root, arm, idx):
    r, g, _ = idx
    f = root / (str(r // 8) + arm)
    return load_generation(f, g, read(f / "latest.json")["records"][g])["worlds"][r % 8]


def example(root, engine, a, idx):
    r, g, s = idx
    w = bank(root, a, idx)
    row = replay(engine, a, w, s)
    ts = row["trials"][12:]
    return dict(
        id=idx,
        material=w["bank"][s],
        sha256=row["sha256"],
        rank=row["rank"],
        after_put=[
            [[[i, v] for i, v in enumerate(words) if v] for words in t["after_put"]] for t in ts
        ],
        executed=ts[0]["executed"],
        bill=sum(t["bill"] for t in ts),
        outputs=[t["outputs"] for t in ts],
        event=w["paths"][s]["event"],
        children=[b["id"] for b in w.get("children", []) if b["receipt"]["parent"] == s],
    )


def trace_origin(root, engine, idx):
    r, g, s = idx
    w = bank(root, "P", idx)
    prior = bank(root, "P", (r, g - 1, s))
    receipt = prior["children"][s]["receipt"]
    parent = receipt["parent"]
    low = min(receipt["pair"])
    path = []
    slot = s
    for t in range(g, -1, -1):
        world = bank(root, "P", (r, t, slot))
        if t < g:
            slot = world["children"][slot]["receipt"]["parent"]
            check(world["paths"][slot]["current"] is False, "positive or unknown predecessor")
        path.append([slot, world["slots"][slot]["sha256"]])
    # Inspect the earlier edit that supplied the guard input or comparison.
    early = {14: 3, 56: 1}[r]
    origin = example(root, engine, "P", idx)
    program = deepcopy(origin["material"])
    pos, before, after = {
        14: (2, ["SLT", 0, 3, 0], ["SLT", 0, 3, 3]),
        56: (3, ["JNZ", 4, 7], ["JNZ", 2, 7]),
    }[r]
    check(program["main"][pos] == before, "guard location")
    program["main"][pos] = after
    # One operand substitution on an isolated copy. Score the diagnostic suffix of the same archived panel.
    panel = w["selection"]["cases"] + w["probe"]["cases"]
    test = engine.evaluate([dict(id=r, programs=[program], panel=panel)], policy="P", slice=7)[
        "worlds"
    ][0][0]
    ts = test["trials"][12:]
    check(all(t["status"] == "COMPLETE" for t in ts), "ablation completion")
    check(value(ts, 0) and value(ts, 1) and not value(ts, 2) and not value(ts, 3), "guard ablation")
    return dict(
        child=origin,
        parent=example(root, engine, "P", (r, g - 1, parent)),
        founder=example(root, engine, "P", (r, 0, path[-1][0])),
        precursor=example(root, engine, "P", (r, early, path[g - early][0])),
        path_hash=digest(path[::-1]),
        receipt=receipt,
        priority=[prior["priority"]["by_slot"][i] for i in receipt["pair"]],
        lower_choice=low,
        lower_hash=prior["slots"][low]["sha256"],
        lower_rank=prior["slots"][low]["rank"],
        inputs=[c["ports"] for c in w["probe"]["cases"]],
        ablation=dict(
            position=pos,
            replacement=after,
            bill=sum(t["bill"] for t in ts),
            outputs=[t["outputs"] for t in ts],
            word_zero=[[m[0] for m in t["after_put"]] for t in ts],
        ),
    )


def compact(s, state):
    out = deepcopy(s)
    out.pop("example")
    out["results"]["effects"].pop("rows")
    for arm in out["results"]["arms"].values():
        reps = arm.pop("replicates")
        choices = arm.pop("choices")
        arm["tied_by_block"] = [choices[str(i)]["tied"] for i in range(64)]
        arm["turnover_by_block"] = [reps[str(i)]["transitions"] for i in range(64)]
        arm["final_choices_by_block"] = [[choices[str(i)][a] for a in ARMS] for i in range(64)]
    out["docker"] = {k: state[k] for k in ("ExitCode", "OOMKilled", "StartedAt", "FinishedAt")}
    return out


def verify(evidence, exe, container):
    s = read(evidence / "summary.json")
    check(s["status"] == "complete" and s["mode"] == "experiment", "run state")
    job = read(evidence / "launch.json")
    ident = read(evidence / "raw/identity.json")
    check(
        job == ident["launch"]
        and s["identity"] == ident
        and digest(job) == s["launch_sha256"]
        and job["revision"] == s["revision"]
        and job["container"] == container["Name"].lstrip("/")
        and job["image_id"] == container["Image"]
        and job["seconds"] == 3600
        and container["State"]["ExitCode"] == 0
        and not container["State"]["OOMKilled"],
        "launch provenance",
    )
    check(sha(exe.read_bytes()) == ident["binary_sha256"] == job["binary_sha256"], "executable")
    inputs = checkpoint8.input_files()
    check(
        inputs == read(evidence / "raw/inputs.json")
        and digest(inputs) == ident["input_sha256"]
        and inputs["tools/dictionary_cases.py"] == ident["generator_sha256"]
        and checkpoint8.verify(job["image_id"]) == ident["bounds"]
        and sha(checkpoint8.FREEZE.read_bytes()) == ident["freeze_sha256"],
        "frozen inputs",
    )
    check(inventory(evidence / "raw") == s["raw"], "raw inventory")
    root = evidence / "raw/run"
    seals = read(root / "winners.json")
    report = s["results"]["arms"]
    freeze = read(ROOT / "configs/slot-priority-v1.json")
    cells, shared = {}, {}
    counts = {a: Counter() for a in ARMS}
    branches = {a: {} for a in ARMS}
    positives = []
    examples = {}
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as engine:
        for spec in freeze["manifests"]:
            a = spec["arm"]
            key = str(spec["cohort"]) + a
            scan(root / key, spec, seals, engine, shared, cells, counts[a], branches[a], positives)
        check(len(shared) == 2048 and len(cells) == 128, "matched banks")
        effect = paired(evidence / "blocks.csv", cells, s["results"]["effects"])
        for a, t in counts.items():
            c = report[a]["counts"]
            rows = [cells[r, a] for r in range(64)]
            for k in (
                "self",
                "unequal",
                "tied_slots",
                "tied_genomes",
                "changed_parent_id",
                "changed_parent_bytes",
            ):
                check(t[k] == c[k], "contest " + k)
            for k in (
                "origins",
                "unknown",
                "turnover",
                "two",
                "new_two",
                "positive",
                "same",
                "root_is_initial",
                "matches_initial",
                "different",
                "changed",
            ):
                t[k] = sum(row[k] for row in rows)
            for k, key in (
                ("turnover", "elite_transitions"),
                ("two", "put2_positive"),
                ("erased", "put3_erased"),
                ("new_two", "put2_origin"),
                ("unknown", "state_unknown"),
                ("different", "champion_id_change"),
                ("changed", "champion_bytes_change"),
            ):
                check(t[k] == c.get(key, 0), key)
            t["final_mean_founders"] = mean(x["founders"] for x in rows)
            t["mean_largest_share"] = mean(x["largest"] for x in rows) / 64
            check(
                t["mean_largest_share"] == report[a]["mechanism"]["founder_max_mean_share"],
                "founder share",
            )
            ties = [x["tied"] for x in rows]
            t["median_tied"] = median(ties)
            t["min_tied"] = min(ties)
            t["max_tied"] = max(ties)
            best = max(branches[a], key=lambda x: len(branches[a][x]["generations"]))
            family = branches[a][best]
            examples[a] = dict(
                start=example(root, engine, a, best),
                generations=family["generations"],
                genomes=len(family["genomes"]),
            )
        origins = [
            trace_origin(root, engine, idx)
            for a, idx in positives
            if bank(root, a, idx)["paths"][idx[2]]["event"] == "origin"
        ]
        inherited = [
            example(root, engine, a, idx)
            for a, idx in positives
            if bank(root, a, idx)["paths"][idx[2]]["event"] == "inherited"
        ]
    audit = dict(
        summary_sha256=sha((evidence / "summary.json").read_bytes()),
        effects=effect,
        arms=counts,
        origins=origins,
        inherited=inherited,
        longest=examples,
        two_by_block={a: [cells[r, a]["two"] for r in range(64)] for a in ARMS},
        transfer=transfer(root / "transfer", seals, report),
    )
    return audit, compact(s, container["State"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("evidence", "exe", "docker", "out"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    audit, report = verify(args.evidence, args.exe, read(args.docker)[0])
    publish(args.out / "audit.json", canonical(audit) + b"\n")
    publish(args.out / "experiment.json", canonical(report) + b"\n")
