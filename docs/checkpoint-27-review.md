# Checkpoint 27 — Engineering and Optimization · Group independent confirmation checks

**Adopt grouped CPU confirmation for new zero-spacing runs.** Both comparisons passed the [published rule](checkpoint-27-handoff.md). The operator's [receipt-checked output](results/checkpoint-27/operator.json) reports that all four studies and a cold restart reproduced the complete original engineering study digest. The restart followed the first durable island of a group. Keep the measured discovery run closed.

| Phase | Serial mean, seconds | Grouped mean, seconds | Change in elapsed time |
| --- | ---: | ---: | ---: |
| Confirmation | 9.872 | 6.258 | −36.6% |
| Screening | 5.9255 | 6.487 | +9.5% |
| Timed pipeline | 41.3245 | 38.1395 | −7.7% |

Pairing serial 1 with grouped 1 and serial 2 with grouped 2 gives pipeline savings of 7.4% and 8.0%. The pooled saving exceeds the 5% gate. Throughput rises from about 74,933 to 81,191 offered proposals per timed pipeline second. Screening precedes the changed code. Both grouped trials had slower screens, but two pairs cannot identify the cause. Keep screen profiling on the engineering backlog.

## Scope and limits

The operator ran [48d6631](https://github.com/brifl/algo-evolve/commit/48d66312d4faa2f6eb0b6794165d6a5a9b540596) on robot1-x with the original [Checkpoint 26](checkpoint-26-review.md) RTX 4090 executable and image (CUDA 13.5.79, driver 621.47). Each trial used seed 260001, 24 matched starts, 1,024 transitions, width 8, five search workers and six schedule workers, for 3,096,576 proposals. Timing sums the recorded pipeline phases through verification. It excludes startup, final publication and the restart trial. The original result and full resource records remain under `~/algo-evolve-runs/cp27-confirm-v1/results`.

Peak cgroup usage was 2,076.5 MiB against 8 GiB, with no reported pressure or limit events. The 3,264 MiB device figure is an aggregate bound including context allowances. The short fixture leaves full archive cache behavior open. Confirmation took 317.3 of 3,195.7 seconds in the previous discovery run. Applying the measured phase saving alone there would save about 116 seconds, or 3.6% of that run. Only a future full run can establish its performance.

## Implementation decision

The spacing protocol opts into grouped witnesses. Pin this in the launch, engineering admission and resume identity. Other protocols remain serial until separately enabled. Keep the serial benchmark path, checks of repeated occurrences, exact program bytes, VM charges, CPU/CUDA agreement, original nomination order and per-island persistence. A resumed group evaluates its outstanding islands. The old source, science keys and archives stay unchanged.

The [reference test](../tests/test_confirmation_benchmark.py) checks eligibility, mixed batches, incorrect costs and recovery with a synthetic positive archive. Local serial, grouped and interrupted/resumed smoke tests used the scalar engine in both roles. The operator's run supplies the hardware evidence.

Next, **Checkpoint 28 — Controlled Research** should determine whether the inherited call in island 307 expanded in place, when two-address behavior appeared, and which edit mattered.
