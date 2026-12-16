"""Archive-only Checkpoint 11 audit. No executable, breeding or evaluation required."""

import argparse
from collections import Counter
from fractions import Fraction
from math import isclose
from pathlib import Path
from random import Random
from statistics import mean, stdev

from checkpoint5_summary import canonical, check, inventory, publish, read, save, sha
from opportunity import CELLS, ODDS, fingerprint, founders, rows
from opportunity_run import archive, load_block
from replacement_plan import apply, material

PRIMARY = "14/consumer_only"
TARGET = PRIMARY + "/late/P"
DIGEST = "68d2ef85b6c957543ce55db058f574b01d4923234ed693c8529ca5e9a70f0a0c"


def recount(log, record, marked, target):
    # Follow unchanged parent links without consulting flags, masks or device counters.
    live = {63} if marked else set()
    lineage = live
    attempts = []
    initial = rows(log, 0)
    for g in range(16):
        check(
            len(live) == record["curve"][g] and len(lineage - live) == record["changed"][g],
            "descent",
        )
        bank = rows(log, g)
        check(all(r[0] != target for r in bank), "unexpected target material")
        if g == 15:
            break
        attempts.append(sum(r[10] in live for r in bank[1:]))
        lineage = {s for s, r in enumerate(bank) if r[10] in lineage}
        live = {s for s in lineage if bank[s][10] in live and bank[s][1] == initial[63][0]}
    check(
        record["counts"] == [sum(attempts[1:]), sum(attempts), 0, 0] and not record["events"],
        "opportunities",
    )
    return initial


def challenge(trials, cases):
    passed = Counter()
    work = bill = 0
    for (status, w, c, y), case in zip(trials, cases, strict=True):
        if status == "COMPLETE" and y == case["expected"]:
            passed[case["group"]] += 1
        work += w
        bill += c
    delete = passed.pop("delete", 0)
    second = passed.pop("second", 0)
    return dict(
        required=sum(passed.values()),
        by_group=passed,
        delete=delete,
        second=second,
        work=work,
        bill=bill,
    )


def answers(cases):
    for case in cases:
        d = {}
        expected = []
        for op, k, v, _ in case["ports"]:
            if op == 1:
                d[k] = v + 1
            elif op == 2:
                d.pop(k, None)
            else:
                expected.append(d.get(k, 0))
        check(expected == [a for a in case["answers"] if a is not None], "answer key")
        case["expected"] = expected
    return cases


def witness(entries, log, founder, known):
    # Reconstruct the observed edit sequence using the founder and no VM execution.
    programs = [founder]
    path = [0]
    for g in reversed(range(15)):
        path.append(rows(log, g)[path[-1]][10])
    path.reverse()
    check(path[0] == 63 and path[3] == 8, "common origin")
    events = []
    for g, (parent, s) in enumerate(zip(path, path[1:])):
        r = rows(log, g)[s]
        p = programs[-1]
        check(fingerprint(p) == rows(log, g)[parent][0], "path parent")
        kind, body, pos, row, k, result = r[14:20]
        if kind == 6:
            defs = p["definitions"].copy()
            defs.pop(str(body))
            p = dict(main=p["main"], definitions=defs)
            edit = ["DROP_DEF", body]
        elif kind == 2:
            check((body, pos, row, k) == (2**32 - 1, 8, 1030, 0), "input edit")
            edit = ["INSERT", 8, ["IN", 4, 0]]
            p = apply(p, [edit])
        elif kind == 4:
            check(
                not p["definitions"]
                and pos == 15
                and body == 2**32 - 1
                and p["main"][15:17] == [["ADD", 3, 3, 6], ["ADD", 2, 2, 0]],
                "factor site",
            )
            edit = ["FACTOR", 15]
            p = dict(
                main=p["main"][:15] + [["CALL", 0, 3, 6, 2, 0]] + p["main"][17:],
                definitions={"0": [["ADD", 0, 0, 1], ["ADD", 2, 2, 3]]},
            )
        elif kind == 3:
            check(pos == 18 and p["main"][pos] == ["MUL", 5, 4, 6], "dead suffix")
            edit = ["DELETE", 18]
            p = apply(p, [("DELETE", pos, ())])
        else:
            check((kind, result) in ((7, 2), (0, 1)), "copy")
            edit = None
        if edit:
            check(result == 0, "failed change")
            events.append([g + 1, s, edit])
        check(fingerprint(p) == r[1] == rows(log, g + 1)[s][0], "path child")
        programs.append(p)
    for c in entries:
        g = c["g"]
        prev = next(p for p in reversed(programs[:g]) if material(p) != material(programs[g]))
        check(
            path[g] == c["slot"]
            and material(programs[g]) == material(c["program"])
            and material(prev) == material(c["prior"]),
            "witness and reversion",
        )
    check(programs[3]["main"][8:10] == known["main"][8:10][::-1], "commuting rows")
    return dict(slots=path, changes=events)


