"""Audit Checkpoint 14 using only the pinned archive and tools. No VM or breeding."""

from collections import Counter, defaultdict
from copy import deepcopy
from csv import DictWriter
from io import StringIO
from math import comb, isclose, sqrt
from pathlib import Path
from random import Random
from statistics import mean, stdev
from struct import unpack_from
import sys

from checkpoint5_summary import canonical, check, inventory, publish, read, save, sha
from checkpoint11_review import answers
from checkpoint12_review import assess, gains, shortcut, track
from memory_cost import LEDGER
from opportunity import STATE, TURN, founders, rank, roles, rows
from opportunity_run import archive, load_block
from replacement_plan import material

DIGEST = "a2ca0e999c440325155457ebafae35099963318620c5e782e1664a500c915d13"
FREEZE = "1840feda22421cda3d8610b90e5f2f316b14d6b8a968c66044c798e0d6c0e5a8"
REV = "e01cbdfa3a2bd2e51cc03b69ce87bbeffe182070"
ARMS = ("consumer_only/late/T2", "consumer_only/late/T4")
N = 2560


def csv(out, name, records):
    buf = StringIO()
    columns = list(dict.fromkeys(k for r in records for k in r))
    writer = DictWriter(buf, fieldnames=columns, lineterminator="\n", restval=0)
    writer.writeheader()
    writer.writerows(records)
    publish(out / name, buf.getvalue().encode())


def provenance(folder, root):
    sums = (folder / "summary.sha256").read_bytes()
    check(sha(sums) == DIGEST, "original checksum list")
    for line in sums.decode().splitlines():
        digest, name = line.split()
        check(sha((folder / name).read_bytes()) == digest, name)
    e = read(folder / "evidence.json")
    report = read(folder / "report.json")
    status = read(folder / "status.json")
    identity = read(root / "identity.json")
    job = read(folder / "launch.json")
    freeze = folder.parent / "source/configs/tournament-v1.json"
    manifest = read(root / "manifest.json")
    check(
        sha(freeze.read_bytes()) == FREEZE == identity["freeze_sha256"]
        and read(freeze)["manifest"] == manifest
        and sha(canonical(manifest)) == report["manifest_sha256"]
        and manifest["bounds"] == report["bounds"],
        "frozen manifest",
    )
    check(
        e == report["evidence"]
        and status["status"] == report["status"] == "complete"
        and e["inventory"] == status["raw"] == inventory(root)
        and identity["launch"] == job
        and e["revision"] == job["revision"] == REV
        and e["blocks"] == N
        and e["tests"] == 27
        and job["seconds"] == 3600
        and job["mode"] == "experiment"
        and job["machine"] == "desktop"
        and job["binary_sha256"] == e["binary_sha256"] == identity["binary_sha256"]
        and job["image_id"] == e["image_id"] == read(freeze)["image_id"]
        and e["input_sha256"]
        == sha(canonical(read(root / "inputs.json")))
        == read(freeze)["input_sha256"],
        "pinned run",
    )

    def stamp(name):
        return (root / name).stat().st_mtime_ns

    seals = read(root / "seal.json")
    cases = read(root / "challenge.json")
    check(
        len(set(seals)) == len(seals) == N
        and sha(canonical(seals)) == cases["seal"]
        and sha(canonical(cases["cases"])) == manifest["challenge_sha256"],
        "seal binding",
    )
    selection = [stamp(f"selection-{i:03}.gz") for i in range(256)]
    challenge = [stamp(f"challenge-{i:03}.gz") for i in range(256)]
    check(
        selection == sorted(selection)
        and challenge == sorted(challenge)
        and selection[-1]
        < stamp("seal.json")
        <= stamp("challenge.json")
        < stamp("controls.gz")
        < challenge[0],
        "challenge opened before seal",
    )
    return e, report["analysis"], manifest, seals, answers(cases["cases"])


def banks(record, data):
    history = bytes.fromhex(record["history"])
    ledger = bytes.fromhex(record["ledger"])
    check(sha(history) == record["digest"], "history")
    banks = [rows(history, g) for g in range(16)]
    exact = main = family = {63}
    eligible = []
    for g, bank in enumerate(banks):
        info = data["generations"][g]
        check(
            exact <= main <= family
            and [len(exact), len(main), len(family)]
            == [info[k] for k in ("exact", "main", "family")],
            "ancestry",
        )
        eligible.append(main)
        if g < 15:
            check(sum(r[10] in main for r in bank[1:]) == info["won"], "main proposals")
            exact = {s for s, r in enumerate(bank) if r[10] in exact and r[1] == banks[0][63][0]}
            main = {
                s
                for s, r in enumerate(bank)
                if r[10] in main and (r[1] == bank[r[10]][0] or r[15] != 0xFFFFFFFF)
            }
            family = {s for s, r in enumerate(bank) if r[10] in family}
        x, f = STATE.unpack_from(history, (g + 1) * TURN - STATE.size)[:2]
        m = unpack_from("<Q", ledger, (g + 1) * LEDGER - 8)[0]
        check([x, m, f] == [sum(1 << s for s in group) for group in (exact, main, family)], "masks")
    return banks, eligible


