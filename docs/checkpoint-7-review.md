# Checkpoint 7 review · Memory survived reproduction but not the next write

**No arm produced a verified origin in any of the 32 matched starts.** Some programs passed a value-writing behavior to descendants for many generations. Within a lifetime, every observed difference after the second PUT disappeared on the third. No program answered a present query correctly in selection, diagnostics or transfer.

Deferring the expense and size tie-breaks kept more writers in the populations. It also left every deferred champion unchanged from generation zero. This is the main reason I would examine how ties are resolved before increasing the search budget.

[Protocol](pressure-v1.md) · [All 32 blocks](results/checkpoint-7/blocks.csv) · [Costs and counts](results/checkpoint-7/experiment.json) · [Ancestry and replay evidence](results/checkpoint-7/audit.json) · [Reproduction instructions](checkpoint-7-run.md#verify-the-completed-run)

**Design review.** The [next handoff](checkpoint-8-handoff.md) adopts the proposed slot-priority comparison. An [offline replay of block 11](vocabulary-probe.md) found that a currently unused binding changed the accessibility of the observed doubling edit. The [long-term composition study](hierarchical-composition.md) remains separate from the next experiment.

## Registered result

The world supplied the same ordered eight-row founders, task inputs, tournament draws and underlying proposal streams within each block. Each arm had 32 populations, 64 slots, generations 0–31, 62,496 non-elite attempts and 1,048,576 search traces. The four-history probe had no effect on selection. All 128 populations finished. A verified origin required a positive non-founder after PUT four with an entirely negative earlier path, including its actual parent.

| Arm | Proposal | Expense and size | Origins / starts | Unknown slots | Binding leads | Transfer passes |
|---|---|---|---:|---:|---:|---:|
| A | Eligible | Always | 0/32 | 245 | 0 | 0/32 |
| B | Local | Always | 0/32 | 210 | 0 | 0/32 |
| C | Eligible | Deferred | 0/32 | 547 | 0 | 0/32 |
| D | Local | Deferred | 0/32 | 479 | 0 | 0/32 |

Each block yielded [0, 0, 0, 0]. For B−A, D−C, C−A and D−B there were **0 positive, 32 tied and 0 negative** differences each. The within-block local and deferral averages and the interaction (D−C)−(B−A) all had mean 0 and sample SE 0. The one-sided exact 95% upper bound per arm is **8.94%** under independent repeated starts. These data do not establish equivalence. The 32 blocks are the independent units.

All arms missed through generation 31. Across 262,144 slots, 1,481 had incomplete prefixes and 260,663 were confirmed negative at the fourth PUT. There were no positive founders, inherited positives, ambiguous positives or restorations at that endpoint. There was no same-lineage correct readout or measurable lag. Key-only comparisons likewise yielded zero retained differences. Joint swaps produced no correct present pairs. The one-key panels alone had zero present hits in 688,128 opportunities per arm, including stops.

## What happened before the fourth PUT

These are exploratory counts of evaluated slots, including elites and descendants. They are not independent discoveries.

| Observation | A | B | C | D |
|---|---:|---:|---:|---:|
| Contained a store | 21,163 | 18,163 | 40,602 | 41,233 |
| Executed a store | 7,003 | 6,349 | 32,622 | 33,444 |
| Executed a load | 6,584 | 6,071 | 32,184 | 33,380 |
| Value-sensitive after PUT one or two | 35 | 33 | 120 | 296 |
| Still sensitive after PUT two | 33 | 31 | 117 | 290 |
| Blocks with any such two-write difference | 12 | 9 | 18 | 17 |
| New negative-to-positive transitions at PUT two | 6 | 4 | 24 | 23 |
| Blocks with such a transition | 6 | 4 | 15 | 13 |
| Still sensitive after PUT three | 0 | 0 | 0 | 0 |

Of 484 early observations, 472 had equal memory by PUT three and 12 could no longer be compared. **All 471 observations sensitive at PUT two had a completed, equal comparison at PUT three.** In 468 the differing words held the raw second value. Only 61 of the 471 programs even contained an instruction reading the operation code. That is an upper bound on the number executing such a read. The programs often failed to distinguish the roles of successive frames.

D's 290 observations came from fewer blocks than C's 117. Block 6 alone supplied 122 of D's observations. The counts of new two-write transitions were nearly identical in C and D. The large difference in observed slots could arise from one branch expanding by chance.

### A local change that lasted 14 generations

In D [replicate 6, generation 18, slot 28], a local REPLACE changed `ST 1,1` to `ST 1,0` in the program inherited from [6, 17, 38]. Register 0 held the incoming value. Register 1 was zero. The parent stored zero. The child wrote the value to word 0, immediately loaded it into register 2, then answered from register 6, which was zero. Parent and child each spent 260 credits on the four diagnostics.

| Word 0 in the child | PUT A | PUT B | PUT C | PUT D |
|---|---:|---:|---:|---:|
| Original | 33,894 | 28,886 | 2,314 | 19,276 |
| Value swap | 28,886 | 33,894 | 2,314 | 19,276 |

Following only children with the same two-write sensitivity gave **88 evaluations and 64 distinct genomes** from generations 18 through 31. The branch peaked at 17 slots in generation 27 and retained six in the final population. It never crossed the unrelated write. The child also wrote before reading on GET, so a subsequent read could only see the new zero.

### The three exceptions to copying

CPU replay showed twice the second value in word 0 in C and D [11, 29, 37] and C [24, 12, 13]. An inserted ADD inside a definition doubled an input before a store. In block 11, FACTOR created the definition one generation earlier. The C and D examples had identical ancestry hashes and count as one history. Block 24 used different code. For example, 27,673 became 55,346 in block 11 and 29,294 became 58,588 in block 24.

All three left no children and answered zero on the probe. An incidental ADD with two identical source operands explains these observations. There was no demonstrated benefit from the arithmetic and no evidence that these programs learned a mapping.

## What selection preserved

| Measure | A | B | C | D |
|---|---:|---:|---:|---:|
| Tournaments decided by lower slot | 2,976 | 5,201 | 52,322 | 53,323 |
| Tournaments decided by expense / size | 27,163 / 13,639 | 28,104 / 12,161 | 0 / 0 | 0 / 0 |
| Changes in elite material across 992 transitions | 231 | 232 | 0 | 0 |
| Mean program rows at generation 31 | 3.43 | 2.18 | 11.10 | 10.96 |
| Executed stores at generation 31, slots out of 2,048 | 140 | 116 | 1,000 | 1,003 |
| Diagnostic gains / restorations | 177 / 137 | 118 / 92 | 42 / 5 | 32 / 6 |
| Complete-panel regressions | 8,213 | 7,297 | 2,891 | 2,456 |
| Distinct behaviors summed over populations | 239 | 246 | 266 | 273 |
| Search work / actual credits, millions | 21.70 / 26.35 | 20.72 / 24.99 | 55.70 / 75.47 | 55.36 / 75.34 |

The lower slot decided 83.7% of all C tournaments and 85.3% of D tournaments. In both arms, an initial program already served every absence and completed the panel. No present answer challenged that ceiling. Once copied into slot 0, an elite won every subsequent equal-score comparison. The final C and D champions matched one another in **32/32** blocks. This outcome is compatible with deterministic tie priority even if local edits affect other branches.

A and B instead ended with one-row OUT champions in all 64 populations. In B, 2,369 of 8,738 local choices targeted a one-row OUT. Every one merely changed which zero register supplied the answer. D had 11 such choices out of 6,171. Hard resource limits still applied in all arms. Search faults numbered 2,696 / 2,292 / 6,044 / 5,288 in A–D order, frame limits 1,728 / 1,488 / 3,542 / 3,178, and credit stops zero. [Aggregate evidence](results/checkpoint-7/experiment.json) separates silence, partial traces, unreached GETs and actual charges.

## Transfer and runtime

All 128 selection champions completed all 41,728 transfer traces. **All 330,496 delivered responses were zero.** Each arm passed 0/192 directed histories. At each of loads 1, 2, 4, 5 and 7 each arm got 0/8,192 present and 8,192/8,192 absent correct. No champion met the 244/256 per-class requirement even at load one. The seed-7 bank is consumed.

The [pinned revision](https://github.com/brifl/algo-evolve/commit/2ad82dde25ded0e2a85e5d7d26778ce7d31d686a) ran on robot1-x with an RTX 4090, driver 621.47, nvcc 13.5.79 and g++ 13.3.0, width 8, slice 64, saves every two generations. Docker exited 0 after **249.94 s**, including 44.80 s of setup and tests, 153.23 s for search, transfer and first analysis, then verification and shutdown. The measured experiment interval processed 249,984 proposals at 1,631/s and 157,494,398 primitives at 1.03M/s.

The first report took 55.49 s, backend and protocol overhead 42.99 s, other host work 30.80 s, evidence 20.16 s, blocking copies 2.00 s, GPU compute and breeding 1.75 s and frontier initialization 0.04 s. The backend residual combines several host operations. Device copies totaled 4.55 GB. Raw evidence was 95.03 MB, about 380 bytes per proposal. Keep exact records at this scale. For larger runs I would first reduce repeated JSON parsing and counting, and verify that every rare path is preserved before sampling routine details.

Peak live device payload was 4,979,736 bytes, peak arena 6,121,728 bytes and reserved memory 32 MiB. The estimated peak was 544 MiB including the context allowance, against a 20 GiB ceiling. Largest combined batch upload and download was 7,805,056 bytes. Worker peak RSS was 467,533,824 bytes and cgroup peak through worker exit was 1,468,837,888 bytes against 8 GiB.

## My recommendation

**Isolate the lower-slot tie-break next.** I would keep D as the control and compare it with D using a seeded random permutation of slots as the final tie-break. Use one permutation per population and generation consistently for tournaments, elite and champion selection. Preserve every earlier ranking field, wallet, task and mutation draw. This would test whether the permanent priority of the copied elite suppresses the exploration of equally scoring writers.

Use fresh matched starts, pre-register the same fourth-PUT endpoint and require correct use on the same lineage before promoting a policy. Report elite turnover and the number of independent blocks acquiring early sensitivity as secondary checks. More turnover alone is insufficient. The strongest competing explanation is that the grammar rarely assembles conditional writes and a usable read path together. If turnover rises but PUT three still erases every difference, I would shift attention to that construction problem. No follow-up treatment has started.

## Verification

The operator container passed 18/18 tests. Git, Docker image, executable, frozen calibration, generator, input hashes, manifests and raw inventory matched. The four original files passed [SHA-256 checks](results/checkpoint-7/summary.sha256) before and after offline regeneration and matched the saved originals byte-for-byte. The [separate audit](../tools/checkpoint7_review.py) recomputed the contrasts from the block table, traced actual parents and negative ancestry, checked tournament ranks and champion seals, and rebuilt transfer answer keys from recorded operations. CPU replay matched all 128 champions on their final development panels and the selected early writers and their parents on their own archived panels. Neither search nor transfer was rerun.
