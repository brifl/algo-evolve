# Checkpoint 27 — Engineering and Optimization · Batch independent CPU checks

**Operator benchmark ready.** Target robot1-x. No new discovery experiment or measured keys. The grouped path is disabled for scientific campaigns. [Implementation](../tools/confirmation_benchmark.py) · [Evidence behind the decision](checkpoint-26-review.md#what-to-measure-next)

## Run once

Use the normal WSL checkout, the same Docker image and RTX 4090 as Checkpoint 26, and at least 5 GiB free in your Linux home. Leave the engineering directory intact. The first command below also reads the two terminal champions from the compact review. The benchmark itself is independent of that file.

```sh
cd ~/src/algo-evolve && git pull --ff-only
python3 -B tools/spacing_review.py --terminals ~/cp26-review/review.json
python3 -B tools/confirmation_benchmark.py launch
```

The Docker job runs detached with a 15-minute limit. Check progress, then read the report. Share both the terminal champion listing and the final benchmark text.

```sh
python3 -B tools/confirmation_benchmark.py status
python3 -B tools/confirmation_benchmark.py read
```

The new directory is `~/algo-evolve-runs/cp27-confirm-v1`. The launcher pins a clean checkout, inspects the original engineering receipt, image and executable, and refuses an existing destination. Only that executable is mounted from the prior run. The container gets a separate output directory. Preserve a failed run and bring back its status and the last lines from the indicated Docker log. No timing or parity decision is valid without the final receipt.

## Why this comparison

Screening consumed 691.2 s, averaging 0.94 CPU cores. Confirmation took 317.3 s at 0.96 cores. They accounted for 31.6% of Checkpoint 26. The screen has the larger total cost, but confirmation repeats thousands of trace requests individually on the scalar reference path. A small local reference comparison on engineering inputs found substantially less elapsed time for grouped requests with equal results. This is a concrete optimization to test separately from any change in screening or GPU occupancy. Even eliminating confirmation entirely would save only 9.9% of that particular run.

Keep precisely the original screening, nomination and selection order. The candidate groups scalar reference checks for the existing batch of at most 16 islands. Cases remain in their original order within each pool. Keep repeated program occurrences, founder checks, individual lineage replay, CPU/CUDA comparison, operation twins and state interventions. There is no confirmation-result sharing between lineages. One request contains at most 64 programs and 16 traces. Persist each complete island receipt in order. On restart group only outstanding islands.

## Frozen comparison

Use the original Checkpoint 26 desktop engineering executable, image, driver, 24 paired starts, 1,024 transitions, seed 260001, width eight, five search workers and six schedule workers. The operator's measured campaign stays closed. A trial has 3,096,576 offered proposals. Use an 8 GiB host limit, original 20 GiB device ceiling, 256 MiB staging and 4 GiB benchmark evidence budget. Record memory pressure events and anonymous and file-backed pages separately. The short fixture cannot reproduce the full 14 GiB archive's cache pressure.

Run serial, grouped, grouped, serial in fresh processes with independent databases. Compare trials 1–2 and 4–3. The pipeline clock sums phases from controls through reduction, including scheduling, calibration, search and verification. It excludes process startup and final publication. Require identical science pins, directed controls, toolkit and complete reduced study digest against the archived engineering reference every time. Perform another grouped run, interrupt after the first durable island replay, restart in a new process, and require the same digest. Exclude that recovery run from timing.

Recommend adoption only if both paired comparisons improve confirmation and total pipeline time, pooled pipeline time falls by at least 5%, and all identity, recovery and resource checks pass. Preserve a negative result. No automatic promotion or extrapolation to full runs. If this fails, inspect the phase breakdown before considering the higher-volume screen.

## Reference checks and handoff

`tests/test_confirmation_benchmark.py` checks mixed requests across the 64-program boundary, corrupt costs, eligibility, timing decisions, and recovery inside a synthetic batch with a known full solution. The original discovery and zero-spacing reference fixtures also pass. An extra one-pair local integration check with the scalar engine substituted for CUDA reproduced the same engineering study digest for serial, grouped and interrupted/resumed trials. The host command was checked with Docker calls stubbed. Actual CUDA timings and device parity await the operator run.

On return, record the compact benchmark outcome and decide whether to enable grouping. Checkpoint 28 — Controlled Research should inspect the [island 307 path](checkpoint-26-review.md#two-routes-into-two-channel-memory) using archived edges. Preserve the distinction between factoring, an actual inline edit, and an independent reconstruction of equivalent code.