def fixed_banks(pair, block):
    # Use the recorded T4 slots on BOTH banks. The pinned reader regenerated
    # all four from Philox. Rank the same slots here without generating children.
    (left, x), (right, y) = [banks(r, block[k]) for k, r in zip(ARMS, pair, strict=True)]
    result = {}
    for g in range(15):
        a, b = left[g], right[g]
        check([r[7] for r in a] == [r[7] for r in b], "priorities")
        draws = []
        for p, q in zip(a[1:], b[1:], strict=True):
            check(p[11:13] == q[11:13] and (p[21], q[21]) == (2, 4), "matched slots")
            draws.append((*q[11:13], q[27] & 63, (q[27] >> 6) & 63))
        values = []
        for j, (bank, live) in enumerate(((a, x[g]), (b, y[g]))):
            order = list(map(rank, bank))
            two = four = up = down = 0
            for r, draw in zip(bank[1:], draws, strict=True):
                short = min(draw[:2], key=order.__getitem__)
                long = min(draw, key=order.__getitem__)
                check(
                    r[10] == (long if j else short) and (not j or r[27] >> 12 == short), "winners"
                )
                u, v = short in live, long in live
                two += u
                four += v
                up += v and not u
                down += u and not v
            info = block[ARMS[j]]["generations"][g]
            check(
                [two, four, up, down] == [info[k] for k in ("two", "four", "promoted", "displaced")]
                and info["won"] == (four if j else two)
                and four - two == up - down,
                "fixed banks",
            )
            values.extend((two, four))
        A, B, C, D = values
        check(D - A == (B - A) + (D - B) == (D - C) + (C - A) and (g or (A, B) == (C, D)), "paths")
        for k, v in zip("ABCD", values):
            label = ("opening_" if not g else "later_") + k
            result[label] = result.get(label, 0) + v
    return (left, right), result


def expand(p):
    # Inline CALLs for a structural comparison only. Rebase jumps in the main.
    def leaf(r, bind):
        op, *args = r
        if op == "CALL":
            actual = [bind[j] for j in args[1:]]
            return [x for part in p["definitions"][str(args[0])] for x in leaf(part, actual)]
        if op in ("IMM", "IN", "JNZ"):
            return [[op, bind[args[0]], args[-1]]]
        return [[op] + [bind[i] for i in args]]

    groups = [leaf(r, range(8)) for r in p["main"]]
    flat = sum(groups, [])
    for r in flat:
        if r[0] == "JNZ":
            r[2] = sum(map(len, groups[: r[2]]))
    return flat


def route(b, k, rec, data, hist, founder):
    # First confirming screen per origin. In the one final-only case, the
    # confirmed prior predates a factoring edit. Inspect its port substitution.
    kind = (
        "first" if data["choices"].get("first", {}).get("outcome", {}).get("confirmed") else "final"
    )
    steps = rec[kind]["edits"]
    if kind == "final":
        check(b == 367 and data["choices"][kind]["reversion"]["confirmed"], "final-only case")
        steps = steps[:-1]
    change = steps[-1]
    g, s = change["g"], change["slot"]
    before = steps[-2]["program"] if len(steps) > 1 else founder
    after = change["program"]
    edge = hist[g - 1][s]
    op, body, pos, word, port, result = edge[14:20]
    check(
        body == 0xFFFFFFFF
        and result == port == 0
        and op in (1, 2)
        and word in (1030, 518)
        and after["main"][pos] == ["IN", word >> 8, 0],
        "operation acquisition",
    )
    direct = any(t["event"] == "operation" and (t["g"], t["slot"]) == (g, s) for t in data["hits"])
    original = expand(founder)
    parent = expand(before)
    if direct:
        check(parent == original, "direct main")
    family = (
        "direct"
        if direct
        else "same expanded"
        if parent == original
        else "without final MUL"
        if parent == original[:-1]
        else "other"
    )
    return dict(
        block=b,
        arm=k[-2:],
        choice=kind,
        g=g,
        slot=s,
        kind="insert" if op == 2 else "replace",
        position=pos,
        register=word >> 8,
        precursor=family,
        calls=int(any(row[0] == "CALL" for row in before["main"])),
        parent=sha(material(before)),
        child=sha(material(after)),
    )


