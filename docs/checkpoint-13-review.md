# Checkpoint 13 · More chances mattered most

**Rewarding memory savings mainly kept a useful parent available.** In the [512 existing blocks](checkpoint-12-review.md), late FF gave parents with continuously unchanged main code 9.37 times as many proposals as late WW. Their pooled chance of inserting the operation read on a fresh draw was also **9.6% higher** (paired 95% interval 6.9% to 12.4%). Together that yielded 10.27 times the summed probability for this route. Only one lineage actually made the repair.

[Block data](results/checkpoint-13/blocks.csv) · [Estimates](results/checkpoint-13/analysis.json) · [Library sizes and sites](results/checkpoint-13/profiles.csv) · [Edit audit](results/checkpoint-13/audit.json) · [Shortcut histories](results/checkpoint-13/shortcuts.json) · [Reproduce offline](checkpoint-13-run.md)

## What the library changed

Every wallet paid the full price. F included first touches in the expense tie-break on completed traces. W counted primitive work. The letters govern the opening and later contests respectively. Count each nonelite proposal from a parent with reader 14’s supplied SLT main still intact, including copy draws at generations 1–14.

For each such parent, q is the probability of inserting `IN 4,0` at row 8 or 9. S sums q across recorded opportunities. S₀ uses the original parent’s q of 3/107,800 for every proposal. These are conditional sums. They can describe available edits without predicting the chance of at least one success or its retention.

| Timing and schedule | Proposals C | Exact / library changed | S | S₀ | S − S₀ | S/C per million |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Late FF | 14,821 | 2,223 / 12,598 | 0.48460 | 0.41246 | 0.07214 | 32.70 |
| Late WF | 8,913 | 1,224 / 7,689 | 0.29468 | 0.24804 | 0.04664 | 33.06 |
| Late FW | 2,891 | 936 / 1,955 | 0.08551 | 0.08045 | 0.00506 | 29.58 |
| Late WW | 1,582 | 478 / 1,104 | 0.04718 | 0.04403 | 0.00315 | 29.82 |
| Early, each schedule | 457 | 181 / 276 | 0.01312 | 0.01272 | 0.00041 | 28.72 |

For late FF, exact parents contributed 0.06186 to S and parents with library changes contributed 0.42274. The average library occupied 72.2 bytes versus 85.6 under late WW. Fewer eligible insertion positions concentrate the chance of hitting either useful main row. This can happen through competition for smaller genomes without selection for future adaptability.

**In block 229, a favorable draw and better odds came apart.** Two library deletions reduced the number of sites from 35 to 29. Adding one unused row raised it to 30. That last change moved the recorded draw from row 14 to the successful row 9 while reducing fresh-draw odds by 3.33%. All four parents had identical receipts over 192 cases. The successful parent still had 16.67% better odds than the supplied one.

## Paired comparison

For each schedule take late minus early, then subtract schedules within block. The table gives mean differences multiplied by one million. Intervals use 4,096 whole-block resamples including zeros, seed 130013.

| Difference | S [95% interval] | Count at original odds, S₀ | Library contribution |
| --- | ---: | ---: | ---: |
| FF − WW | 854.35 [767.05, 942.86] | 719.59 | 134.75 |
| FF − WF, opening only | 370.94 [306.00, 439.10] | 321.12 | 49.82 |
| WF − WW, later only | 483.40 [408.23, 559.06] | 398.47 | 84.93 |
| FF − FW, later only | 779.48 [695.11, 862.88] | 648.44 | 131.03 |
| FW − WW, opening only | 74.87 [56.57, 95.94] | 71.15 | 3.72 |

Both paths and the decomposition held exactly before rounding in every block. At the supplied odds, counts account for **84.2%** of the FF − WW difference. The remaining **15.8%** reflects the observed libraries on those proposals. The component intervals were [650.62, 790.53] and [114.81, 155.97]. This split keeps the recorded parent choices fixed. Changing a library during competition could also change who wins.

The main bottleneck was losing every eligible parent. Of 451,584 late FF destinations, **258,741** had none left. Another 176,257 drew no eligible contestant despite one being present. Only 1,765 drew one and chose another parent. Under late WW, 410,823 destinations had no eligible parent left.

## Actual edits and three near misses

