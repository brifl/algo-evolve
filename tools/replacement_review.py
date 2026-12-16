"""Challenge only the committed Checkpoint 10 choices. Omit the exe for offline audit."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from contextlib import nullcontext
from pathlib import Path

from checkpoint5_summary import canonical, check, read, sha
from checkpoint10 import LOCK, RESULTS, Ledger, add, answers, batches, miss, passed, save_once
from dictionary_engine import Engine, ROOT, order
from repair_plan import origins, selection
from replacement_plan import (
    FRESH,
    FRESH_IDS,
    TRACES,
    apply,
    base_programs,
    cases,
    gate,
    identities,
    material,
)

REQUIRED = ("keep", "update", "plain", "missing", "long_keep", "long_update")


def variants(seal):
    base, off, _ = base_programs()
    bank = {}
    for block, p in base.items():
        name = str(block)
        bank[name + "/start"] = p
        bank[name + "/disabled"] = off[block]
        check(seal["witnesses"][name + "/single"] is None, "unexpected single")
        chosen = seal["witnesses"][name + "/pair"]
        edits = chosen["edits"]
        winner = apply(p, edits)
        check(sha(material(winner)) == chosen["sha256"], "selected material")
        bank[name + "/pair"] = winner
        bank[name + "/pair_disabled"] = apply(off[block], edits)
        for i, label in enumerate(("consumer_only", "input_only")):
            # Dropping IN must decrement a target beyond it. Check the reverse order too.
            intermediate = apply(winner, [("DELETE", edits[i][1], ())])
            restored = apply(intermediate, [edits[i]])
            check(material(restored) == material(winner), "unreachable edit order")
            bank[name + "/" + label] = intermediate
    check(len(set(map(material, bank.values()))) == len(bank), "duplicate interventions")
    return bank


def resume(ledger, seal, hashes):
    """Authenticate the exact ordered responses and index observations needed for rank."""
    passers = {v["sha256"]: v["bill"] for f in seal["families"].values() for v in f["passers"]}
    prices, trials = Counter(), Counter()
    while ledger.traces < seal["traces"]:
        raw = gzip.decompress(ledger.file(ledger.calls).read_bytes())
        ledger.digest = sha(ledger.digest.encode() + raw)
        key, rows = json.loads(raw)
        n = len(rows[0]["trials"])
        ledger.traces = add(ledger.traces, n * len(rows), ledger.limit)
        tag = {2: "gate", 10: "tariffs"}.get(n)
        if tag:
            panel = gate()[:2] if tag == "gate" else gate()[2:]
            check(key == sha(canonical([[r["sha256"] for r in rows], panel])), "rank request")
        for i, r in enumerate(rows):
            h = r["sha256"]
            if tag and h in hashes:
                ledger.refs[tag, h] = (ledger.calls, i)
            if h in passers:
                prices[h] = add(prices[h], sum(t["bill"] for t in r["trials"]))
                trials[h] += n
        ledger.calls = add(ledger.calls, 1)
    check(
        ledger.traces == seal["traces"] and ledger.digest == seal["evidence"],
        "development evidence",
    )
    check(prices == passers and set(trials.values()) == {396}, "development expenses")
    ledger.limit = TRACES


def rank(trials, panel, size):
    hits = [
        a
        for c, t in zip(panel, trials, strict=True)
        for a, b in zip(answers(c), t["outputs"], strict=True)
        if a == b
    ]
    absent = hits.count(0)
    present = len(hits) - absent
    complete = sum(t["status"] == "COMPLETE" for t in trials)
    expense = sum(
        t["bill"] if t["status"] == "COMPLETE" else c["wallet"]
        for t, c in zip(trials, panel, strict=True)
    )
    return dict(
        rank=[min(present, absent), len(hits), complete, expense, size],
        present=present,
        absent=absent,
        bill=sum(t["bill"] for t in trials),
        work=sum(t["work"] for t in trials),
    )


def ranks(ledger, bank):
    births = {str(p["child"]["id"][0]): selection(p["child"]) for p in origins()}
    result = {}
    for name, p in bank.items():
        h = sha(material(p))
        block = name.split("/")[0]
        trials = []
        for tag, panel in (("gate", gate()[:2]), ("tariffs", gate()[2:])):
            if (tag, h) in ledger.refs:
                trials.extend(ledger.lookup(tag, h))
            else:
                trials.extend(ledger.evaluate([p], panel)[0]["trials"])
        (row,) = ledger.evaluate([p], births[block])
        one = rank(row["trials"], births[block], len(material(p)))
        check(one["rank"] == row["rank"], "rank mismatch")
        result[name] = dict(sha256=h, fork=rank(trials, gate(), len(material(p))), one=one)
        if name.endswith("_only"):
            for key in ("fork", "one"):
                a, b, c = [
                    order(result[k][key], True) for k in (block + "/start", name, block + "/pair")
                ]
                result[name][key]["changes"] = [(x > y) - (x < y) for x, y in ((a, b), (b, c))]
    return result


def observe(stats, c, t):
    check(t["bill"] == t["work"] + t["touched"].bit_count() * c["ports"][0][3], "tariff")
    check(c["wallet"] == t["bill"] + t["wallet"], "balance")
    stats.update(traces=1, complete=int(t["status"] == "COMPLETE"), perfect=int(passed(t, c)))
    for field in ("bill", "work"):
        stats[field] = add(stats[field], t[field])
    for a, b in zip(answers(c), t["outputs"], strict=True):
        key = "present" if a else "absent"
        stats[key + "_n"] += 1
        stats[key] += int(a == b)
    if c["group"] == "distractor":
        check(answers(c)[0] > 0, "B must be live")
        stats["B"] += int(answers(c)[0] == t["outputs"][0])


def challenge(ledger, seal):
    bank = variants(seal)
    resume(ledger, seal, {sha(material(p)) for p in bank.values()})
    results = ranks(ledger, bank)
    for r in results.values():
        r.update(groups=defaultdict(Counter), first_misses={}, memory={})
    fresh = [c for i in FRESH_IDS for c in cases(FRESH, i)]
    check(
        len(fresh) == 5376 and ledger.traces + len(fresh) * len(bank) <= TRACES, "challenge budget"
    )
    for batch in batches(fresh, 16):
        rows = ledger.evaluate(list(bank.values()), batch)
        for r, row in zip(results.values(), rows, strict=True):
            for c, t in zip(batch, row["trials"], strict=True):
                group = c["group"]
                observe(r["groups"][group], c, t)
                if not passed(t, c) and group not in r["first_misses"]:
                    r["first_misses"][group] = dict(id=c["id"], **miss(t, c))
                # Slots 12–15 contain private snapshots. ID 12 has interior A < B.
                if c["id"] == 12 and group in ("keep", "update") and t["after_put"]:
                    r["memory"][group] = dict(
                        ports=c["ports"], words=t["after_put"], outputs=t["outputs"]
                    )
    for name, r in results.items():
        total = Counter()
        for k in REQUIRED:
            total.update(r["groups"][k])
        check(total["traces"] == 4608, "incomplete challenge")
        r["required"] = total
        r["confirmed"] = name.endswith("/pair") and total["perfect"] == total["traces"]
        print(name, total["perfect"], "/", total["traces"], "confirmed", r["confirmed"])
    return dict(
        selection=sha(canonical(seal)),
        fresh=sha(canonical(fresh)),
        traces=ledger.traces,
        evidence=ledger.digest,
        results=results,
    )


def review(folder, engine):
    seal = read(LOCK)
    check(
        seal == read(folder / "selection.json") and sha(canonical(identities())) == seal["inputs"],
        "unsealed development result",
    )
    ledger = Ledger(folder, engine)
    report = challenge(ledger, seal)
    save_once(folder / "challenge.json", report, engine is not None)
    if (RESULTS / "challenge.json").exists():
        check(canonical(read(RESULTS / "challenge.json")) == canonical(report), "published result")
    print("Traces", ledger.traces, "new", ledger.dispatched, "report", sha(canonical(report)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path, nargs="?")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    backend = (
        Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference")
        if args.exe
        else nullcontext()
    )
    with backend as engine:
        review(args.out, engine)
