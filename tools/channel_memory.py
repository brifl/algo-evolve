"""Checkpoint 20 — Algorithm Discovery. Pure panels and disjoint assessment bundles."""

from collections import Counter
from contextlib import closing
from hashlib import sha256
from itertools import combinations, permutations, product
from struct import pack

from checkpoint5_summary import canonical, check, read, sha
from dictionary_cases import Stream
from dictionary_engine import ROOT
from engine_pool import bounded_map

TITLE = "Checkpoint 20 — Algorithm Discovery"
TRACK = "Algorithm Discovery"
RECIPE = ROOT / "configs/discovery/channel-memory-v1.json"
VECTORS = ROOT / "docs/fixtures/channel-memory-v1.json"
KEY = "37889b63add8b7c4b3a6612af63a4d49d8dfae95aae95c1d418332be967122eb"
VECTOR_KEY = "fbfd7e2a6322c08309da0932641be8e65956365cabe4e8445362b090f0daf35a"
ARMS = ("Progressive", "Mixed")
CELLS = list(product((1, 64), (475, 1230, 5120)))
TASKS = "ABC"
POOLS = ("screen", "confirmation", "transfer", "diagnostic")


def key(value):
    return sha(canonical(value))


def recipe():
    r = read(RECIPE)
    check(
        key(r) == KEY and key(read(VECTORS)) == VECTOR_KEY,
        "unrecognized channel protocol or vectors",
    )
    return r


DESIGN = recipe()
SCHEDULE = DESIGN["schedule"]


def oracle(ports):
    words = {}
    answers = []
    for op, k, v, p in ports:
        check(
            op in (0, 1)
            and 0 <= k < 16
            and p in (1, 64)
            and 0 <= v <= 65535
            and (v > 0) == bool(op),
            "channel input",
        )
        if op:
            words[k] = v
        answers.append(None if op else words.get(k, 0))
    return answers


def example(task, cell, a, b, values, bits):
    price, wallet = CELLS[cell]
    x, y = values[:2]
    if task == "A":
        ops = [(a, 0), (a, x), (a, 0), (a, y), (a, 0), (a, values[2]), (a, 0)]
        expected = [0, *values]
    elif task == "B":
        r = 1 + bits
        ops = [(a, 0), (a, x)] + [(a, 0)] * r + [(a, y)] + [(a, 0)] * (3 - r)
        expected = [0] + [x] * r + [y] * (3 - r)
    else:
        check(task == "C" and a != b, "interleave channels")
        z = values[2]
        k, u, order = bits >> 2, (bits >> 1) & 1, bits & 1
        channels = [a, b]
        ops = [
            (a, x),
            (b, 0),
            (b, y),
            (channels[k], 0),
            (channels[u], z),
            (channels[order], 0),
            (channels[1 - order], 0),
        ]
        last = [x, y]
        last[u] = z
        expected = [0, values[k], last[order], last[1 - order]]
    ports = [[int(v != 0), ch, v, price] for ch, v in ops]
    answers = oracle(ports)
    check(
        [a for a in answers if a is not None] == expected and len(set(values)) == len(values),
        "answer mismatch",
    )
    return dict(ports=ports, answers=answers, wallet=wallet)


def payloads(stream, n):
    out = []
    while len(out) < n:
        x = 1 + stream.uniform(65535)
        if x not in out:
            out.append(x)
    return out


def training(seed, pair, j, cell, identity):
    i = SCHEDULE["identity_order"].index(identity)
    stream = Stream(seed, pair, j, 9 * cell + i, 2)
    task = identity[0]
    a = stream.uniform(4)
    b = [k for k in range(4) if k != a][stream.uniform(3)] if task == "C" else None
    v = payloads(stream, 2 if task == "B" else 3)
    bits = 0
    for _ in range({"A": 0, "B": 1, "C": 3}[task]):
        bits = 2 * bits + stream.uniform(2)
    return example(task, cell, a, b, v, bits)


def assignment(pair, arm, g, cell):
    e, j = divmod(g, 1024)
    return SCHEDULE["cell_pairs_by_h_then_epoch"][ARMS[arm]][(cell + j + pair) % 3][e]


def panel(seed, pair, arm, g):
    return [
        training(seed, pair, g % 1024, c, name)
        for c in range(6)
        for name in assignment(pair, arm, g, c)
    ]


def history(trace):
    return b"".join(pack("<BBH", op, k, v) for op, k, v, _ in trace["ports"])


def panel_hash(panels):
    # Prices and wallets are fixed by position and also included. Answers follow the raw oracle.
    h = sha256()
    for p in panels:
        for t in p:
            h.update(pack("<HB", t["wallet"], t["ports"][0][3]))
            h.update(history(t))
    return h.digest()


