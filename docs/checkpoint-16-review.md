# Checkpoint 16 · Overlap raised verified throughput by 23% on the RTX 4090

**Keep automatic schedule selection for future paired studies.** The pipeline cleared the [10% threshold](checkpoint-16-handoff.md) in both orders on robot1-x. It saved 1.12–1.14 seconds per 60 pairs including startup and drain. Keep the 20-population selection and eight-world evaluation limits. The result supports the scheduling change at this workload. It does not establish a new scale limit.

## Timed comparison

Each row runs the **same 60 engineering pairs** in six batches of ten, with ordinary gated challenges. Wall time runs from the start of execution through verified export, including engine startup, queue waits, drain and final publication. Overlap is the intersection of challenge and CPU verification intervals. Those phases run concurrently, so their durations cannot be added to get wall time.

| Order | Schedule | Wall s | Verified pairs/s | Selection s | Challenge s | Verify s | Overlap s | Drain s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AB | Serial | 5.992 | 10.013 | 2.643 | 1.694 | 1.501 | 0 | 1.520 |
| AB | Overlap | 4.854 | 12.361 | 2.680 | 1.728 | 1.614 | 1.354 | 0.220 |
| BA | Overlap | 4.852 | 12.366 | 2.654 | 1.749 | 1.619 | 1.357 | 0.251 |
| BA | Serial | 5.972 | 10.046 | 2.656 | 1.672 | 1.487 | 0 | 1.508 |

Verified throughput rose **23.45% in AB and 23.09% in BA**. Wall time fell 19.00% and 18.76%. Verification itself took a little longer under contention, but about 84% ran during challenges. The CPU process started in 93–95 ms. Neither timed pipeline run waited on a full queue. Selection remained the largest stage. Timers inside the four runs recorded 0.59–0.60 s of GPU compute and breeding and 0.34–0.36 s of blocking copies per run.

- **Warmup and stress.** Both schedules processed 60 padded pairs with 228,480 additional traces in 8.009 s serial and 6.747 s overlapped. Gating reduced that work to 63,840 traces in each timed comparison. Only the gated 60-pair comparisons determined the winner.
- **Short final batch.** Both schedules verified 10 + 2 pairs. Overlap took 1.435 s versus 1.440 s serial. Its one full-queue wait cost 156 ms. Startup and drain matter for small jobs.
- **Cost of choosing.** Setup and 31 tests took 69.03 s. Calibration took 40.65 s including 1.34 s outside the eight execution intervals. Incremental tuning used 32.42 s of 300 s. Worker exit came at 109.77 s. The 384 pair executions reuse engineering key 150001. At the observed saving per pair, incremental tuning would break even near 1,720 pairs. That illustration assumes a constant rate. Two short comparisons cannot predict a six-hour run or its host memory peak.

## Integrity and limits

The [compact Docker report](results/checkpoint-16/benchmark.json) is the original 10,129-byte `report.json` from `ae-cp16-5b75a7f4fb05`, SHA-256 `a40be54a39a137eb0cb8df022c86c56267265a46997a41a2c1feadbf1368ff50`. The run used the RTX 4090, driver 621.47, CUDA 13.5.79, GCC 13.3.0 and image `sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b`. The container exited zero. All four receipt checksums, the frozen schedule and the 51.99 MiB local raw inventory matched. Raw evidence stays on robot1-x under `~/algo-evolve-cp16-WfvtduBq/engineering/evidence`.

| Resource | Observed high-water mark | Limit |
| --- | ---: | ---: |
| Combined resident memory in Docker, sampled | 1,517.4 MiB | 6 GiB calibration, 8 GiB hard |
| Cgroup memory peak | 1,402.8 MiB | Same |
| GPU live payload | 18.76 MiB | 20 GiB device ceiling |
| Reserved GPU memory, including peak | 32 MiB | 20 GiB |
| Estimated attributable device peak including context allowance | 544 MiB | 20 GiB |
| Largest request upload plus download | 6.70 MiB | 256 MiB staging |

