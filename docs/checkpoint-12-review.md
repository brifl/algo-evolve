# Checkpoint 12 · Rewarding memory savings helped twice

**Counting first-touch expense in selection increased the late-read advantage by 3.408 proposals per population** for reader 14’s supplied SLT intermediate. The paired SE was 0.177 and the 95% block bootstrap interval was [3.078, 3.758]. The lower endpoint clears the [frozen threshold](memory-cost-v1.md). All 512 matched blocks completed. Changing the opening contest and changing later competition each mattered.

**One family repaired updates.** Its first perfect program and final winner shared one origin. The successful edit came after the lineage had changed its unused library three times. Counting only unchanged programs misses that route. One successful block gives little precision about how pricing affects repair rates.

[Paired blocks](results/checkpoint-12/blocks.csv) · [Estimates and opening switches](results/checkpoint-12/experiment.json) · [Generations and extinction](results/checkpoint-12/generations.csv) · [Controls and misses](results/checkpoint-12/audit.json) · [Passing programs](results/checkpoint-12/reader-229.json) · [Run and verification](checkpoint-12-run.md)

## Separating the opening from later contests

Every wallet paid for work and first touches. Only the expense tie-break changed. F used the actual bill on completed traces and W used primitive work. Both ranked a stopped trace at its opening wallet. The first letter governs generation 0, the second generations 1–14. Final reporting used F everywhere.

The count includes all nonelite proposals from continuously unchanged descendants at generations 1–14, with zeros after extinction. D is late minus early in the same block. Each row has 512 populations per timing. The last three columns count late populations with at least one surviving descendant of the specified kind.

| Schedule | Late mean | Early mean | D | Exact at 2 | Unchanged main at 8 | Any family at 15 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| FF | 4.342 | 0.354 | 3.988 | 295 | 189 | 381 |
| WF | 2.391 | 0.354 | 2.037 | 162 | 117 | 224 |
| FW | 1.828 | 0.354 | 1.475 | 115 | 16 | 74 |
| WW | 0.934 | 0.354 | 0.580 | 65 | 11 | 40 |

| Paired difference in D | Mean | Paired SE | 95% interval | Positive / zero / negative |
| --- | ---: | ---: | ---: | ---: |
| **FF − WW, primary** | **3.408** | **0.177** | **[3.078, 3.758]** | **325 / 187 / 0** |
| FF − WF, opening only with later F | 1.951 | 0.162 | [1.652, 2.273] | 166 / 346 / 0 |
| WF − WW, later only with opening W | 1.457 | 0.127 | [1.219, 1.719] | 159 / 353 / 0 |
| FF − FW, later only with opening F | 2.514 | 0.154 | [2.227, 2.824] | 271 / 240 / 1 |
| FW − WW, opening only with later W | 0.895 | 0.081 | [0.740, 1.059] | 144 / 368 / 0 |

Both diagnostic paths sum to the primary in every block. Through WF the totals were 999 + 746 = 1,745 proposals. Through FW they were 1,287 + 458 = 1,745. The opening effect was larger when later competition also rewarded memory savings. Assigning a fixed percentage to the opening would depend on the order of comparison. Block 14 supplied the lone negative later contrast after an F opening. FW retained one exact parent for one extra proposal at generation 3.

Intervals use 4,096 whole-block resamples with seed 120099. The primary minimum, 10th, 25th, 50th, 75th and 90th percentiles and maximum were 0, 0, 0, 2, 5, 9 and 22. Generations 1 and 2 accounted for 1,211 of the 1,745 additional proposals. The early count agreed across schedules in every block. The late advantage remaining under WW is consistent with primitive work and service also influencing selection. The wallet tariff was held fixed throughout.

## Where the paths separated

The SLT intermediate tied the resident on opening service in all 512 late blocks. In **188**, it used six extra primitives but saved 390 first-touch credits per panel. F chose it as elite in all 188 and W in none. The switch also changed 358 tournament winners. With a W opening, 185 of those 188 families disappeared immediately. These blocks contributed 999 extra proposals to the primary total.

In **260** blocks the intermediate saved both 18 primitives and 390 first-touch credits. All opening parents matched across schedules. Those blocks contributed the other 746 proposals, isolating the effect of later competition. In the remaining **64**, it used 42 extra primitives with no memory saving and left no family after the opening.

No opening parent changed for early SLT, IN-only or reader-only. Early SLT lost the family immediately in 373/512 populations under each schedule. IN-only lost it in 505/512 at either timing and had zero subsequent exact proposals. Reader-only populations carried no supplied mark. The [generation table](results/checkpoint-12/generations.csv) gives all 24 cells. It separates executed work, actual first-touch charges, bills, both possible ranking expenses and the expense used. Blank proposal fields at generation 15 indicate no breeding.

## One successful branch in block 229

The [ancestry and recorded tournaments](results/checkpoint-12/reader-229.json) show how both stages affected this particular route.

