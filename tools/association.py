"""Checkpoint 29 — Algorithm Discovery. Paired histories, private labels and held-out banks."""

from functools import lru_cache, partial
from hashlib import sha256
import json
import sys

import channel_memory as cm
from checkpoint5_summary import canonical, check, read, sha
from dictionary_cases import Stream
from dictionary_engine import ROOT
from replacement_plan import material
import zero_write as zw

TITLE = "Checkpoint 29 — Algorithm Discovery"
TRACK = zw.TRACK
VERSION = 3
KEY = "97373b8889aefe5b996d08e28656b0348cd4ed224f74bd9d8f92defdff0765f5"
VECTOR_KEY = "a28c86b60ecc70768e6f8b75698dd84aa1003fe3fa6bfe8c33d7676c055ccbd7"
SPEC = read(ROOT / "configs/discovery/association-v1.json")
VECTORS = read(ROOT / SPEC["fixture"])
check(
    cm.key(SPEC) == KEY and SPEC["extends"] == zw.KEY and cm.key(VECTORS) == VECTOR_KEY,
    "changed association protocol",
)
DESIGN = {**zw.DESIGN, **SPEC}
TASK, SCHEDULE, ARMS, SEEDS = (DESIGN[k] for k in ("task", "schedule", "arms", "seeds"))
PRIMARY, NEAR, TERMINAL = DESIGN["assessment"]["slots"]
COUNTS = DESIGN["assessment"]["traces_per_version"]
ENGINEERING_TEST = "tests/test_association.py"
GROUPED_CONFIRMATION = True
ALLOW_RESUME_EXTENSION = True
projection = partial(zw.projection, design=DESIGN)


def control(name):
    item = VECTORS["controls"][name]
    check(sha(material(item["program"])) == item["sha256"], "control identity")
    return item["program"]


def check_founders(data):
    forbidden = {material(control(k)).hex() for k in VECTORS["controls"]}
    check(forbidden.isdisjoint(json.loads(data)), "evaluator control in founder bank")


@lru_cache(maxsize=2)
def partition(engineering):
    # All nonzero operands, including *later* writes, respect the split.
    reserved = {x for pair in TASK["reserved_keys"] for x in pair} | set(TASK["reserved_values"])
    stream = zw.stream(engineering, "partition", seeds=SEEDS)
    deck = stream.shuffled(x for x in range(16, 65536) if x not in reserved)
    out = {}
    pos = 0
    for name, n in TASK["partition_sizes"].items():
        out[name] = tuple(deck[pos : pos + n])
        pos += n
    out["diagnostic"] = tuple(deck[pos:])
    check(
        len(out["diagnostic"]) > 1000
        and sum(map(len, out.values())) + len({x for x in reserved if x >= 16}) == 65520,
        "operand partitions",
    )
    return out


def oracle(ports):
    memory = {}
    answers = []
    for op, k, v, p in ports:
        check(
            op in (0, 1) and 0 <= k <= 65535 and p in (1, 64) and 0 <= v <= 65535, "external port"
        )
        if op:
            memory[k] = v
            answers.append(None)
        else:
            check(not v, "read payload")
            answers.append(memory.get(k, 0))
    check(len({row[1] for row in ports}) <= 2, "third label")
    return answers


def trace(cell, ops):
    price, wallet = cm.CELLS[cell]
    ports = [[int(v is not None), k, 0 if v is None else v, price] for k, v in ops]
    return dict(ports=ports, answers=oracle(ports), wallet=wallet)


def example(task, cell, a, b, values, bits, zero):
    # None denotes read. A literal 0 is always a write here.
    x, y = values[:2]
    if task == "F":
        reads = [(b if j == bits else a, None) for j in range(4)]
        return trace(cell, [(a, x), *reads[:2], (a, 0 if zero else y), *reads[2:]])
    # Reuse the adopted A/B/C history templates on two symbolic channels.
    t = cm.example(task, cell, 0, 1, values, bits)
    if zero:
        t = zw.replacement(t, "B" + str(bits + 1) if task == "B" else task)
    for p in t["ports"]:
        p[1] = (a, b)[p[1]]
    return t


def draw_pair(rng, domain):
    i, j = rng.uniform(len(domain)), rng.uniform(len(domain) - 1)
    return domain[i], domain[j + (j >= i)]


def values(rng, deck, n):
    result = []
    while len(result) < n:
        x = deck[rng.uniform(len(deck))]
        if x not in result:
            result.append(x)
    return result


def labels(rng, deck, reverse, training):
    domain = range(4) if training else range(4, 16)
    small, large = draw_pair(rng, domain), draw_pair(rng, deck)
    if reverse is None:
        reverse = small[0] > small[1]
    return tuple((a, b) if (a > b) == reverse else (b, a) for a, b in (small, large))