Only block 229 produced a direct operation insertion, in late FF. No eligible proposals followed that hit in its arm. Payload insertions had the same weight. Block 268 produced one shared by FF and WF. Block 94 produced another in the separately counted opening, shared by FF and FW. Stopping each history at its first insertion of either kind reduced the summed FF − WW contrast from 0.43743 to 0.43543. Block 346 reached its shortcut after changing main and falls outside this count.

| Sealed shortcut | Late schedules | Birth generation | Subsequent proposals per schedule | Correction odds per proposal | Actual corrections |
| --- | --- | ---: | ---: | ---: | ---: |
| 94 | FF, FW | 1 | 11, 11 | 1 in 2,065 | 0 |
| 268 | FF, WF | 5 | 5, 5 | 1 in 1,789 | 0 |
| 346 | FF, WF | 15 | 0, 0 | 1 in 2,230 | 0 |

The six selected histories offered just **16 distinct draws** after matching, including the first transition out. No competing panel exposed the zero-update error. The earlier shortcuts first lost elite status to smaller programs at generations 5 and 7. Exact copies disappeared by generations 7 and 9. Block 346 had no breeding left. The summed correction weight was 0.00812 across these selected draws alone.

On separate copies, changing the payload port to the operation port raised each program from 132/160 to 160/160 required cases with identical completion, work and bills. Both a local field edit and a full-row replacement reach the correction. An easier edit yielded no observed adaptation here.

## One recommendation for design review

**Test four contestants against two in fresh late FF populations.** Keep the first two draws matched, give both arms the same proposal budget, and hold founders, mutation, prices and evaluation fixed. A wider tournament could put a surviving intermediate in more contests. It could also let a cheaper rival displace it faster. Measure both losses and compare confirmed repair origins per block, with S as a diagnostic.

Target 5,120 matched pairs subject to calibration. That gives ten times the independent blocks with 10,240 populations, fewer than the previous 24-arm run. If the observed exposure scales linearly, the control arm would still have a summed direct insertion weight of only 4.85. A sparse result would still leave repair rates uncertain. The follow-up below adopts that scale subject to calibration.

## Independent design review

**Accept the archive result and test four contestants against two.** All 4,096 block rows reconciled with the Checkpoint 12 exact counts, generation totals and source table hashes. The profile counts independently reproduced the summed probabilities. The 36 paired estimates and bootstrap intervals, pooled odds interval and 16 distinct shortcut draws checked out. All 13 CPU tests passed. The [full archive reproduction](checkpoint-13-run.md) remains on robot1-x.

An eligible parent was a descendant of the supplied intermediate whose main code had never changed. In late FF at generations 1–14, the original two contestants included at least one such parent in 16,586 tournaments. An eligible parent won 14,821 of them (89.4%). What would happen if two more contestants entered those same contests, including the draws that missed an eligible parent?

### Holding the population fixed

The [reference probe](../tools/tournament_probe.py) replayed all 512 original late FF populations and matched each block's proposal counts, edit weights and hits, plus the aggregate loss categories. It retained the first two draws in each contest and averaged over all 4,096 ordered extra pairs with replacement. With rank zero best and priority breaking ties, exactly (64 − j)² − (63 − j)² extra pairs have best rank j. Such a pair replaces the old winner only if j ranks higher. The elite is unchanged.

| Selection of parents with continuously unchanged main code | Proposals |
| --- | ---: |
| Recorded with two contestants | 14,821 |
| Expected gains from extra contestants | +11,500.89 |
| Expected losses to extra contestants | −1,648.78 |
| Expected total with four on those same banks | 24,673.12 |

That is a **66.5% immediate increase** on the recorded banks. In 374 of 3,061 banks containing an eligible parent, widening the draw instead decreased the expected count. This calculation never bred from the alternate winners. A change in selection can also reshape future banks and eliminate those parents earlier. [Checkpoint 14](checkpoint-14-handoff.md) measures both effects.

At 5,120 matched pairs, scaling the control's recorded exposure tenfold would give a summed direct insertion weight of 4.85 after the opening or 5.09 including it. The trial may still leave repair rates unresolved. For example, even five pairs favoring one width and none favoring the other give a two-sided exact p of 0.0625. The decision rests on confirmed behavior. The access measurements help explain it.

Run the [CPU build](../README.md#run-the-reference-checks) and then run the following from the repository root. The probe requires no desktop archive and creates no new experimental populations.

```sh
python3 -B tools/tournament_probe.py build/algo-evolve
```
