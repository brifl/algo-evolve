"""Matched opportunity protocol and independent reader of fixed-width receipts."""

from itertools import product
from struct import Struct, unpack

from checkpoint5_summary import check, read, sha
from checkpoint10 import LOCK
from dictionary_cases import PRICES, WALLETS, Stream, trace
from replacement_plan import encoded, material
from replacement_review import variants

ENGINEERING, MEASURED, BOOT = 110001, 110003, 110005
READERS = ("14", "56")
BANKS = ("start", "input_only", "consumer_only")
TIMES = ("late", "early")
ARMS = ("P", "neutral")
CELLS = list(product(READERS, BANKS, TIMES, ARMS))
ODDS = {
    ("14", "consumer_only"): ("3/3351040", "3/215600"),
    ("14", "input_only"): ("3/209440", "3/3449600"),
    ("56", "consumer_only"): ("1/365904", "1/68992"),
    ("56", "input_only"): ("1/66528", "1/396704"),
}
ROW, STATE = Struct("<QQ26I"), Struct("<QQ6I")
TURN = 64 * ROW.size + STATE.size
# Raw receipt fields are present hits, absent hits and completed traces.
PERFECT_SERVICE = (24, 24, 12)


def fingerprint(p):
    h = 14695981039346656037
    for rows in [p["main"]] + [p["definitions"].get(str(i), []) for i in range(8)]:
        h = ((h ^ len(rows)) * 1099511628211) % 2**64
        for row in rows:
            for w in unpack("<II", encoded(tuple(row))):
                h = ((h ^ w) * 1099511628211) % 2**64
    return h


def founders():
    bank = variants(read(LOCK))
    check(
        tuple(bank["56/consumer_only"]["main"][10]) == ("JNZ", 6, 15)
        and tuple(bank["56/pair"]["main"][11]) == ("JNZ", 6, 16),
        "reverse jump",
    )
    return bank


def roles(seed, block, g):
    rng = Stream(seed, block, g, 0)
    # Half ordinary. Rotate both endpoints through every role across blocks.
    i = (g + block) % 16
    if i < 8:
        return rng.distinct(4) + rng.distinct(2)
    keys = rng.distinct(4, [0, 65535] if i < 12 else [65535, 0])
    j = i % 4
    values = [0, 65535] if i % 2 else [65535, 0]
    return keys[j:] + keys[:j] + values


def panel(seed, block, g, early):
    a, b, x, y, u, v = roles(seed, block, g)
    gets = [[0, k, 0] for k in (a, x, a, y)]
    s = int(early)
    return [
        trace([[1, a, u]] + gets[:s] + [[1, key, v]] + gets[s:], price, wallet)
        for price, wallet, key in product(PRICES, WALLETS, (b, a))
    ]


