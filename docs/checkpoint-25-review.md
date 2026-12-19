# Checkpoint 25 — Controlled Research · The loss tied its parent

**Losing zero replacement bought no immediate advantage on ordinary requests.** At birth 2,000 the parent and child both cost 758 credits, used 68 bytes and tied on all 64 Nonzero panels. Every answer matched, including the wrong ones. The bill first fell below 758 at birth **2,020**. On Zero the loss immediately made service worse and cost six more credits per panel.

[Protocol](checkpoint-25-handoff.md) · [Frozen event and inverse](results/checkpoint-25/plan.json) · [All 128 edits and copies](results/checkpoint-25/ledger.md) · [Results and discordances](results/checkpoint-25/results.json) · [Verification and commands](checkpoint-25-run.md)

## One change turned a write into a read

Both paths started in founder slot 23 of [pair 120](checkpoint-23-review.md#pair-120-took-two-routes). We followed 240's first ordinary ABC nomination at 2,112 and 241's first joint ABC nomination at 3,776. A tests immediate recall, B adds rereading and replacement, C interleaves two channels. Joint service requires ordinary and zero replacements.

Across banks 1,984–2,048 both paths always passed ordinary AB. On 240 the first and last joint AB exit were the same edge, **1,999 slot 28 → 2,000 slot 45**. Both zero tasks failed from there through 2,048. Island 241 passed joint AB at all 65 ages. Neither path passed ordinary C in the interval, so the screen skipped zero C. No exclusions or substitutions.

| Main index | Parent | Child | Effect |
| ---: | --- | --- | --- |
| 0 | `IN 3 0` | **`IN 3 2`** | Read the operation bit or the payload into register 3 |
| 1 | `JNZ 3 6` | same | Jump to the store path when register 3 is nonzero |
| 2–4 | `LD 3 3`, `OUT 3`, `END` | same | Load private word 0 on the zero branch, emit and finish |
| 5 | `MUL 5 5 7` | same | Both paths skip this instruction |
| 6–7 | `IN 2 2`, `ST 0 2` | same | Read the payload and store it in word 0 |

A read carries payload zero. The child takes the same branch when asked to **write** zero, leaving the previous word intact. Undoing operand field 1 at main index 0 recovered the parent exactly. Reapplying it recovered the child. There were no definitions. The jump target stayed at 6. The sham, reversal and restoration matched their respective originals on full trial records, including validity, status, work, charges and touches.

| Confirmation bank | Parent passes / 192 | Child passes / 192 | Child queries returning the old value |
| --- | ---: | ---: | ---: |
| A | 192 | 192 | 0 |
| B | 192 | 192 | 0 |
| Zero A | 192 | 0 | 192 |
| Zero B | 192 | 0 | 288 |

The parent passed 768/768. All 480 child errors followed a written zero. Neither program had other wrong answers, silence or stops in confirmation. In the first zero A trace the child returned 31,182 for zero. In the first zero B trace it returned 988 twice.

The operation test supports the mechanism. The parent passed both sides of 12/12 B twins. The child passed all 12 read sides and returned the old value twice on all 12 zero sides. In pair 0, after reading address 0, writing 49,939 and reading it correctly, the fork changed only the operation bit. The parent ended with 0, 0 after writing zero and 49,939 twice after reading. The child ended with 49,939 twice either way. Every earlier answer was correct.

The same pattern held on **64/64** descriptive boundary pairs across addresses 0–15 and values 1, 2, 41 and 65,535. The generic evaluator handled five reads on the read side. The [JSON](results/checkpoint-25/results.json) lists every discordance by zero-based pair, address, value, outputs and completion.

## What the loss cost

We scored each material against the same 64 panel pairs from generations 1,984–2,047. Each panel contains 12 traces with 48 queries and 32 writes. Positive savings mean parent minus child. Rank uses policy P without slot priority. All traces completed, so adjusted expense equals the bill throughout.

| Inputs | Read work | Write work | First touches / credits | Bill | Minimum hits | Total hits / 48 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nonzero, both programs | 240 | 128 | 12 / 390 | 758 | 10 | 42–44 |
| Zero, parent | 240 | 128 | 12 / 390 | 758 | 17 | 42–44 |
| Zero, child | 240 | 134 | 12 / 390 | 764 | 10 | 35–38 |

| Panels | Sum saved | Mean | Range | Cheaper / equal / dearer | Child rank wins / ties / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nonzero | 0 | 0 | 0 to 0 | 0 / 64 / 0 | 0 / 64 / 0 |
| Zero | −384 | −6 | −6 to −6 | 0 / 0 / 64 | 0 / 0 / 64 |

All 3,072 Nonzero responses matched, including validity and C errors. On Zero each of six zero writes took the five-instruction read path instead of the four-instruction store path. Eight answers changed on every panel. Seven written-zero hits became misses. The remaining change was an interleaved nonzero query, wrong on both programs 37 times and corrected by the child 27 times. Unwritten answers stayed fixed. Ranking compares the smaller of correct nonzero and zero counts first. The zero count includes unwritten queries.

## How 32 credits accumulated

The [constructed controls](fixtures/zero-loss-v1.json) distinguish an immediate 80-credit saving from a loss followed by a saving. The actual path shared the delayed control's input change, store change and deletion, with intervening edits. That control ended at 88 bytes. The observed lineage reached 44.

| Birth on 240 | Recorded change | Nonzero bill after | Zero bill after |
| ---: | --- | ---: | ---: |
| 2,000 | Test payload instead of operation | 758 | 764 |
| 2,003 / 2,005 | Add then remove `JNZ 6 8` after the store | 790 → 758 | 790 → 764 |
| 2,013 | `ST 0 2` → `ST 0 3`. The store now uses the payload already in register 3 | 758 | 764 |
| 2,016 | Insert `JNZ 6 6` before the store | 790 | 790 |
| 2,017 | Delete the redundant `IN 2 2` | 758 | 764 |
| 2,020 | Delete `JNZ 6 6` | **726** | **738** |

Register 6 starts at zero, so both added jumps cost work without taking the branch. Deleting the reload saved one instruction per nonzero write. That canceled the second jump's cost. Removing the jump then put the lineage ahead. On Nonzero, write work ended at 96 and read work stayed at 240. On Zero only 26 writes used the shorter path. Across all 128 edges the sole output change was the loss on Zero. No edge changed first-touch charges.

| Path and births | Nonzero credits saved over 64 panels | Zero credits saved over 64 panels | Bytes saved |
| --- | ---: | ---: | ---: |
| 240 before | 0 | 0 | 28 |
| 240 at 2,000 | 0 | −384 | 0 |
| 240 after | +2,048 | +1,664 | 24 |
| **240 net** | **+2,048** | **+1,280** | **52** |
| 241 before | 0 | 0 | 0 |
| 241 at 2,000 | 0 | 0 | −8 |
| 241 after | 0 | 0 | 16 |
| **241 net** | **0** | **0** | **8** |

Every Nonzero panel reconciled to +32 on 240. Size fell from 96 to 68 to 44 bytes. Zero's net +20 per panel includes unequal service. On 241, adding and removing an opening add at 1,994/1,996 cost then recovered 80 per panel. A trailing load at 2,001/2,002 cost then recovered 32. At the matched birth 2,000, slots 47 → 39, `IN 6 3` landed in skipped code. The jump rebased from 6 to 7. Size grew from 68 to 76 bytes and rank worsened on every panel of both arms. Service stayed fixed at 758 credits. At 2,048 it occupied 60 bytes.

## Recommendation for Checkpoint 26 — Algorithm Discovery

**Compare regularly spaced zero requests with clustered requests at equal total exposure.** Give fresh paired starts the same multiset of panels within fixed blocks. Change their order to vary the gaps without changing total requests, prices, wallets, answer frequencies or search effort. Balance block phase across pairs. Freeze the schedules before launch. Keep the original Checkpoint 23 comparison intact.

Measure first joint AB appearance separately from losses, recoveries and progression to verified joint ABC. Sample at the same ages in both arms and retain ancestry across exposure gaps. Track ordinary ABC as a possible cost. Keep independent confirmation, transfer, operation and state checks, and predeclare small-value and address coverage. Require at least two independent starting pairs for recurrence. Seek a new operator budget after review.

This one shared start shows a window in which the shortcut tied on ordinary service and lost under zero exposure. It cannot tell us why the child survived, whether the loss made later simplification more accessible, or how often either route occurs. These were head-to-head comparisons. No tournament was reconstructed.
