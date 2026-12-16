# Checkpoint 13 · How often was a useful edit within reach?

**Reviewed.** The [independent checks](checkpoint-13-review.md#independent-design-review) support a [matched GPU comparison](checkpoint-14-handoff.md). The [results and recommendation](checkpoint-13-review.md) and [read-only reproduction procedure](checkpoint-13-run.md) use the original Checkpoint 12 archive. No new population or transfer was opened.

**Accept [Checkpoint 12](checkpoint-12-review.md) for its measured opportunity effect.** The [new probe](library-access.md) separates a fortunate draw from the chance of success on a fresh draw. Use the existing archive to determine whether competition mainly preserved more parents or also changed the odds of a repair per proposal. Check separately whether the three payload shortcuts survived long enough to offer an easier route.

This is an exploratory, CPU-only analysis. Keep the pinned checkout and archive on robot1-x read-only. No new populations, GPU runs, transfer, change to mutation or promotion of edited controls. Preserve the [existing roadmap](evolution-experiments.md#implementation-and-review-boundaries).

## Reconstruct the opportunities

1. Use only the read-only archive audit at the end of [offline verification](checkpoint-12-run.md#offline-verification). Skip in-place summary regeneration. Read the original pinned source, seal, manifest, inventory and selection records. Work outside the evidence directory. Bind outputs to the verified hashes. Stop on a mismatch. If unavailable, finish the reader and tests against engineering fixtures and give one command to run beside the archive.
2. Use the [turn records](../src/opportunity.hpp), [archive reader](../tools/checkpoint12_review.py) and actual VM edit rules. Replay recorded edits from supplied material without rerunning population selection. Verify parent and child fingerprints, actual bytes where saved, and all three continuity masks. Rejections transmit unchanged material. Cache site counts by canonical bytes and verify a sample including empty libraries, full definitions and nested calls against the reference sites request.
3. For every block, both timings and all four SLT schedules, count each nonelite destination once at parent generations 1–14, including copy draws. Require a continuously identical main program. Preserve zeros. Reconcile exact counts with [blocks.csv](results/checkpoint-12/blocks.csv), main totals and generation counts with [generations.csv](results/checkpoint-12/generations.csv). Keep generation 0 separate and never breed at 15.

## Separate count from accessibility

For each observed parent use the [two-site probability](library-access.md#measure-the-odds-on-a-new-draw). Check eligibility and branch rebasing at both sites. Verify the two payload insertions have the same weight. Record actual proposals of each kind separately from sealed passes. Do not credit a hit twice if it is copied or appears in matching schedules. Keep matched arms separate in treatment estimates.

For each block and arm report the proposal count C, sum S of the conditional probabilities, and S₀ = C × q of the original supplied parent. The difference S − S₀ isolates the effect of changing the library on the recorded opportunities with parents fixed. Split exact and library-changed contributions. Report pooled S/C when C is positive and the distribution of K, N, O and library sizes. Keep outcomes after the first hit separate as a sensitivity check.

Use the same late-minus-early, FF-minus-WW comparison for S, S₀ and their difference. Check the decomposition in every block and both paths through WF and FW. Give paired uncertainty using 4,096 whole-block resamples with a recorded seed, including extinct blocks. Check the late totals against the unrounded [probe bounds](../tools/library_access.py). Treat these as descriptive results conditional on the observed histories.

## Audit the shorter route

Trace the six sealed shortcut choices in blocks 94, 268 and 346 from their first appearance through continuously byte-identical descendants. Count subsequent eligible nonelite proposals **including the first transition out of the shortcut**, through parent generation 14. Check generation 15 contributes zero. Report each schedule separately. Check the number of panels exposing the zero-update error while those copies competed, their losses and the conditional weight of the exact REPLACE correction. Confirm both the local-field and full-row paths. Compare copies before and after that one edit on the same cases. Record any actual correction independently. Never combine these selected near misses with the full-population estimate.

## Review boundary

Add a reproducible offline tool, focused tests and compact block data with a short report. Keep raw evidence on robot1-x. Show an example where a draw moves despite identical execution, a case where the odds change, and the largest source of lost opportunities. Recommend one next experiment with a reason tied to those results. Distinguish an easier mutation from an established improvement in adaptation. Commit, push and stop for review.
