"""Matched tournament streams, fixed-bank comparisons and direct repair accounting."""

from collections import Counter
from fractions import Fraction

from access_archive import direct_edge
from checkpoint5_summary import check, sha
from checkpoint13 import summarize
from dictionary_cases import Stream, philox
from library_access import weight
from memory_cost import continuity, review
from opportunity import fingerprint, panel, rank, rows
from replacement_plan import material

ENGINEERING, MEASURED, BOOT = 140001, 140011, 140099
CELLS = [("consumer_only", "late", f"T{width}") for width in (2, 4)]
KEYS = ["/".join(k) for k in CELLS]
ORIGINAL = weight(5, 35, 11)


def panels(seed, block):
    return [panel(seed, block, g, False) for g in range(16)]


def worlds(bank, seed, block, inputs):
    target = bank["14/pair"]
    for width in (2, 4):
        yield dict(
            id=block,
            neutral=False,
            schedule="FF",
            tournament=width,
            start=bank["14/start"],
            marked=bank["14/consumer_only"],
            panels=inputs,
            target=fingerprint(target),
            target_sha256=sha(material(target)),
        )


def streams(seed, block):
    # 64 divides 2^32. Four uniform draws use exactly one Philox block.
    draws = [
        [tuple(x % 64 for x in philox(seed, (block, g, s, 3 << 24))) for s in range(1, 64)]
        for g in range(15)
    ]
    priorities = []
    for g in range(16):
        rng = Stream(seed, block, g, 0, 8)
        order = rng.shuffled(range(64))
        priorities.append(([order.index(s) for s in range(64)], rng.draw))
    return draws, priorities


def odds(w, profiles):
    result = {}
    marked = w["marked"]
    main = [list(r) for r in marked["main"]]
    for key, info in profiles.items():
        p = info["program"]
        sites = info["sites"]
        k, n, o = sum(bool(x) for x in sites), sites[1], 10 + bool(p["definitions"])
        check(
            str(fingerprint(p)) == key
            and [list(r) for r in p["main"]] == main
            and len(sites) == 6
            and 4 <= k <= 6
            and n == 20 + sum(len(d) + 1 for d in p["definitions"].values() if len(d) < 8),
            "parent library",
        )
        result[int(key)] = (k, n, o)
        if material(p) == material(marked):
            check(weight(k, n, o) == ORIGINAL, "original odds")
    return result


def contest(bank, draws, main, width):
    ranks = list(map(rank, bank))
    count = Counter(won=0, extinct=0, undrawn=0, lost=0)
    parents = set()
    for r, draw in zip(bank[1:], draws, strict=True):
        two = min(draw[:2], key=ranks.__getitem__)
        four = min(draw, key=ranks.__getitem__)
        chosen = r[10]
        check(chosen == (two if width == 2 else four), "realized contest")
        parents.add(chosen)
        short, long = two in main, four in main
        count["two"] += short
        count["four"] += long
        count["promoted"] += long and not short
        count["displaced"] += short and not long
        if not main:
            count["extinct"] += 1
        elif chosen in main:
            count["won"] += 1
        elif main.isdisjoint(draw[:width]):
            count["undrawn"] += 1
        else:
            count["lost"] += 1
    count["slots"] = len(parents)
    count["programs"] = len({bank[i][0] for i in parents})
    check(
        count["four"] - count["two"] == count["promoted"] - count["displaced"]
        and sum(count[k] for k in ("extinct", "won", "undrawn", "lost")) == 63,
        "opportunity partition",
    )
    return count


def path(log, choice):
    s = choice["slot"]
    seen = set()
    for g in range(choice["g"], 0, -1):
        seen.add((g, s))
        s = rows(log, g - 1)[s][10]
    return seen


