# Checkpoint 5 interim review

The supplied learner used feedback on unseen points. The RTX 4060 Laptop GPU passed parity, recovery and unattended execution. Target throughput remains open. The [operator run](checkpoint-5-run.md) is ready on robot1-x.

Tested revision [d4f08a0](https://github.com/brifl/algo-evolve/commit/d4f08a0703b433f2647d2c9bb20552ee001a809c) · [FLEXO summary and per-replicate scores](results/checkpoint-5/flexo.json) · [five samples per workload](results/checkpoint-5/flexo-samples.json) · [measurement contract](checkpoint-5-handoff.md)

## What the learner saw

The evaluator owns the [39-row program](fixtures/platform-v1.json), labels and schedule. The VM receives only four words. The program is absent from the founder and edit catalogs. Recall, fitness, inheritance, pricing and snapshot formats are unchanged. This experiment used only task domain 2 with seed 1, generation 0, replicates 0–15 and entities 0–15. Domain 6 remains unused.

| Arm | Correct queries | Mean | SD across 16 replicates |
|---|---:|---:|---:|
| True feedback | 7,539 / 8,192 | 92.03% | 2.05 pp |
| Zero feedback | 4,102 / 8,192 | 50.07% | 3.78 pp |
| Paired difference | +3,437 / 8,192 | +41.96 pp | 3.76 pp |

Every replicate improved with true feedback. Each arm cost 696,320 primitives, or 2,720 per lifetime. The four-frame fixture ran first. The signed learner, scalar VM and GPU agreed at all 49,152 frame boundaries across both arms, including update and fuel checks. The evaluator compared full VM state across slices. Replacing the query key with its complement changed no state or predictions. A restored pre-query copy matched uninterrupted execution. Clearing just the three learned words made every query class 1, exactly 16/32 in each of 512 lifetimes. Zero teaching labels still cause updates.

For a hand check, the first line has normal (0, 1), offset −4 and flipped labels. The generator excludes y = 4. The first teaching point (−5, 8) has label 0. Predicting 1 from zero weights gives a first update to (5, −8, −1). At the true-feedback query boundary the words are (1, −4, 4) after 1,952 work units. The first query (4, 5) gives −12 and class 0. The saved schedules contain the signed points, per-stream draw counts and hashes. The full traces contain the ports, key, registers, words, status and fuel across all 96 frames for this lifetime in both arms.

**Exploratory probe.** After reproducing all VM query predictions offline from the signed words, we cleared the final bias alone. The intact bias helped on 88 queries and hurt on 43. Lines through the origin scored 889/928 intact and 890/928 with bias cleared. For lines farther than one grid unit from the origin, the figures were 2,635/2,944 and 2,612/2,944. This suggests most of the final predictive signal is in the two coordinate weights. The bias may still have influenced which updates occurred during teaching. These are post hoc development comparisons with no change to training, scoring or selection.

## Underfilled FLEXO measurements

Release, SM 89, CUDA 13.5.79, GCC 13.3.0, driver 621.47. The [summary](results/checkpoint-5/flexo.json) pins image, binary, timing interval and matrix hashes. Each kernel runs 32 members × eight lanes on one independent replicate. All 256 trials completed without faults. These are fixed kernel inputs with four frames. The branch-light program executes 32 rows per frame. The divergent program conditionally skips a 24-trip loop. Only the five-site ring is recall-sized. Larger rings use the same valid port map for synchronous cell throughput. The scalar reference checks both end slots across all eight cases before timing.

| Kernel | Wall trials/s | Median wall work/s (range) | Median event work/s |
|---|---:|---:|---:|
| Light VM | 425,957 | 54.52 M (49.28–55.73 M) | 61.20 M |
| Divergent VM | 235,078 | 65.59 M (61.47–68.15 M) | 70.18 M |
| 5 sites | 636,816 | 12.74 M (11.23–16.20 M) | 16.45 M |
| 256 sites | 449,123 | 459.90 M (406.42–661.98 M) | 631.81 M |
| 4,096 sites | 221,262 | 3.63 G (3.43–3.75 G) | 3.92 G |

VM work counts primitives. Ring work counts cell updates. All five measured intervals follow warmup on the same buffers. The timer includes reset, begin, advance and summary. CUDA events bracket the default stream and can include dispatch gaps and blocking yield checks. Do not add event, blocking copy and inclusive wall times together.

The [laptop baseline](../configs/empty-laptop.json) evaluated 2,048 episodes over eight generations, 2,012 completed, 24 faulted and 12 reached a limit. It recorded 1,189 misses and 46,376 primitives on every repetition. Every run reported each generation and saved a final frontier. The periodic arm also saved every two generations. Histories matched, including a width-one, slice-seven fresh process resume.

| Periodic saves | Process median | Completed/s | Wall primitives/s (range) | Event primitives/s |
|---|---:|---:|---:|---:|
| Off | 356.92 ms | 5,637 | 129,936 (115,725–131,758) | 9,172,759 |
| On | 407.05 ms | 4,943 | 113,933 (109,289–115,948) | 8,673,314 |

The median paired cost was +48.32 ms (−0.77 to +72.37). For periodic runs, the largest interval was the unseparated process remainder, 280.50 ms, including startup, admission, final publication and teardown. Within the generation loop, evidence dominated at 108.09 ms including 50.67 ms required record writes, 53.19 ms periodic writes and 0.24 ms progress offers. Founder preparation and upload took 2.39 ms, compute 3.94 ms, collection 9.52 ms and breeding 2.57 ms. Each number is a separate median. The event rate covers compute and breeding. Blocking copy time overlaps the phase that waited for it. Periodic sample 0 transferred 35,588 bytes up and 308,136 down with 15.25 ms in blocking copies. The final save is included only in wall time.

Max live payload was 2,390,072 bytes. Arena and used pool high water were 2,656,768 bytes, with 32 MiB reserved. The separate primary-context probe observed a 93 MiB free-memory decrease. The estimated peak uses the 512 MiB allowance plus the reservation once, 544 MiB under a 4 GiB ceiling. The kernel warmup delta rounded to zero. Headroom was 1 GiB. The application used no pinned or extra device checkpoint staging. Peak measured child RSS was 150.27 MiB and the evidence directory occupied 3.7 MiB with about 248 GiB available. The run was workload limited at one replicate. The ring planner alone projects 1,364 laptop worlds and rejects 1,365 by ceiling. No laptop widening was attempted.

**Budget recommendation.** Use 80% of a matching five-sample median as a provisional regression flag, then repeat on noise. Defer the dictionary budget until the wider 4090 runs show completed useful trials per wall second with evidence enabled. Freeze hardware, image, seeds, controls, work and storage limits, intervention protocol, success threshold, held-out cases and independent origins before discovery. Kernel rates cannot price a study with durable histories.

## Reproduction and remaining evidence

```sh
python3 tools/checkpoint5.py launch --machine laptop --mode smoke --seconds 420 --revision d4f08a0703b433f2647d2c9bb20552ee001a809c --image-id sha256:d4d41f53b7cf00b37b34bc4ee2253a21eaa252f3bf45bed78cc64ac13e97b2f2 --out "$HOME/cp5-smoke-d4f08a0"
```

This is the command used on FLEXO under Ubuntu WSL. Choose a fresh output path for a repeat. Docker exited 0 with 12/12 CTest checks and 19/19 jobs in 80.29 seconds through measurement. The summary-only command in the [operator guide](checkpoint-5-run.md) reproduced SHA-256 `d78a22544bbe51e6ce81dc5495995a6e56aa1194f146a930f49a2d71ad69fa6f`. The recovery tests checked every one of the 32 archived generation records after changing width and slice. Rehashing those records reproduced all four [Checkpoint 3 digests](results/checkpoint-3/measurements.json). The unattended tests reject missing feedback arms, mixed hashes, interrupted jobs and resource shortfalls.

On robot1-x the pinned Docker image passed 6/6 reference-only tests with `cmake -S . -B /tmp/reference -DCMAKE_BUILD_TYPE=Release && cmake --build /tmp/reference --parallel 5 && ctest --test-dir /tmp/reference --output-on-failure`. The development control with `--backend reference --config configs/empty-desktop.json` reproduced both scores and the full FLEXO schedule digest.

The desktop Docker preflight saw an RTX 4090, driver 621.47 and 490 MiB free. It exited 1 with a retained incomplete summary before CUDA admission. The desktop paired GPU check, large-ring load, sustained laboratory comparison and safe target width remain outstanding. No other job was stopped. See the [one-hour command and resume prompt](checkpoint-5-run.md).
