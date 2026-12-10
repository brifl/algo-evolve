# Checkpoint 4 handoff — save, restore and inspect

## Review status

The implementation at `fb0f2eb32f6d29a05dffc1aafc7016775782c528` passed all 8 CUDA-build and 4 reference-only CTest entries on FLEXO. The committed binary reproduced the Checkpoint 3 archive. The review records recovery evidence, terminal and JSON inspection, measured resource use, and the Docker command and expected digests for the outstanding robot1-x check. The complete FLEXO runs and logs are under `build/cp4-measured-fb0f2eb/`. [Checkpoint 4 review](checkpoint-4-review.md)

**Checkpoint 3 is accepted for deterministic laboratory evolution.** The next engineering milestone is resuming a real run in a fresh process and inspecting what happened. Start with recovery, then add the first CPU view using the same committed data. Keep the current VM, ring, recall schedules, `lab-v1` operators, scoring and random streams fixed. The dictionary, tariff and eligible-edit comparisons remain the first discovery experiments. The later [knowledge transformation study](knowledge-transformation.md) motivates preserving evidence and adds no experimental work to this checkpoint. [Checkpoint 3 results and behavioral audit](checkpoint-3-review.md#what-the-empty-library-programs-did) · [Roadmap](conformance-v1.md#operator-interface-and-implementation-order)

## Why this is the next step

The generation archives reproduced exactly across the tested systems. Yet all 32 generation winners answered zero on all eight recall queries. Their aggregate score obscures that behavior. A researcher should be able to go from a point on a score chart to the individual, its parent, the episodes and the charging history behind the result.

Three current implementation details matter for recovery.

- The population writer saves `resolved.json` at the end of a run. Commit the resolved experiment and immutable input identities before the first episode advances. In the CUDA path, the final measured plan arrives after a wave. Keep initial admission information available at startup and append later measurements without changing the logical identity. [Population writer](../src/lab_output.cpp) · [CUDA wave loop](../src/cuda/workload.cpp)
- A generation record contains founder material, hashes, parent links and edit receipts. Ordinary runs export one particular parent and child. A material hash alone cannot restore an active lane. Retain exact material or a verified reconstruction path, including callable dependencies and the founder source needed by any pending worlds. Preserve the ability to read existing generation and candidate files. [Laboratory output](../src/lab_output.cpp)
- A birth triple is local to a run. Even the scripted and ordinary fixtures both have a child `[0,1,2]` with different histories. Scope inspection and replay evidence by run and logical manifest, identify any scripted inputs, and keep replicate, generation, slot, episode, frame and committed operation position together. GPU lane numbers, batches and timestamps can change on restart.

## Implement in this order

### 1. Durable boundaries

Use the [platform snapshot contract](platform-v1.md#run-configuration-randomness-and-replay) and the existing observation settings. First save after a whole generation has been scored, with an explicit next phase. Then exercise a committed primitive inside a nested call, a completed ring tick and a pending frame. Checkpoints must describe completed, active and queued replicates even when the last physical batch is short. A request during breeding may finish the bank publication first or resume from the intact parent bank with the same draws. Never expose a mixture of banks.

Capture the active material, generation and slot identities, selection and receipt state, world cursor and input schedule, program position, bindings, registers, private memory and touched bits or ring signals, staged/delivered output and validity, fuel, prices, score accumulators and the exact random continuation. Save the next logical draw index when a stream is in use. Counter-derived future draws can be reconstructed from their logical keys at a clean boundary. Include the last acknowledged output records, totals and any parent material needed to finish an export once.

Write bounded, versioned, checksummed chunks. Flush data, publish the complete checkpoint atomically, then publish `latest` and apply retention. Plan simultaneous device scratch, pinned and ordinary host staging, and SSD space including lineage files and the replacement snapshot. Preserve the last usable frontier on interruption, insufficient space or corruption. Report the failing section and required resources. Apply backpressure to required writes and drop only optional samples, with counts.

### 2. Restart through the operator CLI

Support `resume --checkpoint <run>/checkpoints/latest --backend reference` and its CUDA equivalent. Recreate the physical allocation through admission. Validate versions, lengths, hashes, resolved inputs and all required sections before replacing live state. Reuse committed observations by logical key and verify their contents. A conflicting duplicate is an integrity failure. Resuming a completed run must return the existing result. A clean rerun remains available through `run` with a fresh directory.

Compare an uninterrupted run with a fresh-process restore on **each backend**, including a different legal slice and a smaller physical width. Require equal logical state digests at the next common boundary, per-case outputs, stop reasons, work and prices, and every subsequent generation record, child hash and receipt. Record the actual source checkpoint and device settings. Cross-device live migration can be considered separately.

### 3. A first view from committed records

Implement `inspect --run <run>` with a machine-readable summary and a small CPU-rendered view of best and population scores, work and bytes over generations. Include a way to select an individual and inspect its material hash, parent, operator, outcome and available per-case responses. Use the existing generation records and bounded samples or deterministic replay. Mark missing information explicitly for older runs. A minimal terminal view is sufficient. Observation consumes its own bounded queue and never advances the task or genetics streams.

Use the empty-library workload as the first example. Show replicate 0's best score of 4/8 alongside the work decline from 160 to 64 and show the selected program's eight zero outputs. In the scripted control, show 8/8, 360 primitives and 152 bytes for the factored child. Its external FACTOR edit is visible in its provenance. These examples distinguish correct service, cheaper execution and a change in organization.

## Evidence for review

| Check | Required result |
| --- | --- |
| Nested call and ring | Resume the nested witness at work 4 with r3=12 and positions (1,1), (0,1). Deliver 22 at work 8 exactly once. Preserve a live ring and an old-state tick boundary with no duplicate overlay or cell charge. |
| Population | Exercise a scored generation, the following breed and a multi-wave run with a tail. Compare the laptop preset and the desktop IDs 0–3 at widths 1 and 3 with uninterrupted controls. Reconcile per-replicate records even if wave scheduling changes. |
| Failure and retry | Kill a writer before publication, corrupt a chunk, request an incompatible version, exhaust quota, and resume a completed run twice. Verify the prior valid checkpoint survives, with no duplicate births, scores or exports. |
| Observation | Repeat with sampling disabled, enabled and a deliberately slow consumer. Match the logical results. Include an example view and the selected individual's replay. |
| Resource use | Record live, reserved and peak device bytes including staging, peak host and pinned bytes, checkpoint size, pause/write/restore durations, quota and backpressure. Use the working Docker invocation for each host. [Host details](checkpoint-3-review.md#reproduce) |

Use the existing `configs/empty-laptop.json` and `configs/empty-desktop.json` as uninterrupted controls. Their periodic checkpoint interval is zero. Generate test copies with interval 2 and retention 2, using fresh output paths, and assert identical logical digests. Keep the baseline files and archived records intact. Review the implementation commit, test commands, digests, interruption evidence, inspection example and overhead before the next checkpoint. Checkpoint 5 remains target characterization and the hidden-boundary control.

## Copy-ready prompt

> In brifl/algo-evolve, implement Checkpoint 4 from docs/checkpoint-4-handoff.md. Read AGENTS.md and the platform snapshot contract. Use the existing Docker workflows on the laptop and desktop. Implement durable save and fresh-process resume first, then a small CPU inspection view. Prove exact continuation of a nested VM call, a live ring and a multi-generation run across legal slice and batch changes. Exercise interruption, bad checksums, quota limits, duplicate resume and slow observation. Show the 4/8 constant-answer lineage beside the 8/8 factored control. Preserve the baseline experiments and keep the future knowledge transformation treatment out of the execution and scoring paths. Push the verified checkpoint to main and return for review with the SHA, comparison evidence, sample view, measured overhead and any hardware checks still outstanding.
