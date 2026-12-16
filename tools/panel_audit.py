"""Recount selection scores and trace selected winners from sealed batches. No VM calls."""

from collections import Counter
import csv
import gzip

from checkpoint5_summary import canonical, check, read, sha
from opportunity import ROW, TURN, PERFECT_SERVICE, rank, rows
from paired_results import digest, metadata, reduce_pairs, rows as outcome_rows
from tournament_run import commitment, load_block


def observe(record, flags, prior, totals):
    """Distinguish a successful final population from survival of a particular branch."""
    first_ok, final_ok = flags
    winner = record["final"]
    slot = winner["slot"]
    log = bytes.fromhex(record["history"])
    check(len(log) == 16 * TURN and winner["g"] == 15, "final history")
    bank = rows(log, 15)
    check(slot == min(range(64), key=lambda s: rank(bank[s])), "final slot mismatch")
    perfect = bank[slot][2:5] == PERFECT_SERVICE
    totals["perfect"] += perfect
    totals["perfect_confirmed"] += perfect and final_ok
    totals["lost_with_working_prior"] += first_ok and not final_ok and prior
    if not first_ok:
        return
    first = record["first"]
    g = first["g"]
    check(
        0 < g <= 15 and rows(log, g)[first["slot"]][2:5] == PERFECT_SERVICE, "first selection score"
    )
    if g == 15:
        totals["first_at_final"] += 1
        return
    totals["earlier"] += 1
    if not final_ok:
        return
    totals["earlier_and_final"] += 1
    totals["same_material"] += first["sha256"] == winner["sha256"]
    # History row j in generation t gives the parent of slot j in generation t+1.
    for t in range(14, g - 1, -1):
        slot = ROW.unpack_from(log, t * TURN + slot * ROW.size)[10]
        check(0 <= slot < 64, "parent slot")
    totals["direct_descent"] += slot == first["slot"]


def recount(root, results, review):
    """Check the pair table, choice IDs and original selection commitments in lockstep."""
    spec = read(root / "manifest.json")
    meta, _ = metadata(results)
    n = review["pairs"]
    check(
        sha(canonical(spec)) == review["manifest_sha256"] == meta["manifest_sha256"]
        and n == spec["bounds"]["pairs"] == meta["pairs"],
        "manifest identity",
    )
    compact = reduce_pairs(results)
    for key in ("arms", "primary", "confirmed", "first_only", "final_only", "sha256"):
        check(compact[key] == review[key], f"changed {key}")
    check(
        all(
            compact["comparison"][k] == review["comparison"][k]
            for k in ("both", "neither", "left_only", "right_only")
        ),
        "paired table",
    )
    seals = read(root / "seal.json")
    check(
        len(seals) == n and sha(canonical(seals)) == read(root / "challenge.json")["seal"],
        "selection seal",
    )
    path = results / "choices.csv.gz"
    check(meta["choices_sha256"] == digest(path), "choice checksum")
    totals = [Counter(), Counter()]
    size = spec["batch_pairs"]
    check(size > 0 and spec["bounds"]["batches"] == (n + size - 1) // size, "batch size")
    with gzip.open(path, "rt", newline="") as f:
        choices = csv.DictReader(f)
        for b, pair in outcome_rows(results, meta):
            if b % size == 0:
                batch = load_block(root, "selection", b // size)
                check(len(batch) == min(n - b, size), "batch length")
            records = batch[b % size]
            check(commitment(spec, b, records) == seals[b], f"selection {b}")
            for name, record, flags, counts in zip(
                meta["arms"], records, pair, totals, strict=True
            ):
                prior = False
                for k, bit in zip(("first", "final"), flags, strict=True):
                    if k == "first" and k not in record:
                        check(not bit, "missing first")
                        continue
                    choice = next(choices, None)
                    check(
                        choice
                        and choice["arm"] == name
                        and choice["block"] == str(b)
                        and choice["choice"] == k
                        and choice["sha256"] == record[k]["sha256"]
                        and choice["confirmed"] == str(bit)
                        and choice["prior"] in ("0", "1"),
                        f"choice mismatch at {b}",
                    )
                    if k == "final":
                        prior = choice["prior"] == "1"
                observe(record, flags, prior, counts)
        check(next(choices, None) is None, "excess choices")
    fields = (
        "perfect",
        "perfect_confirmed",
        "earlier",
        "earlier_and_final",
        "first_at_final",
        "same_material",
        "direct_descent",
        "lost_with_working_prior",
    )
    result = {k: [t[k] for t in totals] for k in fields}
    if "panel_maxima" in meta:
        check(result["perfect"] == review["selection_perfect_final"], "panel count mismatch")
    return result


def audit_campaign(out, name):
    # campaign.receipt has already checked the completion marker and report digest.
    report = read(out / "report.json")
    root = out / "raw/study"
    study = report["study"]
    check(
        report["freeze"]["launch"]["campaign"] == name
        and report["freeze"]["manifest_sha256"] == study["manifest_sha256"],
        "campaign mismatch",
    )
    counts = recount(root, root / "results", study)
    device = report["device"]
    return dict(
        arms=study["arms"],
        pairs=study["pairs"],
        sha256=study["sha256"],
        **counts,
        phase_s=[round(report[k], 1) for k in ("selection_s", "challenge_s", "verify_s")],
        compute_s=[round(device["gpu_seconds"][k], 2) for k in ("selection", "challenge")],
        blocking_copy_s=round(device["totals"]["blocking_copy_ns"] / 1e9, 2),
        peak_reserved_mib=round(device["peaks"]["peak_reserved_bytes"] / 2**20, 1),
        host_peak_mib=round(report["resources"]["host_peak_bytes"] / 2**20, 1),
    )


def format_audit(a):
    def show(key):
        return " / ".join(map(str, a[key]))

    return "\n".join(
        [
            f'{a["pairs"]:,} sealed pairs · {show("arms")}',
            f'Perfect final panel {show("perfect")}, of those confirmed {show("perfect_confirmed")}.',
            f'First confirmed choice before generation 15 {show("earlier")}, at 15 {show("first_at_final")}.',
            f'Earlier and final confirmed {show("earlier_and_final")}. Within those, '
            f'direct descent {show("direct_descent")}, identical program {show("same_material")}.',
            f'First-only with confirming prior {show("lost_with_working_prior")}.',
            f'Selection / challenge / verification seconds {show("phase_s")}.',
            f'GPU compute seconds for selection / challenge {show("compute_s")}, '
            f'blocking copies {a["blocking_copy_s"]} s.',
            f'Peak GPU reservation {a["peak_reserved_mib"]} MiB, host peak {a["host_peak_mib"]} MiB.',
            f'Pair SHA-256 {a["sha256"]}',
        ]
    )
