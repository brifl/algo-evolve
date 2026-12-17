"""Plan a paired dictionary study, test its plumbing, or compact a sealed archive."""

import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from checkpoint5_summary import canonical, check, publish, read, save, sha
from dictionary_engine import ROOT
from opportunity import PERFECT_SERVICE
from paired_protocol import validate
from paired_results import SCHEMA, brief, digest, fields, reduce_pairs
import tournament_run as run


def plan(recipe):
    validate(recipe)
    n = recipe["target_pairs"]
    sizes = run.limits(n, maximum=n)
    return dict(
        name=recipe["name"],
        primary=recipe["primary"],
        arms=recipe["arms"],
        **{
            k: sizes[k]
            for k in (
                "pairs",
                "batches",
                "populations",
                "proposals",
                "selection_traces",
                "disk_bytes",
            )
        },
        state="design only, hardware admission required",
    )


def export(spec, out, consume, *, scope):
    """consume(emit) checks batches in order. No successful publication on failure."""
    recipe = spec["recipe"]
    cells = validate(recipe)
    names = [a["name"] for a in recipe["arms"]]
    check(cells == spec["cells"] and spec["recipe_sha256"] == sha(canonical(recipe)), "identity")
    check(not out.exists(), "result destination exists")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        pairs = stage / "pairs.csv"
        detail = stage / "choices.csv.gz"
        count = 0
        totals = {a: Counter() for a in names}
        with pairs.open("w", newline="") as stream, gzip.open(detail, "wt", newline="") as log:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(fields(names))
            trace = csv.writer(log, lineterminator="\n")
            trace.writerow(
                (
                    "block arm choice root generation slot sha256 confirmed service confirmation prior "
                    "bill delete second panel_present panel_absent panel_complete"
                ).split()
            )

            def emit(block, arms):
                nonlocal count
                check(block == count, "unordered results")
                flags = []
                for name, cell in zip(names, cells, strict=True):
                    arm = arms["/".join(cell)]
                    choices = arm["choices"]
                    check("final" in choices, "missing final")
                    for k in ("first", "final"):
                        c = choices.get(k)
                        flags.append(
                            int(bool(c and not c["founder"] and c["outcome"]["confirmed"]))
                        )
                        if c:
                            o = c["outcome"]
                            trace.writerow(
                                [
                                    block,
                                    name,
                                    k,
                                    c["root_slot"],
                                    c["g"],
                                    c["slot"],
                                    c["sha256"],
                                    flags[-1],
                                    o.get("original", 0),
                                    o.get("confirmation", 0),
                                    int(c["reversion"]["confirmed"]),
                                    o["bill"],
                                    o.get("delete", 0),
                                    o.get("second", 0),
                                    *c["service"],
                                ]
                            )
                    t = totals[name]
                    final = choices["final"]
                    t["perfect_final"] += tuple(final["service"]) == PERFECT_SERVICE
                    t["working_prior_failed_final"] += (
                        final["reversion"]["confirmed"] and not flags[-1]
                    )
                    t["selection_work"] += arm["work"]
                    t["selection_bill"] += arm["bill"]
                    t["selection_completed"] += arm["complete"]
                    for g in arm["generations"]:
                        for key in (
                            "operation",
                            "payload",
                            "correction",
                            "shortcut_panels",
                            "exposed",
                        ):
                            t[key] += g.get(key, 0)
                writer.writerow([block, *flags])
                count += 1

            consume(emit)
        check(count == spec["bounds"]["pairs"], "partial study")
        meta = dict(
            schema=SCHEMA,
            status="complete",
            scope=scope,
            pairs=count,
            primary=recipe["primary"],
            arms=names,
            file=pairs.name,
            sha256=digest(pairs),
            recipe_sha256=spec["recipe_sha256"],
            manifest_sha256=sha(canonical(spec)),
            choices_sha256=digest(detail),
            panel_maxima=list(PERFECT_SERVICE),
            totals=totals,
        )
        save(stage / "study.json", meta)
        result = reduce_pairs(stage)
        save(stage / "review.json", result)
        publish(stage / "brief.md", brief(result).encode())
        stage.rename(out)
    return result


def smoke(recipe, exe, out):
    # Two engineering pairs exercise the full batch path on an engineering key only.
    spec = run.manifest(recipe["engineering_seed"], 2, recipe)
    with TemporaryDirectory() as tmp:

        def consume(emit):
            run.execute(
                Path(tmp),
                exe,
                ROOT / "configs/empty-desktop.json",
                spec,
                4,
                backend="reference",
                emit=emit,
            )

        return export(spec, out, consume, scope=recipe["name"] + " engineering only")


def compact(root, out):
    """Deliberate recovery path for a missing report. Never launches the VM."""
    check(not out.resolve().is_relative_to(root.resolve()), "output inside archive")
    spec = read(root / "manifest.json")
    recipe = spec["recipe"]
    seed = spec["seed"]
    check(seed in (recipe["measurement_seed"], recipe["engineering_seed"]), "unknown seed")
    engineering = seed == recipe["engineering_seed"]
    gated = spec.get("engineering_challenges") == "gated"
    check(run.manifest(seed, spec["bounds"]["pairs"], recipe, gated=gated) == spec,
          "manifest mismatch")

    def consume(emit):
        run.verify(root, spec, emit=emit)

    return export(
        spec,
        out,
        consume,
        scope=recipe["name"]
        + (" engineering only" if engineering else " reconstructed, check launch provenance"),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd in ("plan", "smoke", "compact"):
        s = sub.add_parser(cmd)
        s.add_argument("source", type=Path, help="recipe JSON, or raw directory for compact")
        if cmd != "plan":
            s.add_argument("out", type=Path)
        if cmd == "smoke":
            s.add_argument("--exe", required=True, type=Path)
    args = p.parse_args()
    if args.cmd == "plan":
        print(json.dumps(plan(read(args.source)), indent=2))
    elif args.cmd == "smoke":
        print(brief(smoke(read(args.source), args.exe, args.out)))
    else:
        print(brief(compact(args.source, args.out)))


if __name__ == "__main__":
    main()
