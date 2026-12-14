"""Post-pilot audit of the sealed Checkpoint 6 records. Reads no live simulation state."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from statistics import mean, stdev

from checkpoint5_summary import canonical, check, inventory, publish, read, sha
from dictionary_cases import panel_id
from dictionary_engine import Engine, ROOT
from dictionary_run import ARMS, history, load_generation, manifest, replay


def service(slot):
    probes = slot["trials"][12:]
    return (
        sum(t["present"] for t in probes),
        sum(t["absent"] for t in probes),
        all(t["status"] == "COMPLETE" for t in probes),
    )


def improves(before, after):
    return (
        before[2]
        and after[2]
        and before[:2] != after[:2]
        and all(x <= y for x, y in zip(before[:2], after[:2]))
    )


def changed_prefixes(slot, i):
    probes = slot["trials"][12:]
    result = []
    for k in range(4):
        comparisons = [
            a["after_put"][k] != b["after_put"][k]
            for a, b in ((probes[0], probes[i]), (probes[3 - i], probes[3]))
            if min(len(a["after_put"]), len(b["after_put"])) > k
        ]
        result.append(any(comparisons) if len(comparisons) == 2 or any(comparisons) else None)
    return result


def example(world, g, s, parent=None):
    slot = world["slots"][s]
    births = world.get("children", [])
    contests = [
        dict(
            pair=b["receipt"]["pair"],
            winner=b["receipt"]["parent"],
            winning_rank=world["slots"][b["receipt"]["parent"]]["rank"],
        )
        for b in births[1:]
        if s in b["receipt"]["pair"]
    ]
    return dict(
        id=[world["id"], g, s],
        parent=parent,
        sha256=slot["sha256"],
        program=world["bank"][s],
        rank=slot["rank"],
        contests=contests,
        children=[b["id"] for b in births if b["receipt"]["parent"] == s],
        service=service(slot),
        bill=sum(t["bill"] for t in slot["trials"][12:]),
    )


def arm_stats(folder, summary, selected):
    spec = manifest("pilot", folder.name)
    check(read(folder / "manifest.json") == spec, "wrong manifest")
    frontier = read(folder / "latest.json")
    check(panel_id(frontier) == summary["history"] == selected["history"], "history anchor")
    totals = Counter()
    reps = [Counter() for _ in range(8)]
    first = {}
    prior = {}
    shared = []
    for rec in history(folder):
        g = rec["generation"]
        check([w["id"] for w in rec["worlds"]] == spec["replicates"], "replicates")
        for w in rec["worlds"]:
            r = w["id"]
            old, served, stored = prior.get(r, (None, [], []))
            births = old["children"] if g else []
            shared.append(
                [
                    r,
                    g,
                    w["selection_hash"],
                    w["probe_hash"],
                    panel_id(w["bank"])
                    if not g
                    else [[b["receipt"]["pair"], b["receipt"]["u7"]] for b in births],
                ]
            )
            check(len(w["slots"]) == 64 and len(births) == (64 if g else 0), "missing slots")
            if g:
                parents = {b["receipt"]["parent"] for b in births}
                for j, signals in enumerate(stored):
                    for name in signals:
                        if j not in parents:
                            totals[name + "_no_child"] += 1
                            first.setdefault(name + "_no_child", example(old, g - 1, j))
            seen = []
            current = []
            ranks = []
            for s, slot in enumerate(w["slots"]):
                trials = slot["trials"]
                check(len(trials) == 16, "incomplete exposure")
                train = trials[:12]
                p, a = [sum(t[k] for t in train) for k in ("present", "absent")]
                totals.update(
                    selection_present=p,
                    selection_absent=a,
                    selection_bill=sum(t["bill"] for t in train),
                    selection_complete=sum(t["status"] == "COMPLETE" for t in train),
                )
                expense = sum(
                    t["bill"] if t["status"] == "COMPLETE" else c["wallet"]
                    for t, c in zip(train, w["selection"]["cases"], strict=True)
                )
                ranks.append(
                    (
                        -min(a, p),
                        -a - p,
                        -sum(t["status"] == "COMPLETE" for t in train),
                        expense,
                        slot["rank"][4],
                        s,
                    )
                )
                after = service(slot)
                totals.update(diagnostic_present=after[0], diagnostic_absent=after[1])
                pslot = births[s]["receipt"]["parent"] if g else None
                parent = [r, g - 1, pslot] if g else None
                past = served[pslot] if g else False
                seen.append(past or (after[2] and after[1] == 8))
                signals = set()
                for i, name in enumerate(("key", "value"), 1):
                    prefix = changed_prefixes(slot, i)
                    for k, x in enumerate(prefix, 1):
                        if x is not False:
                            totals[f"{name}_put{k}_" + ("sensitive" if x else "unavailable")] += 1
                    if True in prefix:
                        signals.add(name)
                        totals[name + "_slots"] += 1
                        totals[name + "_founders"] += int(g == 0)
                        totals[name + "_erased_by_third"] += int(
                            prefix == [True, True, False, False]
                        )
                        first.setdefault(name, example(w, g, s, parent))
                        if g and name not in stored[pslot]:
                            totals[name + "_new"] += 1
                            first.setdefault(
                                name + "_new",
                                dict(
                                    before=example(old, g - 1, pslot),
                                    after=example(w, g, s, parent),
                                    edit=births[s]["receipt"],
                                ),
                            )
                    elif g and name in stored[pslot] and None not in prefix:
                        totals[name + "_lost"] += 1
                        first.setdefault(
                            name + "_lost",
                            dict(
                                before=example(old, g - 1, pslot),
                                after=example(w, g, s, parent),
                                edit=births[s]["receipt"],
                            ),
                        )
                current.append(signals)
                if not g or not s:
                    continue
                before = service(old["slots"][pslot])
                counts = reps[r]
                counts.update(
                    attempts=1,
                    eligible_to_gain_absence=int(before[2] and before[1] < 8),
                    regressions=int(improves(after, before)),
                )
                if improves(before, after):
                    outputs = [v for t in trials[12:] for v in t["outputs"]]
                    previous = [v for t in old["slots"][pslot]["trials"][12:] for v in t["outputs"]]
                    counts.update(
                        gains=1,
                        from_silence=int(set(previous) == {None}),
                        zero_only=int(set(outputs) == {0}),
                        regained=int(past),
                        absent_only=int(after[1] > before[1] and before[0] == after[0]),
                    )
                    first.setdefault(
                        "gain",
                        dict(
                            before=example(old, g - 1, pslot),
                            after=example(w, g, s, parent),
                            edit=births[s]["receipt"],
                        ),
                    )
            best = min(ranks)[-1]
            check(best == w["winner"], "winner rank")
            if g == 31:
                win = selected["winners"][r]
                check(
                    win["id"] == [r, g, best]
                    and win["material"] == w["bank"][best]
                    and win["sha256"] == w["slots"][best]["sha256"],
                    "winner seal",
                )
            prior[r] = (w, seen, current)
    for row in reps:
        check(row["attempts"] == 1953, "short replicate")
        totals.update(row)
    check([x["gains"] for x in reps] == summary["improved"], "gain counts")
    return dict(totals=totals, replicates=reps, first=first, shared=panel_id(shared))


def transfer(root, winners, reported):
    index = read(root / "index.json")
    check(index["winners"] == panel_id(winners), "transfer seal")
    counts = {a: Counter() for a in ARMS}
    for r in range(8):
        data = gzip.decompress((root / f"{r}.json.gz").read_bytes())
        check(index["files"][str(r)] == sha(data), "transfer digest")
        row = json.loads(data)
        check(len(row["cases"]) == 326 and row["replicate"] == r, "transfer cases")
        for j, c in enumerate(row["cases"]):
            live = {}
            key = []
            for op, k, v, price in c["ports"]:
                if op == 1:
                    live[k] = v
                elif op == 2:
                    live.pop(k, None)
                else:
                    check(op == 0, "unknown operation")
                    key.append(live.get(k, -1) + 1)
            check(key == [v for v in c["answers"] if v is not None], "independent answer key")
            for a in ARMS:
                t = row["results"][a][j]
                hits = [y for y, v in zip(key, t["outputs"], strict=True) if y == v]
                check(
                    hits.count(0) == t["absent"] and len(hits) - hits.count(0) == t["present"],
                    "transfer scores",
                )
                counts[a].update(
                    work=t["work"],
                    traces=1,
                    complete=int(t["status"] == "COMPLETE"),
                    zero_answers=t["outputs"].count(0),
                    queries=len(key),
                    directed_pass=int(j < 6 and key == t["outputs"] and t["status"] == "COMPLETE"),
                )
    for a in ARMS:
        check(counts[a]["work"] == index["work"][a] == reported["work"][a], "transfer work")
    return counts


def replays(engine, folder, first):
    """Replay the actual parents and children on their four archived histories."""
    records = read(folder / "latest.json")["records"]
    examples = {}
    for event in ("gain", "key_lost", "value_new"):
        if event not in first:
            continue
        for role in ("before", "after"):
            entry = first[event][role]
            r, g, s = entry["id"]
            slot = load_generation(folder, g, records[g])["worlds"][r]["slots"][s]
            series = []
            for i, trial in enumerate(slot["trials"][12:]):
                trace = replay(engine, folder, r, g, s, 12 + i)
                check(trace["sha256"] == entry["sha256"], "replay identity")
                frames = trace["frames"]
                words = [f["state"]["memory"] for f in frames[:4]]
                check(words == trial["after_put"], "private words differ at replay")
                series.append(
                    dict(
                        word0=[w[0] for w in words],
                        outputs=trial["outputs"],
                        frame_sha256=panel_id(frames),
                    )
                )
            examples[event + "_" + role] = series
    return examples


def review(root, exe):
    summary = read(root / "summary.json")
    check(summary["status"] == "complete" and summary["mode"] == "pilot", "no complete pilot")
    check(summary["raw"] == inventory(root / "raw"), "raw archive checksum")
    folder = root / "raw/pair-0"
    results = summary["results"]
    winners = read(folder / "winners.json")
    arms = {a: arm_stats(folder / a, results["arms"][a], winners[a]) for a in ARMS}
    check(all(x["shared"] == results["shared"] for x in arms.values()), "unmatched arms")
    check(sha(exe.read_bytes()) == summary["identity"]["binary_sha256"], "replay binary")
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as engine:
        for a in ARMS:
            arms[a]["replays"] = replays(engine, folder / a, arms[a]["first"])
    delta = [
        1000 * (b["gains"] - a["gains"]) / 1953
        for a, b in zip(arms["baseline"]["replicates"], arms["eligible"]["replicates"], strict=True)
    ]
    effect = results["paired"]
    check(
        delta == effect["differences"]
        and mean(delta) == effect["mean"]
        and stdev(delta) / 8**0.5 == effect["se"],
        "paired estimate",
    )
    return dict(
        summary_sha256=sha((root / "summary.json").read_bytes()),
        arms=arms,
        transfer=transfer(folder / "transfer", winners, results["transfer"]),
        programs={a: [w["material"] for w in winners[a]["winners"]] for a in ARMS},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    publish(args.out, canonical(review(args.evidence, args.exe)) + b"\n")
