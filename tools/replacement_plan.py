"""Checkpoint 10 frozen cases and edits. Nothing here schedules a VM."""

from functools import cache
from itertools import product
from struct import pack

from checkpoint5_summary import canonical, check, read, sha
from dictionary_cases import PRICES, WALLETS, Stream, trace
from dictionary_engine import ROOT
from repair_paths import layout
from repair_plan import FULL, controls, origins

PROPOSALS, TRACES, DEVELOPMENT = 670_000, 2_000_000, 1_850_000
COUNTS = {14: (70655, 246240), 56: (78949, 273504)}
FAMILIES = ("single", "pair")
DEV, FRESH = 10010, 10011
FRESH_IDS = range(128)
OPCODES = "IMM ADD MUL SLT LD ST IN OUT JNZ END CALL".split()
IMM = (0, 1, 2, 3, 0xFFFFFFFF, 0xFFFFFFFE)
REG = range(8)


def base_programs():
    pairs = origins()
    study = read(ROOT / "docs/results/checkpoint-9/study.json")
    base, ablated = {}, {}
    bank = controls()
    checks = {"zero": bank["zero"], "scan": bank["restored"]}
    for pair in pairs:
        b = pair["child"]["id"][0]
        for guard, group in ((True, base), (False, ablated)):
            p = group[b] = layout(pair, guard, FULL)[0]
            arm = "protected" if guard else "disabled"
            info = study["blocks"][str(b)][arm]["witness_steps"]["4095"]
            check(sha(material(p)) == info["sha256"], "reader material")
            checks[f"{b}/{arm}"] = p
        for mask in (4071,) if b == 14 else (1339, 3583):
            checks[f"{b}/{mask}"] = layout(pair, True, mask)[0]
    return base, ablated, checks


@cache
def encoded(row):
    op, *args = row
    k = 0
    if op in ("IMM", "IN", "JNZ"):
        k = args.pop()
    if op == "CALL":
        k = (args.pop(0) << 8) | args.pop()
    return pack("<4BI", OPCODES.index(op), *(args + [0] * (3 - len(args))), k)


def body(rows):
    return b"".join(encoded(tuple(r)) for r in rows)


@cache
def library(defs):
    return b"".join(pack("<BBH", i, len(rows), 0) + body(rows) for i, rows in defs)


def material(p):
    defs = tuple(sorted((int(k), tuple(map(tuple, v))) for k, v in p["definitions"].items()))
    return pack("<HH", len(p["main"]), len(defs)) + body(p["main"]) + library(defs)


def generated(length):
    for op, fields in zip(
        OPCODES[:-1],
        (
            (REG, IMM),
            (REG, REG, REG),
            (REG, REG, REG),
            (REG, REG, REG),
            (REG, REG),
            (REG, REG),
            (REG, range(4)),
            (REG,),
            (REG, range(length + 1)),
            (),
        ),
        strict=True,
    ):
        for args in product(*fields):
            yield (op, *args)


def reads(row):
    op = row[0]
    if op in ("ADD", "MUL", "SLT", "LD"):
        return row[2:]
    if op == "ST":
        return row[1:]
    if op in ("OUT", "JNZ"):
        return row[1:2]
    return ()


def proposals(length, family):
    if family == "single":
        for kind, delta in (("INSERT", 1), ("REPLACE", 0)):
            rows = list(generated(length + delta))
            for i, row in product(range(length + delta), rows):
                yield ((kind, i, row),)
        for i in range(length):
            yield (("DELETE", i, ()),)
    else:
        check(family == "pair", "unknown family")
        consumers = [[r for r in generated(length + 2) if d in reads(r)] for d in REG]
        for i, d, port in product(range(length + 1), REG, range(4)):
            for row in consumers[d]:
                yield (("INSERT", i, ("IN", d, port)), ("INSERT", i + 1, row))


