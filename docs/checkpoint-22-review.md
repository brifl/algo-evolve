# Checkpoint 22 — Controlled Research

**One early edit still controlled whether the program could write at all.** On island 76, removing a branch that first enabled rereading erased every nonzero answer. Restoring it recovered every answer and charge. The other three paths gave us two unresolved mappings and one simultaneous gain. **0 of 4 first gains across 3 starting pairs met the specific reuse criterion.** Only one allowed an endpoint intervention, so this leaves open how often an earlier strategy survived.

[Brief](results/checkpoint-22/summary.md) · [Question and rules](checkpoint-22-handoff.md) · [Frozen events and programs](results/checkpoint-22/plan.json) · [Counts, costs and counterexamples](results/checkpoint-22/results.json) · [Verification commands](checkpoint-22-run.md)

## What the branches acquired

A asks for the latest value immediately after a write. B adds repeated reads and replacement. C interleaves two addressed channels. Each birth below follows the actual parent of the next slot back from the first sampled ABC export. A birth is the child's position on that path. An island could have had a different working program earlier.

| Island · start · schedule | First A | First B and AB | First C and ABC | ABC export | Samples checked |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 · 30 · Progressive | 1,168 | 1,376 | 2,250 | 2,304 | 37 |
| 61 · 30 · Mixed | 1,168 | 1,376 | 3,127 | 3,136 | 50 |
| 71 · 35 · Mixed | 1,565 | 4,019 | 4,019 | 4,032 | 64 |
| 76 · 38 · Progressive | 265 | 1,262 | 2,203 | 2,240 | 36 |

No founder passed B. On these paths every B transition also changed AB, and every C transition also changed ABC. These are screen results at every birth. The table below checks the selected changes on the original confirmation bank. Each triple gives passing traces out of 192 each for A, B and C. A task requires all 192.

| Island | Event | Birth | Parent A / B / C | Child A / B / C | Test at the fixed export |
| ---: | --- | ---: | --- | --- | --- |
| 60 | First | 1,376 | 192 / 0 / 0 | 192 / 192 / 0 | Unresolved after factoring |
| 60 | Last distinct | 2,250 | 192 / 48 / 120 | 192 / 192 / 192 | Simultaneous with first ABC |
| 61 | First | 1,376 | 192 / 0 / 0 | 192 / 192 / 0 | Unresolved after factoring |
| 61 | Last distinct | 3,127 | 192 / 0 / 96 | 192 / 192 / 192 | Simultaneous with first ABC |
| 71 | First and only | 4,019 | 192 / 144 / 114 | 192 / 192 / 192 | Simultaneous with first ABC |
| 76 | First | 1,262 | 0 / 0 / 0 | 192 / 192 / 0 | Broad loss of A, B and C |
| 76 | Last distinct | 2,213 | 48 / 48 / 0 | 192 / 192 / 192 | Unresolved after factoring |

All seven changes reversed to the exact parent and reapplied to the exact child. All seven B transitions confirmed. The primary outcomes were **0/4 specific, 1/4 broad regression, 1/4 simultaneous and 2/4 unresolved**. The three secondary events across two pairs yielded **0/3 specific, 2/3 simultaneous and 1/3 unresolved**. They cannot replace the first gains. The rule for simultaneous acquisition refers to the **first** ABC on the path. Island 76 already had ABC before 2,213.

## How each program worked

The world supplied an operation port, channel numbers usable as private addresses, a zero payload for reads and exclusively nonzero payloads for writes. Registers reset every frame. Private words persist. The lineages supplied the programs below. Instruction positions start at zero.

### Pair 30 · Islands 60 and 61

Both paths used the same idea at birth 1,376. The parent loaded word 0 and returned its old value, then stored the payload into word 0. A read therefore erased the very value it returned. The child added `ST 2 3` after that store. Register 2 held the operation code. On a read, the new store put the old value back into word 0. On a write, it sent the old value to word 1, leaving the new payload in word 0. Both branches went from 0 to 192 B passes. Count this starting pair once.

At 1,378 each branch combined both stores into a call, with bindings `CALL 0 6 1 2 3` on 60 and `CALL 0 7 1 2 3` on 61. The frozen mapping stops when the tracked row enters a factored body. Neither case has a verified single-row inverse through those bindings. Removing the entire call would also remove the earlier store. The resemblance of a later instruction cannot establish descent.

