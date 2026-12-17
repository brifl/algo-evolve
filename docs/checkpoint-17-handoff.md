# Checkpoint 17 · Did Spread produce better candidates or pick better winners?

**Version 2 completed all 32,000 pairs.** [Results and recommendation](checkpoint-17-review.md) · [Validation amendment](checkpoint-17-run.md) · [Recovery receipt](results/checkpoint-17/recovery.json). The first run stopped before validation. All 590 completed election pairs were retained.

**Use the saved Checkpoint 15 populations once.** All 32,000 pairs are already on robot1-x. Reconstruct the programs present at generation 15, give the same populations two fresh final elections and check which programs work on independent cases. This is an exploratory follow-up to [the audit](checkpoint-15-review.md). The archive predates this question. No new evolution is needed.

[Validation amendment](../configs/analyses/final-banks-v2.json) · [Base configuration](../configs/analyses/final-banks-v1.json) · [Original schedule](../configs/studies/panel-diversity.json) · [Source counts and hashes](results/checkpoint-15/operator-summary.json) · [Engineering review](checkpoint-16-review.md)

## Decide what to count before seeing answers

A bank is the complete set of 64 programs in one population at generation 15, before picking its winner. The unit of analysis is one original matched pair. Keep all pairs, including those where both original winners failed.

**Primary outcome A** is one when the bank contains at least one eligible program that passes all 160 new required cases. Count a bank once regardless of clones or multiple solutions. The only decision is the [exact two-sided paired test](../tools/paired_stats.py) on availability, Spread minus Repeat, at 0.05. Report both rates, the four counts, the difference per 1,000 and the interval for Spread's share of discordances. An inconclusive difference does not establish equal availability.

**Secondary outcomes** include whether the original archived winner passes the new test and whether each new election picks a passing program. Use the same new validation set for every comparison. Report this table in counts out of 32,000.

| Schedule during evolution | Any eligible pass | Original winner | Fresh Repeat election | Fresh Spread election |
| --- | ---: | ---: | ---: | ---: |
| Repeat | A_R | O_R | Y_RR | Y_RS |
| Spread | A_S | O_S | Y_SR | Y_SS |

For any winner rule, a missed opportunity is A = 1 and winner pass = 0. A winner pass with A = 0 is an error. Per row, winner passes plus missed opportunities must equal A. The fresh-test gap for the original winners equals the availability gap plus Repeat misses minus Spread misses. Keep the [original 457 and 919](checkpoint-15-review.md) on their original test.

- Compare the two rows **within each fresh election column**. A consistent lead on the same exam supports a difference in the populations presented to the judge.
- Compare the two fresh election columns **within each row**. Count both directions of winner success changes on the exact same banks. This isolates how the final panel affects selection for those banks. Report whether this difference varies by training schedule.
- Report confirmed slot counts and distinct confirmed program counts per bank, including zeroes. A bank with one good program and a bank full of copies can have equal availability and very different chances of picking a good winner. Keep the paired population as the statistical unit throughout.

The primary result concerns what survived to the final generation. It cannot count every solution ever born or demonstrate an increased rate of invention. All secondary contrasts are descriptive.

## Recover the banks without rerunning evolution

1. Mount `$HOME/algo-evolve-runs/panel-diversity/evidence` read-only. Use a new output directory outside it. Check the original completion checksums, launch, manifest, founders, recipe, pair digest and recorded inventory identity against the configuration. Verify consumed selection files against the ordered global seals as they are read. Never rewrite a historical receipt, repeat the Checkpoint 15 audit, or run its selection or challenge workload.
2. Extend [replay_edits](../src/access.inc) to optionally emit the final bank. It already applies the stored edit and parent receipts, validates fingerprints, genome sizes, continuity masks and saved choice bytes. Skip bulky parent exports when only the final bank is needed. Use [the original founders](../tools/opportunity.py) and preserve every slot, including duplicates. Independently rank the stored generation-15 rows with archived priority and recover the original winner's slot and exact bytes. Fail closed on mismatches, omissions or a wrong source.
3. Stream the original ten-pair batches. Store a content-addressed program table keyed on canonical [material bytes](../tools/replacement_plan.py) and a compact map from pair, arm and slot to program and priority. Compare bytes on key reuse. Keep the table disk-backed or demonstrably bounded. Do not send genomes or large tables to either model.

