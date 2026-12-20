"""Checkpoint 23 — Algorithm Discovery. Paired search panels and isolated evaluation cases."""

from contextlib import closing
from functools import lru_cache
from itertools import combinations, permutations
from math import ceil

import channel_memory as cm
from checkpoint5_summary import GIB, check, read
from dictionary_cases import Stream
from dictionary_engine import ROOT
from engine_pool import bounded_map

TITLE = "Checkpoint 23 — Algorithm Discovery"
TRACK = "Algorithm Discovery"
RECIPE = ROOT / "configs/discovery/zero-write-v1.json"
KEY = "191d9bc148264f00d27e5f3a5213c679cc9b3a8c3b6ca20f329f640092f54863"
VECTOR_KEY = "8f7c5bf8b78cb9094ce7be5488a94ab0a94e4ff8d2064fe0075579684f2abb70"
DESIGN = read(RECIPE)
VECTORS = ROOT / DESIGN["fixture"]
check(cm.key(DESIGN) == KEY and cm.key(read(VECTORS)) == VECTOR_KEY, "changed zero-write protocol")
ARMS = DESIGN["arms"]
SEEDS = DESIGN["seeds"]
TASK = DESIGN["task"]
SCHEDULE = DESIGN["schedule"]
COUNTS = DESIGN["assessment"]["traces_per_version"]
CLASSES = TASK["semantic_read_classes"]
SIZES = TASK["first_payload_partition_sizes"]
FRAMES = TASK["replacement_frame_zero_based"]


def projection(report, reserve, design=DESIGN):
    """Scale windows by exposure, endpoint checks by islands. Keep engineering setup as margin."""
    check(report["study"]["engineering"], "projection requires engineering data")
    p = report["phases"]
    factor = (
        design["checks"]["island_rounds"] / report["study"]["search"]["totals"]["island_rounds"]
    )
    scaled = {
        k: ceil(p[k]["wall_s"] * factor)
        for k in ("resolve", "search", "screen", "verify", "reduction")
    }
    endpoint = ceil(p["confirmation"]["wall_s"] * design["pairs"] / report["study"]["pairs"])
    fixed = ceil(report["profile"]["setup_s"] + p["controls"]["wall_s"]) + reserve
    # Includes a full shutdown reserve. Model four leads per island and slower deep windows.
    size = ceil(report["store_bytes"] * factor)
    return dict(
        scaled_s=scaled,
        endpoints_s=endpoint,
        fixed_s=fixed,
        reserve_s=reserve,
        typical_s=fixed + sum(scaled.values()) + endpoint,
        conservative_s=fixed + ceil(1.75 * sum(scaled.values())) + 4 * endpoint,
        store_bytes=size,
        disk_with_margin_bytes=2 * size + 2 * GIB,
    )


def oracle(ports):
    """Presence comes from membership. A zero payload never denotes a read by itself."""
    memory, answers, labels = {}, [], []
    for op, k, v, p in ports:
        check(op in (0, 1) and 0 <= k < 16 and p in (1, 64) and 0 <= v <= 65535, "port")
        if op:
            memory[k] = v
            answers.append(None)
        else:
            check(v == 0, "read payload")
            labels.append(2 if k not in memory else int(memory[k] == 0))
            answers.append(memory.get(k, 0))
    return answers, labels


def stream(engineering, pool, task=0, ordinal=0, *, seeds=SEEDS):
    # Partition, assessment and diagnostics share only the engineering key in fixtures.
    rep = 1 + list(seeds).index(pool) if engineering else 0
    seed = seeds["engineering" if engineering else pool]
    return Stream(seed, rep, task, ordinal, 6)


def partition(engineering, seeds=SEEDS):
    return _partition(*stream(engineering, "partition", seeds=seeds).key)


@lru_cache(maxsize=4)
def _partition(*coordinates):
    deck = Stream(*coordinates).shuffled(range(1, 65536))
    splits = {}
    pos = 0
    for name, n in SIZES.items():
        splits[name] = tuple(v for v in deck[pos : pos + n] if v != 41)
        pos += n
    check(pos == 65535 and sum(map(len, splits.values())) == 65534, "payload partition")
    return splits


