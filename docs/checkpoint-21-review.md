# Checkpoint 21 — Engineering and Optimization

**Use five search workers and six schedule workers on robot1-x.** A [detached run](results/checkpoint-21/integration.json) of the normal engineering entry point sustained **87.5% GPU and 57.1% CPU during search** and committed 72,766 proposals/s. It completed all checks. A cold restart produced the identical search, nomination and study hashes. The utilization target applies to average search activity on this machine. Setup, assessment and archive checks have different demands.

The operator requested this optimization while [Checkpoint 20 — Algorithm Discovery](checkpoint-20-review.md) was running. Codex developed it separately on the laptop and waited for the operator's container to exit before measuring on the desktop. The scientific campaign used its original serial build throughout. Its 964.8 seconds of search included 398.8 seconds of GPU computation and breeding, 192.7 of host birth checks and output preparation and only 11.3 of blocking copies. The opportunity was to overlap work on independent islands.

## Matched measurement

All runs used the engineering seed, the same eight-island batches, 16 births per window and 64 slots per island. Each trial started with a fresh database and VM processes. Wall time includes startup, schedule checks, genetic verification, compression, transactional writes, progress, and shutdown. Verified throughput also charges a separate offline reread of the ordered search commitments and retained banks. The two repetitions of each schedule had equal roots, effort totals and counts. Each row averages the two repetitions. Compare workers within a fixture.

| Rounds per island | Workers | Search s | CPU cores of 8 | GPU busy | Search proposals/s | Verified proposals/s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 256 | 1 | 21.19 | 0.99 | 37.6% | 36,542 | 36,475 |
| 256 | 2 | 15.31 | 1.87 | 58.9% | 50,557 | 50,428 |
| 256 | 4 | 11.04 | 3.66 | 84.1% | 70,095 | 69,841 |
| 256 | 6 | 11.79 | 5.22 | 80.2% | 65,684 | 65,465 |
| 512 | 4 | 23.86 | 3.66 | 80.7% | 64,886 | 64,682 |
| 512 | 5 | 21.26 | 4.55 | 89.0% | 72,812 | 72,560 |

- [Initial comparison](results/checkpoint-21/benchmark.json) at [9101041](https://github.com/brifl/algo-evolve/commit/9101041e0428ac0ad42f7f2a6e2f5e3ef3aab179) used 24 pairs, 774,144 proposals and 654,282 material changes per run. Order was 1, 2, 4, 6, 6, 4, 2, 1. Four workers delivered 1.91 times serial verified throughput. Six used more CPU and lost throughput.
- [Follow-up](results/checkpoint-21/confirmation.json) at [46c86c3](https://github.com/brifl/algo-evolve/commit/46c86c3e81871138028067417455d0ab696b8952) used 24 pairs at twice the depth and order 4, 5, 5, 4. Each run committed 1,548,288 proposals and 1,310,435 changes. Five workers improved verified throughput by 12.2% over four. The average CPU cost rose from 87.3 to 96.7 core-seconds. Summed blocking copy time fell from 0.435 to 0.410 s. Both schedules stored 77,209,600 bytes. These short engineering trials do not establish a speedup for an entire deep scientific run.
- The CPU-only preparation check used the original four pairs at 4,096 rounds. Six workers reproduced the frozen schedule and all held-out commitments in 0.83–0.85 s versus 3.90 s serially. Only the coordinator draws held-out cases after forming the global set of training histories.

Both comparisons used the i7-13700 and RTX 4090, eight available logical CPUs, CUDA 13.5.79, driver 621.47 and the exact [original engineering binary and Docker image](results/checkpoint-20/engineering.json). The benchmark sampled whole-device activity every 250 ms with `nvidia-smi` and measured CPU seconds from the container cgroup. The five-worker figure uses 170 samples over two complete search intervals. Dropping the first and last four samples per trial gives 91.4%. Power averaged 96.7 W. GPU busy time measures whether a kernel was active. It cannot establish occupancy, arithmetic efficiency or peak FLOPS. Per-worker VM times overlap and cannot be added to estimate utilization.

## Bounds and recovery

[Workers](../tools/engine_pool.py) own persistent VM processes. Each verifies sealed inputs, executes a window, checks the response and compresses receipts. The [coordinator](../tools/discovery_store.py) can have at most five batches outstanding and never issues a second window for an island before committing the first. Only the coordinator touches SQLite. It rechecks the budget, batch length and island order and publishes one durable cursor per transaction. A stop discards uncommitted work, bounded by 640 island rounds. The desktop schedule is pinned before search. The laptop launcher retains its single-worker default.

With five workers the desktop had 2,800 MiB mean and 2,902 MiB peak whole-device memory in the matched comparison. Per VM the peak live payload was 7,870,136 bytes, reserved and peak reserved were both 32 MiB. Counting the coordinator as a sixth simultaneous context bounds live payload at 45.0 MiB, reserved at 192 MiB and attributable peak including context allowances at **3.19 GiB of 20 GiB**. The detached controls and search together bound transfer staging at 41.5 MiB of 256 MiB. Peak host use in that invocation was 1.66 GiB of 8 GiB. The fixed workload remains well below the platform's full-load VRAM target. No extra allocations, proposals or scientific samples were added to raise memory use.

At [cbcb9c1](https://github.com/brifl/algo-evolve/commit/cbcb9c181f185a227d00c00925e0b7e1088fa9fb), the detached engineering invocation finished in 55.48 seconds including build, tests and reduction. Search used 21.28 seconds. Status retains `resources.search_mean` with CPU cores, GPU percentage and sample count. It counts only fresh GPU readings during search, at about two-second intervals. The uninterrupted job had 11 such samples. A forced pause after 128 committed island rounds charged 29 seconds and resumed with 391 seconds remaining. The final 24,576 rounds reproduced the uninterrupted study and the five-worker benchmark search root. The campaign directory and pinned scientific release remain separate.

The [4060 full-depth parity check](results/checkpoint-21/laptop.json) used width two and four workers on four engineering pairs. It reproduced the original desktop search root `67cbc328…` and all 2,064,384 proposal charges over 4,096 births per island. Search took 84.29 s with 85.5% mean GPU use. The 4 GiB laptop limits held. The CPU and both CUDA backends also passed the small directed and interrupted tests. The reference suite passed all 20 tests.

## Reproduction and next step

Use a clean checkout of 46c86c3 on an idle robot1-x with the original engineering VM in place. These are bounded engineering comparisons. Choose new output directories.

```sh
python3 -B tools/discovery_benchmark.py ~/cp21-comparison-copy
python3 -B tools/discovery_benchmark.py --confirm ~/cp21-confirmation-copy
```

For the existing detached results use `cd ~/algo-evolve-cp21-Nz58Wglg/selected` followed by `python3 -B tools/discovery.py verify --engineering` or `python3 -B tools/discovery.py verify --pause-test`. The operator's scientific archive uses the [original commands](checkpoint-20-run.md#operator-commands).

Keep the measured schedule for the next compatible desktop workload. Recalibrate on engineering inputs if the VM, device or batch geometry changes. The next research decision is the [ancestry experiment](checkpoint-20-review.md#recommendation-for-design-review). No additional scientific campaign has been authorized or started.