def evaluate(
    index, selected, block, histories, trials, cases, extra, totals, passing, programs, losses
):
    offset = gate = parent = 0
    for i, (b, pair) in enumerate(selected):
        pop = block[b]
        jobs = defaultdict(list)
        chosen = []
        for k, rec, hist in zip(ARMS, pair, histories[i], strict=True):
            arm = k[-2:]
            stats = totals[arm]
            for kind in ("final", "first"):
                if kind not in rec:
                    continue
                c = dict(cell=k, kind=kind, **rec[kind])
                row = pop[k]["choices"][kind]
                track(c, hist, FOUNDERS, row, jobs, len(chosen))
                chosen.append(c)
                check(not row["founder"] and row["sha256"] == c["sha256"], "supplied")
                logs = trials["original"][offset]
                outcome = assess(logs, cases, extra)
                prior = assess(trials["prior"][offset], cases, extra)
                offset += 1
                check(outcome == row["outcome"] and prior == row["reversion"], "fresh scores")
                stats[kind] += 1
                stats[kind + "_seeded"] += row["source"] == "seeded"
                stats[kind + "_passes"] += outcome["confirmed"]
                stats[kind + "_prior_passes"] += prior["confirmed"]
                stats[kind + "_perfect_panel"] += row["service"] == [24, 24, 12]
                for group in ("delete", "second"):
                    stats[kind + "_" + group] += outcome.get(group, 0) == 16
                if (outcome.get("original"), outcome.get("confirmation")) == (84, 48):
                    stats[kind + "_84_48"] += 1
                if not outcome["gate"]:
                    continue
                replay = trials["replay"][gate]
                altered = trials["altered"][gate]
                gate += 1
                check(logs == replay and assess(replay, cases, extra) == outcome, "slice seven")
                mod = deepcopy(c["program"])
                site = next(i for i, r in enumerate(mod["main"]) if r[0] == "IN" and r[2] == 0)
                mod["main"][site][-1] = 2
                tested = assess(altered, cases, extra)
                check(
                    row["intervention"]
                    == dict(
                        edit=[site, c["program"]["main"][site], mod["main"][site]],
                        sha256=sha(material(mod)),
                        outcome=tested,
                    )
                    and not tested["gate"],
                    "intervention",
                )
                if (tested.get("original"), tested.get("confirmation")) == (84, 48):
                    shortcut(cases, altered)
                    stats["stale_after_edit"] += 1
                programs[row["sha256"]] = c["program"]
                passing.append(
                    dict(
                        block=b,
                        arm=arm,
                        choice=kind,
                        root=row["root_slot"],
                        birth=row["birth"][0],
                        slot=row["birth"][1],
                        sha256=row["sha256"],
                        prior=row["prior"],
                        work=outcome["work"],
                        bill=outcome["bill"],
                        prior_pass=int(prior["confirmed"]),
                        site=site,
                        altered_original=tested.get("original", 0),
                        altered_confirmation=tested.get("confirmation", 0),
                        delete=outcome.get("delete", 0),
                        second=outcome.get("second", 0),
                    )
                )
        scores = trials["parents"][parent : parent + len(jobs)]
        parent += len(jobs)
        gains(jobs, scores, chosen, pop, extra)
        for j, c in enumerate(chosen):
            k = c["cell"]
            d = pop[k]["choices"]
            if (
                c["kind"] != "final"
                or not d.get("first", {}).get("outcome", {}).get("confirmed")
                or d["final"]["outcome"]["confirmed"]
            ):
                continue
            row = d["final"]
            g, s = row["birth"]
            check(g == 15, "last-generation loss")
            hist = histories[i][ARMS.index(k)]
            edge = hist[14][s]
            slot = next(i for i, job in enumerate(jobs["late", 15]) if job[0] == j)
            digest, prior_rank, w, bill = scores[-1][slot]
            check(digest == row["prior"], "loss comparison")
            r = hist[15][s]
            a, other, x, y, u, v = roles(140011, b, 15)
            losses.append(
                dict(
                    block=b,
                    arm=k[-2:],
                    slot=s,
                    old_key=a,
                    other_key=other,
                    miss1=x,
                    miss2=y,
                    old=u,
                    new=v,
                    prior_confirmed=int(row["reversion"]["confirmed"]),
                    prior_service=prior_rank[1],
                    final_service=r[2] + r[3],
                    prior_bill=bill,
                    final_bill=r[9],
                    prior_work=w,
                    final_work=r[8],
                    kind=edge[14],
                    body=edge[15] if edge[15] < 8 else -1,
                    site=edge[16],
                    prior_row=" ".join(
                        map(
                            str,
                            (
                                c["prior"]["main"]
                                if edge[15] >= 8
                                else c["prior"]["definitions"][str(edge[15])]
                            )[edge[16]],
                        )
                    ),
                    original=row["outcome"].get("original", 0),
                    confirmation=row["outcome"].get("confirmation", 0),
                )
            )
    check(
        offset == len(trials["original"]) == len(trials["prior"])
        and gate == len(trials["replay"]) == len(trials["altered"])
        and parent == len(trials["parents"]),
        f"batch {index} cardinalities",
    )


