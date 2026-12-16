"""Frozen Checkpoint 9 inputs. No VM calls, population or transfer streams."""

from copy import deepcopy

from checkpoint5_summary import canonical, check, read, sha
from dictionary_cases import PRICES, STAGES, WALLETS, Stream, trace, training
from dictionary_engine import ROOT, cases, program
from value_pressure import OUTPUT, ROWS

MAX_STATES = 32768
MAX_TRACES = 1000000
IDS = range(96)
SEED = 9009
LABELS = "SABCDEFGHIJK"
STORE = 1
FULL = (1 << len(LABELS)) - 1
AUDIT = ROOT / "docs/results/checkpoint-8/audit.json"

# Parent row boundaries. Insert in displayed order immediately before the
# original row. @n always names a parent row, even when n moves. S is special.
INSERTS = {
    14: {
        3: [
            ["IMM", 2, 2],
            ["LD", 4, 2],
            ["SLT", 5, 4, 1],
            ["JNZ", 5, "@3"],
            ["SLT", 5, 1, 4],
            ["JNZ", 5, "@3"],
            ["LD", 7, 3],
        ],
        5: [["IN", 6, 0], ["ADD", 3, 3, 6], ["ADD", 2, 2, 0], ["ST", 2, 1]],
    },
    56: {
        3: [
            ["IN", 0, 1],
            ["IMM", 3, 1],
            ["LD", 5, 3],
            ["SLT", 6, 5, 0],
            ["JNZ", 6, "@3"],
            ["SLT", 6, 0, 5],
            ["JNZ", 6, "@3"],
            ["OUT", 4],
        ],
        5: [["IN", 6, 0], ["ADD", 7, 7, 6]],
        6: [["ST", 3, 0]],
    },
}


def origins():
    audit = read(AUDIT)
    pairs = audit["origins"]
    check([p["child"]["id"] for p in pairs] == [[14, 27, 40], [56, 5, 4]], "children")
    check([p["parent"]["id"] for p in pairs] == [[14, 26, 32], [56, 4, 51]], "parents")
    return pairs


def selection(entry):
    block, g, _ = entry["id"]
    return training(8, block, g, STAGES[g])["cases"]


def controls():
    scan = cases()["evaluator_only"]["linear_scan"]
    impaired = deepcopy(scan)
    check(impaired["main"][16] == ["OUT", 5], "linear scan")
    impaired["main"][16] = ["OUT", 2]
    return {
        "zero": program(OUTPUT),
        "reader": program(*ROWS, OUTPUT),
        "impaired": impaired,
        "restored": scan,
    }


def challenges():
    """Identical fork prefixes from blank memory. Only the oracle sees answers."""
    for i in IDS:
        rng = Stream(SEED, 9, 0, i, domain=2)
        edge = [(0, 65535), (65535, 0)][i] if i < 2 else ()
        a, b, x, y, c = rng.distinct(5, edge)
        u, v = rng.distinct(2, edge)
        for key, value in ((a, u), (b, u), (a, v)):
            for delete in (False, True):
                prefix = [[1, key, value]] + ([[2, x, 0]] if delete else [])
                for queries in ([a, x, b], [b, x, a]):
                    ops = prefix + [[0, k, 0] for k in queries]
                    for price in PRICES:
                        for wallet in WALLETS:
                            yield "one", trace(ops, price, wallet, id=i)
        for name, op, query in (
            ("unrelated", [1, c, v], c),
            ("update", [1, a, v], b),
            ("delete", [2, a, 0], b),
        ):
            ops = [[1, a, u], op] + [[0, k, 0] for k in (a, query, x)]
            yield name, trace(ops, id=i)
        for k, j in ((a, b), (b, a)):
            for m, n in ((u, v), (v, u)):
                ops = [[1, k, m], [1, j, n]] + [[0, t, 0] for t in (a, b, x, y)]
                yield "crossed", trace(ops, id=i)


def identities():
    return {
        "audit": sha(canonical(read(AUDIT))),
        "selection": {
            str(p["child"]["id"][0]): {
                side: sha(canonical(selection(p[side]))) for side in ("parent", "child")
            }
            for p in origins()
        },
        "controls": sha(canonical(controls())),
        "challenges": sha(canonical(list(challenges()))),
    }


if __name__ == "__main__":
    print(canonical(identities()).decode())
