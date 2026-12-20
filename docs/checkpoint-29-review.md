# Checkpoint 29 — Algorithm Discovery · Recall survived a read but failed a decoy

**Neither arm produced a nominee in 512 matched starts.** The recurrence threshold was two independently verified Opaque origins. One Opaque program kept the value across rereads and correctly handled overwriting with zero. It ignored the key. In the next selection round it lost every tournament it entered, even though it answered six more queries correctly than each winner.

[Fixed protocol](association-v1.md) · [Results, programs and draws](results/checkpoint-29/review.json) · [Read-only analysis](../tools/association_review.py) · [Reproduction](checkpoint-29-run.md#verified-completion)

## What the null result means

Each fresh founder bank started two isolated islands. Addressed keys fit in the 16 private words as addresses. Opaque keys were at least 16. Both arms had an operation bit, payload, price and the same sequence of requests. A tested immediate recall, B rereading and replacement, and F rejecting one decoy among four reads. Joint success required both ordinary and zero replacements.

| Outcome | Addressed | Opaque |
| --- | ---: | ---: |
| Islands without a nomination | 512 | 512 |
| Verified one-entry origins | 0 | 0 |
| Terminal islands with a joint ABF carrier | 0 | 0 |
| Joint C among verified origins | 0/0 | 0/0 |
| Descriptive near misses passing joint A on confirmation | 175 | 173 |
| Of these, also passing joint B | 0 | 1 |
| Terminal slot 0 passing joint B | 0 | 0 |

Opaque only 0, Addressed only 0, both 0, neither 512. The difference was 0 per 1,000 pairs. The exact paired p-value was 1. With no discordances the interval for Opaque's share is undefined. **The study cannot distinguish the arms.** There were no eligible two-key C results. The task changes label range, diversity and fault exposure together. Even the arm with a usable address failed here. The four verified [earlier origins](checkpoint-26-review.md) faced a different task and schedule.

No founder passed the joint screen. There was no primary candidate to fail confirmation or leave descendants. Screens sampled every 64 generations, so short-lived behavior between samples can escape detection. Each island's descriptive near miss favored the number of fully passed joint tasks before ordinary tasks and trace counts. These selected examples cannot estimate the prevalence of a strategy across all births.

The evaluator's keyed reference passed joint ABF in both arms and failed joint C in both. Direct indexing passed both services in Addressed and faulted on all 1,152 Opaque confirmation traces. The one-word control passed AB in both and failed F. No control was seeded.

## Three distinct failures

The [reference check](../tests/test_association_review.py) gives the archived programs the same short request pattern with labels from their arms. Write 41 at a, read b, read a, replace a, read a twice. The four outputs show exactly where service breaks.

| Program | Replace with 83 | Replace with 0 |
| --- | --- | --- |
| Required answers | 0, 41, 83, 83 | 0, 41, 0, 0 |
| Opaque 377 · slot 21 at 1,984 | 41, 41, 83, 83 | 41, 41, 0, 0 |
| Opaque 377 · four winners against slot 21 | 41, 0, 83, 0 | 41, 0, 0, 0 |
| Addressed 620 and 750 · selected near misses | 0, 41, 83, 0 | 0, 41, 0, 0 |
| Addressed 764 · slots 20 and 50 at 3,392 | 0, 41, 83, 83 | 0, 41, 41, 41 |

**377 retained the value and ignored the key.** Its 64-byte program calls one two-instruction definition twice. First it loads word 0 and puts the incoming payload there. The second call stores the old value at the address given by the operation bit. A read restores word 0. A write puts the old value in word 1, leaving the new value in word 0. No instruction reads the key port. This differs from comparing the incoming key with a remembered key.

It passed all 768 ordinary and zero A and B confirmations plus 96 of 384 F traces. All 288 errors were false hits on decoys. In the zero version, a decoy after a zero replacement happens to receive the right answer. The program also passed AB on transfer. It passed all 12 operation and 12 payload pairs, including all payload swaps, and failed all 12 written-key and 12 query-key pairs. It was the only designated near miss with joint AB on confirmation.

**620 and 750 read destructively.** These 44-byte programs load and output the addressed word, then always store the payload. A read supplies zero, erasing the word. Each passed 576 of 1,152 confirmation traces. Both avoided decoy false hits and lost consecutive rereads. Their selected slots were 0 at generations 2,048 and 2,560 respectively.

**764 ignored a zero write.** Searching the verified window counts found ten perfect training slot-rounds on islands 538, 592, 764 and 926. All ten were ordinary Addressed panels. Two coincided with a screen, both on 764. Each indexed by key and branched on the payload, treating zero as a read. Each passed 48/48 on each ordinary task and 0/16 on the first tested batch of each zero task. The screen stopped each failed task there. These are post hoc observations. Ten scores do not imply ten discoveries.

## Why 46 correct answers lost to 40

At generation 1,984 on island 377, slot 21 answered 36/36 nonzero and 10/12 zero queries correctly. It missed both decoys. Each of its four tournament winners answered 29/36 and 11/12. The [adopted rank](../src/dictionary_rules.hpp) compares the smaller raw hit count first. **11 beat 10 before total accuracy or expense entered the comparison.** Both completed all 12 traces. The winners also cost less, 702 versus 1,326 credits.

| Destination | Four drawn slots | Winner |
| ---: | --- | ---: |
| 33 | 19, 27, 60, 21 | 27 |
| 46 | 56, 21, 40, 16 | 56 |
| 52 | 29, 13, 21, 12 | 13 |
| 62 | 51, 21, 57, 21 | 57 |

The reader regenerated all 63 draws and checked their winners and the elite against the archived receipts. Slot 21 ranked 41st of 64. Slot 7 took the elite position. Slot 21 left no child. This explains the fate of one exact slot. Related material elsewhere, earlier gains and the effect of a different rank across populations remain open.

**Erasing the value helped on a decoy.** All four winners ignored the key and cleared word 0 on every read. Their scores and bills reproduced on the original panel. One decoy came immediately after a write, when all five returned the wrong value. The other came after a live read. The winners had already erased the value and returned zero, exactly what that decoy required. Slot 21 retained the value and returned it again. The extra correct zero determined the ordering even though erasure cost seven correct nonzero answers. Two winning slots, 27 and 56, had identical bytes.

## Faults and costs

| Observation | Addressed | Opaque |
| --- | ---: | ---: |
| Completed selection traces out of 1,610,612,736 per arm | 1,598,881,181 | 1,597,843,564 |
| Address faults | 9,916,670 | 11,194,175 |
| Other stops | 1,814,885 | 1,574,997 |
| Terminal slot 0 confirmation traces completed | 589,824 | 589,824 |
| Decoy false hits | 9,216 | 24,912 |
| Lost consecutive rereads | 100,800 | 99,648 |
| Nonzero answers on written zeros | 0 | 0 |

All terminal champions completed confirmation without faults. Yet 337 Addressed and 339 Opaque champions got **none** of their 2,688 nonzero queries right. Always answering zero can avoid false hits. On matched changed-query histories, 116 Addressed champions faulted only on the Opaque encoding in all 12 pairs each. The remaining 396 and all 512 Opaque champions had no fault on either encoding. Sensitivity alone does not identify the memory access.

The fixed run scored 4,194,304 island rounds, sampled 4,259,840 slots and offered 264,241,152 nonelite proposals. There were 223,767,434 material changes, 38,424,054 copies and 2,049,664 rejections. Selection offered 12,884,901,888 queries over 3,221,225,472 traces and charged 117,574,697,986 primitives and 186,994,332,845 credits. The compact evidence lists assessment work and bills separately by pool after reuse.

## Recovery and next decision

The [run record](checkpoint-29-run.md#verified-completion) reconciles both attempts. All search was durable in 45.4 minutes. A watchdog interrupted the first attempt during cost accounting. One resume finished the report. Offline verification reproduced the complete study. Across both attempts the workers used 86.3 minutes of the approved 180, excluding the gap between invocations.

**Checkpoint 30 — Engineering and Optimization.** Prioritize progress and throughput while checking cached verdicts. Make the remaining work visible after the last island, preserve the stall detector for genuinely stuck work and test recovery on engineering inputs with identical charges and digests.

**Checkpoint 31 — Controlled Research.** Before a larger search, test how often the rank penalizes retaining a value across reads. Freeze a comparison of correct rereaders and destructive readers on matched ordinary and mixed histories with different decoy positions. Count reversals under the existing rank and actual selection opportunities separately. Island 377 motivates this question. A causal claim about discovery rates would require a fresh, separately approved experiment. No new campaign is authorized.
