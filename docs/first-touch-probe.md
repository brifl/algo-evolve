# Why the successful family got a chance

[Checkpoint 11](checkpoint-11-review.md) recorded one independent repair from a supplied intermediate. **The founder of that family would have left no offspring in the same opening contests if expense had counted only primitive work.** This is a one-generation counterfactual. Other families could still have succeeded.

## Replay the first decision

In block 132, reader 14, late reads and competitive reproduction, 63 copies of the starting reader faced one copy of the supplied SLT intermediate in slot 63. Every program answered 12 of 24 live and all 24 missing queries correctly and completed all 12 traces.

| Opening cost across those traces | Reader | SLT intermediate |
| --- | ---: | ---: |
| Primitive work | 1,206 | 1,212 |
| Charges for first access to each word | 1,560 | 1,170 |
| Billed credits | 2,766 | 2,382 |

The intermediate ran six extra operations and saved 390 credits on memory. It won the elite slot and both tournaments it entered. Destination 25 drew slots 63 and 7. Destination 52 drew 11 and 63. Comparing work alone makes it lose all three. The [recorded ancestry](results/checkpoint-11/audit.json) of the successful program passes through that elite copy.

For each of 256 opening blocks we replayed both programs at each timing, held the contestants fixed and changed only the comparison of completed expense. There were no service differences or expense ties.

| Timing | SLT wins with all charges | SLT wins counting work alone |
| --- | ---: | ---: |
| Late | 224 | 126 |
| Early | 62 | 62 |

Of the 98 late populations that switched, 96 would lose the supplied family at the first transition. In two a self-draw still selects slot 63. The 98 blocks account for 531 of the observed 1,225 extra opportunities. That sum is descriptive. A counterfactual for later generations requires [new matched runs](checkpoint-12-handoff.md).

## One input separates a repair from a shortcut

We replayed the 85 first-perfect choices in the 14 blocks where they appeared, verified all 15 distinct programs against the reported hashes and challenge scores, and reconstructed both [block 132 programs](results/checkpoint-11/reader-132.json) and their last-change reversions. The seven programs that passed 84/96 had failed on updates to zero. On the original challenge those updates always replaced 65,535 at price 1.

A separate check crossed keys 0, 17 and 65,535, previous values 7 and 65,535, new values 0 and 13, two prices, three wallets and two read schedules. Each case asked twice for the updated key with missing queries interleaved. All traces completed.

| Program | Updated to 0 | Updated to 13 |
| --- | ---: | ---: |
| Each of the seven shortcuts | 0/72 | 72/72 |
| First and final programs from block 132, each | 72/72 | 72/72 |
| First program from 132 with its operation input changed to the payload | 0/72 | 72/72 |
| Shortcut from 188 with its payload input changed to the operation | 72/72 | 72/72 |

Blocks 132 and 188 read different ports at row 8. The payload port returns zero both for a GET and for a PUT of zero. The operation port distinguishes those events. Changing that one operand reversed the failure in both directions on these cases. These were post-hoc interventions on copies, with no feedback to evolution.

## What the lineage built

The first successful program appeared in generation 3. Its final descendant used 168 bytes versus 244, and saved 816 primitive executions across 816 challenge frames. Its library contains a two-addition definition with one call site. That is evidence of factoring. Multiple uses or improved adaptability would need separate tests. Dropping unused definitions and deleting the trailing multiply account for the net savings. Factoring itself added 12 encoded bytes.

The [reference probe](../tools/first_touch_probe.py) uses committed inputs and deterministic CPU replay. It reads no desktop archive. Run from the repository root with the [reference build](../README.md#run-the-reference-checks).

```sh
python3 -B tools/first_touch_probe.py build/algo-evolve
```
