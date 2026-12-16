"""Bounded reference-only repair enumeration, with batch replay and a selection lock."""

import argparse
import gzip
import json
from collections import Counter
from contextlib import nullcontext
from pathlib import Path

from checkpoint5_summary import canonical, check, publish, read, sha
from dictionary_engine import Engine, ROOT
from replacement_plan import (
    COUNTS,
    DEVELOPMENT,
    FAMILIES,
    PROPOSALS,
    TRACES,
    apply,
    base_programs,
    development,
    identities,
    material,
    proposals,
)

RESULTS = ROOT / "docs/results/checkpoint-10"
LOCK = RESULTS / "selection.json"
MAX64 = 2**64 - 1


def add(value, delta, limit=MAX64):
    check(0 <= value <= MAX64 and 0 <= delta <= MAX64 - value, "counter overflow")
    check(value + delta <= limit, f"cap {limit} reached after {value}, next batch {delta}")
    return value + delta


def answers(case):
    return [v for v in case["answers"] if v is not None]


def passed(t, case):
    return t["status"] == "COMPLETE" and t["outputs"] == answers(case)


def miss(t, c):
    return dict(
        ports=c["ports"],
        wallet=c["wallet"],
        expected=answers(c),
        actual=t["outputs"],
        status=t["status"],
        bill=t["bill"],
    )


def save_once(path, obj, write):
    data = canonical(obj) + b"\n"
    if write and not path.exists():
        publish(path, data)
    check(path.read_bytes() == data, f"changed evidence {path}")


