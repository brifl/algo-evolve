# Checkpoint 30 — Engineering and Optimization · Overlap two screen blocks

**Adopt two evaluators for grouped desktop association screening.** Brian's RTX 4090 run cut pooled screening time by **35.91%** and the full post-search interval by **16.56%**. Both adjacent comparisons improved. All required parity, resource and recovery checks passed. The earlier [watchdog and accounting improvements](checkpoint-30-run.md#decision-on-reliability) stay in place independently of speed.

[Operator receipt](results/checkpoint-30/result.json) · [Frozen protocol](../configs/benchmarks/screen-v1.json) · [Profile and commands](checkpoint-30-run.md) · [Adoption](https://github.com/brifl/algo-evolve/commit/86b6552afa90c7ddd3fe8ecef9507795ff8747e1)

## Paired results

Each trial sums the minimum-rate and total-accuracy engineering fixtures. Each policy ran in a fresh process from a private copy of the same post-search input with an empty assessment cache. Order was serial, paired, paired, serial. The second comparison uses the fourth trial as its baseline.

| Wall seconds | Serial 1 | Paired 2 | Paired 3 | Serial 4 |
| --- | ---: | ---: | ---: | ---: |
| Screening | 22.446 | 14.526 | 14.543 | 22.907 |
| Through verified post-search publication | 55.167 | 45.749 | 45.975 | 54.762 |

The paired savings were 35.29% and 36.51% for screening, clearing the 10% pooled gate. Post-search savings were 17.07% and 16.05%. The post-search clock includes screening. The full Docker invocation took about 266 seconds including setup, integrity checks and recovery trials outside the comparison.

The [profile](results/checkpoint-30/profile.json) located 60.4% of screen time in the VM request and response interval. The [second evaluator](../tools/engine_pool.py) handles the next independent material block while the coordinator evaluates the first. The coordinator alone verifies device plans and writes results in block order. The same 576 requests per policy tested 4,749,296 traces per two-policy trial. Pooled throughput rose from 209,437 to 326,763 traces/s. CPU time across both measured repetitions was almost unchanged at 43.65 versus 43.62 core-seconds. Overlap explains the wall-time improvement without a reduction in logical work.

## Evidence and limits

- Release [b75e177](https://github.com/brifl/algo-evolve/commit/b75e17706d57f175ea851d500e7dca821558639c) used the sealed 29.1 engineering binary on the RTX 4090, NVCC 13.5.79, driver 621.47 and Docker image pinned in the receipt. Each policy used seed 290001, 24 pairs, 1,024 transitions, width eight and grouped confirmation. The benchmark performed no breeding.
- The publication SHA-256 is `3ff1e82f1b22aa7103330b449241d09d639d2010ee6654ddc1425d09df8fbbb2`. The operator command verified all 12 step receipts. The [repository test](../tests/test_screen_benchmark.py) recomputed the frozen decision against the baseline profile. Both policies matched the original study, search, cursor, nominations, all six scoped cache digests, replay, charges and error counts.
- Both interruptions followed 4,096 of 48,454 verified verdicts. Each fresh process completed accounting with zero VM requests. No proposal or assessment was repeated on recovery. The monitor still treats a frozen worker as stalled after 120 seconds.
- Host memory peaked at 2.64 GiB against 8 GiB. No cgroup limit or OOM event occurred. The two-VM bounds were 9.61 MiB live, 64 MiB reserved and peak reserved, 1,088 MiB with contexts against 20 GiB and 13.82 MiB of staging traffic against 256 MiB. Peak recorded scratch was 2.12 GiB against 4 GiB. Overall GPU activity averaged 18.9% over 1,045 samples. This includes confirmation and recovery.
- [Discovery](../tools/discovery.py) enables the path only for grouped version 3 desktop association jobs at width eight with five search workers. The second VM closes before confirmation. The laptop and older protocols retain their serial path. Ranking, stopping rules, prices, allocation limits and the frozen archives remain unchanged.

The small engineering trials establish a throughput improvement under these conditions. They cannot predict the fraction of compatible work or the effect of storage pressure on longer studies. If the measured reduction held over the 2,395.4 seconds of screening in 29.1, the arithmetic saving would be about 14 minutes. That projection has no full-campaign measurement.

## Operator workflow and next review

Run `./run 30` in `~/src/algo-evolve` on robot1-x to read the verified result. The [wrapper](../tools/run_experiment.py) launches fresh jobs, follows active jobs and returns completed reports. It never repeats a completed study. After an interrupted run use the same command with `--resume`. [Usage](../README.md#run-an-experiment)

The Linux reference build passed all 38 tests with `ctest --test-dir ../ref30 --output-on-failure -j4`. The RTX 4060 CUDA checks reproduced both policy digests and exercised ordered commit after a peer failure. A disposable Docker job reported at 0 and 30 seconds and exited at 32 seconds. On robot1-x, `./run 30` and `./run 29.1 --engineering` read existing reports without launching containers.

**Stop for design review before 31.** I recommend the [proposed key discrimination analysis](checkpoint-30-handoff.md#decision-after-engineering). The [memory probe](checkpoint-29-1-memory.md) showed why information in private words and information that changes an answer need separate tests. Freeze the matched sample before inspecting any further archived windows. No new discovery campaign is authorized.
