# Dictionary pilot v1

**Question.** With the same number of offspring, does choosing mutations at syntactically eligible sites produce more useful children? Separately, when can an evolved program retain the association between a key and a value and later use it? This is a development pilot. Eight pairs can reveal where search stalls. A policy change needs confirmation on fresh pairs.

[Checkpoint 6 handoff](checkpoint-6-handoff.md) · [Dictionary, tariff and discovery criteria](evolution-experiments.md#3-make-the-organism-build-a-data-structure) · [Baseline grammar](laboratory-v1.md#founder-and-mutation-grammar)

## Why test four histories?

The [Checkpoint 5 proposal](checkpoint-5-review.md#my-recommendation-for-the-next-experiment) holds the values fixed and swaps two keys. A value sequence alone cannot pass that test. There is a second shortcut. **A program can ignore the value port completely.** We built one in 22 ordinary VM rows. It remembers just the first key, answers 8 for that key, 13 for another small key and 0 for large keys. This deliberately exploits the example's key ranges and fixed values.

Here A = 101, B = 4097, C = 32769, D = 65535, X = 26503 and Y = 51983. Append C→3 and D→5 to each pair of PUTs. Then GET B, A, X, Y. The shortcut answers below were measured on the reference VM.

| First two writes | Correct answers | First-key shortcut | Does it pass? |
| --- | --- | --- | --- |
| A→7, B→12 | 13, 8, 0, 0 | 13, 8, 0, 0 | Yes |
| B→7, A→12 | 8, 13, 0, 0 | 8, 13, 0, 0 | Yes |
| A→12, B→7 | 8, 13, 0, 0 | 13, 8, 0, 0 | No |
| B→12, A→7 | 13, 8, 0, 0 | 8, 13, 0, 0 | No |

Swapping either component alone changes the map. Swapping both preserves it while reversing insertion order. Score these relationships on the answers. Valid internal layouts can change with insertion order.

The [fixture](fixtures/dictionary-binding-v1.json) records all four histories, two negative controls, exact memory before GET, outputs, work and touched words. The positive programs come from the [existing controls](fixtures/dictionary-v1.json). At [51c6fd1](https://github.com/brifl/algo-evolve/commit/51c6fd1e0d45e5592ee18309e6df0ca1b0d7cdd5) the scalar VM reproduced these data at slices 1, 7 and 64. Both scans got 16/16, the shortcut got 12/16 including all eight original queries, and last-value got 0/16. Fixture bills apply price 1 to observed work and touches. Checkpoint 6 must verify actual debits. Keep the fixture, its constants and all four programs evaluator-only.

## Freeze the comparison

Use a versioned pilot identity. Log the full manifest, pinned source, image and device, exact generator and operator order, founder hashes, schedule fingerprints, checkpoints and budget. Commit before the first search. No tuning from interim data. Keep `recall-v1`, `lab-v1` and their recorded results reproducible.

| Setting | Both arms |
| --- | --- |
| Workload | `vm32-v1`, `dictionary-v1`, `word-market-v1`, 16 words, 256 work per frame, 4,096 per trace, tier pricing off |
| Start | Seed `0000000000000006`, replicate IDs 0–7. Generate 64 ordinary eight-row empty-library founders per replicate. Compare ordered hashes across arms. |
| Exposure | Generations 0–31 inclusive. One elite and 63 proposals per transition. 16,384 evaluations and 15,624 non-elite attempts per arm. |
| Invariants | Same tournament draws, founder bytes, exogenous cases, budgets and selection rule within each matched pair. After divergence, the same draw can choose different parents. Start every trace from fresh state. |
| Sole treatment | Baseline uses the existing proposal distribution. Eligible uses the site policy below. No seeded code, retries, extra parents, local edits or archive. |

Use the existing [Philox domains](platform-v1.md#run-configuration-randomness-and-replay). In domain 4 both arms first draw U(7). Zero is COPY in both. On a nonzero draw the baseline follows its existing kind and site rules. In the eligible arm draw one uniform index over kinds with at least one structural site, in REPLACE, INSERT, DELETE, FACTOR, INLINE, DROP_DEF order. Then draw uniformly across the chosen kind's sites, main first, definitions by ascending ID, positions ascending. DROP_DEF sites are unreferenced IDs. INSERT includes the final boundary. Consume U(1) as usual.

Use [bounded syntax checks](evolution-experiments.md#2-spend-mutation-opportunities-where-they-can-do-work). For fixed edits check the resulting structure, including rebasing, arity, room, definition availability and call depth. For generated rows require shape and room for a legal row, then use the normal operand generator once. Keep final validation, rejected copies and byte-identical edits visible. With no eligible kind log a fallback copy. Never run a candidate to choose an edit. Pin hand-worked masks, draw cursors and receipts before device implementation.

## Twelve selection traces per evaluation

Use the [wallet semantics](evolution-experiments.md#1-give-resourcefulness-an-opportunity-to-pay) and [balanced ranking](evolution-experiments.md#3-make-the-organism-build-a-data-structure). GET requires an explicit zero response for absence or value + 1 for presence. Silence is always wrong. Charge stopped traces their opening wallet only in the ranking tie-break. Keep the actual ledger separate. No credit for intermediate state or any diagnostic behavior.

1. Choose a common peak load for the generation. Use 1 for generations 0–7. For 8–15 repeat [2, 2, 1, 2] twice. For 16–31 repeat [4, 2, 4, 1] four times. This retains simpler workloads on a fixed schedule. Compare scores within the same panel. A change of difficulty can shift scores across generations.
2. Generate one history per replicate and generation in domain 2, entity 0. At load 1 put A and delete missing Z to separate the write from reads. At load 2 put A and B, then overwrite A. At load 4 put A, B, C and D, overwrite A, delete B and insert E. Draw distinct 16-bit keys, including two never written, and fresh values. Sample by U(65536) with rejection of duplicate keys and identical overwrite values. Exercise 0 and 65535 explicitly in conformance and transfer cases. No key ranges by role in search.
3. Draw a uniformly random live key. In the hot panel request it twice. In the uniform panel request two live keys sampled without replacement, sharing the first with the hot panel. At load 1 repeat the sole key in both, with independent GET permutations. Include two absent queries, one for deleted B at load 4 and otherwise never-written keys. Shuffle the four GETs with descending Fisher–Yates, using the same permutation in both patterns at loads 2 and 4. Finish all writes before queries.
4. Cross both patterns with both prices (1, 64) and all three opening balances (475, 1,230, 5,120). Reuse the same operations across price and wallet. Balance 5,120 covers the full work limit and all first touches at the high price. Expose only the current price on port 3. Count 24 present and 24 absent requests per candidate including stops. Report by load, price, pattern and wallet. Expect some cells to be uninformative, particularly the one-key hot/uniform contrast.

## Four diagnostic traces per evaluation

Generate a separate four-history panel per replicate in domain 2 at generation 0, entity 12. Keep it fixed across both arms and generations. Draw six distinct sparse keys, four distinct values and a common shuffled GET order per replicate. Use the crossed design above with price 1 and balance 5,120. Do not reuse the example constants as a panel. Exclude all diagnostics from selection, ranking, operator choice and random streams used for training.

Run all four once for every scored slot including founders and elites. Join each child to its actual parent's saved results by run ID, birth ID, genome hash and panel hash. This compares them on identical inputs even at curriculum changes. Persist the small evidence needed at the breeding boundary. No per-child parent rerun. An uninterrupted and resumed run must agree on these joins.

For each lineage retain first occurrence, persistence and loss of each signal, including temporarily equal or worse edits. Keep stops in denominators. Report unavailable comparisons separately.

- **Storage.** Compare the 16 private words after each PUT, especially after the common suffix. Count key-only and value-only sensitivity separately. A change immediately after a write that disappears before GET reveals short retention. Compare exact words, excluding counters, wallet, touched flags, registers and status. Compare only normally completed prefixes.
- **Use.** Compare actual delivered values at matching GETs across histories. Separate changes, correct changes and unchanged correct answers under joint reversal. Silence and early stops cannot qualify as a changed value. Record present and absent counts separately.
- **Binding lead.** Require all four traces to finish with all 16 GETs correct. This is a lead on the fixed panel. Confirmation requires fresh histories and causal replay. Derive a storage-to-use delay along the same ancestry path. Avoid subtracting first-event times from unrelated branches.

## Endpoints and transfer

**Primary comparison.** Report improved children per 1,000 non-elite attempts per replicate on the common diagnostic panel. Count a service improvement when parent and child finish all four traces, neither class loses correct answers and at least one improves. Count savings separately for identical delivered answers with all four complete and lower total actual bill. Show savings on fully correct service separately. A cheaper constant answer cannot win the primary comparison. Report partial completion gains, total billed credits, status changes, observable behavior diversity and the entire [proposal funnel](evolution-experiments.md#2-spend-mutation-opportunities-where-they-can-do-work). Distinguish deliberate copies, impossible proposals, invalid edits, unchanged bytes, viable changed genomes and useful changes.

Report all eight paired differences, mean, standard error across pairs, wins/ties/losses, first binding leads and misses at the cap. Do not use individual births or GETs as independent repetitions. Keep the final rank winner per replicate and arm using selection data alone. Retain the first binding lead for later investigation even if lost. Never pick a winner by looking at held-out scores.

**Transfer.** Seal the generator, keys and scoring rules before search. After both arms finish, freeze the 16 final winners and evaluate each once on the six directed histories and 64 new traces per peak load 1, 2, 4, 5 and 7. Use domain 6, the same paired replicate ID, generation 0 and entity 64 × load-index + trace-index, zero-based. For each load fix 16 PUT or DELETE frames and eight GETs per trace, four present and four absent. Include changed hot keys where multiple live bindings permit that comparison. Use the existing [24-frame protocol and discovery requirements](evolution-experiments.md#3-make-the-organism-build-a-data-structure), price 1 and generous credit. Include both fork continuations, cold starts, fresh keys, overwrites, holes and exactly 256 present and 256 absent GETs per load. A pass requires all directed cases, normal completion throughout and at least 244/256 in **each** class at **every** load. Seal this bank against reuse for claims after any redesign. Preserve all misses and stopped trials. Report one-key transfer separately.

A passing candidate earns a separate intervention and cost review before any discovery claim. Use fresh, separately capped work for selected traces and targeted, unrelated and rescued memory interventions. No later evidence can be fed back into this pilot.