class Ledger:
    """One ordered cache of VM responses. Never dispatch a cached panel again."""

    def __init__(self, folder, engine):
        self.folder, self.engine = folder, engine
        self.attempts = self.traces = self.calls = self.dispatched = 0
        self.limit = min(DEVELOPMENT, TRACES)
        self.digest = ""
        self.refs = {}

    def dispatch(self, programs, panel):
        # The adapter admits up to eight equal-width worlds and 64 slots per world.
        rows = []
        while programs:
            n = min(len(programs), 64)
            width = min(len(programs) // n, 8)
            worlds = [
                dict(id=10, programs=programs[i * n : (i + 1) * n], panel=panel)
                for i in range(width)
            ]
            result = self.engine.evaluate(worlds, policy="P", slice=7, breed=False)
            rows.extend(r for world in result["worlds"] for r in world)
            programs = programs[n * width :]
        return rows

    def file(self, index):
        return self.folder / f"{index:05}.json.gz"

    def evaluate(self, programs, panel, tag=None):
        cost = len(programs) * len(panel)
        self.traces = add(self.traces, cost, self.limit)
        hashes = [sha(material(p)) for p in programs]
        key = sha(canonical([hashes, panel]))
        path = self.file(self.calls)
        if path.exists():
            data = gzip.decompress(path.read_bytes())
            identity, rows = json.loads(data)
            check(identity == key, f"changed request {path}")
        else:
            check(self.engine is not None, f"missing batch {path}")
            self.dispatched = add(self.dispatched, cost)
            rows = self.dispatch(programs, panel)
            data = canonical([key, rows])
            publish(path, gzip.compress(data, compresslevel=1, mtime=0))
        self.digest = sha(self.digest.encode() + data)
        for j, (r, h) in enumerate(zip(rows, hashes, strict=True)):
            check(r["sha256"] == h and len(r["trials"]) == len(panel), "VM identity or shape")
            if tag:
                self.refs[tag, h] = (self.calls, j)
        self.calls = add(self.calls, 1)
        return rows

    def lookup(self, tag, digest):
        index, j = self.refs[tag, digest]
        row = json.loads(gzip.decompress(self.file(index).read_bytes()))[1][j]
        check(row["sha256"] == digest, "cached material")
        return row["trials"]


def controls(ledger, bank, panel):
    rows = ledger.evaluate(list(bank.values()), panel[:2], "gate")
    report = {}
    for name, r in zip(bank, rows, strict=True):
        ts = r["trials"]
        out = [t["outputs"] for t in ts]
        bills = [t["bill"] for t in ts]
        check(all(t["status"] == "COMPLETE" for t in ts), "stopped control")
        check(
            all(passed(t, c) for t, c in zip(ts, panel[:2], strict=True)) == (name == "scan"), name
        )
        if name.endswith("protected"):
            check(out == [[8, 0, 8, 0]] * 2, "protected reader")
        if name.endswith("disabled"):
            check(out == [[0] * 4, [43, 0, 0, 0]], "disabled reader")
        if name == "scan":
            check(bills == [338, 274], "scan cost")
        if name == "zero":
            check(out == [[0] * 4] * 2, "zero")
        report[name] = dict(outputs=out, bill=bills)
    ample = [c for c in panel[12:] if c["wallet"] == 5120 and c["ports"][0][3] == 1]
    for j in range(0, len(ample), 16):
        batch = ample[j : j + 16]
        (row,) = ledger.evaluate([bank["scan"]], batch)
        check(all(passed(t, c) for t, c in zip(row["trials"], batch, strict=True)), "scan oracle")
    c = next(c for c in ample if c["id"] == 0 and c["group"] == "missing")
    (row,) = ledger.evaluate([bank["56/3583"]], [c])
    t = row["trials"][0]
    check(answers(c) == [8, 0, 8, 0] and t["outputs"] == [7, 0, 7, 0], "key-zero control")
    report["56/3583"]["key_zero"] = miss(t, c)
    return report


def unique(ledger, base, family, counts):
    # Family lengths are disjoint within a block. Definitions differ across blocks.
    seen = set()
    start = material(base)
    for edits in proposals(len(base["main"]), family):
        ledger.attempts = add(ledger.attempts, 1, PROPOSALS)
        counts["attempts"] = add(counts["attempts"], 1)
        p = apply(base, edits)
        key = material(p)
        if key == start:
            counts["noops"] += 1
        elif key in seen:
            counts["aliases"] += 1
        else:
            seen.add(key)
            counts["unique"] += 1
            yield p, edits


def batches(items, width):
    batch = []
    for item in items:
        batch.append(item)
        if len(batch) == width:
            yield batch
            batch = []
    if batch:
        yield batch


def record(counts, trials):
    for t in trials:
        counts[t["status"]] += 1
        counts["work"] = add(counts["work"], t["work"])
        counts["bill"] = add(counts["bill"], t["bill"])


def screen(ledger, base, family, panel, summary):
    counts = summary["counts"] = Counter(invalid=0, aliases=0, noops=0, gate_pass=0)
    gate = summary["gate"] = Counter()
    survivors = []
    for batch in batches(unique(ledger, base, family, counts), 512):
        cached, new = {}, []
        for p, edits in batch:
            h = sha(material(p))
            if ("gate", h) in ledger.refs:
                cached[h] = ledger.lookup("gate", h)
            else:
                new.append(p)
        if new:
            rows = ledger.evaluate(new, panel[:2], "gate")
            cached.update({r["sha256"]: r["trials"] for r in rows})
        for p, edits in batch:
            h = sha(material(p))
            ts = cached[h]
            record(gate, ts)
            a, b = [passed(t, c) for t, c in zip(ts, panel[:2], strict=True)]
            gate["keep"] += a
            gate["update"] += b
            if a and b:
                counts["gate_pass"] += 1
                survivors.append(
                    dict(
                        edits=edits,
                        sha256=h,
                        bill=sum(t["bill"] for t in ts),
                        bytes=len(material(p)),
                        program=p,
                    )
                )
            elif "first_miss" not in summary:
                i = int(a)
                summary["first_miss"] = dict(edits=edits, sha256=h, trial=miss(ts[i], panel[i]))
    check(counts["unique"] + counts["aliases"] + counts["noops"] == counts["attempts"], "counts")
    return survivors


def deeper(ledger, pool, panel, summary):
    stats = summary["deeper"] = Counter()
    for i, batch in [(2, panel[2:12])] + [
        (i, panel[i : i + 16]) for i in range(12, len(panel), 16)
    ]:
        if not pool:
            break
        remaining = []
        for group in batches(pool, 64):
            rows = ledger.evaluate(
                [v["program"] for v in group], batch, "tariffs" if i == 2 else None
            )
            for v, row in zip(group, rows, strict=True):
                record(stats, row["trials"])
                for j, (t, c) in enumerate(zip(row["trials"], batch, strict=True)):
                    if not passed(t, c):
                        stats["failed_" + c.get("group", "tariffs")] += 1
                        if "deeper_miss" not in summary:
                            summary["deeper_miss"] = dict(
                                sha256=v["sha256"], index=i + j, edits=v["edits"], trial=miss(t, c)
                            )
                        break
                    v["bill"] = add(v["bill"], t["bill"])
                else:
                    remaining.append(v)
        pool = remaining
    summary["counts"]["passes"] = len(pool)
    summary["passers"] = [{k: x for k, x in v.items() if k != "program"} for v in pool]
    return min(pool, key=lambda v: (v["bill"], v["bytes"], v["sha256"]), default=None)


def develop(ledger, stage):
    base, _, bank = base_programs()
    panel = development()
    inputs = identities()
    check(inputs == read(ROOT / "docs/fixtures/replacement-v1.json"), "changed frozen inputs")
    results = dict(
        inputs=sha(canonical(inputs)),
        controls=controls(ledger, bank, panel),
        families={},
        witnesses={},
    )
    print("Verified controls", ledger.traces, flush=True)
    if stage == "controls":
        return
    pools = {}
    for block, p in base.items():
        for family, expected in zip(FAMILIES, COUNTS[block], strict=True):
            key = f"{block}/{family}"
            info = results["families"][key] = {}
            pools[key] = screen(ledger, p, family, panel, info)
            check(info["counts"]["attempts"] == expected, "neighborhood size")
            print(key, info["counts"], "traces", ledger.traces, flush=True)
    for key, pool in pools.items():
        info = results["families"][key]
        pick = results["witnesses"][key] = deeper(ledger, pool, panel, info)
        if pick:
            p = base[int(key.split("/")[0])]
            check(material(apply(p, pick["edits"])) == material(pick["program"]), "path")
            check(
                abs(len(p["main"]) - len(pick["program"]["main"])) == len(pick["edits"])
                or len(pick["edits"]) == 1,
                "shorter path",
            )
        print(key, "passed", info["counts"]["passes"], flush=True)
    results.update(proposals=ledger.attempts, traces=ledger.traces, evidence=ledger.digest)
    save_once(ledger.folder / "selection.json", results, ledger.engine is not None)
    if LOCK.exists():
        check(canonical(read(LOCK)) == canonical(results), "committed selection mismatch")
    print("Selection", sha(canonical(results)), "traces", ledger.traces, flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path, nargs="?")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stage", choices=["controls", "develop"], required=True)
    args = parser.parse_args()
    if args.exe:
        args.out.mkdir(parents=True, exist_ok=True)
    backend = (
        Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference")
        if args.exe
        else nullcontext()
    )
    with backend as engine:
        ledger = Ledger(args.out, engine)
        develop(ledger, args.stage)
        print("New traces", ledger.dispatched)
