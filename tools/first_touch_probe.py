"""Reference replay of selected Checkpoint 11 families and post-hoc paired checks."""

import argparse
import csv
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path

from checkpoint5_summary import check, read
from checkpoint11_review import TARGET, answers, challenge, witness
from dictionary_cases import PRICES, WALLETS, Stream, trace
from dictionary_engine import Engine, ROOT
from opportunity import CELLS, MEASURED, audit, contestants, founders, fresh, panel, rows, worlds
from opportunity_run import score

RESULTS = ROOT / "docs/results/checkpoint-11"


def opening(engine, bank):
    # No breeding. Only compare completed trials with equal service and unequal work.
    programs = [bank["14/start"], bank["14/consumer_only"]]
    with (RESULTS / "blocks.csv").open() as f:
        observed = {int(r["block"]): int(r["interaction"]) for r in csv.DictReader(f)}
    switched = Counter()
    for early in (False, True):
        wins = Counter()
        for block in range(256):
            cases = panel(MEASURED, block, 0, early)
            world = dict(id=block, programs=programs, panel=cases)
            rows = engine.evaluate([world], policy="P", slice=7, breed=False)["worlds"][0]
            a, b = rows
            check(a["rank"][:3] == b["rank"][:3] and a["rank"][2] == 12, "opening service")
            work = [sum(t["work"] for t in r["trials"]) for r in rows]
            bills = [r["rank"][3] for r in rows]
            check(bills[0] != bills[1] and work[0] != work[1], "tie")
            for r, w, cost in zip(rows, work, bills, strict=True):
                touch = sum(
                    t["touched"].bit_count() * c["ports"][0][3]
                    for t, c in zip(r["trials"], cases, strict=True)
                )
                check(w + touch == cost, "tariff")
            winners = bills[1] < bills[0], work[1] < work[0]
            wins[winners] += 1
            if winners != (True, False):
                continue
            # Only slot 63 differs. A losing singleton needs a self-draw to reproduce.
            drawn = []
            for slot in range(1, 64):
                rng = Stream(MEASURED, block, 0, slot, 3)
                x, y = rng.uniform(64), rng.uniform(64)
                if 63 in (x, y):
                    drawn.append((slot, x, y))
            self_draws = sum(x == y for _, x, y in drawn)
            switched.update(
                blocks=1,
                observed=observed[block],
                orig=len(drawn),
                alternate=self_draws,
                extinct=int(not self_draws),
            )
            if block == 132:
                check(drawn == [(25, 63, 7), (52, 11, 63)], "block 132 contests")
                check(bills == [2766, 2382] and work[1] - work[0] == 6, "block 132 bills")
                print("block 132 work", work, "bills", bills, "contests", drawn)
        expected = (
            {(True, True): 62, (False, False): 194}
            if early
            else {(True, True): 126, (True, False): 98, (False, False): 32}
        )
        check(wins == expected, "opening ranks")
        print("early" if early else "late", "wins with and without first-touch ranking", wins)
    check(
        switched == Counter(blocks=98, observed=531, orig=189, alternate=2, extinct=96),
        "fixed opening comparison",
    )
    print("late switches, non-elite selections and immediate family losses", switched)


