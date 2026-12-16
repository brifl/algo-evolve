# Checkpoint 12 · Which contests reward saving memory?

This [fixed comparison](checkpoint-12-handoff.md) tests whether giving credit for memory savings in the expense tie-break increases the late-read advantage of reader 14's supplied SLT intermediate. The [opening probe](first-touch-probe.md) motivated separate comparisons at the first transition and during later competition. Any discoveries describe adaptation from supplied readers.

## Assignment and scoring

Use seed 120011 and sequential block IDs starting at zero. Reserve 120001 and 120005 for engineering, with the old engineering key 110001 used for compatibility tests. Each block crosses the three [reader 14 starts](opportunity-v1.md), two read timings and four expense schedules. All 24 populations share the original case generator, full range and endpoint rotation, priority permutation, pairs of contestants and mutation streams. No material crosses populations. Slot 63 receives the intermediate where specified. All other slots receive the protected reader. The input and SLT edits are supplied separately. All three starts have no CALL.

Each population scores 64 slots on 12 fresh episodes at each of 16 generations. Each PUT/GET trace has six frames and four balanced queries. Preserve the [wallet](evolution-experiments.md#1-give-resourcefulness-an-opportunity-to-pay), 16 private words, no tier surcharge, frame limit 256, lifetime 4,096 and slice 64. Each of 15 transitions copies one elite and makes 63 nonelite proposals under [policy P](slot-priority-v1.md).

The first letter of FF, WF, FW and WW governs the generation 0 parent decision and the second governs generations 1–14. Every trace pays actual primitive and first-touch charges, including failed service. F compares actual bill on completed traces. W compares primitive work on completed traces. Both compare the opening wallet for any stopped trace. Keep the weaker-class, total service, completion, deferral, size and shuffled priority rules. The generation 15 report uses F for every arm and has no births.

## Lineages and analysis

On unchanged descent retain the exact mark. Independently retain a main-program mark across library-only changes. The unchanged main cannot execute a definition. Lose each mark forever on the first corresponding change. Count all family members even after changes. Require exact ⊆ main ⊆ family at every generation. None of these observations affects selection.

The primary count is the number of nonelite proposals from exact-mark parents in transitions starting at generations 1–14. Retain extinct populations with zeros. Let D be late minus early within block and schedule for SLT-only. The only directional test is **D(FF) − D(WW)**. Require all complete matched blocks, all controls and a strictly positive lower 95% endpoint. Reuse the previous whole-block bootstrap with Python Random seed 120099, 4,096 resamples of n blocks with replacement and nearest indices round(p × 4095). Report mean, sample SD divided by √n, signs and quantiles at 0, 10, 25, 50, 75, 90 and 100 percent. Report all block values and extinction curves. Engineering outcomes never establish support.

The diagnostic paths through WF and FW must each sum to the primary difference in every block.

| Contrast | Interpretation |
| --- | --- |
| D(FF) − D(WF) | Opening only with later F |
| D(WF) − D(WW) | Later competition with opening W |
| D(FF) − D(FW) | Later competition with opening F |
| D(FW) − D(WW) | Opening only with later W |

For all starting banks retain separate per-generation counts, work, billed credits, first-touch charges and both comparison expenses. Report immediate loss of the supplied family and opening parent switches. Keep the [exact-target weights](repair-access.md) and stopped T counter on exact material only. Include generation zero through the first direct hit in destination order. Continue scoring the full run. Keep direct hits, other changed arrivals and estimated probabilities distinct. No new estimate uses the main-only mark.

## Functional checks

Seal the best final choice by F and priority, plus the earliest perfect non-founder by generation then slot, across every block before challenge execution. Bind both ledgers, ancestry, material, changed steps and the last distinct parent. Preserve work, bills and scores for the choices. At each changed step rescore its parent on that child's own selection panel. Record the earliest strict gain on the lexicographic service triple (weaker class, total correct, traces completed) along each chosen path. Cost savings alone do not count as service gains.

Use [the previous challenge structure](opportunity-v1.md#seal-and-challenge) on seed 120012 with new IDs. Require complete correct answers on all 96 service cases. Report 16 live deletions and 16 second-key tests separately. The stricter gate additionally requires all 64 new confirmation cases on seed 120013. Four key sets including endpoints each cross zero and nonzero prior payload, zero and nonzero update, early and late timing and prices 1 and 64. Cycle all three wallets across key sets. Ask for A three times with two intervening missing keys. Reject duplicate ports or overlap with selection.

Both previously locked repairs and the two [block 132 examples](results/checkpoint-11/reader-132.json) must pass both gates. The payload shortcut must fail the original and stricter gates, passing only 48 confirmation cases. All are evaluator controls. Challenge each last distinct parent. For every original-gate pass repeat the full panel at slice seven and perturb the first main operation read to read the payload instead. If none exists, change the first payload read to operation. Record the exact site and before/after instructions. This tests dependence on that read. Inspect lineages before claiming a mechanism.

Exclude the three supplied materials from discovery counts. Group related passes conservatively by block, physical root slot and root material across choices and matched arms. Preserve the first changed edge and distinguish intermediate descent, ordinary residents in seeded populations and reader-only populations. Source categories may share an origin. Count distinct blocks separately. Repair counts are secondary.

## Verification and admission

Keep the original [history format](../src/opportunity.hpp). The separate ledger adds actual work, bill, present and absent scores and stop reason per trace, an execution checksum covering touched words, outputs, validity and frame count, main equality on each edge and the main mask. Rebuild both ranks from trace receipts. Verify matching histories through the first differing parent choice, identical first births within opening mode, and identical later births for equal later rules following identical opening parent choices. Validate restores at both the schedule switch and generation eight. Any unmatched execution, budget failure or incomplete archive invalidates the study.

For n blocks allow 294,912n selection traces, 8,640n same-panel parent traces and 192 × (192n + 5) challenge traces. The latter covers 48 choices per block, their reversions, replays and interventions plus five controls. Cap each selection or parent trace at 1,536 primitives and each fresh trace at 4,096. Check unsigned 64-bit totals, two atomic block snapshots per block, 1 GiB plus 32 MiB per block for evidence and the physical preset limits.

Use six 4090 engineering blocks with all parent and fresh slots filled, plus a width-one laptop smoke. Use the slowest block for each of selection, challenge and two archive verifications. Add compute time scaled to the separate selection and additional work caps. Apply 35% margin to the block total, add 130% of setup rounded up, 30 seconds fixed overhead and 180 seconds reserve. Freeze the largest of 512, 256 and 128 strictly below 2,700 seconds. Pin the image and the executable rebuilt from the freeze commit. The hard cap is one hour including setup and shutdown. Preserve partial evidence. No resizing, tuning, transfer or additional population run.
