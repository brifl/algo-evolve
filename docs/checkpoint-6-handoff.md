# Checkpoint 6 — the first dictionary pilot

**Complete.** The [verified review](checkpoint-6-review.md) covers all eight pairs, the actual parents of early gains and losses, transfer and throughput. Use the [offline checks](checkpoint-6-run.md#verify-on-return) to inspect the operator archive. The transfer bank has been used. No second treatment has started.

**Accept Checkpoint 5.** Implement and run one [paired development pilot](dictionary-pilot-v1.md). Can better targeted mutation proposals improve useful service, and can we find the first step from storing something to answering by key? The portable result is a replayable lineage with a specific behavior, including evidence of where the search failed.

## What the last report changes

The [engineering report](checkpoint-5-review.md) is the measurement record. A separate review at [51c6fd1](https://github.com/brifl/algo-evolve/commit/51c6fd1e0d45e5592ee18309e6df0ca1b0d7cdd5) passed the six reference tests and reran the development control. An independent signed calculation reproduced all 512 lifetimes' prediction sequences and final weights. The scalar summary matched both device summaries, including 7,539 vs 4,102 correct out of 8,192 and positive differences in all 16 pairs. The supplied control demonstrates within-lifetime learning. Evolution has yet to discover such a learner here.

Both published summary hashes checked out. Recomputing all 25 measurement groups from 125 archived samples reproduced the timing distributions. Device numbers come from the recorded Docker runs. In wide periodic recall, collection and evidence took a median 91.6% of process time, compute and breeding 0.27%. The 19 GiB estimate came from a separate large-ring kernel workload. Defer any additional occupancy campaign. Protect recovery and measure the real dictionary workload before optimizing it.

Keep Codex's paired arms, development scale, cost assumptions and key-swap idea. [A shortcut passed both proposed histories without reading a value](dictionary-pilot-v1.md#why-test-four-histories). Add value-only and joint swaps. Four fixed diagnostics per scored slot cost 3,040 additional traces per arm versus the original maximum, approximately 1.2% more total search work at the cap. The protocol here supersedes the proposed budget in the report.

## 6A. Prove the instrument before search

1. Implement the versioned dictionary task, tariff and rank with the existing VM. Keep public ports and evaluator-private state separate. Check the [two supplied programs and six histories](fixtures/dictionary-v1.json), the [four diagnostic histories](fixtures/dictionary-binding-v1.json), the all-zero responder and a silent program. Resolve evaluator inputs independently of founder material. Reject attempts to seed control names. Assert silence never solves absence, zero is a valid stored value and 65535 returns 65536.
2. Test [the ledger](evolution-experiments.md#1-give-resourcefulness-an-opportunity-to-pay) on scalar and CUDA. Reproduce the hot-key crossover, the 8-credit example, exact exhaustion, denied first touch, invalid address, pending nested call, ordinary work limits and scheduler yields. After each frame compare private state, output, touched words, actual bill, wallet, counters, rank and stop reasons. Preserve true charges separately from ranking adjustments. Generate test families with independent answer keys. Verify instructions cannot read the evaluator’s answer key or telemetry.
3. Conform both proposal paths and all parent comparisons. Verify identical founders, fixed panels and draws where shared. Require equivalent scores, receipts, offspring bytes, probe records and history digests across scalar/CUDA, width and slices. Save and resume across a stage change in a fresh process. Preserve the previous checkpoint tests and replay the four archived recall histories. Test with online diagnostics disabled on a short engineering fixture and verify identical evolutionary decisions. Diagnostic settings must never feed selection.
4. Validate a short end-to-end run using separate **engineering** seed and IDs. Cover all task stages and a short final batch. Exercise the local report on an incomplete pair, a corrupt input and a null result. Record the generator order, rejection draws, stage boundaries, completion rules and disjoint evaluation streams in fixtures. Test the holdout generator on dummy streams. Do not inspect domain 6 during development.

## 6B. Calibrate, freeze and run

Use the [existing Docker launcher and offline verifier](checkpoint-5-run.md) as the starting point. Exercise a small run on available hardware. Use robot1-x for the measured pilot. Run five fixed, equal-work calibration batches at eight replicates × 64 slots with all 16 traces, representative long and faulting programs, reporting and periodic saves every two generations. Include breeding, transfer, evidence, restore checks and startup in projections. Recheck VRAM, host staging, RSS, disk quota and evidence bytes, leaving the desktop headroom and free evidence space of at least the larger of 1 GiB or the projected need.

| Budget per arm | Traces | Maximum primitives |
| --- | ---: | ---: |
| 16,384 slots × 12 selection traces | 196,608 | 805,306,368 |
| 16,384 slots × 4 fixed diagnostics | 65,536 | 268,435,456 |
| Search including diagnostics | 262,144 | 1,073,741,824 |
| 8 frozen winners × (6 directed + 320 unseen) | 2,608 | 10,682,368 |
| Total | 264,752 | 1,084,424,192 |

Use checked 64-bit totals. The combined cap of 2,168,848,384 primitives exceeds signed 32-bit range. At the proposed allowance of one million primitives per wall second, both arms together would take about 36.1 minutes at their work caps before setup and reporting. This is an estimate. Require a measured projection within 45 minutes for the full job and a hard 3,600-second limit including build, tests and shutdown. Reserve time to flush both frontiers and report incomplete comparisons. If the projection fails, profile first. If collection still dominates, batch the per-slot program copies in [the CUDA collector](../src/cuda/batch.cpp), prove identical history and repeat calibration. If still over budget, return the measurements for review. No dropping records, shrinking an arm or extending the job.

Freeze and commit the paired manifests and protocol before search. The detached command may run the calibration as its first phase and automatically proceed only if the frozen bounds pass. Pin the clean revision, image, binary, generator and input hashes in the run record. No unused work buys additional offspring. Run matched arms in a deterministic order, persist the first hit and final winner with ancestry, and seal both arms before opening the transfer bank. Do not rerun a disappointing result. Keep heavy work and statistics on the operator's hardware. Deliver a tested, detached one-command launch and summarize-only path. If running on the operator's machine requires a handoff, leave the command and resume prompt, then end the agent session. No polling loop in chat.

## Come back for review

The automatic one-page summary and compact JSON should let us answer the following from local aggregates.

- How many proposals were impossible, unchanged, viable, behaviorally different and useful? Show paired effects and uncertainty, quality vs cost, diversity, actual work and timing. Separate answer changes from merely completing more traces.
- Where did memory first survive intervening writes, when did it affect answers, and did those lineages persist? Include the earliest example by generation, replicate, slot and arm, even if later lost. Compare with its actual parent. Show a lost example when available and keep every miss.
- What transferred to fresh keys and loads, by query class? Include counts, denominator, lineage and replay commands. State the strongest shortcut still consistent with the observations. Include the measured bottleneck and all incomplete runs.

Check the full summaries locally. Push compact verified results and the review to main. Return here after the paired pilot or a concrete blocker. **Stop before a second experiment.** If writes rarely retain information, examine the execution traces and propose local edits. If persistent differences repeatedly disappear before use, propose a neutral-retention comparison. If correct binding transfers, propose targeted interventions with sham edits and rescue. Keep the original controls, hidden-boundary search, ecology and [knowledge transformation](knowledge-transformation.md) separate.

## Copy-ready prompt

> Pull main in brifl/algo-evolve. Follow AGENTS.md and implement Checkpoint 6 from docs/checkpoint-6-handoff.md and docs/dictionary-pilot-v1.md. Verify the ledger, counterexamples, replay and both mutation policies. Calibrate before freezing the paired pilot. Give me one tested unattended Docker command for robot1-x, capped at one hour, with automatic summaries and a resume prompt. End the session while I run it. On return, verify the summaries locally, push the compact report and return for design review even if there were zero discoveries. Do not start another treatment.
