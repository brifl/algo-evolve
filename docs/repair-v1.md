# Checkpoint 9 · Frozen repair comparison

This is an offline accessibility test on [two archived births](checkpoint-9-handoff.md). Does starting with the store reduce the edits to correct service? Does the inherited condition allow routes that an unconditional store cannot take? Test whether that same condition obstructs replacement. The null for the parent is to install S first and follow exactly the child's path. These are **supplied edits**, with no attempt to sample mutation probabilities or infer a global minimum.

## Inputs and checks

Use the [audit](results/checkpoint-8/audit.json) at [46d3e7d](https://github.com/brifl/algo-evolve/commit/46d3e7d6b71426f5fad054e162fa41be93eddc6a), [generator](../tools/repair_plan.py) and [canonical SHA-256 identities](fixtures/repair-v1.json). Check each parent and child against its own recorded hash and rank with seed 8, block and generation. Reapply the main-row receipt and require exact child material. Replay each child's original and condition-disabled diagnostic bills, words and responses. Use **only the child's 12 selection traces** to compare the two starts in that pair. Keep all programs out of breeding. Leave the search archive and transfer streams closed.

Use the reference dictionary VM, policy P without breeding or slot comparisons, 16 words, slice 7, frame 256, lifetime 4,096 and the [usual wallet](dictionary-pilot-v1.md#twelve-selection-traces-per-evaluation). Compare [deferred intrinsic ranks](pressure-v1.md#edits-and-ranking) at each step. Maximize weaker class, total correct, then completed traces. Minimize failure-adjusted expense and bytes only for nonzero weaker class. Check actual bills independently of rank. Development success requires 24/24 present, 24/24 absent and 12/12 complete.

Before enumeration verify [controls](value-pressure.md) on both birth panels. OUT 4 alone must give all zeroes and the seven-row reader the first value plus one throughout. Both scans should hit the credit limit on the two high-price 475 traces. Changing row 16 from OUT 2 to OUT 5 should recover all 20 affordable present answers with identical expense. Require the published ranks and check outputs and completions.

## Two fixed lists

Indices name rows of the **parent**, starting at zero. Insertions in each group precede the named row in letter order, even when installed in a different order. No definition edits. Preserve the original store site separately. In block 56, I and J precede S, which precedes original row 5.

| Edit | 14, parent 26/32 → child 27/40 | 56, parent 4/51 → child 5/4 |
| --- | --- | --- |
| S | Replace row 5 MUL 4,2,6 with ST 0,3 | Insert ST 1,7 before row 5 |
| A | Before 3 · IMM 2,2 | Before 3 · IN 0,1 |
| B | LD 4,2 | IMM 3,1 |
| C | SLT 5,4,1 | LD 5,3 |
| D | JNZ 5,@3 | SLT 6,5,0 |
| E | SLT 5,1,4 | JNZ 6,@3 |
| F | JNZ 5,@3 | SLT 6,0,5 |
| G | LD 7,3 | JNZ 6,@3 |
| H | Before 5 · IN 6,0 | OUT 4 |
| I | ADD 3,3,6 | Before 5 · IN 6,0 |
| J | ADD 2,2,0 | ADD 7,7,6 |
| K | ST 2,1 | Before 6 · ST 3,0 |

The two less-than tests skip the read or second OUT on either kind of mismatch. The operation code adds one on PUT. In 14 the positive-word flag directs the key to word 2 or 3 alongside the value in 0 or 1. In 56 the original jump skips both stores once word 0 is nonzero. The late IN 0,1 supplies K. These are data dependencies. All subsets are syntactically permitted, including incomplete computations.

For each list separately fix the original guard or the archived ablation throughout. In 14 change row 2 from SLT 0,3,0 to SLT 0,3,3. In 56 change row 3 from JNZ 4,@6 to JNZ 2,@6. Register 2 remains zero there. The target follows END from 6 to 7 on installing S. Resolve @n to the current position of original row n. Rebase every existing target at or above an insertion by one, including an end sentinel. Generated targets already name the post-edit layout. Verify each counted edge by applying one [ordinary main edit](laboratory-v1.md#founder-and-mutation-grammar) to its source and matching the complete destination. Exclude invalid layouts and edges. A run-time stop is a scored outcome.

## Paths and selection before challenge

Use bits 0–11 in S,A,…,K order. The parent starts empty and may add S once. The child starts at S. Each step adds one missing bit. No removals, guard changes, repetitions or other steps on a path. Evaluate each distinct valid genome once per development panel, reusing cached evidence across starts. Count distinct edit orders even when they converge. Record invalid subsets, stops, work, bill, word touches, bytes, class counts and edge outcomes. Count all paths to **first** success, the shortest ones and those with no strictly worse step. Also count successes with S prohibited. Verify the S-first baseline including its initial rank change.

For each start select the shortest successful path, breaking ties by fewer declines, better final intrinsic rank and then lexicographic edit order (S first, then A–K). Separately select the shortest successful path with no declines using the same ties. If either set is empty, report that and take the best reachable rank under its constraint, then fewest steps, declines and lexical order. Apply the shortest rule also to any successful store-free route per guard. Always include S+A–K in full to check the intended construction even if a shortcut passes. Freeze both pairs' choices before scoring any challenges. Do not replace failed witnesses.

## Fresh cases and limits

Use the same 96 identifiers on both pairs. Philox seed 9009, replicate 9, generation 0, domain 2, entities 0–95 give distinct 16-bit keys a,b,x,y,c and distinct values u,v within each draw group. Force a,b and u,v to 0,65535 then 65535,0 for the first two IDs. See the generator for exact order. From blank state write a→u, b→u or a→v separately. Optionally delete missing x. Replay each identical prefix with GET a,x,b and b,x,a, at both prices and all three wallets. Require **every answer and normal completion** on these 6,912 traces for confirmation after development success.

Separately, after a→u, write c→v, update a→v or delete a. Ask for a, the distractor (c or b) and x. Cross both assignments of u,v with both orders of a,b, then ask a,b,x,y. Use price 1 and wallet 5,120 for these 672 traces. Check retention, the newer answer, deletion and both associations separately. Test each chosen ordinary mask with S present and absent, guard on and off. Compare one switch at a time. Record first counterexamples in generator order. No inference of dictionary discovery.

Hard ceilings are **32,768 subset states** and **1,000,000 reference traces** including checks. Plan 2 × 2 × 4,096 = 16,384 states, 196,608 development traces, 24 parent checks, 96 controls and 16 diagnostic traces. Reuse child checks. At most 11 ordinary masks per block × four switch combinations × 7,584 challenge traces gives a total bound of 864,136. Charge before dispatch, stop at the limits and report any incomplete coverage. No expansion after results. Stop for design review.