def balance():
    for h in range(3):
        for a in range(2):
            x = [assignment(h, a, 1024 * e, 0) for e in range(4)]
            check(sorted(sum(x[:3], [])) == SCHEDULE["identity_order"][:6], "unequal exposure")
            check(x[3] == assignment(h, 1 - a, 3072, 0), "different final epoch")
            for e in range(4):
                count = Counter(n[0] for c in range(6) for n in assignment(h, a, 1024 * e, c))
                check([count[k] for k in TASKS] == SCHEDULE[ARMS[a]][e], "task counts")


def bundles(pool, t, c, channels):
    # One stream per indivisible matched bundle. Advance only that stream on collision.
    task = TASKS[t]
    if pool == "diagnostic":
        yield [(2, 0, 2 if task == "C" else 1, 0), (2, 0, 2 if task == "C" else 1, 2)]
        return
    confirm = pool == "confirmation"
    pairs = list(permutations(channels, 2))
    for i in range(8 if task == "C" or not confirm else 16):
        if task == "C":
            a, b = (
                list(combinations(channels, 2))[c] if confirm else pairs[(8 * c + i) % len(pairs)]
            )
            yield [
                (x, y, i, swap)
                for x, y in ([(a, b), (b, a)] if confirm else [(a, b)])
                for swap in range(2 if confirm else 1)
            ]
        else:
            a = channels[(i + 8 * c) % len(channels)]
            bits = ((i + 8 * c) // len(channels)) % 2 if task == "B" else 0
            yield [(a, None, bits, swap) for swap in range(2 if confirm else 1)]


def assessment(engineering, used):
    result = {}
    rejects = 0
    for index, pool in enumerate(POOLS):
        seed = DESIGN["seeds"][
            "engineering" if engineering else ("confirmation" if index == 3 else pool)
        ]
        channels = DESIGN["task"]["transfer_channels" if pool == "transfer" else "channels"]
        tasks = result[pool] = {}
        for t, task in enumerate(TASKS):
            traces = tasks[task] = []
            for c in [5] if pool == "diagnostic" else range(6):
                for i, group in enumerate(bundles(pool, t, c, channels)):
                    stream = Stream(seed, 100 + index, 6 * t + c, i, 6)
                    while True:
                        v = payloads(stream, (2 if task == "B" else 3) + (pool == "diagnostic"))
                        group_traces = []
                        for a, b, bits, swap in group:
                            values = v[: 2 if task == "B" else 3]
                            if swap == 1:
                                values[:2] = values[1::-1]
                            if swap == 2:
                                values[0] = v[-1]
                            group_traces.append(example(task, c, a, b, values, bits))
                        keys = {history(x) for x in group_traces}
                        check(len(keys) == len(group), "duplicate in bundle")
                        if keys.isdisjoint(used):
                            used.update(keys)
                            traces.extend(group_traces)
                            break
                        rejects += 1
            check(
                len(traces) == DESIGN["assessment"]["traces_per_task"].get(pool, 2), "pool length"
            )
    return result, rejects


def training_segment(segment):
    seed, island, start, stop = segment
    pair, arm = divmod(island, 2)
    hashes = bytearray()
    histories = []
    for g in range(start, stop, 16):
        p = [panel(seed, pair, arm, g + i) for i in range(16)]
        hashes.extend(panel_hash(p))
        histories.extend(history(t) for row in p for t in row)
    return island, stop, hashes, histories


def resolve(engineering, pairs, rounds, progress, *, workers=1):
    """Pin each 16-row window before founders are scored. No outcome enters this pass."""
    balance()
    check(
        rounds % 64 == 0
        and 0 < rounds <= 4096
        and 0 < pairs <= 64
        and (engineering or (pairs, rounds) == (64, 4096)),
        "discovery geometry",
    )
    seed = DESIGN["seeds"]["engineering" if engineering else "search"]
    used = set()
    segments = (
        (seed, i, g, min(g + 256, rounds)) for i in range(2 * pairs) for g in range(0, rounds, 256)
    )
    seals = {str(i): "" for i in range(2 * pairs)}
    progress("schedules", 0, 2 * pairs * rounds)
    with closing(bounded_map(training_segment, segments, workers)) as results:
        for i, stop, hashes, histories in results:
            seals[str(i)] += hashes.hex()
            used.update(histories)
            progress("schedules", i * rounds + stop, 2 * pairs * rounds)
    # Only the coordinator draws assessment bundles, after the global union.
    unique = len(used)
    pools, rejections = assessment(engineering, used)
    pins = dict(
        title=TITLE,
        track=TRACK,
        design=KEY,
        vectors=VECTOR_KEY,
        engineering=engineering,
        pairs=pairs,
        rounds=rounds,
        seed=seed,
        schedules=key(seals),
        unique_training_histories=unique,
        pools={p: key(v) for p, v in pools.items()},
        rejected_bundles=rejections,
    )
    return pins, seals, pools
