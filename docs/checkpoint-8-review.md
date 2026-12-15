# Checkpoint 8 · Two ways to protect the first value

**Two independent P populations evolved memory that survived both unrelated writes. Neither used it to answer a query.** Shuffling priority changed which programs reproduced. The evidence for an increase in the probability of persistent storage is still weak.

[Protocol](slot-priority-v1.md) · [64 paired outcomes](results/checkpoint-8/blocks.csv) · [Counts and costs](results/checkpoint-8/experiment.json) · [Lineages and CPU checks](results/checkpoint-8/audit.json) · [Verification](checkpoint-8-run.md#completed-run)

## Registered result

Each pair shared ordered founders, cases and random streams for tournaments and edits. Both arms used local edits and deferred cost and size comparisons. On exact ties D favored the lower slot and P used a new seeded order for each bank.

| Outcome | D | P |
|---|---:|---:|
| Starts acquiring fourth-PUT sensitivity | 0/64 | 2/64 |
| Unassessable fourth-PUT slots | 967 | 973 |
| Elite material changes | 0/1,984 | 1,949/1,984 |
| Final winner matched initial material | 64/64 | 0/64 |
| Blocks sensitive after PUT two | 29/64 | 29/64 |
| Second-PUT differences erased at PUT three | 112/112 | 237/242 |
| Correct use on an origin path / transfer passes | 0 / 0 | 0 / 0 |

Only pairs 14 and 56 favored P. With 62 ties and no losses, **P−D was +3.125 percentage points** (paired SE 2.192 points, exact two-sided p = 0.50). D's one-sided 95% upper bound is 4.57% under independent starts. Both arms completed all starts. Unknown prefixes stayed unknown.

## What survived

Both origins added a store to a parent with a dormant condition. Every earlier ancestor was confirmed negative. Both births followed tied tournaments where P chose different material from the lower slot on that same bank. This comparison covers one decision. The arms had already diverged.

- **Block 14, generation 27, slot 40.** A comparison introduced at generation 3 tested whether word 0 was positive. Replacing a multiply with `ST 0,3` made the result select the destination. The first value, 40,928, stayed in word 0 while 50,823, 41,833 and 61,017 successively occupied word 1. The comparison consumed the loaded value. Output came from a separate zero register. This program left no offspring.
- **Block 56, generation 5, slot 4.** The founder already had a jump. A generation-1 load supplied its condition. Inserting `ST 1,7` wrote 44,691 to word 0 once. Every later frame skipped the store because the load returned a nonzero word. The program had already staged zero. Three descendants retained the effect through generation 7.

In CPU replay, changing one operand to disable each condition made the third PUT erase the difference again. The four diagnostic histories cost 232 credits in block 14 and 176 in block 56, versus 228 and 260 with the conditions disabled. Across all five positive slots, GET loaded a differing word 80 times. None reached a delivered answer through data operands. Both mechanisms depend on the first value being nonzero and ignore the requested key.

No program answered a present query correctly, including 1,376,256 one-key opportunities per arm. All 128 champions returned zero on every transfer query. The container finished in 374.74 seconds and retained 107.88 MB of raw evidence.

## Independent design review

The [reference probe](retention-probe.md) exposed the raw stored value in both children with one edit each. The same edits left their parents answering zero. Encoding made every present answer correct on the single-key panels while losing every absent answer. The larger panels always update the first key. Both programs protected the old value. [Checkpoint 9](checkpoint-9-handoff.md) will test what these structures contribute to a working reader before any further search.

## My recommendation

**Keep P as a candidate and investigate retrieval before scaling.** Chance expansion of a few families is a strong alternative explanation. P had 27 new two-write origins against D's 30. One P family supplied 90 of 242 positive slots over 17 generations and never survived the third PUT. Turnover alone cannot establish a policy advantage.

I would start with a bounded offline repair study of both archived origins and their parents. Separate three abilities on held-out cases — returning the encoded value, recognizing the matching key and rejecting an absent key. Include a zero first value to expose the empty-word assumption. Use the [supplied reader and impaired scan](value-pressure.md) to distinguish a reachable output repair from missing key storage. Keep repaired code outside search. No follow-up treatment has started.