def fresh(seed):
    cases = []
    for i in range(16):
        a, b, x, y, u, v = roles(seed + 1, 0, i)
        rng = Stream(seed + 1, 0, i, 1)
        p, update, other = [1, a, u], [1, a, v], [1, b, v]

        def get(k):
            return [0, k, 0]

        tail = rng.shuffled([get(a), get(x), get(a), get(y)])
        early = [get(a)] + rng.shuffled([get(x), get(a), get(y)])
        for label, ops in (
            ("late_keep", [p, other] + tail),
            ("late_update", [p, update] + tail),
            ("early_keep", [p, early[0], other] + early[1:]),
            ("early_update", [p, early[0], update] + early[1:]),
            ("repeated", [p, other, update, get(a), p, update] + tail),
            ("ordinary", [p] + tail),
            ("delete", [p, [2, a, 0]] + tail),
            ("second", [p, other, get(b), get(x), get(a), get(y)]),
        ):
            cases.append(trace(ops, PRICES[i % 2], WALLETS[(i // 2) % 3], group=label, id=i))
    return cases


def worlds(bank, seed, block):
    panels = {t: [panel(seed, block, g, t == "early") for g in range(16)] for t in TIMES}
    for reader, name, timing, arm in CELLS:
        target = bank[reader + "/pair"]
        w = dict(
            id=block,
            start=bank[reader + "/start"],
            neutral=arm == "neutral",
            panels=panels[timing],
            target=fingerprint(target),
            target_sha256=sha(material(target)),
        )
        if name != "start":
            w["marked"] = bank[reader + "/" + name]
        yield w


def rank(r):
    p, a, complete, expense, size, priority = r[2:8]
    m = min(p, a)
    return -m, -(p + a), -complete, expense if m else 0, size if m else 0, priority


def inherit(mark, family, counts, events, g, edges):
    next_mark, next_family = set(), set()
    for s, (parent, same, hit) in enumerate(edges):
        if parent in family:
            next_family.add(s)
        if parent in mark and same:
            next_mark.add(s)
        direct = s != 0 and parent in mark
        if direct:
            counts[0] += g > 0
            counts[1] += counts[2] == 0
        if hit and not same:
            counts[2 if direct else 3] += 1
            events.append([g, s, "direct" if direct else "other"])
    return next_mark, next_family


def rows(log, g):
    return list(ROW.iter_unpack(memoryview(log)[g * TURN : g * TURN + 64 * ROW.size]))


def audit(w, result, pairs, priorities=None):
    width = w.get("tournament")
    check(width in (None, 2, 4), "tournament width")
    log = bytes.fromhex(result["history"])
    check(len(log) == 16 * TURN and sha(log) == result["digest"], "contest archive")
    initial = [fingerprint(w["start"])] * 64
    mark = {63} if "marked" in w else set()
    family = mark.copy()
    if mark:
        initial[-1] = fingerprint(w["marked"])
    current, founders = initial, set(initial)
    counts, events, curve, changed = [0] * 4, [], [], []
    work = bill = complete = rejected = copies = 0
    neutral, first, ancestry = bytearray(), None, []
    for g in range(16):
        bank = rows(log, g)
        state = STATE.unpack_from(log, (g + 1) * TURN - STATE.size)
        curve.append(len(mark))
        changed.append(len(family - mark))
        ancestry.append(family)
        check([r[0] for r in bank] == current, "material chain")
        check(sorted(r[7] for r in bank) == list(range(64)), "priority permutation")
        if priorities:
            check(([r[7] for r in bank], state[6]) == priorities[g], "priority stream")
        ranks = list(map(rank, bank))
        best = min(range(64), key=ranks.__getitem__)
        elite = min(range(64), key=lambda s: bank[s][7]) if w["neutral"] else best
        edges = []
        for s, r in enumerate(bank):
            work += r[8]
            bill += r[9]
            complete += r[4]
            check(
                max(r[2:4]) <= 24 and r[4] <= 12 and r[8] <= r[9] <= 27300
                and (r[8] if "schedule" in w else r[9]) <= r[5] <= 27300, "score bounds"
            )
            if not first and r[2:5] == PERFECT_SERVICE and r[0] not in founders:
                first = (g, s)
            if g == 15:
                check(not r[1] and not any(r[10:]), "terminal birth")
                continue
            parent, a, b, flags = r[10:14]
            if s:
                draw = pairs[g][s - 1]
                check((a, b) == draw[:2] and r[21] == (width or 2), "matched contestants")
                expected = a if w["neutral"] or ranks[a] <= ranks[b] else b
                if width:
                    proof = draw[2] | (draw[3] << 6) | (expected << 12)
                    check(r[27] == (proof if width == 4 else 0), "extra contestants")
                    if width == 4:
                        expected = min(draw, key=ranks.__getitem__)
                rejected += r[19] > 2
                copies += r[14] == 0
            else:
                expected = elite
                check(r[14] == 7 and r[19] == 2 and r[21] == 0 and not r[27], "elite")
            check(parent == expected, "parent choice")
            same, hit = r[1] == current[parent], r[1] == w["target"]
            check(
                same == bool(flags & 32) and hit == bool(flags & 64) and (same or r[19] == 0),
                "inheritance flags",
            )
            edges.append((parent, same, hit))
            if w["neutral"]:
                off = g * TURN + s * ROW.size
                neutral.extend(log[off : off + 16] + log[off + 48 : off + ROW.size])
        if edges:
            mark, family = inherit(mark, family, counts, events, g, edges)
            current = [r[1] for r in bank]
        check(
            state[:6] == (sum(1 << i for i in mark), sum(1 << i for i in family), *counts),
            "device counters",
        )
    choices = {}
    for kind, where in (("first", first), ("final", (15, best))):
        if where is None:
            check(kind not in result, "unexpected witness")
            continue
        c = result[kind]
        g, s = where
        check(
            (c["g"], c["slot"]) == where
            and sha(material(c["program"])) == c["sha256"]
            and fingerprint(c["program"]) == rows(log, g)[s][0],
            "candidate",
        )
        prior, source = rows(log, g)[s][0], s
        for j in reversed(range(g)):
            before = rows(log, j)
            source = before[source][10]
            if before[source][0] != prior:
                prior = before[source][0]
                break
        check(fingerprint(c["prior"]) == prior, "last change reversion")
        choices[kind] = dict(
            g=g,
            slot=s,
            sha256=c["sha256"],
            supplied_line=s in ancestry[g],
            prior=sha(material(c["prior"])),
        )
    return dict(
        counts=counts,
        events=events,
        curve=curve,
        changed=changed,
        choices=choices,
        neutral=sha(neutral),
        work=work,
        bill=bill,
        complete=complete,
        rejected=rejected,
        copies=copies,
        digest=result["digest"],
    )


def contestants(seed, block):
    def pair(g, s):
        rng = Stream(seed, block, g, s, 3)
        return rng.uniform(64), rng.uniform(64)

    return [[pair(g, s) for s in range(1, 64)] for g in range(15)]


def check_block(seed, block, bank, results):
    pairs = contestants(seed, block)
    priorities = []
    for g in range(16):
        rng = Stream(seed, block, g, 0, 8)
        order = rng.shuffled(range(64))
        priorities.append(([order.index(s) for s in range(64)], rng.draw))
    data = {
        "/".join(key): audit(w, r, pairs, priorities)
        for key, w, r in zip(CELLS, worlds(bank, seed, block), results, strict=True)
    }
    for reader, name in product(READERS, BANKS):
        key = f"{reader}/{name}/"
        late, early = (data[key + t + "/neutral"] for t in TIMES)
        check(late["neutral"] == early["neutral"], "neutral divergence")
    return data
