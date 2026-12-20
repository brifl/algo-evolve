"""Checkpoint 29 — Algorithm Discovery. Post hoc fixed-reader comparison, no breeding."""

from collections import Counter
import sys

import association as a
from checkpoint5_summary import check, read, sha
from dictionary_engine import Engine, ROOT
from replacement_plan import material

STUDY = "ad593248ae02f35becd6aba3866736afe598f74643b746c2ba257c92b59a0ff7"


def readers(review):
    check(
        review["study_sha256"] == STUDY and review["pins"]["science"]["design"] == a.KEY,
        "different study",
    )
    d = review["diagnostic"]
    retained = d["near_misses"]["377"]
    rivals = [draw["winner"] for draw in d["contest"]["contests"]]
    check([r["slot"] for r in rivals] == [27, 56, 13, 57], "different draws")
    p = retained["program"]
    # Removing the operation input and second use of the same definition gives slot 13.
    check([r[0] for r in p["main"]] == ["IN", "CALL", "IN", "CALL", "OUT"], "call sites")
    short = dict(p, main=p["main"][:2] + p["main"][4:])
    check(short == rivals[2]["program"], "different shorter program")
    return [retained, *rivals]


def score(case, result, panel, retains):
    check(sha(material(case["program"])) == case["sha256"] == result["sha256"], "material")
    p = z = 0
    for t, trial in zip(panel, result["trials"], strict=True):
        word, expected = 0, []
        for op, _, payload, _ in t["ports"]:
            if op:
                word = payload
            else:
                expected.append(word)
                if not retains:
                    word = 0
        check(trial["status"] == "COMPLETE" and trial["outputs"] == expected, "reader model")
        answers = [y for y in t["answers"] if y is not None]
        for y, observed in zip(answers, expected, strict=True):
            p += (observed == y != 0)
            z += observed == y == 0
    check(result["rank"][:3] == [min(p, z), p + z, 12], "VM score")
    return p, z


def inspect(vm, cases, g):
    panel = a.panel(a.SEEDS["engineering"], 0, 1, g)
    world = dict(id=0, programs=[c["program"] for c in cases], panel=panel)
    rows = vm.evaluate([world], breed=False)["worlds"][0]
    held, *others = [
        score(c, r, panel, i == 0) for i, (c, r) in enumerate(zip(cases, rows, strict=True))
    ]
    check(len(set(others)) == 1, "rivals differ in accuracy")
    erased = others[0]
    # Only F starts with a write. Number its reads 1–4, skipping the second write.
    misses, mixed = [], 0
    for t in panel:
        ports = t["ports"]
        if ports[0][0]:
            keys = [k for op, k, _, _ in ports if not op]
            (miss,) = [j for j, k in enumerate(keys, 1) if k != ports[0][1]]
            misses.append(miss)
            if ports[3][2] == 0:
                mixed = miss
    check(len(misses) == 2 and sum(misses) % 2 == 1, "decoy parity")
    answers = [y for t in panel for y in t["answers"] if y is not None]
    z = answers.count(0)
    p = len(answers) - z
    check(len(answers) == 48 and p and z, "offered counts")

    def key(hits, normalized):
        x, y = hits
        return (min(x * z, y * p) if normalized else min(x, y), x + y)

    def winner(normalized):
        left, right = key(held, normalized), key(erased, normalized)
        check(left != right, "comparison requires later tie breaks")
        return "retain" if left > right else "erase"

    return mixed, (p, z), held, erased, winner(False), winner(True)


def main(exe):
    cases = readers(read(ROOT / "docs/results/checkpoint-29/review.json"))
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as vm:
        groups = Counter(inspect(vm, cases, g) for g in range(a.SCHEDULE["cycle"]))
    print(a.TITLE, "· fixed readers · engineering pair 0, Opaque")
    print("Mixed F decoy (0 ordinary) | panels | offered | retain | erase | raw | rates")
    for (miss, offered, held, erased, raw, rates), n in sorted(groups.items()):
        print(miss, n, offered, held, erased, raw, rates, sep=" | ")
    for i, name in ((-2, "raw"), (-1, "rates")):
        wins = sum(n for k, n in groups.items() if k[i] == "retain")
        print(f"Retain wins under {name} · {wins}/{sum(groups.values())}")


if __name__ == "__main__":
    main(sys.argv[1])
