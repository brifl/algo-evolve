# Checkpoint 10 · Can an automatic search repair stale memory?

**Accept [Checkpoint 9](checkpoint-9-review.md).** At [e82e951](https://github.com/brifl/algo-evolve/commit/e82e951e019932747ac6f69b8398196a6ee1ac03) a clean CPU build passed all ten reference tests. Repeating all 354,184 traces matched the development lock and study byte for byte. The offline checks independently predicted the outputs of all 182,016 challenge traces. The one-edit advantage equals the head start from inheriting the store. We have no evidence yet that the children adapt faster beyond that step.

Both full readers retained the first value after 96/96 unrelated writes and failed all 96 updates. The [key-role probe](key-role-probe.md) also found a cheaper variant that beat its full reader on every existing one-key panel. Guard against both stale data and accidental shortcuts.

## One bounded CPU experiment

Can ordinary VM edits preserve a protected association when another key arrives and replace it when the same key returns? Start separately from the two **supplied** full readers, mask 4095 with the guard enabled, reconstructed by [layout](../tools/repair_paths.py). Let a program generate and test edits without a hand-written patch or preferred site. This measures accessibility within a declared neighborhood. Population discovery and multi-key lookup remain separate questions.

### Specify the behavior before looking for repairs

- From blank memory write A→u. Fork into B→v and A→v with only that key changed. Ask for A twice interleaved with two never-written keys. The expected live answers are u+1 and v+1 respectively. Require both traces complete and every answer correct. B is live in the first fork. Score retrieval of B separately as a multi-key diagnostic. Never credit a zero for B as a correct miss.
- A small reference check used A=11, B=44, u=7, v=42 and GETs 11,1,11,55. Both originals returned 8,0,8,0 in both forks. Both disabled guards returned 0,0,0,0 then 43,0,0,0. These controls must fail the paired gate. The supplied linear scan passed this example at price 1, spending 338 and 274 credits respectively. Check it against the oracle with ample credit. Retain zero, both shortest repairs and mask 3583 in block 56 as negative controls.
- Freeze the development cases, fresh challenge generator and IDs, edit enumeration, ordering, selection, cost accounting and caps in Git before enumeration. Use separate development and challenge streams. Keep the existing VM, tariffs, 256/4,096 work limits and dictionary answers. No breeding, GPU run or transfer access.

### Search the same neighborhood for each reader

1. Try every single main-row insertion and replacement from the [ordinary generator](laboratory-v1.md#founder-and-mutation-grammar) excluding CALL, plus every single main-row deletion. Include all six generated IMM values and the legal end target. Preserve definitions and rebase existing jumps.
2. Separately try two adjacent insertions at every original boundary. The first is any IN. The second is any generated primitive that reads that register as an operand. Include ADD, MUL, SLT, LD, ST, JNZ and OUT. Count aliases such as ADD with two matching sources only once per instruction. Use existing opcodes, all legal operands and the final layout for a new jump. This family deliberately favors input use. It excludes most possible two-edit programs.
3. With main lengths 18 and 20 expect 149,604 single proposals and 519,744 paired proposals before validation, duplicates and no-ops. Stream bounded batches. Record attempts, invalid edits, aliases, unique material, stops and passes by block and family. Compare identical material once per panel. Verify each reported path by applying the edits to the starting program. Record any shorter route to the same material.

### Challenge the surviving programs

Use the two-trace fork first, then reject any remaining development error, including regressions on ordinary one-key service. Keep all stopped trials as failures. Include zero as a key and as a value independently, 65,535, equal and unequal payloads, lower and higher distractors, missing keys on either side of interior keys and encoded values, reversed reads and repeated intervening GETs. Vary which roles receive boundary values. Cover both prices and all three wallets. Keep a separate fresh set of at least 64 IDs, with additional intervening writes and repeated updates.

Before opening fresh cases, seal the cheapest passing program per starting reader and family by total development bill, then bytes and canonical hash. Publish a null when none passed. Require every paired and one-key challenge to complete correctly for confirmation. Score live deletion, crossed assignments and the distractor's value separately. Report first misses. For each witness trace the relevant memory and decisions, revert each new edit independently and disable the original condition. Does the repair reuse key comparison, replace protection, or exploit a feature of the cases? Compare any legal intermediate steps using the current rank on identical cases. Show expense and completion even on ties.

### Budget and return

Cap at 670,000 proposals and two million reference traces across both readers, including controls, intermediates and challenges. Two initial traces per proposal fit in 1,338,696 traces. Reserve room for challenges before deeper screening. Use checked 64-bit counters, deterministic ordering and compact local evidence. Stop and report incomplete coverage if a bound is reached. Preserve the selection lock across restart. Reproduce the report from saved evidence.

Return the minimal **tested** edit distance, counts, actual edits and costs, counterexamples and one recommendation. If a repair passes, propose how to measure the probability of acquiring it under actual mutation and selection. If none passes, identify which behavior fails first. Keep baseline task, rank, library, mutation and search code unchanged. Stop for design review.

## Copy-ready prompt

> Pull main in brifl/algo-evolve. Follow AGENTS.md and docs/checkpoint-10-handoff.md. Run the bounded CPU-only automatic repair study. Freeze the protocol first, seal witnesses before fresh challenges, verify the results and push the compact review with your recommendation. Keep population runs and transfer closed. Stop for design review.