def paired(table, analysis):
    vectors = {}
    for reader, bank in ODDS:
        key = reader + "/" + bank

        def diff(b):
            def count(t, arm):
                return b[f"{key}/{t}/{arm}"]["counts"][0]

            return (count("late", "P") - count("late", "neutral")) - (
                count("early", "P") - count("early", "neutral")
            )

        x = [diff(b) for b in table]
        report = analysis["effects"][key]
        check(
            x == report["by_block"]
            and mean(x) == report["mean"]
            and stdev(x) / 16 == report["paired_se"],
            "paired effect",
        )
        vectors[key] = x
        if key != PRIMARY:
            check(not any(x), "unexpected interaction")
    rng = Random(110005)
    draws = sorted(
        sum(vectors[PRIMARY][rng.randrange(256)] for _ in range(256)) / 256 for _ in range(4096)
    )
    check([draws[102], draws[3993]] == analysis["effects"][PRIMARY]["interval"], "percentiles")
    for key, summary in analysis["weighted"].items():
        reader, t, arm = key.split("/")
        total = Fraction()
        for name in ("consumer_only", "input_only"):
            p, q = map(Fraction, ODDS[reader, name])
            cell = f"{reader}/{name}/{t}/{arm}"
            conditional = q * sum(b[cell]["counts"][1] for b in table) / 256
            check(isclose(conditional, analysis["cells"][cell]["conditional"]["mean"]), "qT")
            total += p * conditional
        check(isclose(total, summary["mean"]), "weighted orders")
    return vectors[PRIMARY]


