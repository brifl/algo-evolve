"""Read-only audit of the completed Checkpoint 12 archive, using the pinned tools."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from fractions import Fraction
from math import isclose, sqrt
from pathlib import Path
from random import Random
from statistics import mean, stdev
from struct import unpack_from

from checkpoint5_summary import canonical, check, inventory, publish, read, save, sha
from checkpoint11_review import answers
from memory_cost import CELLS, LEDGER, SCHEDULES
from opportunity import ODDS, STATE, TURN, fingerprint, founders, rows
from opportunity_run import archive, load_block
from replacement_plan import apply, material

DIGEST = "2911f79afba23bf55a3045a97fff4a11e02995aff2d95bc810a195223952d4bc"
FULL = "consumer_only/late/FF"
N = 512


def provenance(folder, root, evidence):
    sums = folder / "summary.sha256"
    check(sha(sums.read_bytes()) == DIGEST, "original digest list")
    for line in sums.read_text().splitlines():
        digest, name = line.split()
        check(sha((folder / name).read_bytes()) == digest, name)
    check(inventory(root) == evidence["inventory"], "inventory")
    last = max(p.stat().st_mtime_ns for p in root.glob("selection-*.gz"))
    first = min(p.stat().st_mtime_ns for p in root.glob("challenge-*.gz"))
    seals = read(root / "seal.json")
    panel = read(root / "challenge.json")
    check(
        last
        < (root / "seal.json").stat().st_mtime_ns
        <= (root / "challenge.json").stat().st_mtime_ns
        < (root / "controls.gz").stat().st_mtime_ns
        < first
        and len(seals) == N
        and sha(canonical(seals)) == panel["seal"],
        "selection, seal, control and challenge order",
    )
    manifest = read(root / "manifest.json")
    check(manifest["challenge_sha256"] == sha(canonical(panel["cases"])), "challenge hash")
    cases = answers(panel["cases"])
    cross = Counter(
        (c["old"] == 0, c["new"] == 0, c["early"], c["ports"][0][3])
        for c in cases
        if c["group"] == "confirmation"
    )
    check(len(cross) == 16 and set(cross.values()) == {4}, "confirmation coverage")
    return seals, cases


def ancestry(record, data, seeded, target):
    """Propagate from parent indices, material fingerprints and edit destinations."""
    log, ledger = (bytes.fromhex(record[k]) for k in ("history", "ledger"))
    check(sha(log) == record["digest"] == data["digest"], "history")
    banks = [rows(log, g) for g in range(16)]
    exact = main = family = {63} if seeded else set()
    first = None
    initial = {r[0] for r in banks[0]}
    counts = []
    for g, bank in enumerate(banks):
        p = data["per_generation"][g]
        check(
            exact <= main <= family
            and len(main) == p["main"]
            and len(family) == p["family"]
            and len(exact) == data["curve"][g],
            "descent counts",
        )
        for s, r in enumerate(bank):
            check(r[0] != target, "unexpected exact arrival")
            if first is None and r[2:5] == (24, 24, 12) and r[0] not in initial:
                first = (g, s)
        if g < 15:
            for label, live in (("exact", exact), ("main", main), ("family", family)):
                n = sum(r[10] in live for r in bank[1:])
                check(n == p[label + "_attempts"], "proposal count")
                if label == "exact":
                    counts.append(n)
            family = {s for s, r in enumerate(bank) if r[10] in family}
            exact = {s for s in family if bank[s][10] in exact and bank[s][1] == banks[0][63][0]}
            main = {
                s
                for s in family
                if bank[s][10] in main
                and (bank[s][1] == bank[bank[s][10]][0] or bank[s][15] != 0xFFFFFFFF)
            }
        marks = STATE.unpack_from(log, (g + 1) * TURN - STATE.size)
        (main_bits,) = unpack_from("<Q", ledger, (g + 1) * LEDGER - 8)
        check(
            [sum(1 << s for s in live) for live in (exact, main, family)]
            == [marks[0], main_bits, marks[1]],
            "saved masks",
        )
    check(
        [sum(counts[1:]), sum(counts), 0, 0] == data["counts"] and not data["events"], "exact count"
    )
    saved = record.get("first")
    check(first == ((saved["g"], saved["slot"]) if saved else None), "first perfect")
    return banks, sum(counts[1:])


def paired(table, analysis):
    # The primary and both paths share every draw, including extinct blocks.
    vs = {
        s: [b["consumer_only/late/" + s] - b["consumer_only/early/" + s] for b in table]
        for s in SCHEDULES
    }
    for key, x, y in (
        ("FF-WW", "FF", "WW"),
        ("opening_full_later", "FF", "WF"),
        ("later_work_open", "WF", "WW"),
        ("later_full_open", "FF", "FW"),
        ("opening_work_later", "FW", "WW"),
    ):
        vs[key] = [u - v for u, v in zip(vs[x], vs[y])]
    rng = Random(120099)
    indices = [[rng.randrange(N) for _ in range(N)] for _ in range(4096)]
    for key, v in vs.items():
        draws = sorted(sum(v[j] for j in ix) / N for ix in indices)
        ordered = sorted(v)
        check(
            analysis["effects"][key]
            == dict(
                mean=mean(v),
                paired_se=stdev(v) / sqrt(N),
                by_block=v,
                interval=[draws[102], draws[3993]],
                positive=sum(x > 0 for x in v),
                negative=sum(x < 0 for x in v),
                zero=v.count(0),
                quantiles=[ordered[i] for i in (0, 51, 128, 256, 383, 460, 511)],
            ),
            key,
        )
    cols = [t + "_" + s for s in SCHEDULES for t in ("late", "early")]
    result = [",".join(["block", *cols, *vs])]
    for b, rec in enumerate(table):
        primary = vs["FF-WW"][b]
        check(
            primary
            == vs["opening_full_later"][b] + vs["later_work_open"][b]
            == vs["later_full_open"][b] + vs["opening_work_later"][b],
            "path identity",
        )
        values = [rec["consumer_only/" + col.replace("_", "/")] for col in cols]
        result.append(",".join(map(str, [b, *values, *(v[b] for v in vs.values())])))
    return ("\n".join(result) + "\n").encode()


def assess(trials, cases, extra):
    # Use the dictionary rebuilt from the raw ports, including zero-valued updates.
    hits = Counter()
    for (status, w, b, y), c in zip(trials, cases, strict=True):
        group = c["group"]
        if status == "COMPLETE" and y == c["expected"]:
            hits[group if group in ("delete", "second", "confirmation") else "original"] += 1
            if group == "confirmation" and not c["new"]:
                hits["zero"] += 1
        hits["work"] += w
        hits["bill"] += b
    extra["fresh_traces"] += len(trials)
    extra["fresh_work"] += hits["work"]
    extra["fresh_bill"] += hits["bill"]
    return dict(
        hits,
        gate=hits["original"] == 96,
        confirmed=hits["original"] == 96 and hits["confirmation"] == 64,
    )


def shortcut(cases, trials):
    errors = Counter()
    for c, (status, _, _, y) in zip(cases, trials, strict=True):
        if c["group"] in ("delete", "second"):
            continue
        check(status == "COMPLETE", "shortcut stop")
        if y != c["expected"]:
            writes = [p[2] for p in c["ports"] if p[0] == 1]
            check(writes[0] != 0 and writes[-1] == 0, "zero update")
            check(
                all(
                    (x, z) == (writes[0] + 1, 1)
                    for x, z in zip(y, c["expected"], strict=True)
                    if x != z
                ),
                "stale payload",
            )
            errors[c["group"]] += 1
    check(errors == dict(late_update=4, early_update=4, repeated=4, confirmation=16), "shortcut")
    return errors


def track(c, banks, bank, row, batches, i):
    """Backtrack each choice, then pair each changed edge with the parent's rescore."""
    s = c["slot"]
    key, t, _ = c["cell"].split("/")
    path = [s]
    changes = []
    for j in reversed(range(c["g"])):
        edge = banks[j][s]
        parent = edge[10]
        if edge[1] != banks[j][parent][0]:
            changes.append((j + 1, s))
        s = parent
        path.append(s)
    source = "reader_only" if key == "start" else "seeded" if s == 63 else "resident"
    check(s == c["origin"] == row["root_slot"] and source == row["source"], "physical origin")
    p = bank["14/" + (key if s == 63 else "start")]
    prev = p
    for (g, slot), edit in zip(reversed(changes), c["edits"], strict=True):
        check((g, slot) == (edit["g"], edit["slot"]), "change order")
        child = banks[g][slot]
        check(fingerprint(edit["program"]) == child[0], "changed program")
        batches[t, g].append((i, slot, sha(material(p)), child))
        prev, p = p, edit["program"]
    check(
        material(p) == material(c["program"])
        and material(prev) == material(c["prior"])
        and sha(material(prev)) == row["prior"]
        and sha(material(p)) == row["sha256"],
        "last distinct parent",
    )
    return path[::-1]