def diagnostics(w, record, data, draws):
    log = bytes.fromhex(record["history"])
    probabilities = odds(w, record["profiles"])
    used = set()
    paths = {k: path(log, c) for k, c in data["choices"].items()}
    for k, choice in data["choices"].items():
        g, slot = choice["g"], choice["slot"]
        choice["service"] = list(rows(log, g)[slot][2:5])
        edits = record[k]["edits"]
        choice["birth"] = [edits[-1]["g"], edits[-1]["slot"]] if edits else [0, choice["root_slot"]]
    main = exact = {63}
    shortcuts = {}
    hits, generations, proposals = [], [], []
    for g, original in enumerate(data["per_generation"]):
        bank = rows(log, g)
        row = Counter(main=len(main), exact=data["curve"][g], family=original["family"])
        row["shortcut_slots"] = len(shortcuts)
        if shortcuts:
            ops = w["panels"][g][1]["ports"]
            zero = ops[0][2] != 0 and ops[1][2] == 0
            check(
                ops[0][1] == ops[1][1] and all((bank[s][2] < 24) == zero for s in shortcuts),
                "shortcut exposure",
            )
            row.update(shortcut_panels=1, exposed=int(zero))
        if g < 15:
            row.update(contest(bank, draws[g], main, w["tournament"]))
            check(row["won"] == original["main_attempts"], "realized opportunity count")
            row.update(
                exact_attempts=original["exact_attempts"],
                family_attempts=original["family_attempts"],
            )
            total = Fraction()
            inherited = {}
            for s, edge in enumerate(bank):
                parent = edge[10]
                event = None
                if s and parent in main:
                    tag = bank[parent][0]
                    used.add(tag)
                    total += weight(*probabilities[tag])
                    event = direct_edge(edge)
                    proposals.append((g, s, parent in exact, probabilities[tag], event))
                    if event == "payload":
                        inherited[s] = (edge[16], g + 1, s)
                if parent in shortcuts:
                    site, born, dest = shortcuts[parent]
                    if edge[13] & 32 or edge[15] != 0xFFFFFFFF:
                        inherited[s] = shortcuts[parent]
                    elif edge[14:20] == (1, 0xFFFFFFFF, site, 1030, 0, 0):
                        event = "correction"
                    if s:
                        row["shortcut_attempts"] += 1
                if event:
                    row[event] += 1
                    hits.append(
                        dict(
                            event=event,
                            g=g + 1,
                            slot=s,
                            site=edge[16],
                            child=edge[1],
                            parent=bank[parent][0],
                            shortcut=[born, dest] if event == "correction" else None,
                            captured=[
                                k
                                for k, c in data["choices"].items()
                                if (c["g"], c["slot"]) == (g + 1, s)
                            ],
                            descendants=[k for k, p in paths.items() if (g + 1, s) in p],
                        )
                    )
            row["S"] = float(total)
            row["S0"] = float(row["won"] * ORIGINAL)
            shortcuts = inherited
            main = continuity(main, bank)
            exact = {s for s, r in enumerate(bank) if r[10] in exact and r[13] & 32}
        generations.append(dict(row))
    check(used == probabilities.keys(), "unused profile")
    access = summarize(proposals)
    check(access["C"] == sum(r["won"] for r in generations[1:15]), "access count")
    return dict(
        generations=generations,
        hits=hits,
        choices=data["choices"],
        access={k: float(v) if isinstance(v, Fraction) else v for k, v in access.items()},
        work=data["work"],
        bill=data["bill"],
        complete=data["complete"],
    )


def match(histories):
    # Equal materials in equal slots on a shared panel imply equal execution.
    # Equal selected materials imply equal edits, including rejected and local paths.
    (ea, ba), (eb, bb) = histories
    for g in range(16):
        for x, y in zip(ea[g], eb[g], strict=True):
            if not g or x[0] == y[0]:
                check(x == y, "matched execution")
        if g == 15:
            break
        for (h, x), (k, y) in zip(ba[g], bb[g], strict=True):
            if ea[g][x[0]][0] == eb[g][y[0]][0]:
                check(
                    h == k
                    and (x[3] ^ y[3]) in (0, 1)
                    and x[4:11] == y[4:11]
                    and x[12:-1] == y[12:-1],
                    "matched edit streams",
                )


def decompose(left, right):
    a, b, c, d = left["two"], left["four"], right["two"], right["four"]
    check(
        a == left["won"] and d == right["won"] and d - a == (b - a) + (d - b) == (d - c) + (c - a),
        "fixed-bank paths",
    )
    return dict(
        A=a,
        B=b,
        C=c,
        D=d,
        total=d - a,
        immediate2=b - a,
        history4=d - b,
        immediate4=d - c,
        history2=c - a,
    )


def check_pair(bank, seed, block, inputs, records):
    draws, priorities = streams(seed, block)
    arms, histories = {}, []
    for key, w, r in zip(KEYS, worlds(bank, seed, block, inputs), records, strict=True):
        data, history = review(w, r, draws, priorities, seed)
        arms[key] = diagnostics(w, r, data, draws)
        histories.append(history)
    match(histories)
    for g in range(15):
        change = decompose(*(arms[k]["generations"][g] for k in KEYS))
        if not g:
            check(change["history2"] == change["history4"] == 0, "opening banks")
    return arms