1. The world supplied the reader, key comparison and SLT edit at slot 63. WF and WW lost its entire family immediately. FF and FW produced the same three descendants.
2. At generation 1, slots 60 and 0 tied on service in the tournament for destination 60. Slot 60 used 1,170 primitives and paid 2,730 credits. Slot 0 used 1,176 and paid 2,346. FF picked slot 0 and FW picked slot 60. The FW family disappeared by generation 4.
3. In FF the lineage dropped unused definitions 3 and 1, then inserted an addition into unused definition 4. The first deletion ended exact continuity at generation 2. The main program stayed unchanged through generation 4.
4. At generation 5, slot 39 inserted `IN 4,0` at row 9 after the second mismatch jump. On a matching key the supplied SLT could now distinguish GET from PUT and allow replacement on PUT. On the same panel, correct answers rose from 36/48 to 48/48 and completions stayed at 12/12. Work rose from 1,188 to 1,266 and the bill from 2,358 to 2,826. This was the first service gain on both passing paths.
5. Descendants removed the remaining unused definitions. The final winner occupied 164 bytes, down from 232 at the first pass. Both main programs exactly matched the [locked reader 14 repair](checkpoint-10-review.md). Their libraries differed from that repair. [Checkpoint 11](checkpoint-11-review.md) found the operation read on the other side of the jump.

| Choice or replay | Original | Confirmation | Work on all 192 | Bill |
| --- | ---: | ---: | ---: | ---: |
| First perfect and final, each | 96/96 | 64/64 | 22,588 | 47,548 |
| Undo the first passer’s operation read | 20/96 | 4/64 | 21,552 | 43,898 |
| Restore the final winner’s last deleted definition | 96/96 | 64/64 | 22,588 | 47,548 |
| Read payload in place of operation, each | 84/96 | 48/64 | 22,588 | 47,548 |

Both slice-seven replays matched every receipt. Restoring the last definition raised size to 184 bytes and left execution unchanged. The targeted substitutions preserved work, bill and completion but returned stale values on 12 original and 16 confirmation traces. Every such miss followed a nonzero-to-zero update. The crossed cases separate that failure from timing and price.

Both known repairs and both block 132 controls passed all 160 required traces. The payload control reproduced the same misses, as did six first-perfect choices from three distinct programs. All four positive controls and both new passes scored 0/16 on live deletion and 0/16 on second-key retrieval.

One of 12,288 final choices and one of 26 first-perfect choices passed both gates. The 26 first-perfect choices represented eight distinct programs. Both passes belonged to the same seeded origin in late SLT FF, **1/512** in that cell and zero in each other cell. No supplied founder was counted. Resident lines in seeded populations contributed 7,566 finals and eight first choices, reader-only populations 4,096 and four, and seeded lines 626 and 14. Only the final winner’s last distinct parent passed both gates. Six finals passed deletion alone and none passed second-key retrieval.

## Recommendation for design review

**Measure access to the functional edit on the archived, unchanged main programs.** Late FF yielded 14,821 proposals from parents with continuously unchanged main code, including 2,223 with wholly unchanged material. Late WW yielded 1,582 and 478. A library edit can change mutation odds even when the program calls no definitions. No population produced the locked repair bytes by any route. The frozen exact-target estimates remain specific to that material.

For a bounded offline follow-up, reconstruct those parents and compute the existing mutation rule’s probability of inserting the operation read on either side of the jump. Contrast the corresponding payload reads and compare the paired totals across schedules. This would distinguish a larger pool of surviving parents from a higher chance of a useful edit per proposal. It would also test how much the exact count overlooks without inferring a repair rate from one family. No additional population run or transfer is open.

## Independent design review

**Accept the opportunity result.** The nine estimates and their intervals reproduced from 512 paired rows with the frozen resampling rule. The [generation totals](results/checkpoint-12/generations.csv) reconcile with the proposal counts and bills. The pinned revision reproduced all 118 input hashes and the manifest. CPU replay of the eight blocks containing the 26 first-perfect choices reproduced their material hashes and scores, the controls, block 229's family histories across schedules, and both winning paths, reversions and port substitutions. The original raw archive audit remains on robot1-x.

The two stages reinforced each other. The post-hoc interaction D(FF) − D(WF) − D(FW) + D(WW) averaged **1.057 additional proposals** beyond the sum of the two single-stage effects relative to WW. The paired bootstrap interval was [0.838, 1.297]. This is exploratory. One successful origin cannot establish a change in the probability of repair.

[Targeted replays](library-access.md) reproduced both the Checkpoint 11 and 12 repairs. In block 229, adding an unused row made this particular next draw succeed while making a fresh successful insertion slightly less likely. The [Checkpoint 13 archive study](checkpoint-13-handoff.md) adopts the proposed accounting and separately measures chances to correct three near misses.

A CPU-only build revealed that the archive test unconditionally requested CUDA for its last engineering block. Passing the selected backend to the test workload restored all 12 reference checks. The production default remains CUDA. The archived run and pinned source are unchanged.