def gains(batches, scores, selected, block, extra):
    found = {}
    groups = [
        (g, batches[t, g]) for t in ("late", "early") for g in range(1, 16) if (t, g) in batches
    ]
    for (g, group), trials in zip(groups, scores, strict=True):
        for (i, s, h, r), (digest, rank, w, b) in zip(group, trials, strict=True):
            check(h == digest, "same-panel parent")
            extra["parent_work"] += w
            extra["parent_bill"] += b
            extra["parent_traces"] += 12
            service = [min(r[2:4]), sum(r[2:4]), r[4]]
            if service > rank[:3] and i not in found:
                found[i] = dict(
                    g=g,
                    slot=s,
                    parent=h,
                    before=rank[:3],
                    after=service,
                    parent_cost=[w, b],
                    child_cost=list(r[8:10]),
                )
    for i, c in enumerate(selected):
        row = block[c["cell"]]["choices"][c["kind"]]
        check(row.get("gain") == found.get(i), "first service gain")


def witness(c, path, banks, bank):
    """Rebuild the passing branch from the supplied SLT program and edit records."""
    p = deepcopy(bank["14/consumer_only"])
    steps = []
    for g, s in enumerate(path[1:], 1):
        edge = banks[g - 1][s]
        kind, body, pos, word, _, result = edge[14:20]
        if kind == 6:
            p["definitions"].pop(str(body))
            steps.append([g, s, "drop", body])
        elif kind == 2 and body == 4:
            check((pos, word) == (2, 16777217), "library insertion")
            p["definitions"]["4"].insert(pos, ["ADD", 0, 0, 1])
            steps.append([g, s, "insert in definition 4", pos, ["ADD", 0, 0, 1]])
        elif kind == 2:
            check((body, pos, word) == (0xFFFFFFFF, 9, 1030), "operation read")
            p = apply(p, [("INSERT", 9, ["IN", 4, 0])])
            steps.append([g, s, "insert in main", pos, ["IN", 4, 0]])
        else:
            check((kind, result) in ((7, 2), (0, 1)), "copy")
        check(fingerprint(p) == edge[1] == banks[g][s][0], "reconstructed edit")
    check(
        material(p) == material(c["program"])
        and canonical(p["main"]) == canonical(bank["14/pair"]["main"])
        and material(p) != material(bank["14/pair"]),
        "locked main, different library",
    )
    return dict(
        slots=path,
        edits=steps,
        program=p,
        bytes=len(material(p)),
        prior_bytes=len(material(c["prior"])),
    )


