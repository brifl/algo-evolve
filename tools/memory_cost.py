"""Checkpoint 12 matched inputs, compressed trial decoder and independent audit."""

from copy import deepcopy
from functools import lru_cache
from itertools import combinations, product
from struct import Struct, unpack_from

from checkpoint5_summary import canonical, check, read, sha
from dictionary_cases import PRICES, WALLETS, Stream, trace
from dictionary_engine import ROOT
from opportunity import BANKS, TIMES, audit, contestants, fingerprint, fresh, panel, rows
from replacement_plan import material

ENGINEERING, MEASURED, BOOT = 120001, 120011, 120099
SCHEDULES = ("FF", "WF", "FW", "WW")
CELLS = list(product(BANKS, TIMES, SCHEDULES))
EXAMPLE = ROOT / "docs/results/checkpoint-11/reader-132.json"
COST = Struct("<14I")
LEDGER = COST.size * 64 + 8
WALLETS12 = tuple(w for _ in PRICES for w in WALLETS for _ in range(2))


def panels(seed, block):
    return {t: [panel(seed, block, g, t == "early") for g in range(16)] for t in TIMES}


def worlds(bank, seed, block):
    inputs = panels(seed, block)
    target = bank["14/pair"]
    for name, timing, schedule in CELLS:
        w = dict(
            id=block,
            neutral=False,
            schedule=schedule,
            start=bank["14/start"],
            panels=inputs[timing],
            target=fingerprint(target),
            target_sha256=sha(material(target)),
        )
        if name != "start":
            w["marked"] = bank["14/" + name]
        yield w


def challenge_cases(seed):
    cases = fresh(seed)
    for c in cases:
        c["id"] += seed
    for i in range(4):
        rng = Stream(seed + 2, i, 0, 0)
        a, x, y = rng.distinct(3, [0] if i == 0 else [65535] if i == 1 else [])
        _, u, v = rng.distinct(3, [0])
        # Every key set crosses both payload axes, read order and tariff independently.
        for old, new, early, price in product((0, u), (0, v), (False, True), PRICES):
            gets = [[0, k, 0] for k in (a, x, a, y, a)]
            split = int(early)
            cases.append(
                trace(
                    [[1, a, old]] + gets[:split] + [[1, a, new]] + gets[split:],
                    price,
                    WALLETS[i % 3],
                    group="confirmation",
                    id=seed + 16 + i,
                    early=early,
                    old=old,
                    new=new,
                )
            )
    return cases


def controls(bank):
    examples = read(EXAMPLE)["choices"]
    result = {r: bank[r + "/pair"] for r in ("14", "56")}
    for kind, c in examples.items():
        check(c["sha256"] == sha(material(c["program"])), "block 132")
        result[kind] = c["program"]
    shortcut = deepcopy(result["first"])
    check(shortcut["main"][8] == ["IN", 4, 0], "example moved")
    shortcut["main"][8][-1] = 2
    result["payload"] = shortcut
    return result


def schedule(w, g):
    return "F" if g == 15 else w["schedule"][int(g > 0)]


def ledger_rows(buf, g):
    start = g * LEDGER
    return list(COST.iter_unpack(memoryview(buf)[start : start + 64 * COST.size]))