## Cross two fresh elections with both banks

For source pair `b`, generate a base sequence of 16 late panels using [opportunity.panel](../tools/opportunity.py) with the configured panel seed and block `b`. Apply the two original offset vectors with [assign](../tools/paired_protocol.py). Take index `g = ((b // 16) - b) % 16` from both sequences. The base phase is now `(b // 16) % 16`. Each original final phase meets each new phase in exactly 125 pairs. Both banks in a pair receive the identical Repeat panel and the identical Spread panel. Each has 12 traces and the same prices and wallets. The shared first setting across panels is intentional.

Evaluate the 64 slots with the same late, full-price service rank, budgets and cost tie-breaks as Checkpoint 15. Preserve the archived shuffled priority of each slot for both fresh elections. No breeding, new priorities, mutation or learning between evaluations. Include all slots when electing. If supplied material wins, record a failure without promoting a runner-up. Seal the bank map, panel digests and all winner IDs in pair order before validation. The validator must never choose a winner.

## Check all eligible programs economically

Use [challenge_cases](../tools/memory_cost.py) with the configured challenge seed. Filter out the delete and second-key groups, keeping the other cases in generator order for the pinned hash. Check uniqueness and disjointness of the new validation port histories from the old selection, previous test and new elections before opening outcomes. The existing case generator uses the next two seed values internally. Retain the two repairs, two block-132 controls and the failing payload shortcut as evaluator-only checks. Only the two exact supplied starting materials are ineligible, even if they reappear.

Require normal completion and every answer correct across 96 service and 64 confirmation cases. Use fresh VM state for every case. A single failed required case proves failure. Test in fixed chunks with early rejection, and check every required case for survivors. Verify the shortcut with the full control set. On engineering fixtures compare early rejection with exhaustive classification. Never infer failure from a poor selection score.

Cache only identical program bytes on the same cases and execution rules. Validation is shared across all banks, so classify each distinct eligible program once. Map the results back to every occurrence. A cross-bank cache must include the panel identity for election scores. Keep slot priority outside the cache. Report both logical coverage and actual evaluated traces, cache reuse, work and bill separately. The uncached main comparison has 4,096,000 slot occurrences, 98,304,000 election traces and at most 655,360,000 required validation traces before controls and integrity checks.

## Engineering and operator boundary

Reuse the existing VM, Docker, resource checks, [status reporting](../tools/campaign_progress.py), paired statistics and compact publication. Keep this an archive analysis path separate from the evolution launcher. The Checkpoint 16 speedup was measured on a different workload. Admit this workload on its own measurements.

- In-session, use only small synthetic or existing engineering-key fixtures. Check CPU and CUDA parity, reconstruction against known full banks, a hidden passing candidate behind two failing winners, identical material in different slots, a supplied winner, cost ties, corrupted receipts, short batches and interrupted publication. For one small engineering bank, the original panel and priorities must reproduce the recorded ranks and winner. Check case and election mapping, independent of batching.
- Pin source, image, binary, configuration, case hashes and budget. On the 4090 allow up to one hour unattended by default, with conservative admission and the desktop resource limits. Support restart at a checked batch boundary with identical pins. If a single invocation will not fit, preserve verified work and use bounded resumable invocations. Never shrink the fixed sample or report interim scientific results. Keep a global election seal before validation even across invocations.
- Give the operator one tested detached command, progress and read commands, the time and space estimate, and any resume instruction. Publish a checksummed brief of about 2 KiB plus machine-readable totals and bounded case lookup. Retain program material, per-pair flags, seals and detailed timing locally.

**Stop after engineering validation and the operator handoff.** Push verified work on main per AGENTS.md. The operator runs the full archive analysis separately. Do not start an agent to watch it.