- **60** lost A and B at 2,069 and regained A at 2,131. Before 2,250, a jump on the channel number skipped restoration on nonzero channels. Deleting `JNZ 5 9` let reads restore the old value at any requested address. The remaining payload branch skips restoration on writes. B returned with the first ABC. C slipped at 2,252 and returned at 2,254. The export still writes the payload first and repairs the word on reads.
- **61** lost B at 1,460. It lost and recovered A at 1,208 → 1,211, 1,461 → 1,471, 1,887 → 1,888 and 2,406 → 2,407. At 3,127, inserting `END` just after output stopped a read before it could store zero. A nonzero payload jumps straight to the store. This regained B and first reached ABC. The export prevents the destructive write altogether.

### Pair 35 · Island 71

A disappeared for one birth at 2,669 and again at 2,921. It returned at 2,670 and 2,922. Until 4,019, the read path returned the requested value but also cleared word 0. The inserted `LD 3 5` saved word 0 in register 3 while register 5 still held zero. A later load obtained the requested answer. The read's zero payload then supplied address 0 for `ST 0 3`, restoring the saved word. Nonzero writes skip to that store with the requested address and payload intact. B and C first passed together. There was no earlier successful B edit to test for reuse.

### Pair 38 · Island 76

The parent at 1,261 had just lost A. It sent every store to word 3 while reading word 0. Inserting `JNZ 7 4` at row 1 let a nonzero payload skip both the assignment of address 3 and the load. The default address was zero, so writes now reached the word that reads used. Reads still stored zero into scratch word 3. A and B succeeded together.

A and B fell at 2,189 and returned with C at 2,203. All three fell at 2,212. At 2,213, adding `ADD 1 2 7` before the load made the read address equal to the channel plus the zero read payload. Previously the load always read word 0. All three tasks returned. At 2,218 the addition and load became `CALL 0 1 2 7 1`. That secondary edit has no verified local inverse across the call.

The **first** jump survived. The receipts track it to row 2 targeting row 5 at export 2,240. This was the only eligible endpoint reversion.

```text
IN  7 2    read payload
IN  2 1    read channel
JNZ 7 5    nonzero payload goes to the store   ← remove only this row
LD  7 2    replace register 7 with the old word
OUT 7      return that word
ST  2 7    store register 7 at the requested channel
```

Without the jump, even a write loads the old word over the incoming payload and stores the old word back. Starting from empty memory, every answer stays zero. The first A trace expected `[0, 47174, 23168, 43623]` and received four zeros with normal completion. This edit remained necessary for general service even though the code around it changed.

## The paired intervention

Each C template generated two histories differing only in the channel read at frame 3. One reads the channel that must stay intact. The other reads the channel about to be overwritten. Both must give the same final two answers. These are 192 matched diagnostics from known cases.

To qualify, a reversion had to preserve perfect A, lose B and C, and make at least one repeated case fail only on the final untouched value while the overwritten partner passed. Both cases had to finish normally, with no discordances in the reverse direction across the bank.

Every original export and serialization sham passed both members of all 192 pairs. On 76, restoring the branch also passed all 192 pairs. Original, sham and applicable restoration matched byte for byte and on every output, stop and charge. **Reversion failed both members in 192/192 pairs**, always at the intervening read, before the final queries. Both directions of whole-trace discordance and both directions of untouched-value discordance were zero. There were zero selective, replacement-only, both-final-only or stopped pairs.

| 76 variant | Bytes | Task | Passed / 192 | First touches | Work | Actual bill |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Original, sham or restored | 52 | A | 192 | 192 | 6,912 | 13,152 |
| Same | 52 | B | 192 | 192 | 6,144 | 12,384 |
| Same | 52 | C or either twin bank, each | 192 | 384 | 6,912 | 19,392 |
| Reverted | 44 | A | 0 | 192 | 6,720 | 12,960 |
| Reverted | 44 | B | 0 | 192 | 5,760 | 12,000 |
| Reverted | 44 | C or either twin bank, each | 0 | 384 | 6,720 | 19,200 |

All 23,424 measured trials completed with zero faults. The [JSON](results/checkpoint-22/results.json) records each variant's per-task charges, answer counts, statuses and first failure. Identical controls reference their original after comparison. A lower bill for a failed program says nothing about efficiency at matched service.

## Recommendation for Checkpoint 23 — Algorithm Discovery

**Make writing zero consequential.** Keep direct channel addressing, the operation port and a matched nonzero-write control. After writing 41 to one channel, either write zero there or read it. The next two reads must yield 0, 0 in the first history and 41, 41 in the second. The distinguishing input at the fork is the operation bit. Freeze fresh cases and the budget in design review.

Every export uses the nonzero-payload convention. Island 76 shows how deeply that shortcut can participate in storage. Pair 30 shows that an earlier solution could also use the explicit operation input. This makes operation-sensitive replacement a focused next question. Keep opaque keys for a separate treatment. These selected paths cannot establish a population reuse rate or whether the first edit made later discovery easier.