@lru_cache(maxsize=32768)
def reconcile(words):
    work = bill = full = primitive = complete = present = absent = 0
    for i, x in enumerate(words):
        w = x & 2047
        b = (x >> 11) & 8191
        status = x >> 28
        opening = WALLETS12[i]
        price = PRICES[i // 6]
        check(
            3 <= status <= 7 and w <= b <= opening and (b - w) % price == 0 and b - w <= 16 * price,
            "trial ledger",
        )
        work += w
        bill += b
        present += (x >> 24) & 3
        absent += (x >> 26) & 3
        complete += status == 3
        full += b if status == 3 else opening
        primitive += w if status == 3 else opening
    return work, bill, present, absent, complete, full, primitive


def continuity(main, bank):
    # No supplied main contains CALL. Only edits outside main and unchanged edges
    # can transmit its identity. A restoration cannot re-enter the set.
    return {s for s, r in enumerate(bank) if r[10] in main and (r[13] & 32 or r[15] != 0xFFFFFFFF)}


def trace_choice(w, result, where, choice, log):
    c = result[where]
    g, s = c["g"], c["slot"]
    terminal = rows(log, g)[s]
    choice.update(work=terminal[8], bill=terminal[9], comparison=terminal[5])
    path = []
    for j in range(g - 1, -1, -1):
        r = rows(log, j)[s]
        if not r[13] & 32:
            path.append((j + 1, s, r[1]))
        s = r[10]
    check(c["origin"] == s and choice["supplied_line"] == ("marked" in w and s == 63), "lineage")
    ancestor = w["marked"] if choice["supplied_line"] else w["start"]
    choice["source"] = (
        "reader_only" if "marked" not in w else "seeded" if choice["supplied_line"] else "resident"
    )
    choice["founder"] = any(
        material(c["program"]) == material(w[k]) for k in ("start", "marked") if k in w
    )
    choice["root_slot"] = s
    choice["changes"] = len(path)
    if path:
        choice["branch"] = [path[-1][0], path[-1][1], sha(material(c["edits"][0]["program"]))]
    for (g, s, h), step in zip(reversed(path), c["edits"], strict=True):
        check((step["g"], step["slot"], fingerprint(step["program"])) == (g, s, h), "edit path")
        last = ancestor
        ancestor = step["program"]
    check(
        material(ancestor) == material(c["program"])
        and material(last if path else ancestor) == material(c["prior"]),
        "path endpoint",
    )


def review(w, result, pairs, priorities, seed):
    record = audit(w, result, pairs, priorities)
    log = bytes.fromhex(result["history"])
    costs = bytes.fromhex(result["ledger"])
    mask = (w["schedule"][0] == "W") + 2 * (w["schedule"][1] == "W")
    binding = [result["digest"], sha(costs), mask, w["id"], w["target"], seed, 16]
    if "tournament" in w:
        binding.append(w["tournament"])
    check(
        len(costs) == 16 * LEDGER and sha(canonical(binding)) == result["checkpoint"],
        "cost checkpoint",
    )
    main = family = exact = {63} if "marked" in w else set()
    per = []
    executions = []
    births = []
    for g in range(16):
        bank = rows(log, g)
        ledger = ledger_rows(costs, g)
        mode = schedule(w, g)
        full = primitive = work = bill = 0
        for r, line in zip(bank, ledger, strict=True):
            x, y, p, a, n, f, m = reconcile(line[:12])
            check(
                (x, y) == r[8:10] and (p, a, n, f if mode == "F" else m) == r[2:6],
                "expense reconstruction",
            )
            full += f
            primitive += m
            work += x
            bill += y
        if g == 0:
            record["opening"] = dict(
                elite=bank[0][10],
                resident=list(bank[0][2:10]),
                founder=list(bank[63][2:10]),
                parents=[r[10] for r in bank],
            )
        per.append(
            dict(
                main=len(main),
                family=len(family),
                full=full,
                primitive=primitive,
                work=work,
                bill=bill,
                comparison=full if mode == "F" else primitive,
            )
        )
        # Align execution before looking at offspring. No expense or edge fields here.
        executions.append([(r[0], r[7], line[:13]) for r, line in zip(bank, ledger)])
        if g < 15:
            births.append([(r[1], r[10:]) for r in bank])
            for label, live in (
                ("exact_attempts", exact),
                ("main_attempts", main),
                ("family_attempts", family),
            ):
                per[-1][label] = sum(r[10] in live for r in bank[1:])
            main = continuity(main, bank)
            exact = {s for s, r in enumerate(bank) if r[10] in exact and r[13] & 32}
            family = {s for s, r in enumerate(bank) if r[10] in family}
            check(all(ledger[s][13] for s in main), "main changed")
        check(
            exact <= main <= family
            and sum(1 << s for s in main) == unpack_from("<Q", costs, (g + 1) * LEDGER - 8)[0],
            "main mask",
        )
    check(sum(x["exact_attempts"] for x in per[1:15]) == record["counts"][0], "primary")
    for kind, choice in record["choices"].items():
        trace_choice(w, result, kind, choice, log)
    del record["neutral"]
    record["per_generation"] = per
    return record, (executions, births)


def matched(histories):
    for a, b in combinations(SCHEDULES, 2):
        (ea, ba), (eb, bb) = histories[a], histories[b]
        for g in range(16):
            check(ea[g] == eb[g], "execution diverged before decisions")
            if g == 15:
                break
            same = all(x[1][0] == y[1][0] for x, y in zip(ba[g], bb[g]))
            if not same:
                check(a[int(g > 0)] != b[int(g > 0)], "different parent under identical rank")
                break
            # Tie flags may differ even when a comparison selects the same parent.
            for (h, r), (k, t) in zip(ba[g], bb[g]):
                check(
                    h == k and r[:3] == t[:3] and r[4:] == t[4:] and (r[3] ^ t[3]) in (0, 1),
                    "mutation mismatch",
                )
    for a, b in (("FF", "FW"), ("WF", "WW")):
        check(histories[a][1][0] == histories[b][1][0], "opening births")
    for a, b in (("FF", "WF"), ("FW", "WW")):
        x, y = histories[a][1], histories[b][1]
        if [r[1][0] for r in x[0]] == [r[1][0] for r in y[0]]:
            check(x[1:] == y[1:], "persistent divergence after coincident opening")


def check_block(seed, block, bank, results):
    pairs = contestants(seed, block)
    priorities = []
    for g in range(16):
        rng = Stream(seed, block, g, 0, 8)
        order = rng.shuffled(range(64))
        priorities.append(([order.index(s) for s in range(64)], rng.draw))
    data, group = {}, {}
    for key, w, r in zip(CELLS, worlds(bank, seed, block), results, strict=True):
        name = "/".join(key)
        data[name], group[key[-1]] = review(w, r, pairs, priorities, seed)
        if len(group) == 4:
            matched(group)
            group = {}
    return data
