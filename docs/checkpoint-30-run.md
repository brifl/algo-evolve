# Checkpoint 30 — Engineering and Optimization · Screening benchmark

**Reliability checks passed. The speed decision awaits Brian's detached benchmark.** Keep serial screening in production. The measured comparison has not started. All inputs are from the two Checkpoint 29.1 engineering fixtures. No search, new discovery or access to the measured discovery archives is needed.

[Handoff](checkpoint-30-handoff.md) · [Frozen comparison](../configs/benchmarks/screen-v1.json) · [4090 profile](results/checkpoint-30/profile.json) · [4060 check](results/checkpoint-30/laptop.json) · [4090 restart](results/checkpoint-30/smoke.json)

## Operator commands

Use Ubuntu on robot1-x with Docker Desktop running. The [tested release](https://github.com/brifl/algo-evolve/commit/b75e17706d57f175ea851d500e7dca821558639c) is already installed in the detached check's private checkout. Leave it, the stopped containers and the original fixtures in place. Start once.

```sh
cd ~/algo-evolve-runs/cp30-screen-check/source && python3 -B tools/screen_benchmark.py launch
```

The following commands assume the same directory. Check progress with one snapshot of the current trial, policy, phase, unit and phase ETA.

```sh
python3 -B tools/screen_benchmark.py status
```

Only after an unexpected exit, inspect the named container's logs. Resume from the last sealed step with the balance of the original hour. The launcher charges elapsed time through container exit. It requires the original revision, image, binary and an exited prior container.

```sh
python3 -B tools/screen_benchmark.py launch --resume
```

After completion, check the receipt and recompute the decision.

```sh
python3 -B tools/screen_benchmark.py read
```

The result lives in `~/algo-evolve-runs/cp30-screen-v1/results/result.json`. The expected receipt has `parity: true`, four screening and post-search durations, savings and a boolean `passed`. The last two worker phases, `pause` and `resume`, are automatic recovery checks. The operator only needs to resume if the outer container exits without a receipt. Keep SQLite stores, device plans and raw studies local.

Budget **about 5–7 minutes**, allow 12 minutes for a slower system. The hard limit is one hour. Four repetitions at the baseline profile's 53.53 s per two-policy trial would take 214 s. Two extra interruption and restart checks, setup, monitoring, private copies and integrity scans add time. Plan for about 2.2 GiB of scratch, a 4 GiB quota and at least 5 GiB free. The desktop had 345 GiB free. The container caps host memory at 8 GiB with no extra swap allowance. The device limits are 20 GiB VRAM, 1 GiB external headroom and 256 MiB staging.

## Decision on reliability

Retain verified progress and the original 120-second watchdog. The [controlled clock test](../tests/test_accounting.py) uses the real tally, progress writer and watchdog with simulated elapsed times. It covers a 90-second count query, 4,096 + 4,096 + 1 verified rows and a final 90-second gap. The 450-second moving sequence passed. A frozen count, first chunk, later chunk, pre-publication gap or publication stalled at 121 seconds. A completed count alone cannot produce success. The summary seal is required.

The tally checks admission on both sides of the count and after the final batch. The worker checks space and deadline again before publication and after hashing the sealed archive. The duration in `profile.accounting_s` includes counting and checking both arms and is nested within reduction. No outcome is added to the progress counters. The previous damaged-proof, cross-policy and cold-restart checks still apply.

The [selection test](../tests/test_association.py) interrupts verification during accounting and opens the same SQLite archive read-only in another interpreter. Under both policies, the uninterrupted and resumed canonical study, cursor and complete validation ledger matched, including coverage, charges and skipped zero tasks. A separate [block interruption](../tests/test_screen_benchmark.py) forced the peer evaluator to fail. Exactly 512 entries had committed. Finishing with a fresh pair of VMs reproduced the serial cache, including proofs and insertion order.

The detached check on the 4090 used minimum rate. The first container exited during accounting after 4,096 of 48,454 verdicts. The second received 3,575 seconds of the original 3,600, restarted the tally from zero and finished with **zero VM requests**. The study, nominations, all six scoped caches, search cursor, replay and charges matched the original engineering receipt. A delayed-restart test covers an expired pulse from a prior container. The supervisor now records the new trial start before it samples progress.

## Baseline profile and target

The [profile release](https://github.com/brifl/algo-evolve/commit/c2347c32b1cb7622b31496fd18ba0d01891714a8) used the [original engineering engine and settings](results/checkpoint-29-1/desktop.json) on the RTX 4090 under Docker, NVCC 13.5.79 and driver 621.47. The JSON receipts include full image and engine IDs. Engineering seed 290001 generated 24 pairs × two encodings × 1,024 transitions per policy with 16-round windows, five search workers and six schedule workers. No transitions were repeated. Screening used width eight, up to 64 programs per world and blocks of 16 traces.

The [trial](../tools/screen_trial.py) checks the source digest and engineering identities before preparing one fixed private copy per policy. It removes the assessment caches and downstream choices, nominations, controls and replay, then compacts the fixture. Every timed process starts with a hash-checked private copy and an empty assessment cache. SQLite file pages may be in the operating system cache. The [original stores](checkpoint-29-1-run.md#verification-and-reproduction) are mounted read-only. The fixed input hashes must match the profiling run.

| Exclusive screen interval in seconds | Minimum rate | Total accuracy |
| --- | ---: | ---: |
| Bank read and decode | 0.047 | 0.047 |
| Material hashing and deduplication | 0.022 | 0.022 |
| Scoped cache queries and hit decoding | 0.054 | 0.055 |
| Program preparation, grouping, result checks and accumulation | 1.318 | 1.313 |
| Request serialization | 0.650 | 0.647 |
| VM exchange | 6.805 | 6.735 |
| Response decoding | 0.405 | 0.400 |
| Device plan checks and logging | 0.032 | 0.032 |
| Verdict encoding and compression | 0.968 | 0.972 |
| Inserts including proofs | 0.214 | 0.218 |
| Transaction commits | 0.407 | 0.423 |
| Other work including nomination and progress | 0.326 | 0.311 |
| **Screen total** | **11.249** | **11.177** |
| **Post-search total including screen** | **27.277** | **26.253** |
| Verification and reduction within post-search | 2.549 | 2.492 |
| Accounting within reduction | 0.921 | 0.897 |

The two screens evaluated 48,207 unique materials each, counted separately by encoding and policy. Each sent 576 requests with 2,378 worlds. Program-block fill was 50.3% of 512 possible slots per request. The two workloads tested 2,374,608 and 2,374,688 traces, together **211,782 traces/s** or **4,299 unique materials/s**. The 3.34 seconds of fixture preparation are outside those measurements.

**VM exchange occupied 13.54 of 22.43 seconds (60.4%).** This interval spans the pipe write to the completed response read. CUDA reported 0.70 seconds of execution and 2.25 seconds of blocking copies inside it. Host VM parsing, assembly, verification, response construction, startup and IPC share the remaining interval. The profile cannot separate those costs further. CPU usage was 21.29 core-seconds over both screens, about 0.95 cores. Cgroup I/O during screening recorded 24 KiB of reads and 458 MiB of writes. Deferred writes can cross phase boundaries.

Across post-search sampling the GPU averaged 17.9% activity over 218 samples, peaking at 46%. Host memory peaked at 1,005 MiB with zero pressure stalls or limit events. The serial VM used up to 4.81 MiB live and 32 MiB reserved and peak reserved. The bound including context was 544 MiB. The candidate check bounded both VMs together at 9.61 MiB live, 64 MiB reserved and peak reserved, 1,088 MiB with context and 13.82 MiB of staging traffic. The smoke test measured no cgroup pressure or limit events. Small fixtures cannot establish production throughput or memory pressure.

## One candidate and the adoption gate

Overlap two independent screen blocks to use otherwise idle host capacity while one VM handles a request. Each VM processes the same 512-key lookup block it would have seen in serial. Only the coordinator accesses SQLite, commits blocks and publishes plans in order. The peer cannot cross an island, policy, encoding or assessment scope. Classification, 16-trace stops, skipped zero tasks, first failures, proof format, nominations, grouped confirmation and replay are unchanged. The second VM closes before confirmation. Production continues to use one.

The [benchmark](../tools/screen_benchmark.py) freezes the baseline, candidate, candidate, baseline order at [83c8fbb](https://github.com/brifl/algo-evolve/commit/83c8fbbe0c15a91b7632e6ff6d32ba16ed4482d1). The later watchdog correction leaves the candidate and intervals intact. Each step starts a fresh process per policy. The screen clock starts before assessment and ends at the transition to confirmation, including peer setup and shutdown. Post-search includes VM startup, screen, grouped confirmation, transfer, replay, verification, reduction, SQLite seal, archive hashing, durable study publication and readback. Additional cross-run cache checks, fixture copies, interruption and recovery are outside those intervals. Detailed inner phase instrumentation runs only for the profile.

Sum both policy durations per trial. Compare 1 against 2 and 4 against 3. Require **both** screen improvements, at least 10% pooled screen savings and no increase in pooled post-search time. Any mismatch in study digest, costs, errors, coverage, scoped verdict proofs, nomination, cursor, replay, recovery or resource limits blocks adoption. The smoke test supplies no speed decision. Keep the baseline if any gate fails.

## Reproduction and return

- The Linux release build passed all 37 tests with `ctest --test-dir ../ref30 --output-on-failure -j4`. The 4060 Docker fixture passed `python3 -B tests/test_screen_benchmark.py /tmp/vm cuda` and `python3 -B tests/test_selection.py /tmp/vm cuda` using the 29.1 engineering binary. The new classification test includes cache hits, a partial tail, faults, duplicate material, early exits and successful readers.
- The profile command was `python3 -B tools/screen_benchmark.py profile` on the 4090 at `c2347c3`. The smaller 4060 fixture used the laptop engineering home from 29.1 and the same profile function. The [laptop receipt](results/checkpoint-30/laptop.json) is a compatibility check. It uses one pair and 64 transitions.
- The desktop check used `launch --smoke`, `status --smoke`, `launch --smoke --resume` after exit, then `read --smoke`. It exercised both Docker attempts. A separate dry check constructed the full command without invoking Docker. No full comparison directory existed at handoff.
- On return, read the sealed comparison first. Check the ordered trial receipts and adoption gates, publish the compact result and decide whether to enable the candidate. Keep [Checkpoint 31](checkpoint-30-handoff.md#decision-after-engineering) closed until review.
