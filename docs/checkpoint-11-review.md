# Checkpoint 11 · Delaying the first read gave one repair step more chances

**Reader 14’s supplied SLT intermediate gained 4.785 subsequent mutation opportunities per population** when all reads followed the second write, after subtracting the neutral timing difference. The paired SE was 0.315. The 95% block bootstrap interval [4.184, 5.430] clears the [frozen directional threshold](opportunity-v1.md). All 256 blocks completed. All 1,536 neutral timing pairs matched on material, parents and edits throughout.

**One lineage repaired updates and later cut its cost.** The two passing programs share one origin. The world supplied the reader, its hand-written key comparison and the SLT edit. Ordinary mutation supplied an operation-code read that made the comparison useful. No reader-only population yielded a passing choice.

[Block contrasts](results/checkpoint-11/blocks.csv) · [All 24 cells, uncertainty and extinction curves](results/checkpoint-11/experiment.json) · [Ancestry, controls and reversions](results/checkpoint-11/audit.json) · [Run and verification](checkpoint-11-run.md)

## Why timing mattered

The primary count includes all nonelite proposals from continuously unchanged descendants at generations 1–14. Extinct populations contribute zeros. Every row below includes 256 populations per timing. Survival counts refer to the start of each scored generation. The last column counts populations with at least one descendant that had undergone a material change.

| Reader 14 SLT-first | Mean count | Alive at 1 | At 2 | At 4 | At 8 | At 10 | Changed family still present at 15 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P late | 5.137 | 224 | 168 | 51 | 4 | 0 | 198 |
| P early | 0.352 | 63 | 12 | 2 | 0 | 0 | 8 |
| Neutral, each timing | 0.234 | 47 | 8 | 0 | 0 | 0 | 32 |

The paired contrast was positive in 184 blocks, zero in 71 and negative in one. Its minimum, 10th, 25th, 50th, 75th, 90th percentiles and maximum were −1, 0, 0, 4, 7, 11 and 30. The other three timing interactions were zero in every block.

At generation zero the SLT intermediate tied the resident on present answers, absent answers and completed traces in every comparison. **Expense decided the winner.** It was cheaper in 224 late blocks and 62 early blocks. In the 162 blocks where the initial winner switched, the contrast summed to 1,064 of the total 1,225 extra opportunities.

The [exploratory breakdown](results/checkpoint-11/diagnostics.json) points to the cost of first accessing memory. On all 224 late openings with a nonzero stored key, the intermediate saved exactly 390 first-touch credits per panel. In 98 of those blocks it even ran six more primitives. The [earlier probe](checkpoint-10-review.md) explains the trade. A matching GET can erase the stored value, sacrificing a repeat hit. With both writes first, the intermediate can answer the update once and avoid accessing two extra words on that history. Across three wallets at prices 1 and 64, two words cost 390 credits. Moving one GET earlier erased the entire first-touch saving.

The contrast averaged +5.734 in the 128 blocks starting with randomized inputs and +3.836 in the 128 starting with endpoint inputs. Every block subsequently saw both. Generations 1 and 2 contributed 811 of the 1,225 extra opportunities. By generation 10 all continuous marks were gone.

## One repair outside the exact targets

Every population supplied its best final program. Another 85 choices were the first non-founder programs to score perfectly in their population. One of 6,144 final choices and one of 85 first choices passed all 96 required fresh traces. Those 85 selections represented just 15 distinct programs from 14 blocks. All 81 first choices from reader 56 failed.

Both passes came from **block 132, reader 14 SLT-first, late P**. That is 1/256 populations in this cell, 0/256 in its early P partner, 0/512 in the corresponding neutral cells and 0/2,048 across reader-only banks. One success gives little evidence about differences in repair rates.

1. Slot 63 became the elite. At generation 2, slot 16 lost unused definition 0. Its main program still matched the SLT intermediate. This change ended the continuous mark on that branch.
2. At generation 3, slot 8 inserted `IN 4,0` at row 8, just **before** the second mismatch jump. The [Checkpoint 10 repair](checkpoint-10-review.md) put it just after. The jump reads register 5. On a match the supplied SLT now compares operation code with occupancy, preserving the value on GET and allowing replacement on PUT. Both new programs matched the known reader 14 repair’s outputs and stop status on all 128 challenges.
3. Descendants dropped four more unused definitions, factored two additions into a call, then removed an unused trailing multiply at generation 14. The generation 15 winner descended from slot 8. Its encoded size was 168 bytes, down from 244 at the first pass.

