"""Reproduce the Checkpoint 4 five-cell recall observation on the scalar backend."""

import argparse
from collections import Counter
from copy import deepcopy
import itertools
import json
from pathlib import Path
from statistics import mean, stdev
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CASES = list(itertools.product((0, 1), repeat=3))
ARMS = ("tournament", "neutral")
REPLICATES = range(32)
GENERATIONS = range(32)


def read(path):
    return json.loads(path.read_text())


def run(exe, out, arm):
    config = read(ROOT / "configs/empty-laptop.json")
    config["logical"].update(profile="ring-lut-v1", selection=arm,
                             replicate_ids=list(REPLICATES), population=32,
                             evaluated_generations=len(GENERATIONS))
    config["physical"]["backend"] = "reference"
    config["observation"].update(output_dir=str(out / arm), progress_every_generations=0)
    path = out / f"{arm}.json"
    path.write_text(json.dumps(config, indent=2) + "\n")
    subprocess.run([exe, "run", "--config", path, "--backend", "reference",
                    "--out", out / arm], check=True, stdout=subprocess.DEVNULL)
    result = read(out / arm / "result.json")
    if (result["episodes"], result["work"], result["births"]) != (262144, 5242880, 31744):
        raise ValueError(f"unexpected budget for {arm}")
    print(arm, result["logical_sha256"])
    return result["worlds"]


def tick(material, state, a=0, b=0, q=0):
    old = [a, state[1], q, state[3], b]
    return [(table >> (4 * old[i - 1] + 2 * old[i] + old[(i + 1) % 5])) & 1
            for i, table in enumerate(material["tables"])]


def before_query(material, a, b, blanks):
    state = tick(material, material["initial"], a=a)
    state = tick(material, state, b=b)
    for _ in range(blanks):
        state = tick(material, state)
    return state


def retained(material):
    """Which earlier inputs can be distinguished at the two readable memory sites?"""
    zero = before_query(material, 0, 0, 1)
    a = before_query(material, 1, 0, 1)[1] != zero[1]
    b = before_query(material, 0, 1, 1)[3] != zero[3]
    return ("A" * a + "B" * b) or "-"


def replay(material, blanks=1, flip=None):
    """Independent synchronous replay. Intervene on committed signals before port overlay."""
    answers = []
    for a, b, q in CASES:
        state = before_query(material, a, b, blanks)
        if flip is not None:
            state[flip] ^= 1
        answers.append(tick(material, state, q=q)[2])
    return answers


def score(answers):
    return sum(output == case[case[2]] for output, case in zip(answers, CASES))


def examine(exe, run_dir, generations, hit):
    key = ",".join(map(str, hit["id"]))
    selected = json.loads(subprocess.check_output(
        [exe, "inspect", "--run", run_dir, "--select", key]))["selected"]
    material = selected["candidate"]["material"]
    answers = replay(material)
    observed = [(ep["case"], ep["output"], ep["status"], ep["work"]) for ep in selected["episodes"]]
    expected = [(list(c), a, "COMPLETE", 20) for c, a in zip(CASES, answers)]
    if selected["sha256"] != hit["sha256"] or observed != expected or score(answers) != 8:
        raise ValueError(f"inspection mismatch at {key}")
    ancestry = [hit]
    while "parent_id" in ancestry[-1]:
        child = ancestry[-1]
        _, generation, slot = child["parent_id"]
        parent = generations[generation]["slots"][slot]
        if parent["id"] != child["parent_id"] or parent["sha256"] != child["parent_sha256"]:
            raise ValueError(f"broken lineage at {child['id']}")
        ancestry.append(parent)
    # Post-hoc lineage audit. Reverse each inherited bit difference separately in the winner.
    history = []
    for slot in reversed(ancestry):
        rep, g, i = slot["id"]
        bank = read(run_dir / f"replicate-{rep}" / f"material-{g}.json")
        if score(replay(bank[i])) != slot["score"]["correct"]:
            raise ValueError(f"ancestral replay mismatch at {slot['id']}")
        history.append(retained(bank[i]))
    reversions = {}
    founder = ancestry[-1]["founder_material"]
    for field in ("initial", "tables"):
        for site, value in enumerate(material[field]):
            delta = value ^ founder[field][site]
            for bit in range(delta.bit_length()):
                if delta & (1 << bit):
                    altered = deepcopy(material)
                    altered[field][site] ^= 1 << bit
                    reversions[f"{field}.{site}.{bit}"] = score(replay(altered))
    changes = []
    for site in range(5):
        altered = replay(material, flip=site)
        changes.append([sum(x != y and c[2] == q for x, y, c in zip(answers, altered, CASES))
                        for q in (0, 1)])
    return dict(id=hit["id"], sha256=hit["sha256"], material=material,
                edit=[hit["op"], hit["args"]], parent_sha256=hit["parent_sha256"],
                slots_from_founder=[s["id"][2] for s in reversed(ancestry)],
                scores_from_founder=[s["score"]["correct"] for s in reversed(ancestry)],
                retained_from_founder=history, correct_after_reversion=reversions,
                correct_by_blanks=[score(replay(material, n)) for n in range(5)],
                changed_by_site_query=changes)