def panels(seed, pair, g):
    check(
        seed in (SEEDS["engineering"], SEEDS["search"]) and 0 <= pair < 512 and 0 <= g < 4096,
        "association coordinate",
    )
    deck = partition(seed == SEEDS["engineering"])["search"]
    block = [[], []]
    for c in range(6):
        r = (c + pair + g // 2) % 6
        for row, name in enumerate(SCHEDULE["cell_rows_by_rotation"][r]):
            rng = Stream(seed, pair, g, 2 * c + row, 2)
            f = name == "F"
            reverse = bool((g // 48 + pair + c + r) % 2) if f else None
            keys = labels(rng, deck, reverse, True)
            v = values(rng, deck, 3 if name == "A" else 2)
            bits = (g // 12 + pair + c + 2 * (r % 2)) % 4 if f else int(name == "B2")
            zero = (pair + g) % 2 and row == SCHEDULE["zero_replacement_row"][r]
            # Generate exactly one history then relabel it. Neither arm can
            # change the payload draw stream, wallet, read order or answers.
            a, b = keys[0]
            t = example(name[0], c, a, b, v, bits, zero)
            block[0].append(t)
            ports = [[op, keys[1][int(k != a)], x, p] for op, k, x, p in t["ports"]]
            block[1].append(dict(ports=ports, answers=t["answers"], wallet=t["wallet"]))
    return block


def panel(seed, pair, arm, g):
    check(arm in (0, 1), "association arm")
    return panels(seed, pair, g)[arm]


def panel_hash(panels):
    # v1/v2 history() encodes a one-byte address. Seal the entire 16-bit input.
    return sha256(canonical(panels)).digest()


def segment(args):
    seed, pair, start, stop = args
    hashes = [bytearray(), bytearray()]
    for g in range(start, stop, 16):
        block = [panels(seed, pair, j) for j in range(g, g + 16)]
        for arm in range(2):
            hashes[arm].extend(panel_hash([x[arm] for x in block]))
    return pair, stop, hashes


def diagnostics(engineering):
    decks = partition(engineering)
    out = [{k: [] for k in SPEC["assessment"]["diagnostic_pairs"]} for _ in ARMS]
    for i in range(12):
        rng = zw.stream(engineering, "diagnostic", 0, i, seeds=SEEDS)
        x, y = values(rng, decks["diagnostic"], 2)
        if i % 2 == 0:
            x = TASK["reserved_values"][(i // 2) % 4]
        keys = [(4 + i // 2, 5 + i // 2), TASK["reserved_keys"][i // 2]]
        for arm, ab in enumerate(keys):
            a, b = ab[::-1] if i % 2 else ab

            def history(write=a, query=a, value=x, replace=None):
                return trace(
                    5,
                    [(a, None), (write, value), (query, None), (a, replace), (a, None), (a, None)],
                )

            original = history()
            for label, other in (
                ("written_key", history(write=b)),
                ("query_key", history(query=b)),
                ("payload", history(value=y)),
                ("operation", history(replace=0)),
            ):
                out[arm][label].extend([original, other])
    # Replay the same material on both encodings of each query-key reversal.
    # These cross-arm faults are descriptive and never affect qualification.
    twins = [
        case for pair in zip(*(x["query_key"][1::2] for x in out), strict=True) for case in pair
    ]
    for cases in out:
        cases["fault_pairs"] = twins
    return out


def assessment(engineering):
    decks = partition(engineering)
    pools = {arm: {} for arm in ARMS}
    rejected = {}
    for pool, counts in COUNTS.items():
        used = [set(), set()]
        rejected[pool] = 0
        for j, (task, n) in enumerate(counts.items()):
            for i in range(n):
                rng = zw.stream(engineering, pool, j, i, seeds=SEEDS)
                cell = i // 8 % 6
                bits = {"A": 0, "B": i % 2, "F": i % 4, "C": i % 8}[task]
                reverse = bool((i // 4) % 2) if task != "C" else bool(i // 48 % 2)
                while True:
                    keys = labels(rng, decks[pool], reverse, False)
                    v = values(rng, decks[pool], 3 if task in "AC" else 2)
                    bundle = [
                        [example(task, cell, a, b, v, bits, z) for z in (False, True)]
                        for a, b in keys
                    ]
                    ids = [[tuple(tuple(p[:3]) for p in t["ports"]) for t in row] for row in bundle]
                    if all(used[a].isdisjoint(ids[a]) for a in range(2)):
                        break
                    rejected[pool] += 1
                for a, arm in enumerate(ARMS):
                    used[a].update(ids[a])
                    bank = pools[arm].setdefault(pool, {})
                    for k, t in zip((task, "zero_" + task), bundle[a], strict=True):
                        check(oracle(t["ports"]) == t["answers"], "assessment answer")
                        bank.setdefault(k, []).append(t)
    for arm, rows in zip(ARMS, diagnostics(engineering), strict=True):
        pools[arm]["diagnostic"] = rows
    return pools, rejected


def resolve(engineering, pairs, rounds, progress, *, workers=1):
    return zw.resolve(
        engineering, pairs, rounds, progress, workers=workers, study=sys.modules[__name__]
    )


def directed(engine):
    import association_eval

    return association_eval.directed(engine)
