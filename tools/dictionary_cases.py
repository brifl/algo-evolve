"""Deterministic exogenous panels for dictionary-pilot-v1. No candidate code."""

from checkpoint5_summary import canonical, check, sha

VERSION = "dictionary-panels/1"
LOADS = [1, 2, 4, 5, 7]
STAGES = [1] * 8 + [2, 2, 1, 2] * 2 + [4, 2, 4, 1] * 4
WALLETS = [475, 1230, 5120]
PRICES = [1, 64]


def philox(seed, counter):
    a, b, c, d = counter
    mask = 2**32 - 1
    k, high = seed & mask, seed >> 32
    for _ in range(10):
        x, y = 0xD2511F53 * a, 0xCD9E8D57 * c
        a, b, c, d = (y >> 32) ^ b ^ k, y & mask, (x >> 32) ^ d ^ high, x & mask
        k, high = (k + 0x9E3779B9) & mask, (high + 0xBB67AE85) & mask
    return a, b, c, d


class Stream:
    def __init__(self, seed, rep, gen, entity, domain=2):
        self.key = [seed, rep, gen, entity, domain]
        self.draw = 0
        self.rejected = []

    def uniform(self, n):
        check(0 < n <= 2**32, "bad range")
        seed, r, g, e, d = self.key
        while self.draw < 2**26:
            index = self.draw
            self.draw += 1
            if index % 4 == 0:
                self.block = philox(seed, (r, g, e, d * 2**24 + index // 4))
            word = self.block[index % 4]
            if word < 2**32 // n * n:
                return word % n
            self.rejected.append([index, word, "range"])
        raise ValueError("Philox stream exhausted")

    def fresh(self, exclude=()):
        while True:
            x = self.uniform(65536)
            if x not in exclude:
                return x
            self.rejected.append([self.draw - 1, x, "duplicate"])

    def distinct(self, n, initial=()):
        result = list(initial)
        while len(result) < n:
            result.append(self.fresh(result))
        return result

    def shuffled(self, x):
        x = list(x)
        for i in range(len(x) - 1, 0, -1):
            j = self.uniform(i + 1)
            x[i], x[j] = x[j], x[i]
        return x

    def record(self):
        return dict(key=self.key, draws=self.draw, rejected=self.rejected)


def trace(ops, price=1, wallet=5120, **meta):
    """Only ports enter VM frames. Build the independent answer key by execution."""
    live = {}
    ports = []
    answers = []
    peak = 0
    for op, k, v in ops:
        ports.append([op, k, v, price])
        answers.append(live.get(k, -1) + 1 if op == 0 else None)
        if op == 1:
            live[k] = v
        elif op == 2:
            live.pop(k, None)
        peak = max(peak, len(live))
    check(peak <= 7, "dictionary overflow")
    return dict(ports=ports, answers=answers, wallet=wallet, load=peak, **meta)


def balanced(c, n):
    answers = [x for x in c["answers"] if x is not None]
    check(len(answers) == 2 * n and answers.count(0) == n, "unbalanced GET panel")
    return c


def training(seed, rep, gen, load):
    r = Stream(seed, rep, gen, 0)
    keys = r.distinct(load + 2 + (load == 4))
    live = keys[:load]
    values = [r.fresh() for _ in live]
    ops = [[1, k, v] for k, v in zip(live, values, strict=True)]
    absent = keys[-2:]
    if load == 1:
        ops.append([2, absent[1], 0])
    else:
        ops.append([1, live[0], r.fresh([values[0]])])
    if load == 4:
        deleted = live.pop(1)
        ops.extend([[2, deleted, 0], [1, keys[4], r.fresh()]])
        live.append(keys[4])
        absent = [deleted, keys[-2]]
    first = live.pop(r.uniform(load))
    second = live[r.uniform(len(live))] if live else first
    order = r.shuffled(range(4))
    panel = []
    for pattern, k in (("hot", first), ("uniform", second)):
        if pattern == "uniform" and load == 1:
            order = r.shuffled(range(4))
        reads = [first, k, *absent]
        history = ops + [[0, reads[j], 0] for j in order]
        for price in PRICES:
            for wallet in WALLETS:
                panel.append(balanced(trace(history, price, wallet, pattern=pattern), 2))
    return dict(stream=r.record(), cases=panel)


def diagnostic(seed, rep):
    r = Stream(seed, rep, 0, 12)
    a, b, c, d, x, y = r.distinct(6)
    u, v, j, k = r.distinct(4)
    suffix = [[1, c, j], [1, d, k]] + [[0, t, 0] for t in r.shuffled([b, a, x, y])]
    cases = []
    for keys, values in ((False, False), (True, False), (False, True), (True, True)):
        ops = [[1, b if keys else a, v if values else u], [1, a if keys else b, u if values else v]]
        cases.append(balanced(trace(ops + suffix), 2))
    return dict(stream=r.record(), cases=cases)


def transfer_case(seed, rep, load_index, index, domain):
    """The caller unlocks domain 6 only after both winner lists are sealed."""
    load = LOADS[load_index]
    r = Stream(seed, rep, 0, 64 * load_index + index, domain)
    edge = (0, 65535) if index == 0 else (65535, 0) if index == 1 else ()
    keys = r.distinct(load + 5, edge)
    live = keys[:load]
    ops = [[1, key, r.fresh()] for key in live]
    ops.extend([[2, live.pop(0), 0], [1, keys[load], r.fresh()]])
    live.append(keys[load])
    hot = live[r.uniform(load)]
    while len(ops) < 9:
        ops.append([1, live[r.uniform(load)], r.fresh()])
    if edge:
        hot = keys[load]
        ops[-1] = [1, hot, edge[0]]

    def reads(hot, deleted, missing):
        return [[0, k, 0] for k in r.shuffled([hot, hot, deleted, missing])]

    ops += reads(hot, keys[0], keys[-1])
    # Make a hole, refill it, and change the hot key after the first GET block.
    deleted = live.pop(live.index(hot) if load == 1 else (live.index(hot) + 1) % load)
    new = keys[load + 1]
    ops.extend([[2, deleted, 0], [1, new, r.fresh()]])
    live.append(new)
    for i in range(4):
        ops.append([1, live[r.uniform(load)], r.fresh()])
    ops.append([1, new, edge[1] if edge else r.fresh()])
    ops += reads(new, deleted, keys[-2])
    c = balanced(trace(ops, stream=r.record()), 4)
    check(c["load"] == load and len(ops) == 24, "transfer geometry")
    return c


def panel_id(panel):
    return sha(canonical(panel))
