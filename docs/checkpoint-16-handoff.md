# Checkpoint 16 · Overlap CPU verification with GPU evaluation

**Completed through engineering verification.** [Review, recommendation and operator commands](checkpoint-16-review.md) · [Verified Docker report](results/checkpoint-16/benchmark.json). Both comparisons selected overlap. Proceed to the [Checkpoint 17 archive study design](checkpoint-17-handoff.md).

**Engineering only.** Compare the serial campaign with one bounded pipeline on robot1-x. Add progress reporting. Keep the current scientific protocol and the completed campaign intact. The [Checkpoint 15 audit](checkpoint-15-review.md) is complete. Use its [compact data](results/checkpoint-15/operator-summary.json). Skip archive scans, replay and measured seeds.

## Why start here

In [the current runner](../tools/tournament_run.py), all selection batches finish and are sealed before any challenges. Then 1,249.1 seconds of challenges finish before 1,007.4 seconds of verification begin. A CPU verifier can already check a finished challenge while the next one runs. This is the first schedule to test.

- With the other times fixed and perfect overlap, the historical 3,778.0 seconds would become 2,770.6 seconds (46.2 minutes). This optimistic limit ignores startup, drain and contention. A 10% increase in whole-job throughput on that workload would require saving about 343.5 seconds net.
- All timed GPU compute and breeding combined occupied 373.48 seconds of the recorded intervals. Even halving that time in isolation would save only about 187 seconds. Blocking copies took 416.41 seconds. Keep the 20-population selection and eight-world evaluation limits for this comparison. Defer wider requests and transfer format changes until the overlap result is known.

## 1. Preserve the existing audit

Keep the [campaign entry point](../tools/campaign.py), recipe and [atomic export](../tools/experiment.py). Extract one batch verifier from the current verification loop and use it in both schedules. Use the existing serial path as the reference.

1. Seal every selection in order. Verify the persisted global seal, fresh case binding and controls before admitting challenge batches to the verifier. Never expose a fresh score to selection.
2. Keep a single GPU owner. After a challenge snapshot is atomically written and passes its quota check, send the batch index to one CPU-only verifier. Start the verifier safely without inheriting a CUDA context or open engine pipes. Bound pending work to one queued batch plus one being verified. Let the producer wait when full.
3. Have one owner for ordered counters and staged exports. Prefer small descriptors and compact checked rows over copying histories across processes. Verify saved evidence against seals, ordered IDs, parent and challenge scores, work and bill limits, controls and coverage exactly once. Validate archive completeness after the producer finishes.
4. Drain the verifier and require success from both sides before publication. On either failure, interruption, stall or deadline, stop the other side, reap children, preserve evidence and withhold the completion receipt. Test a full queue with a failed consumer. A worker failure cannot trigger a silent measured rerun.

## 2. Tune early using verified throughput

Run short **engineering** checks inside the existing Docker workflow. Provide a standalone engineering command with its own output directory that cannot start a measured campaign. No new simulation platform or per-experiment runner is needed.

- Time serial and overlapped execution on the same 60 engineering pairs, six batches of ten. Use a warmup, then alternate order (AB, BA). Measure wall time from selection through fully verified export, including queue waits, process startup and drain. Compare verified pairs per second. Record setup, calibration overhead and phase durations separately. Avoid adding concurrent phase times together.
- The current engineering key triggers padded challenge work. Keep that stress calibration for resource admission. For choosing a schedule, exercise ordinary gated challenges on engineering data as well. Make workload shape explicit and recorded. Never substitute measurement keys for this test. Check a partial last batch separately.
- Select overlap only when both representative comparisons show at least 10% higher throughput and all parity and resource checks pass. Default to serial for noisy or inconclusive timing. Fail closed on parity errors. Bound incremental tuning to five minutes, charge it to the deadline and freeze the chosen profile before any future measurement. Use a conservative admission estimate until the new timing model is demonstrated.
- Keep the existing 8 GiB host ceiling with 2 GiB calibration headroom, 20 GiB VRAM ceiling, 256 MiB staging, storage and deadline gates. Check the combined process tree and cgroup peak. The last host peak of 5,034.9 MiB leaves about 1,109 MiB below the calibration threshold if it recurs. A 32 MiB GPU reservation does not establish host headroom.

## 3. Make progress and failure visible

Publish a small atomic status file outside the sealed evidence. Expose it through a read-only campaign status command. Report phase, selected, challenged and verified counts against plan, elapsed time, recent verified throughput, ETA or insufficient data, deadline margin and resource peaks. Show both challenge and verification progress while they overlap. Distinguish calibration, draining, publication, stale status, confirmed exit without a valid receipt and success. Keep candidate outcomes hidden. Support reading a finished older campaign from its receipt without rewriting it.

## Acceptance and review boundary

Compare program bytes, parent choices, histories, ledgers, seals, challenge answers, charges, candidate IDs and pair flags on identical engineering inputs. Compare decoded scientific records when compression headers or timing differ. Include interrupted publication, malformed evidence, missing or duplicate batches, and a parity regression test using the corrected panel scores.

Commit the implementation, checks, operator command and one compact hardware report. Record revision, image, GPU, toolkit and driver, work size, both timing comparisons, stage overlap, queue stalls, resource peaks, parity and the selected profile or reason for keeping serial. Keep raw evidence local. If the target machine is unavailable, supply the exact standalone command and expected output. **Stop for review with the engineering result.** Leave the next scientific run unlaunched.