def inference(table, a):
    # Sum both inclusive tails directly and substitute reported endpoints into the binomial.
    for kind in ("primary", "first", "final"):

        def hit(r, k):
            return (
                bool(r[k + "_first"] or r[k + "_final"])
                if kind == "primary"
                else bool(r[k + "_" + kind])
            )

        counts = Counter((hit(r, "T2"), hit(r, "T4")) for r in table)
        t = a[kind]
        left, right = counts[True, False], counts[False, True]
        n = left + right
        check(
            [t[k] for k in ("neither", "both", "t2_only", "t4_only")]
            == [counts[False, False], counts[True, True], left, right],
            "paired counts",
        )
        p = min(1, 2 * min(sum(comb(n, j) for j in range(x + 1)) for x in (left, right)) / 2**n)
        check(
            p == t["p"]
            and right / n == t["t4_share"]
            and t["per_1000"] == 1000 * (right - left) / N
            and t["favors"] == "T4"
            and right > left
            and p < 0.05,
            "paired inference",
        )
        lo, hi = t["interval"]
        for x, q in ((right, lo), (left, 1 - hi)):
            check(
                isclose(
                    sum(comb(n, i) * q**i * (1 - q) ** (n - i) for i in range(x, n + 1)),
                    0.025,
                    abs_tol=1e-12,
                ),
                "exact interval",
            )
    # Recalculate both diagnostic paths and their shared resampling on complete pairs.
    vectors = defaultdict(list)
    for phase in ("opening", "later"):
        for r in table:
            A, B, C, D = [r[phase + "_" + j] for j in "ABCD"]
            for name, v in dict(
                total=D - A, immediate2=B - A, history4=D - B, immediate4=D - C, history2=C - A
            ).items():
                vectors[phase + "/" + name].append(v)
        for k in "ABCD":
            check(sum(r[phase + "_" + k] for r in table) == a["paths"][phase][k], "path total")
    rng = Random(140099)
    draws = defaultdict(list)
    for _ in range(4096):
        sample = [rng.randrange(N) for _ in range(N)]
        for k, v in vectors.items():
            draws[k].append(sum(map(v.__getitem__, sample)) / N)
    for k, v in vectors.items():
        sample = sorted(draws[k])
        check(
            a["effects"][k]
            == dict(
                mean=mean(v), paired_se=stdev(v) / sqrt(N), interval=[sample[102], sample[3993]]
            ),
            k,
        )


def measurements(root, e):
    plans = archive(root / "plans.gz")
    t = e["timing"]
    selected = plans[:256]
    check(
        all(p["batch"] == 20 and p["active_episode_lanes"] == 15360 for p in selected),
        "device width",
    )
    steady = {}
    for field in (
        "live_payload_bytes",
        "arena_request_bytes",
        "reserved_bytes",
        "peak_reserved_bytes",
        "estimated_attributable_peak_bytes",
    ):
        steady[field] = sorted({p[field] for p in selected})
    result = dict(
        steady_selection=steady,
        verification_s=t["verification"]["verify_s"],
        engine_s=t["engine_ns"] / 1e9,
    )
    for phase, group in (("selection", selected), ("challenge", plans[256:])):
        elapsed = t[phase]
        check(
            len(elapsed) == 256
            and isclose(
                sum(p["measurement"]["compute_and_breed_ns"] for p in group) / 1e9,
                e["gpu_seconds"][phase],
            ),
            "device timers",
        )
        result[phase] = dict(
            requests=len(group),
            seconds=sum(r["seconds"] for r in elapsed),
            snapshots_s=sum(r["evidence_s"] for r in elapsed),
            bytes=sum((root / f"{phase}-{i:03}.gz").stat().st_size for i in range(256)),
            traffic=sum(p["upload_bytes"] + p["download_bytes"] for p in group),
            copy_s=sum(p["blocking_copy_ns"] for p in group) / 1e9,
            gpu_s=e["gpu_seconds"][phase],
        )
    result.update(
        {
            k.removesuffix("_ns") + "_s": sum(r[k] for r in t["selection"]) / 1e9
            for k in ("reconstruct_ns", "parse_ns", "roundtrip_ns")
        }
    )
    return result