def apply(p, edits):
    """Apply ordinary main edits in sequence. A generated target is already rebased."""
    rows = p["main"].copy()
    for kind, pos, row in edits:
        removed = int(kind != "INSERT")
        added = int(kind != "DELETE")
        check(0 <= pos <= len(rows) - removed, "edit site")
        delta = added - removed
        if delta:
            for i, old in enumerate(rows):
                if old[0] == "JNZ" and old[2] >= pos + removed:
                    rows[i] = ("JNZ", old[1], old[2] + delta)
        rows[pos : pos + removed] = [row] if added else []
        check(
            1 <= len(rows) <= 64 and all(r[0] != "JNZ" or 0 <= r[2] <= len(rows) for r in rows),
            "invalid layout",
        )
    return dict(main=rows, definitions=p["definitions"])


def gate():
    # The first two trials have the handoff's ample wallet and low price.
    return [
        trace([[1, 11, 7], [1, k, 42]] + [[0, q, 0] for q in (11, 1, 11, 55)], price, wallet)
        for price in PRICES
        for wallet in reversed(WALLETS)
        for k in (44, 11)
    ]


def roles(seed, i):
    rng = Stream(seed, 10, 0, i, domain=2)
    a, b, x, y, c = rng.distinct(
        5,
        (
            [0, 65535],
            [65535, 0],
            [1, 0, 65535],
            [65534, 65535, 0],
        )[i % 4]
        if i % 16 < 4
        else (),
    )
    u, v, w, t = rng.distinct(4)
    j = i % 16
    if j == 0:
        u = 7 if seed == DEV else max(1, u)
    if j in (1, 4):
        u = 0
    if j in (2, 5):
        u = 65535
    if j in (3, 6):
        v = 0
    if j == 7:
        v = 65535
    if j in (8, 9):
        v = u
    if j in (10, 11):
        # Put both the key and encoded value strictly between the two misses.
        a, b, c = rng.distinct(5, [0, 65535])[2:]
        x, y = 0, 65535
        u, v = rng.distinct(4, [65534, 65535])[2:]
    if j in (12, 13):
        a, b = sorted((a, b), reverse=j == 13)
    if j == 14:
        t = 65535
    if j == 15:
        w = 0
    return a, b, x, y, c, u, v, w, t


def get(*keys):
    return [[0, k, 0] for k in keys]


def cases(seed, i):
    a, b, x, y, c, u, v, w, t = roles(seed, i)
    first = [[1, a, u]]
    suffix = get(a, x, a, y)
    if i % 2:
        suffix.reverse()
    prefix = first + (get(a, x) if i % 4 < 2 else get(y, a) if i % 4 == 2 else [])
    histories = {
        "keep": prefix + [[1, b, v]],
        "update": prefix + [[1, a, v]],
        "plain": first,
        "missing": first + [[2, x, 0]],
    }
    if seed == FRESH:
        longer = first + [[1, c, w], [1, a, t], [0, a, 0], [1, a, u]]
        histories.update(long_keep=longer + [[1, b, v]], long_update=longer + [[1, a, v]])
    for price, wallet in product(PRICES, WALLETS):
        for group, ops in histories.items():
            yield trace(ops + suffix, price, wallet, group=group, id=i)
    if seed == FRESH:
        yield trace(first + [[2, a, 0]] + suffix, group="delete", id=i)
        yield trace(first + [[1, b, v]] + get(b, x, a, y), group="distractor", id=i)
        other = v if v != u else (u + 1) % 65536
        for (k, second), (m, n) in product(((a, b), (b, a)), ((u, other), (other, u))):
            yield trace([[1, k, m], [1, second, n]] + get(a, x, b, y), group="crossed", id=i)


def development():
    return gate() + [case for i in range(16) for case in cases(DEV, i)]


def identities():
    _, _, bank = base_programs()
    return dict(
        controls={k: sha(material(p)) for k, p in bank.items()},
        development=sha(canonical(development())),
    )


if __name__ == "__main__":
    print(canonical(identities()).decode())