def opening(block, delta, stats):
    f, w = (block["consumer_only/late/" + s]["opening"] for s in ("FF", "WF"))
    resident, marked = f["resident"], f["founder"]
    check(resident[:3] == marked[:3] and resident[2] == 12, "opening service")
    cost = resident[-1] - marked[-1]
    work = resident[-2] - marked[-2]
    check((f["elite"] == 63) == (cost > 0) and (w["elite"] == 63) == (work > 0), "expense switches")
    group = stats[work, cost - work]
    group["blocks"] += 1
    group["primary_sum"] += delta
    group["tournaments"] += sum(i != j for i, j in zip(f["parents"][1:], w["parents"][1:]))
    group["elite"] += f["elite"] != w["elite"]
    group["work_open_family_lost"] += 63 not in w["parents"]


def review(folder, out):
    root = folder / "raw"
    report = read(folder / "report.json")
    analysis, e = report["analysis"], report["evidence"]
    seals, cases = provenance(folder, root, e)
    table = archive(root / "counts.gz")
    check(len(table) == N and sha(canonical(table)) == e["analysis_sha256"], "counts")
    bank = founders()
    target = fingerprint(bank["14/pair"])
    supplied = {
        sha(material(bank["14/" + key])) for key in ("consumer_only", "input_only", "start")
    }
    extra, totals = Counter(), Counter()
    control_logs = archive(root / "controls.gz")
    controls = {
        k: assess(log, cases, extra)
        for k, log in zip(("14", "56", "final", "first", "payload"), control_logs, strict=True)
    }
    check(
        controls == e["timing"]["verification"]["controls"]
        and all(v["confirmed"] for k, v in controls.items() if k != "payload")
        and [controls["payload"][k] for k in ("original", "confirmation", "zero")] == [84, 48, 16],
        "controls",
    )
    vectors, winners, first = [], {}, {}
    opening_costs = defaultdict(Counter)
    for b, block in enumerate(table):
        records = load_block(root, "selection", b)
        trials = load_block(root, "challenge", b)
        selected = []
        counts = {}
        batches = defaultdict(list)
        replay = []
        for factors, rec in zip(CELLS, records, strict=True):
            key = "/".join(factors)
            data = block[key]
            banks, counts[key] = ancestry(rec, data, factors[0] != "start", target)
            for field in ("complete", "work", "bill", "copies", "rejected"):
                totals[field] += data[field]
            for kind in ("final", "first"):
                if kind not in rec:
                    continue
                i = len(selected)
                c = dict(cell=key, kind=kind, **rec[kind])
                selected.append(c)
                row = data["choices"][kind]
                check(row["sha256"] not in supplied and not row["founder"], "supplied choice")
                path = track(c, banks, bank, row, batches, i)
                logs = trials["original"][i]
                original = assess(logs, cases, extra)
                prior = assess(trials["prior"][i], cases, extra)
                check(
                    row["outcome"] == original and row["reversion"] == prior, "fresh and reversion"
                )
                totals[kind] += 1
                totals[kind + "_" + row["source"]] += 1
                totals[kind + "_delete"] += original.get("delete") == 16
                totals[kind + "_second"] += original.get("second") == 16
                totals[kind + "_gain"] += "gain" in row
                totals["reversion_passes"] += prior["gate"]
                if kind == "first":
                    item = first.setdefault(
                        c["sha256"],
                        dict(
                            block=b,
                            original=original["original"],
                            confirmation=original.get("confirmation", 0),
                            cells=[],
                        ),
                    )
                    item["cells"].append(key)
                    if original["original"] == 84:
                        check(
                            [x[3] for x in logs] == [x[3] for x in control_logs[-1]]
                            and ["IN", 4, 2] in c["program"]["main"],
                            "payload near miss",
                        )
                if not original["gate"]:
                    continue
                check(
                    (b, key) == (229, FULL) and original["confirmed"] and logs == control_logs[0],
                    "new pass vs reader 14",
                )
                idx = len(replay)
                check(assess(trials["replay"][idx], cases, extra) == original, "replay costs")
                altered = trials["altered"][idx]
                replay.append(logs)
                observed = assess(altered, cases, extra)
                modified = deepcopy(c["program"])
                modified["main"][9] = ["IN", 4, 2]
                check(
                    row["intervention"]
                    == dict(
                        sha256=sha(material(modified)),
                        edit=[9, ["IN", 4, 0], ["IN", 4, 2]],
                        outcome=observed,
                    )
                    and [x[3] for x in altered] == [x[3] for x in control_logs[-1]]
                    and all(x[:3] == y[:3] for x, y in zip(logs, altered)),
                    "payload intervention",
                )
                if kind == "final":
                    check(trials["prior"][i] == logs, "library reversion")
                winners[kind] = dict(row, **witness(c, path, banks, bank))
        check(
            len(selected) == len(trials["original"]) == len(trials["prior"])
            and replay == trials["replay"]
            and len(replay) == len(trials["altered"]),
            "slice seven",
        )
        check(
            sha(canonical([selected, [r["checkpoint"] for r in records]])) == seals[b], "commitment"
        )
        gains(batches, trials["parents"], selected, block, extra)
        vectors.append(counts)
        check(len({counts["consumer_only/early/" + s] for s in SCHEDULES}) == 1, "early agreement")
        opening(block, counts[FULL] - counts["consumer_only/late/WW"], opening_costs)
        if b == 229:
            # At the first post-opening tournament on the successful path, costs conflict.
            split = {}
            for factors, rec in zip(CELLS, records):
                if factors[:2] != ("consumer_only", "late"):
                    continue
                r = rows(bytes.fromhex(rec["history"]), 1)
                split[factors[-1]] = dict(
                    opening=block["/".join(factors)]["opening"]["parents"].count(63),
                    contenders=r[60][11:13],
                    parent=r[60][10],
                    family=[p["family"] for p in block["/".join(factors)]["per_generation"]],
                    work_bill=[r[s][8:10] for s in r[60][11:13]],
                    service=[r[s][2:5] for s in r[60][11:13]],
                )
    check(
        winners["final"]["slots"][:6] == winners["first"]["slots"]
        and winners["final"]["gain"] == winners["first"]["gain"],
        "shared origin",
    )
    csv = paired(vectors, analysis)
    fields = [
        "exact",
        "main",
        "family",
        "exact_extinct",
        "main_extinct",
        "family_extinct",
        "exact_attempts",
        "main_attempts",
        "family_attempts",
        "work",
        "touch",
        "bill",
        "full",
        "primitive",
        "comparison",
    ]
    generations = [",".join(["start", "timing", "schedule", "generation", *fields])]
    for key, cell in analysis["cells"].items():
        name = key.split("/")[0]
        for g, p in enumerate(cell.pop("per_generation")):
            generations.append(
                ",".join([*key.split("/"), str(g), *(str(p.get(k, "")) for k in fields)])
            )
        check(mean(x[key] for x in vectors) == cell["primary"], "cell mean")
        if name != "start":
            q = Fraction(ODDS["14", name][1])
            check(
                isclose(
                    float(q * mean(b[key]["counts"][1] for b in table)), cell["conditional"]["mean"]
                ),
                "qT",
            )
    timing = e.pop("timing")
    verify = timing["verification"]
    check(
        totals["work"] == verify["selection_work"]
        and all(
            extra[k] == verify[k]
            for k in ("parent_traces", "parent_work", "fresh_traces", "fresh_work")
        ),
        "work accounting",
    )
    costs = dict(
        selection_s=sum(x["seconds"] for x in timing["selection"]),
        challenge_s=sum(x["seconds"] for x in timing["challenge"]),
        parse_ns=sum(x["parse_ns"] for x in timing["selection"]),
        reconstruct_ns=sum(x["reconstruct_ns"] for x in timing["selection"]),
        evidence_s=sum(x["evidence_s"] for x in timing["selection"] + timing["challenge"]),
        **{k: v for k, v in verify.items() if k not in ("controls", "per_block")},
    )
    for effect in analysis["effects"].values():
        del effect["by_block"]
    audit = dict(
        summary_sha256=DIGEST,
        seal_sha256=sha(canonical(seals)),
        selection=totals,
        additional=extra,
        late_openings=[
            dict(work_saved=w, touch_saved=t, **data)
            for (w, t), data in sorted(opening_costs.items())
        ],
        first_materials=first,
        controls=controls,
        stale_payload_errors=shortcut(cases, control_logs[-1]),
    )
    out.mkdir(exist_ok=True)
    publish(out / "blocks.csv", csv)
    publish(out / "generations.csv", ("\n".join(generations) + "\n").encode())
    save(out / "audit.json", audit)
    save(out / "reader-229.json", dict(cell=FULL, block=229, choices=winners, late=split))
    save(out / "experiment.json", dict(report, costs=costs))
    print(totals, extra, audit["late_openings"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    review(args.evidence, args.output)