| Sealed choice | Required | Undo last material change | Work over 128 cases | Work after undo |
| --- | ---: | ---: | ---: | ---: |
| First perfect, generation 3 | 96/96 | 20/96 | 14,569 | 13,916 |
| Final, generation 15 | 96/96 | 96/96 | 13,753 | 14,569 |

Both slice-seven replays matched. Removing the input read broke repeated service. On fresh ID 0 after an unrelated write, the two live replies changed from [16198, 16198] to [16198, 0]. Restoring the multiply cost exactly one primitive and one credit per frame across 816 frames, with identical outputs. The final program spent 30,393 credits versus 31,209 for its reversion. The reversion matched the first passer’s outputs, status, work and bill on every case.

**A shortcut failed on zero.** All 85 first choices completed every challenge. Seven distinct programs, accounting for 44 choices, passed 84/96. All seven missed precisely the 12 update and repeated-write cases that replaced 65,535 with zero. Every wrong reply was the stale 65,536 instead of 1. In block 188, for example, reader 14 acquired `IN 4,2` in the same position as the successful `IN 4,0`. Port 2 reads zero on both GET and PUT of zero. This pattern is exploratory. Those inputs also shared price 1 and the previous payload.

Both known controls passed 96/96. They and the two new choices each scored 0/16 on live deletion and 0/16 on second-key retrieval. Across final choices, 833/6,144 passed deletion alone and none passed second-key retrieval. Returning zero can satisfy deletion without retaining anything.

## Exact completion was rare under the model

No marked proposal directly completed either locked repair. No other path arrived at those bytes. The successful family illustrates two exclusions at once, a prior library change and a different insertion site.

For reader 14 SLT-first the stopped count T includes generation zero. Its mean was 6.832 late and 0.809 early under P, and 1.242 at either neutral timing. Under independent uniform draws, multiplying by 3/215600 estimates conditional direct completion at 0.00951%, 0.00113% and 0.00173% respectively.

The table gives **modeled direct completions per trillion independent initial proposals** with 95% whole-block bootstrap intervals. Each estimate sums the two [first-proposal weights](repair-access.md) times their conditional estimates. It assumes admission of a matching first proposal into the specified resident bank. These estimates apply to two specific sequences of bytes. Zero hits leave the possibility of exact repair open. The model cannot predict waiting times for functional solutions.

| Reader | P late | P early | Neutral, each timing |
| --- | ---: | ---: | ---: |
| 14 | 85.40 [77.66, 93.96] | 10.36 [7.59, 13.43] | 30.95 [26.57, 35.81] |
| 56 | 1.51 [0.30, 3.33] | 1.51 [0.30, 3.33] | 96.58 [82.95, 111.71] |

## Recommendation for design review

**Test whether rewarding first-touch savings keeps the intermediate alive.** Pair P with an arm that subtracts first-touch charges from the expense tie-break on completed traces only. Continue debiting every wallet in full and preserve penalties for stopped traces, byte tie-breaks, priorities and mutation streams. Compare the late-minus-early effect on unchanged opportunities between arms. A smaller gap would implicate the ranking reward for memory savings. The current experiment cannot separate that reward from differences in primitive work and later service. The follow-up design below tests this proposal.

## Independent design review

**Accept the opportunity result.** The 256 block contrasts and their bootstrap interval reproduce from the committed data. We checked all 110 frozen inputs at the pinned revision and replayed the 85 first-perfect choices on the CPU. The raw desktop archive remains on robot1-x.

In a [post-hoc replay](first-touch-probe.md), holding the original opening draws fixed and counting only work in the expense comparison switched the elite in 98 late blocks and no early blocks. In 96 of those 98, including block 132, the supplied family would have had no offspring. [Checkpoint 12](checkpoint-12-handoff.md) will test the opening and later effects separately on fresh blocks.

The same replay separated operation identity from payload. Substituting the payload input in the first successful program broke all 72 tests of updates to zero. The reciprocal edit fixed all 72 in a near miss. Preserve both [successful programs](results/checkpoint-11/reader-132.json) as evaluator controls. Count them as one origin. The effect on the probability of completing a repair remains open.