def values(rng, xs, task):
    out = [xs[rng.uniform(len(xs))]]
    while len(out) < (2 if task == "B" else 3):
        v = 1 + rng.uniform(65535)
        if v not in out:
            out.append(v)
    return out


def modify(trace, frame, op=1):
    ports = trace["ports"].copy()
    ports[frame] = [op, ports[frame][1], 0, ports[frame][3]]
    return dict(ports=ports, answers=oracle(ports)[0], wallet=trace["wallet"])


def replacement(trace, name):
    f = FRAMES[name]
    check(trace["ports"][f][0] == 1 and trace["ports"][f][2], "replacement position")
    return modify(trace, f)


def panels(seed, pair, g):
    check(
        seed in (SEEDS["engineering"], SEEDS["search"]) and 0 <= pair < 256 and 0 <= g < 4096,
        "training coordinates",
    )
    xs = partition(seed == SEEDS["engineering"])["search"]
    return draw_panels(seed, pair, g, xs)


def draw_panels(seed, pair, g, xs):
    ordinary, zero = [], []
    for c in range(6):
        rotation = (c + g + pair) % 6
        for row, name in enumerate(SCHEDULE["cell_rows_by_rotation"][rotation]):
            rng = Stream(seed, pair, g, 2 * c + row, 2)
            a = rng.uniform(4)
            b = [x for x in range(4) if x != a][rng.uniform(3)] if name == "C" else None
            v = values(rng, xs, name[0])
            bits = int(name == "B2")
            if name == "C":
                bits = 4 * rng.uniform(2) + 2 * rng.uniform(2) + rng.uniform(2)
            t = cm.example(name[0], c, a, b, v, bits)
            ordinary.append(t)
            zero.append(
                replacement(t, name)
                if SCHEDULE["zero_arm_replacement_row_by_rotation"][rotation] == row
                else t
            )
    return ordinary, zero


def panel(seed, pair, arm, g):
    return panels(seed, pair, g)[arm]


