"""Checkpoint 29.1 — Algorithm Discovery. Post hoc memory probes without breeding."""

from collections import defaultdict
from itertools import product
import sys

import association as a
from checkpoint5_summary import check, read, sha
from dictionary_engine import Engine, ROOT
from replacement_plan import material
from selection_review import REPORT
from zero_eval import correct

OLD = (41, 53, 65535)
LATEST = (83, 0, 65534)
PAIRS = list(product(OLD, LATEST))


def history(x, y):
    # B with one extra final read to meet the intervention interface.
    return [(17, v) for v in (None, x, None, y, None, None, None)]


def inspect(vm, cases):
    """Independently run each prefix to inspect the committed private words."""
    states = defaultdict(dict)
    programs = [c["program"] for c in cases]
    for x, y in PAIRS:
        panel = [a.trace(5, history(x, y)[:n]) for n in range(4, 8)]
        result = vm.evaluate([dict(id=0, programs=programs, panel=panel)], audit=True, breed=False)
        check(len(result["states"]) == len(programs) * len(panel), "state coverage")
        for i, (case, row) in enumerate(zip(cases, result["worlds"][0], strict=True)):
            check(row["sha256"] == case["sha256"] == sha(material(case["program"])), "material")
            for j, (trial, trace) in enumerate(zip(row["trials"], panel, strict=True)):
                check(correct(trial, trace), "unexpected answer")
                words = result["states"][i * len(panel) + j]["memory"]
                check(len(words) == 16 and not any(words[2:]), "unexpected memory layout")
                states[case["island"]][x, y, j] = tuple(words[:2])
    return states


def group(states):
    models = {
        "latest, previous": lambda x, y: (y, x),
        "latest, sum": lambda x, y: (y, x + y),
        "latest, previous if zero": lambda x, y: (y, x if y == 0 else 0),
        "latest, zero": lambda x, y: (y, 0),
        "zero, latest": lambda x, y: (0, y),
    }
    groups = defaultdict(list)
    for island, data in states.items():
        check(len(data) == 4 * len(PAIRS), "missing state")
        matches = [
            k
            for k, model in models.items()
            if all(v == model(x, y) for (x, y, _), v in data.items())
        ]
        check(len(matches) == 1, "unclassified or ambiguous state")
        groups[matches[0]].append(island)
    return dict(groups)


def swap(vm, case, states):
    # Before the first read after replacement, exchange memories in both directions.
    for left, right in [((41, y), (53, y)) for y in LATEST] + [((41, 83), (41, 65534))]:
        if left[1] == right[1]:
            words = zip(states[left + (0,)], states[right + (0,)], strict=True)
            diff = [i for i, (x, y) in enumerate(words) if x != y]
            check(diff in ([], [1]), "unexpected prior-value difference")
        pair = [a.trace(5, history(*xy)) for xy in (left, right)]
        out = vm.request(
            "intervene", program=case["program"], pair=pair, frame=4, channel_version=a.VERSION
        )
        contrasts = [(left, right), (right, left)]
        for trials, (own, donor) in zip(out["directions"], contrasts, strict=True):
            check(all(t["status"] == "COMPLETE" for t in trials), "swap failure")
            check([t["answer"] for t in trials] == [own[1], 0, donor[1]], "unexpected effect")


def costs(vm, rows):
    programs = [c["program"] for c in rows]
    totals = [0] * len(rows)
    for g in range(a.SCHEDULE["cycle"]):
        panel = a.panel(a.SEEDS["engineering"], 0, 1, g)
        world = dict(id=0, programs=programs, panel=panel)
        answers = None
        results = vm.evaluate([world], breed=False)["worlds"][0]
        check(len(results) == len(rows), "comparison coverage")
        for i, row in enumerate(results):
            check(len(row["trials"]) == len(panel), "panel coverage")
            check(row["sha256"] == rows[i]["sha256"], "comparison material")
            check(all(t["status"] == "COMPLETE" for t in row["trials"]), "incomplete panel")
            outputs = [t["outputs"] for t in row["trials"]]
            if answers is None:
                answers = outputs
            check(answers == outputs, "different service")
            totals[i] += sum(t["bill"] for t in row["trials"])
    for j in range(0, len(rows), 3):
        print(rows[j]["island"], *totals[j : j + 3])
    print("Combined", *(sum(totals[i::3]) for i in range(3)))


def main(exe):
    receipt = read(ROOT / "docs/results/checkpoint-29-1/review.json")
    check(receipt["report_sha256"] == REPORT, "different publication")
    rate, accuracy = [receipt["members"][p] for p in ("minimum-rate-v1", "total-accuracy-v1")]
    first = rate["opaque_AB"]
    check(len(first) == len({c["pair"] for c in first}) == 14, "pair coverage")
    comparison = []
    for saved, other, end1, end2 in zip(
        first,
        accuracy["opaque_AB"],
        rate["terminal_champions"],
        accuracy["terminal_champions"],
        strict=True,
    ):
        check(
            all(saved[k] == other[k] for k in ("sha256", "island", "slot", "generation")),
            "unmatched near miss",
        )
        check(saved["screen"]["AB"][0] == saved["generation"], "different first sample")
        check(saved["island"] == end1["island"] == end2["island"], "terminal join")
        check((saved["confirmation"][1] & 3) == 3, "early AB")
        if all((c["confirmation"][1] & 3) == 3 for c in (end1, end2)):
            comparison.extend([saved, end1, end2])
    check(len(comparison) == 36, "expected 12 complete triplets")
    print(receipt["title"], "· previous payload in private memory")
    with Engine(exe, ROOT / "configs/empty-laptop.json", "reference") as vm:
        for name, cases in [
            ("first AB examples", first),
            ("rate slot 0", comparison[1::3]),
            ("accuracy slot 0", comparison[2::3]),
        ]:
            states = inspect(vm, cases)
            print(name, group(states))
            for case in cases:
                swap(vm, case, states[case["island"]])
        print("Island · bills on engineering cycle · near miss / rate terminal / accuracy terminal")
        costs(vm, comparison)


if __name__ == "__main__":
    main(sys.argv[1])