The host gate uses the larger memory figure. The resident sum can count shared pages twice. Both host peaks include setup. GPU reservation stayed far below the 18–20 GiB full-load target. This comparison fixed request widths and did not test memory saturation.

`ctest --test-dir /tmp/build --output-on-failure` passed 31/31 inside the pinned desktop build. The laptop Docker suite also passed 31/31 with two parallel tests. The final two-pair fixture produced SHA-256 `c9e79cd43a5dd4e494b29cf33444d925e30d90978b5f8b7c04ee2d167672288a` on CPU, RTX 4060 Laptop and RTX 4090 across both schedules. Its perfect-final counts were [1, 0] using the corrected [24, 24, 12] maxima.

A separate read of the **engineering files only** compared decoded selection records including programs, parent choices, histories and ledgers, challenges including parent scores, controls, manifests, seals, candidate IDs, costs and pair flags. They agreed within every workload. [Regression tests](../tests/test_campaign_pipeline.py) cover missing, duplicate, misordered and malformed data, a failed consumer behind a full queue, stalls, interruption and publication failure. The completed Checkpoint 15 campaign and audit were left untouched. No scientific run was launched.

## Reproduce the engineering check

On robot1-x use a clean checkout at the [tested revision](https://github.com/brifl/algo-evolve/commit/e2ca1f0bc61edb800e295aee64ffd9900289b438) with the pinned Docker image already installed. From the repository root, choose a new output directory on the Linux filesystem. The tested command builds, runs CTest and benchmarks in a detached container with a 900 s outer limit.

```sh
python3 -B tools/campaign.py benchmark panel-diversity --out ../engineering
```

The benchmark accepts a campaign name and a fresh output path. It reads the recipe's engineering key, has no measured mode or seed argument and returns after writing the engineering decision. Reusing an output path fails. The operator can read progress at any time.

```sh
python3 -B tools/campaign.py status --out ../engineering
```

For a named campaign use `python3 -B tools/campaign.py status NAME`. This read-only command supports older completed campaigns from their checksummed receipt. No Docker connection is required for those. Live progress files sit beside the worker log outside `raw/`. They contain no scores or outcomes. While running, the plan and counters refer to the named calibration trial or measured study. A finished benchmark counts pair executions across trials, including repeated inputs.

- The supervisor samples the Docker process tree and CPU use about four times per second. CPU usage is expressed in cores. GPU utilization and used MiB are whole-device samples about every two seconds. The device plan gives the simulation's own high-water marks.
- Recent throughput uses up to 20 intervals between verified batches. ETA estimates seconds to the last verification of the current trial. Margin subtracts this estimate from remaining launch time. Later trials, publication and inventory can still consume time. Before two completions the estimate is unavailable.
- A stale heartbeat is distinct from Docker confirming exit without a valid receipt. Completion requires a checksummed report. Check `evidence/worker.log` on failure. Retain the evidence and diagnose the failed stage before considering another run.

## What changed

The existing campaign path still seals every selection before evaluation. The [verifier](../tools/tournament_run.py) checks the saved global commitment, independent cases and controls before any batch can enter verification. It reads each ordered batch from disk, checks selection and parent evidence, fresh answers and charges, then streams checked rows to the existing atomic exporter. The serial schedule defers batch checks until the engine exits.

In the [overlapped schedule](../tools/verification_pipeline.py), a spawned CPU process owns verification counters and the private export. One GPU producer sends indices only after each atomic save and quota check. One batch may wait behind the active verification. Clean engine exit permits final coverage checks and drain. The parent requires verifier exit zero before publishing results. Failure, interruption, stall or deadline withholds the receipt. The supervisor cleans up the worker process group. There is no automatic retry.

For a future authorized campaign the [selector](../tools/campaign_tuning.py) runs in the same container, charges calibration to the job deadline and pins the decision and schedule digest before measurement. Both gated comparisons must deliver at least 1.10× verified throughput to select overlap. A split decision keeps serial. Broken parity or failed resource checks stop admission. The existing conservative serial estimate still uses padded work and slowest batch costs. No overlap credit increases the admitted sample.