def templates(pool, task):
    if pool == "transfer":
        channels = TASK["transfer_channels"]
        if task == "C":
            for i, (a, b) in enumerate(permutations(channels, 2)):
                for bits in range(8):
                    yield (8 * i + bits) % 6, a, b, bits
        else:
            for i in range(48):
                yield (i + i // 12) % 6, channels[i % 12], None, (i // 12) % 2 if task == "B" else 0
        return
    for c, pair in enumerate(combinations(TASK["channels"], 2)):
        for j in range(COUNTS[pool][task] // 6):
            if task == "C":
                reverse = j % 2 if pool == "screen" else (j // 8) % 2
                a, b = pair[::-1] if reverse else pair
                yield c, a, b, j % 8
            else:
                yield c, j % 4, None, (j // 4) % 2 if task == "B" else 0


def diagnostics(engineering, xs, seeds=SEEDS):
    twins, memory = {}, {}
    used = set()
    rejected = 0
    for task in "BC":
        n = DESIGN["assessment"]["operation_twins_per_task"][task]
        histories = twins[task] = []
        for i in range(n):
            rng = stream(engineering, "diagnostic", cm.TASKS.index(task), i, seeds=seeds)
            v = values(rng, xs, task)
            base = cm.example(task, 5, i, (i + 1) % 16, v, int(task == "C"))
            f = FRAMES["B1" if task == "B" else "C"]
            zero, twin = modify(base, f), modify(base, f, 0)
            for case in (zero, twin):
                h = cm.history(case)
                check(h not in used, "duplicate diagnostic")
                used.add(h)
            histories.extend((zero, twin))
        first = histories[1]
        rng = stream(engineering, "diagnostic", cm.TASKS.index(task), n, seeds=seeds)
        while True:
            x = xs[rng.uniform(len(xs))]
            f = 1 if task == "B" else 0
            ports = [p[:] for p in first["ports"]]
            ports[f][2] = x
            other = dict(ports=ports, answers=oracle(ports)[0], wallet=first["wallet"])
            h = cm.history(other)
            if h not in used and (task == "B" or x != ports[2][2]):
                used.add(h)
                memory[task] = [first, other]
                break
            rejected += 1
    return dict(twins=twins, memory=memory), rejected


def assessment(engineering, seeds=SEEDS):
    xs = partition(engineering, seeds)
    pools, rejected = {}, {}
    for pool in COUNTS:
        cases = pools[pool] = {}
        used = set()
        rejected[pool] = 0
        for t, task in enumerate(cm.TASKS):
            ordinary, zero = [], []
            for i, (c, a, b, bits) in enumerate(templates(pool, task)):
                rng = stream(engineering, pool, t, i, seeds=seeds)
                while True:
                    base = cm.example(task, c, a, b, values(rng, xs[pool], task), bits)
                    changed = replacement(base, f"B{bits + 1}" if task == "B" else task)
                    keys = {cm.history(base), cm.history(changed)}
                    check(len(keys) == 2, "unchanged template")
                    if keys.isdisjoint(used):
                        used.update(keys)
                        break
                    rejected[pool] += 1
                ordinary.append(base)
                zero.append(changed)
            check(len(ordinary) == COUNTS[pool][task], "assessment coverage")
            cases[task], cases["zero_" + task] = ordinary, zero
    pools["diagnostic"], rejected["diagnostic"] = diagnostics(engineering, xs["diagnostic"], seeds)
    return pools, rejected


def segment(args):
    seed, pair, start, stop = args
    hashes = [bytearray(), bytearray()]
    for g in range(start, stop, 16):
        pair_panels = [panels(seed, pair, g + j) for j in range(16)]
        for arm in range(2):
            hashes[arm].extend(cm.panel_hash(p[arm] for p in pair_panels))
    return pair, stop, hashes


def resolve(engineering, pairs, rounds, progress, *, workers=1, study=None):
    design = DESIGN if study is None else study.DESIGN
    check(
        0 < pairs <= design["pairs"]
        and 0 < rounds <= 4096
        and rounds % 64 == 0
        and (engineering or (pairs, rounds) == (design["pairs"], SCHEDULE["last_bank"])),
        "discovery geometry",
    )
    seeds = design["seeds"]
    seed = seeds["engineering" if engineering else "search"]
    protocol = study if study is not None and hasattr(study, "assessment") else None
    parts = protocol.partition(engineering) if protocol else partition(engineering, seeds)
    seals = {str(i): "" for i in range(2 * pairs)}
    jobs = ((seed, i, g, min(g + 256, rounds)) for i in range(pairs) for g in range(0, rounds, 256))
    progress("schedules", 0, 2 * pairs * rounds)
    generate = segment if study is None else study.segment
    with closing(bounded_map(generate, jobs, workers)) as results:
        for pair, stop, hashes in results:
            for arm, h in enumerate(hashes):
                seals[str(2 * pair + arm)] += h.hex()
            progress("schedules", 2 * (pair * rounds + stop), 2 * pairs * rounds)
    if protocol:
        pools, rejections = protocol.assessment(engineering)
    else:
        pools, rejections = assessment(engineering, seeds)
    if study is not None and hasattr(study, "boundary"):
        pools["diagnostic"]["boundary"] = study.boundary()
    pins = dict(
        title=TITLE if study is None else study.TITLE,
        track=TRACK,
        design=KEY if study is None else study.KEY,
        vectors=protocol.VECTOR_KEY if protocol else VECTOR_KEY,
        channel_version=protocol.VERSION if protocol else 2,
        engineering=engineering,
        pairs=pairs,
        rounds=rounds,
        seed=seed,
        schedules=cm.key(seals),
        partitions={k: cm.key(v) for k, v in parts.items()},
        pools={k: cm.key(v) for k, v in pools.items()},
        rejected_bundles=rejections,
    )
    return pins, seals, pools