def review(folder, out):
    root = folder / "raw"
    sums = folder / "summary.sha256"
    check(sha(sums.read_bytes()) == DIGEST, "original digest list")
    for line in sums.read_text().splitlines():
        h, f = line.split()
        check(sha((folder / f).read_bytes()) == h, "published " + f)
    report = read(folder / "report.json")
    evidence = report["evidence"]
    check(evidence["inventory"] == inventory(root), "raw inventory")
    table = archive(root / "counts.gz")
    check(len(table) == 256 and sha(canonical(table)) == evidence["analysis_sha256"], "analysis")
    analysis = report["analysis"]
    delta = paired(table, analysis)
    bank = founders()
    cases = answers(read(root / "challenge.json")["cases"])
    control_logs = archive(root / "controls.gz")
    controls = [challenge(t, cases) for t in control_logs]
    check(len(controls) == 2 and all(c["required"] == 96 for c in controls), "repairs")
    seals = read(root / "seal.json")
    summary, initial, origin = Counter(), Counter(), Counter()
    fresh, lineage = [], None
    first_hashes = set()
    extra = Counter()

    def charge(logs):
        for log in logs:
            extra["traces"] += len(log)
            extra["work"] += sum(t[1] for t in log)
            extra["bill"] += sum(t[2] for t in log)

    charge(control_logs)
    csv = ["block,P_late,P_early,neutral_late,neutral_early,interaction,T_late_P,T_early_P"]
    for b, block in enumerate(table):
        records = load_block(root, "selection", b)
        selected = []
        wins = []
        for factors, r in zip(CELLS, records, strict=True):
            reader, name, t, arm = factors
            key = "/".join(factors)
            data = block[key]
            log = bytes.fromhex(r["history"])
            check(sha(log) == data["digest"] == r["digest"], "history")
            start = recount(log, data, name != "start", fingerprint(bank[reader + "/pair"]))
            if key.startswith(PRIMARY) and arm == "P":
                resident, mutant = start[0], start[63]
                check(resident[2:5] == mutant[2:5] and resident[5] != mutant[5], "initial service")
                win = mutant[5] < resident[5]
                check((start[0][10] == 63) == win, "elite")
                wins.append(win)
                initial[t + ("_cheaper" if win else "_dearer")] += 1
                initial[t + "_surviving_families"] += data["changed"][-1] > 0
            if arm == "neutral" and t == "late":
                check(data["neutral"] == block[key.replace("late", "early")]["neutral"], "neutral")
                summary["neutral_pairs"] += 1
            for field in ("bill", "work", "copies", "rejected", "complete"):
                summary[field] += data[field]
            for kind in ("final", "first"):
                if kind in r:
                    selected.append(dict(cell=key, kind=kind, **r[kind]))
        tag = "/".join("win" if x else "lose" for x in wins)
        origin[tag + "_blocks"] += 1
        origin[tag + "_delta"] += delta[b]
        values = [
            block[f"{PRIMARY}/{t}/{arm}"]["counts"]
            for arm in ("P", "neutral")
            for t in ("late", "early")
        ]
        csv.append(
            ",".join(map(str, [b, *[x[0] for x in values], delta[b], values[0][1], values[1][1]]))
        )
        check(sha(canonical([selected, [r["digest"] for r in records]])) == seals[b], "seal")
        tests = load_block(root, "challenge", b)
        for logs in tests.values():
            charge(logs)
        replay = []
        passes = []
        for c, t, p in zip(selected, tests["original"], tests["prior"], strict=True):
            kind, key = c["kind"], c["cell"]
            choice = block[key]["choices"][kind]
            result, prior = challenge(t, cases), challenge(p, cases)
            check(
                choice["sha256"] == sha(material(c["program"]))
                and choice["prior"] == sha(material(c["prior"]))
                and choice["passed"] == (result["required"] == 96)
                and choice["reverted"] == (prior["required"] == 96)
                and choice["delete"] == (result["delete"] == 16)
                and choice["second"] == (result["second"] == 16),
                "fresh assessment",
            )
            summary[kind + "_sealed"] += 1
            summary[kind + "_delete"] += choice["delete"]
            summary[kind + "_second"] += choice["second"]
            summary["reversions_passing"] += choice["reverted"]
            if kind == "first":
                first_hashes.add(c["sha256"])
                summary[key[:2] + "_first"] += 1
                summary[key[:2] + "_marked_origin"] += choice["supplied_line"]
            if choice["passed"]:
                check((b, key) == (132, TARGET) and not choice["known"], "new pass")
                check(
                    all((x[0], x[3]) == (y[0], y[3]) for x, y in zip(t, control_logs[0])),
                    "reader 14 observed outputs",
                )
                if kind == "final":
                    for x, y, case in zip(t, p, cases, strict=True):
                        frames = len(case["ports"])
                        check(
                            x[0] == y[0] == "COMPLETE"
                            and x[3] == y[3]
                            and y[1] - x[1] == y[2] - x[2] == frames,
                            "one saved instruction per frame",
                        )
                passes.append(c)
                replay.append(t)
                fresh.append(
                    dict(block=b, cell=key, kind=kind, **choice, original=result, reversion=prior)
                )
        check(tests["replay"] == replay, "slice seven replay")
        if passes:
            check(
                len(passes) == 2
                and tests["prior"][selected.index(passes[0])]
                == tests["original"][selected.index(passes[1])],
                "first vs final reversion",
            )
            lineage = witness(
                passes, bytes.fromhex(records[8]["history"]), bank[PRIMARY], bank["14/pair"]
            )
    check(len(fresh) == 2 and lineage, "two related passes")
    summary["distinct_first"] = len(first_hashes)
    timing = evidence.pop("timing")
    for field in ("traces", "work"):
        check(extra[field] == timing["verification"]["additional_" + field], "challenge totals")
    costs = dict(
        parse_ns=sum(x["parse_ns"] for x in timing["selection"]),
        reconstruct_ns=sum(x["reconstruct_ns"] for x in timing["selection"]),
        evidence_s=sum(x["evidence_s"] for x in timing["selection"] + timing["challenge"]),
        selection_s=sum(x["seconds"] for x in timing["selection"]),
        challenge_s=sum(x["seconds"] for x in timing["challenge"]),
        **{k: v for k, v in timing["verification"].items() if k not in ("per_block", "controls")},
    )
    out.mkdir(exist_ok=True, parents=True)
    publish(out / "blocks.csv", ("\n".join(csv) + "\n").encode())
    save(
        out / "audit.json",
        dict(
            totals=summary,
            additional=extra,
            initial=initial,
            initial_pairs=origin,
            controls=controls,
            passes=fresh,
            lineage=lineage,
            summary_sha256=DIGEST,
        ),
    )
    for effect in analysis["effects"].values():
        del effect["by_block"]
    save(out / "experiment.json", dict(**report, costs=costs))
    print(summary, initial, origin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    review(args.evidence, args.output)
