# Checkpoint 14 · Wider tournaments produced more confirmed repairs

**T4 repaired 47 of 2,560 populations. T2 repaired 9 of 2,560.** Four contestants added 14.84 confirmed populations per 1,000 at the same proposal budget. The [frozen decision](tournament-v1.md#screen-and-decision) favors T4. The advantage survived when we looked only at the final winner, but final selection also discarded some working repairs.

The run took **6 minutes 33 seconds** on robot1-x. [Elapsed time and scale limits](checkpoint-14-scale.md) explain why a larger study is practical and where the work went. [Verification and reproduction](checkpoint-14-run.md) cover the original archive, independent checks and CPU replay.

## What counted

We supplied a protected reader in 63 slots and the reader plus a comparison in slot 63. Each population had to finish the update mechanism. We kept late reads, full first-touch pricing, 16 scored generations and 945 nonelite proposals per population. T4 continued the same parent stream for two more draws. Everything else followed the [matched design](checkpoint-14-handoff.md).

Each arm sealed the first perfect non-founder, if any, and its best final program before fresh scoring. A choice needed all 96 service and 64 confirmation cases correct with normal completion. Each population counted at most once.

| Screen | T2 | T4 | T4 minus T2 per 1,000 |
| --- | ---: | ---: | ---: |
| Either choice, primary | 9/2,560 (0.352%) | 47/2,560 (1.836%) | +14.84 |
| First choice | 9/2,560 | 46/2,560 | +14.45 |
| Final choice | 8/2,560 | 36/2,560 | +10.94 |
| Both choices within one population | 8/2,560 | 35/2,560 | +10.55 |

Across the [2,560 pairs](results/checkpoint-14/pairs.csv), 2,504 had neither arm confirm, zero had both, 9 had T2 alone and 47 had T4 alone. The two-sided exact paired test gave **p = 2.572 × 10⁻⁷**. T4 took 47/56 discordances (83.93%, exact 95% interval 71.67–92.38%). That interval describes the direction among discordances. Only the either-choice comparison determined the decision.

The [99 passing choices](results/checkpoint-14/passes.csv) represent [65 distinct programs](results/checkpoint-14/programs.json) and 56 distinct block and root origins. All 56 descended from slot 63. No ordinary resident line confirmed. Every passing choice scored 0/16 on deletion and 0/16 on second-key retrieval. Another 83 T4 final choices passed deletion alone. None passed second-key retrieval. The evidence supports completing a supplied one-key reader.

The strongest alternative explanation for the size of the advantage is visibility. T4 produced 120 first-perfect choices to T2's 34. A width that keeps a repair visible at either checkpoint can win even if the two widths generate the same number of transient repairs. The experiment measures the yield of this screen. It cannot count every repair ever born.

## How wider draws changed access

An eligible parent retained the supplied main code continuously. It could change unused definitions. For each scored bank we checked who would win with the first two slots and with all four. Only the assigned width produced children.

| Parent generations | A · T2 bank, two | B · T2 bank, four | C · T4 bank, two | D · T4 bank, four |
| --- | ---: | ---: | ---: | ---: |
| Opening | 4,363 | 8,582 | 4,363 | 8,582 |
| 1–14 | 78,485 | 131,313 | 149,896 | 209,907 |

At opening both history differences were zero. Each bank gained 4,223 eligible winners and displaced four. Later, the increase of **131,422 proposals** averaged 51.34 per pair (95% whole-pair bootstrap interval 48.68–54.03). It was positive in 1,731 pairs, negative in 385 and zero in 444.

| Later path | Extra draws on a fixed bank | Accumulated bank differences |
| --- | ---: | ---: |
| Through B | B − A = 52,828 (61,313 promotions less 8,485 displacements) | D − B = 78,594 |
| Through C | D − C = 60,011 (86,028 promotions less 26,017 displacements) | C − A = 71,411 |

Both paths reconciled within every pair. Immediate widening on T2 banks added 67.3%, close to the [prior replay's 66.5%](checkpoint-13-review.md#holding-the-population-fixed). The two histories differ in every inherited consequence of earlier selections. The [audit](results/checkpoint-14/audit.json) gives both paths and diagnostic intervals from 4,096 whole-pair resamples.

| Later destinations or parent property | T2 | T4 |
| --- | ---: | ---: |
| No eligible parent left | 1,257,732 | 1,307,313 |
| Eligible available, none drawn | 912,839 | 647,660 |
| Drawn and beaten | 8,864 | 93,040 |
| Won | 78,485 | 209,907 |
| Distinct reproducing slots per bank | 36.20 | 28.03 |
| Distinct reproducing programs per bank | 33.92 | 23.88 |
| Wins with exact material continuously intact | 11,430 | 20,129 |
| Wins after a library change | 67,055 | 189,778 |
| Sum of two-site operation weights S | 2.588 | 7.402 |
| Same wins at original odds S₀ | 2.184 | 5.842 |

Wider tournaments concentrated reproduction. In [generation 3](results/checkpoint-14/generations.csv) T4 still produced 33,285 eligible proposals against T2's 9,347. By generation 14 only 29 T4 banks and 241 T2 banks retained eligible parents, producing 91 and 1,028 proposals respectively. Extinct banks stay in the denominator. Opening S equaled S₀ at 0.121 and 0.239. S covers two insertion sites on unchanged main code and cannot predict total repair yield.

## What the successful lineages changed

All 12 operation insertions on the frozen two-site route (T2 one, T4 eleven) were captured immediately and had a confirmed final descendant. That accounts for only 12 of the 56 origins. The remaining 44 had already changed main code. The following [structural comparison](results/checkpoint-14/routes.csv) is exploratory. It expands calls, maps their registers back and rebases jumps in the parent immediately before the observed operation read.

| Parent before the read | T2 | T4 |
| --- | ---: | ---: |
| Continuously unchanged main | 1 | 11 |
| Same expanded instructions after main changes | 2 | 8 |
| Same expanded instructions except for the final multiply | 4 | 22 |
| Other parent instructions | 2 | 6 |

The lineages often found the same idea through a different representation. In 54 origins the relevant edit inserted an operation read. Two replaced another instruction. In 55 it wrote register 4. In **block 1151** the lineage first changed the comparison to use register 2 and then inserted `IN 2,0`. The fresh behavior depended on the operation input in all 99 choices. Changing the first operation read to payload broke all 99. In 97 it produced the familiar stale-value error, scoring 84 and 48. Both block 1151 choices instead scored 45 and 16. The intervention tests dependence on the read. It cannot establish that dropping the multiply or factoring code caused the repair.

No last distinct parent of a confirming first choice confirmed. Of the 44 confirming finals, 28 had a confirming prior, so their last change was unnecessary for passing this screen. Both locked repairs and both block 132 controls passed. The payload control failed at 84 and 48. All original-gate passes matched the slice-seven replay.

### Where the screen missed changes

On the continuous-main route we recorded four T2 and nine T4 payload insertions, including one T4 opening hit. Block 1659 shared one such birth across arms. The screen caught two T2 and seven T4 births exactly and a descendant of one further T2 birth. During generations 1–14 the shortcut competed on 21 T2 and 30 T4 panels. Five and eight respectively exposed the zero-update error. Shortcut parents received 76 and 275 proposals. Final scoring added one T2 and two T4 panels, with one further T4 exposure.

In **1659**, T2 later replaced payload with operation at generation 10, slot 26. The corrected program earned a perfect selection score but neither sealed path included it. It has no fresh verdict. In contrast, **T4 block 367** had changed main code before the shortcut appeared. Its first choice scored 84 and 48. A port correction at generation 14 produced the passing prior of the final winner, followed by factoring at generation 15. This was the only final-only success. The frozen direct count excludes that changed-main path.

## One recommendation for design review

**Keep T4 and test whether more varied selection panels preserve working repairs.** The current panel runs one key and value assignment six times across price and wallet settings. Only 36 of 74 perfect T4 final winners confirmed. In the [twelve populations with a confirming first choice and failing final winner](results/checkpoint-14/losses.csv), all twelve final winners were born at generation 15. In ten of the eleven T4 losses, reversing the final change restored confirmed behavior. In all ten, parent and child answered 48/48 on the child's selection panel, and the child saved 12–780 credits. Six saved exactly 12 by deleting a comparison or jump. A parent rescore documents the ranking incentive, even where the parent was no longer present in that final bank.

I propose **32,000 fresh matched pairs**, subject to [new calibration](checkpoint-14-scale.md). Compare the current T4 panel with one that spreads the existing endpoint rotation across the six price and wallet cells. Keep twelve traces, one retention and one update per cell. For example, use phase offsets 0, 8, 1, 9, 2 and 10 modulo 16, with the first cell shared and fresh within-pair keys for the others. Each cell visits all phases. Every panel gets three ordinary and three endpoint assignments and at least one nonzero-to-zero update. Freeze the mapping and disjoint cases before collecting data.

Make **confirmed final yield per population** the primary paired outcome. Retain first and either-choice yield, last-change losses and costs as diagnostics. A stricter panel might discard shortcuts that can later be corrected, as in block 367. Final yield measures the net result. Increasing the sample on the original width question alone has less value. The [Checkpoint 15 design](checkpoint-15-handoff.md#frozen-comparison) adopts this question and matches each setting’s exact examples across arms. The [compact brief](results/checkpoint-14/brief.md) uses the archived table and audit alone.
