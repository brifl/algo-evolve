# Checkpoint 14 · Do wider tournaments produce more confirmed repairs?

**Target 5,120 fresh matched pairs on the RTX 4090.** Accept the [Checkpoint 13 recommendation](checkpoint-13-review.md#one-recommendation-for-design-review) subject to calibration. The [replay](checkpoint-13-review.md#independent-design-review) suggests a large immediate gain in access to one useful edit. Stronger competition might also concentrate reproduction among a few cheaper rivals and close that route sooner. Test both possibilities in one experiment.

## Change only the number of contestants

Use the [Checkpoint 12](memory-cost-v1.md) reader 14 SLT-only, late, FF cell. Keep the supplied comparison in slot 63, 63 residents, 16 scored generations, full first-touch charges, 12 selection traces per generation, endpoint rotation, private state and budgets. Every transition preserves one elite and creates 63 nonelite proposals using the existing policy P mutation law. No births at generation 15. This measures completion from a supplied precursor. Keep the ports, gate, timing, library, prices and selection criteria fixed throughout the run.

- **T2** uses the existing two draws with replacement. **T4** uses those same two slot indices and the next two uniform draws from that destination's parent stream. Keep self-draws and duplicates. Choose the best rank under the same shuffled priority including when all four tie on service and cost. Slot zero uses the existing elite rule without draws.
- Keep the block ID and seed identical within each pair. Match tasks, slot priorities, parent stream, edit stream and local edit stream. Parent material can diverge, so later edit outcomes can differ even with identical stream keys. Keep each population isolated. Never let batch order or tournament width change the random keys.
- Give the experiment a new identity. Freeze disjoint engineering, selection, fresh evaluation and analysis streams, all manifests, scale, controls and tests before observing measured outcomes. Reuse no measured blocks. No adaptive tuning or unplanned extension.

## Decide from confirmed behavior

Use a fixed two-choice screen per population, as in Checkpoint 12. Seal the first perfect non-founder on its selection panel (if any) and best final material before opening any fresh answers. Record birth, source, lineage, material hashes, last distinct parent, service and actual costs. Exclude supplied materials. Use new hidden cases following the previous 96 service and 64 confirmation designs. Require every answer and normal completion on all 160. Keep deletion and second-key retrieval separate. Preserve the positive and payload controls, slice-seven replay, last-change reversion and targeted input intervention. No edited copy can qualify.

**Primary outcome** is whether at least one sealed choice in the population confirms. This measures the yield of the specified screen. It can miss a short-lived repair between the two choices. Report the paired counts for neither, both, T2 only and T4 only, both rates, and the difference per 1,000 populations. Give each block one vote. Count shared origins once in a separate lineage inventory while retaining both arm outcomes. Break out the first and the final choices so acquisition and retention are visible.

Predeclare a two-sided exact paired test at 0.05. Under the null of equally likely directions for each independent discordant pair, compare the T4-only count with a fair binomial on all discordant pairs. Double the smaller inclusive tail and cap at one. Report the exact 95% interval on the T4 share of discordant pairs when defined. Favor a width on repair yield only if its rate is higher and the test clears the threshold. With no discordances report p = 1 and the share as undefined. Sparse or inconclusive evidence leaves T2 as the baseline. A difference in opportunity counts alone cannot establish a better repair rate.

## Explain what changed

Retain [Checkpoint 13](checkpoint-13-run.md#checks-and-outputs) accounting for each arm. Keep generation 0 separate from parent generations 1–14. Include zeros after extinction. Record the continuous exact, main and family masks, proposals C, summed two-site weights S, S at the original odds, actual operation and payload insertions and any later corrections. Check whether the screen captured each direct hit. Count panels that exposed the zero-update error while a shortcut competed. Summarize loss by absence of an eligible parent, absence from the draw and losing the contest. Track distinct selected parent slots and distinct parent programs per generation.

**Separate the immediate effect of wider draws from the effect of population history.** With each bank held fixed, score both the first two contestants and all four. Use the same four recorded indices on both arms, even when only the first two chose the parent. Compute the following counts of wins by a parent with continuously unchanged main code.

| Count | Population history | Contest scored |
| --- | --- | --- |
| A | T2 | First two |
| B | T2 | All four |
| C | T4 | First two |
| D | T4 | All four |

A and D must equal the realized proposal counts. B and C are offline comparisons. No hypothetical child enters a bank. For each pair, verify that the total difference D − A equals the immediate change B − A plus the remaining difference D − B. Also show the reverse order through C, with D − C for the immediate change on T4 banks and C − A for history under the first two draws. At generation 0 both history differences must be zero. Later it includes all accumulated differences in the banks. Report promotions and displacements separately. Summarize paired diagnostic differences with 4,096 whole-pair bootstrap draws using one frozen seed. These diagnostics do not enter selection or change the primary decision.

## Scale and verification

- At 5,120 pairs the experiment has 10,240 populations, 10,485,760 scored slots, 9,676,800 nonelite proposals and 125,829,120 selection traces, capped at 193,273,528,320 selection primitives. Recompute all bounds for challenges, checks, lineage reconstruction, staging, snapshots, evidence and disk. Run a checked resource plan including GPU peaks and host RAM. Stream results to disk. Count pairs separately from physical batches.
- Batch independent pairs together to amortize overhead. Ten pairs per batch would fit the existing 24-world limit in 512 full batches if the device plan permits. Test width one and regrouped batches, reordered arms, restart after generation 1 and 8, and changed slice. Match CPU and CUDA receipts and the previous T2 engineering baseline. Keep prior protocol formats and pinned checkouts intact. Store or reconstruct and verify all four indices, the two-draw winner and actual winner. Reject a wrong width, swapped stream keys, corrupted extra draw, wrong parent or broken seal. Test duplicate contestants, deferred comparisons, tied costs and priority, an extra contestant winning, and complete extinction.
- Use the [Docker workflow](checkpoint-12-run.md) with new paths. Smoke test the laptop profile and calibrate the 4090 on engineering inputs. Project the complete workflow including setup, conservative compute and evidence costs, two verifications, analysis and 180 seconds of reserve. Freeze the largest of **5,120, 2,560 or 1,280 pairs** projected below 45 minutes. If none fits, report the bottleneck before any measured run. Retain the one-hour hard limit. Do not expand the experiment based on results or unused time.

## Review boundary

Give the operator one tested detached command for robot1-x and a resume prompt. End the session while the operator runs it. On return verify completeness, all pair matches, budgets, seal and offline regeneration before interpreting results. Leave the raw evidence on robot1-x. Push compact reproducible results, costs and one recommendation. Stop for design review.