def review(folder, out):
    root = folder / "raw"
    e, a, m, seals, cases = provenance(folder, root)
    counts = archive(root / "counts.gz")
    v = e["timing"]["verification"]
    check(len(counts) == N and sha(canonical(counts)) == e["analysis_sha256"], "counts")
    extra = Counter()
    controls = archive(root / "controls.gz")
    check(
        {
            k: assess(t, cases, extra)
            for k, t in zip(("14", "56", "final", "first", "payload"), controls, strict=True)
        }
        == v["controls"],
        "controls",
    )
    shortcut(cases, controls[-1])
    totals = {k[-2:]: Counter() for k in ARMS}
    table, passing, losses, routes, events, programs = [], [], [], [], [], {}
    for index in range(256):
        pairs = load_block(root, "selection", index)
        check(len(pairs) == 10, "batch size")
        histories = []
        selected = []
        for j, pair in enumerate(pairs):
            b = 10 * index + j
            check(
                sha(canonical([140011, b, m["panel_sha256"][b], [2, 4], pair])) == seals[b],
                "pair seal",
            )
            block = counts[b]
            histories_b, values = fixed_banks(pair, block)
            histories.append(histories_b)
            selected.append((b, pair))
            for k, r, hist in zip(ARMS, pair, histories_b, strict=True):
                data = block[k]
                arm = k[-2:]
                for field in ("work", "bill", "complete"):
                    totals[arm][field] += data[field]
                for kind in ("first", "final"):
                    values[arm + "_" + kind] = int(
                        data["choices"].get(kind, {}).get("outcome", {}).get("confirmed", False)
                    )
                for key in ("S", "S0", "exact_C", "changed_C"):
                    values[arm + "_" + key] = data["access"].get(key, 0)
                if values[arm + "_first"] or values[arm + "_final"]:
                    routes.append(route(b, k, r, data, hist, FOUNDERS["14/consumer_only"]))
                for hit in data["hits"]:
                    event = dict(block=b, arm=k, **hit)
                    check(event in a["events"], "insertion")
                    events.append(event)
            table.append(dict(block=b, **values))
        evaluate(
            index,
            selected,
            counts,
            histories,
            load_block(root, "challenge", index),
            cases,
            extra,
            totals,
            passing,
            programs,
            losses,
        )
    for field in ("work", "bill"):
        extra["selection_" + field] = sum(r[field] for r in totals.values())
    for k, value in extra.items():
        check(value == v[k] and value <= m["bounds"][k], k)
    check(
        len(events) == len(a["events"])
        and len(passing) == a["inventory"]["confirmed"]["choices"]
        and len(programs) == a["inventory"]["confirmed"]["materials"]
        and len({(p["block"], p["root"]) for p in passing})
        == a["inventory"]["confirmed"]["origins"]
        and all(p["root"] == 63 for p in passing),
        "origins",
    )
    inference(table, a)
    generations = []
    for k in ARMS:
        for g, expected in enumerate(a["totals"][k]):
            combined = Counter()
            for d in counts:
                row = d[k]["generations"][g]
                combined.update(row)
                combined["extinct_banks"] += not row["main"]
            check(dict(combined) == expected, "generation totals")
            generations.append(dict(arm=k[-2:], generation=g, **combined))
    out.mkdir()
    for name, records in (
        ("pairs", table),
        ("generations", generations),
        ("passes", passing),
        ("routes", routes),
        ("losses", losses),
    ):
        csv(out, name + ".csv", records)
    publish(out / "programs.json", canonical(programs) + b"\n")
    publish(out / "summary.sha256", (folder / "summary.sha256").read_bytes())
    # Preserve aggregate evidence, keep the full batch logs on the target.
    evidence = {k: v for k, v in e.items() if k != "timing"}
    save(
        out / "audit.json",
        dict(
            arms=totals,
            checks=extra,
            seal=sha(canonical(seals)),
            evidence=evidence,
            timers=measurements(root, e),
            controls=v["controls"],
            analysis={k: v for k, v in a.items() if k not in ("inventory", "totals")},
            inventory=a["inventory"]["confirmed"],
        ),
    )


if __name__ == "__main__":
    FOUNDERS = founders()
    review(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