def summarize(rows):
    if [r["replicate"] for r in rows] != list(REPLICATES):
        raise ValueError("expected one ordered record for each paired replicate 0..31")
    changes = [int(bool(r["tournament"]["first"])) - int(bool(r["neutral"]["first"]))
               for r in rows]
    print(f"Paired difference in first hits {mean(changes):+.3f}, "
          f"SE {stdev(changes) / len(rows)**0.5:.3f} over {len(rows)} populations")
    print("Founders by inputs retained", sum((Counter(r["founder_bits"]) for r in rows), Counter()))
    for arm in ARMS:
        hits = [r[arm]["first"] for r in rows if r[arm]["first"]]
        print(arm, len(hits), "first hits,", sum(r[arm]["final_best"] == 8 for r in rows),
              "final hits")
        print("  Scores at delays 0..4", Counter(tuple(h["correct_by_blanks"]) for h in hits))
        print("  Inputs retained by ancestors at generation 0",
              Counter(h["retained_from_founder"][0] for h in hits))
        print("  Answer changes by site [query A, query B]",
              Counter(str(h["changed_by_site_query"]) for h in hits))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summarize", type=Path, help="read paired JSONL without running a simulation")
    parser.add_argument("exe", nargs="?", type=Path)
    parser.add_argument("out", nargs="?", type=Path, help="new directory for receipts, materials and summary")
    args = parser.parse_args()
    if args.summarize:
        if args.exe or args.out:
            parser.error("--summarize takes only a paired JSONL file")
        summarize([json.loads(line) for line in args.summarize.read_text().splitlines()])
        return
    if not args.exe or not args.out:
        parser.error("provide the binary and a new output directory")
    args.out.mkdir(parents=True)
    worlds = {arm: run(args.exe, args.out, arm) for arm in ARMS}
    rows = []
    for rep in REPLICATES:
        row = {"replicate": rep}
        founders = None
        for arm in ARMS:
            path = args.out / arm / f"replicate-{rep}"
            gens = [read(path / f"generation-{g}.json") for g in GENERATIONS]
            if founders is not None and founders != gens[0]["slots"]:
                raise ValueError(f"unmatched founders in replicate {rep}")
            founders = gens[0]["slots"]
            if any(s["score"]["correct"] == 8 for s in founders):
                raise ValueError(f"unexpected perfect founder in replicate {rep}")
            hit = next((s for g in gens[1:] for s in g["slots"] if s["score"]["correct"] == 8), None)
            row[arm] = dict(chain=worlds[arm][str(rep)]["chain"],
                            final_best=gens[-1]["best_score"]["correct"],
                            first=examine(args.exe, args.out / arm, gens, hit) if hit else None)
        row["founder_bits"] = dict(Counter(retained(s["founder_material"]) for s in founders))
        rows.append(row)
    (args.out / "ring-recall.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    summarize(rows)


if __name__ == "__main__":
    main()