def replay(engine, bank):
    saved = read(RESULTS / "audit.json")
    found = read(RESULTS / "diagnostics.json")["first_perfect"]
    example = read(RESULTS / "reader-132.json")
    cases = answers(fresh(MEASURED))
    unique, hits, winners = {}, Counter(), {}
    groups = {(r["block"], r["reader"]) for r in found.values()}
    for block, reader in sorted(groups):
        # Only the reported reader in the 14 blocks with a first-perfect choice.
        selected = [
            (cell, w)
            for cell, w in zip(CELLS, worlds(bank, MEASURED, block), strict=True)
            if cell[0] == reader
        ]
        results = engine.request(
            "contest", worlds=[w for _, w in selected], begin=0, end=16, seed=MEASURED, slice=7
        )["worlds"]
        pairs = contestants(MEASURED, block)
        for (cell, world), result in zip(selected, results, strict=True):
            audit(world, result, pairs)
            if "first" in result:
                choice = result["first"]
                h = choice["sha256"]
                check(found[h]["block"] == block and found[h]["reader"] == reader, "origin")
                unique[h] = choice["program"]
                hits[h] += 1
            if block != 132 or "/".join(cell) != TARGET:
                continue
            check(
                (example["seed"], example["block"], example["cell"]) == (MEASURED, block, TARGET),
                "example source",
            )
            entries = [result[k] for k in ("first", "final")]
            history = bytes.fromhex(result["history"])
            check(
                [i for i, r in enumerate(rows(history, 0)) if r[10] == 63] == [0, 25, 52],
                "original parent choices",
            )
            check(
                witness(entries, history, world["marked"], bank["14/pair"]) == saved["lineage"],
                "ancestry",
            )
            for ref in saved["passes"]:
                kind = ref["kind"]
                choice = result[kind]
                record = example["choices"][kind]
                check(
                    record == {k: choice[k] for k in ("g", "slot", "sha256", "program")}
                    and choice["sha256"] == ref["sha256"],
                    "extracted material",
                )
                winners[kind] = choice["program"]
                trials = score(engine, [choice["program"], choice["prior"]], cases, 1, 7)
                for key, logs in zip(("original", "reversion"), trials, strict=True):
                    check(challenge(logs, cases) == ref[key], "challenge or reversion")
    check(hits == {h: r["selections"] for h, r in found.items()}, "choice multiplicities")
    logs = score(engine, list(unique.values()), cases, 1, 7)
    for h, trials in zip(unique, logs, strict=True):
        check(challenge(trials, cases)["required"] == found[h]["required"], "required score")
    print("replayed", sum(hits.values()), "first choices,", len(unique), "programs")
    shortcuts = {
        found[h]["block"]: p for h, p in unique.items() if found[h]["stale_only_on_zero_updates"]
    }
    return shortcuts, winners


def update_cases():
    for a, old, new, price, wallet, early in product(
        (17, 0, 65535), (7, 65535), (0, 13), PRICES, WALLETS, (False, True)
    ):
        prefix = [[1, a, old]] + ([[0, a, 0]] if early else [])
        tail = [[1, a, new]] + [[0, key, 0] for key in (a, 5, a, 655)]
        yield trace(prefix + tail, price, wallet, new=new, old=old)


def intervention(engine, shortcuts, winners):
    check(len(shortcuts) == 7 and len(winners) == 2, "program set")
    programs = {**shortcuts, **winners}
    # Reciprocal operand substitution on copies. Hold each library fixed.
    for name, old, new, label in (("first", 0, 2, "132-value"), (188, 2, 0, "188-op")):
        variant = deepcopy(programs[name])
        check(variant["main"][8] == ["IN", 4, old], "port")
        variant["main"][8][2] = new
        programs[label] = variant
    cases = answers(list(update_cases()))
    correct = Counter()
    for i in range(0, len(cases), 12):
        batch = cases[i : i + 12]
        world = dict(id=0, programs=list(programs.values()), panel=batch)
        rows = engine.evaluate([world], policy="P", slice=7, breed=False)["worlds"][0]
        for label, row in zip(programs, rows, strict=True):
            for t, case in zip(row["trials"], batch, strict=True):
                check(t["status"] == "COMPLETE", "unavailable trace")
                passed = t["outputs"] == case["expected"]
                if not passed:
                    old = case["old"] + 1
                    check(t["outputs"][-4:] == [old, 0, old, 0], "unexpected error")
                correct[label, case["new"]] += passed
    for label in programs:
        zero = 0 if label in shortcuts or label == "132-value" else 72
        check((correct[label, 0], correct[label, 13]) == (zero, 72), "update result")
        print(label, "correct for new payload 0 / 13", zero, 72)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    bank = founders()
    with Engine(args.exe, ROOT / "configs/empty-desktop.json", "reference") as engine:
        opening(engine, bank)
        intervention(engine, *replay(engine, bank))
