# Checkpoint 5 review

**Accepted for target characterization and validation of the supplied learner.** The RTX 4090 delivered **91,780 completed recall episodes/s** with reporting, full lineage records and periodic saves. Collection and evidence writing occupied 91.6% of wall time. The supplied learner gained 41.96 percentage points from real feedback on unseen development queries. No discovery search ran.

Tested revision [d4f08a0](https://github.com/brifl/algo-evolve/commit/d4f08a0703b433f2647d2c9bb20552ee001a809c) · [robot1-x summary](results/checkpoint-5/robot1-x.json) · [90 desktop samples](results/checkpoint-5/robot1-x-samples.json) · [FLEXO summary](results/checkpoint-5/flexo.json) · [35 laptop samples](results/checkpoint-5/flexo-samples.json) · [measurement contract](checkpoint-5-handoff.md)

**Review outcome.** The [Checkpoint 6 handoff](checkpoint-6-handoff.md) keeps the recommendations below and revises the diagnostic panel and work cap. A [tested counterexample](dictionary-pilot-v1.md#why-test-four-histories) passed both suggested histories without reading values. The original recommendation and estimates follow for comparison.

## My recommendation for the next experiment

**Find out when a lineage first remembers which value belongs to which key.** I would use the two diagnostic traces already priced into the [paired dictionary pilot](#proposed-discovery-budget) to test this. The [five-cell recall probe](recall-probe.md) found useful state seven generations before it improved the score. Dictionary scores alone could hide a similar gap between retaining information and retrieving it.

Give a parent and its child the same pair of development histories at generous credit, each starting from clean memory. Change only the order of the first two keys. Keep the value sequence, last two writes, query order, timing and prices fixed. For example, let A, B, C, D, X and Y be distinct keys.

| History | PUT sequence | Expected outputs for GET B, A, X, Y |
|---|---|---|
| First | A→7, B→12, C→3, D→5 | 13, 8, 0, 0 |
| Swapped | B→7, A→12, C→3, D→5 | 8, 13, 0, 0 |

Remembering only the last value or the sequence of values predicts identical answers in both histories. A correct lookup must reverse the first two answers and still return zero for both absent keys. Before search, verify the pair with the two supplied controls and a last-value baseline. Preassign different sparse keys, values and query orders across independent replicate pairs to expose position-specific shortcuts. Both mutation arms get the same cases. Keep this probe outside fitness, proposal choice and tie-breaking.

Record three observations separately for normally completed prefixes. Do the private words differ just before the first GET? Do answers change? Are both answer sequences correct? A state difference alone could be unused data. Track the earliest appearance of each behavior and how often descendants retain it, including lineages whose scores never rise. Report stops and failures in the denominator. One successful pair is a lead for replay, with the [full transfer and intervention tests](evolution-experiments.md#3-make-the-organism-build-a-data-structure) still required.

**What would change my recommendation?** If useful differences repeatedly appear and then disappear before descendants exploit them, I would prioritize the proposed neutral-retention comparison. If the arms seldom produce persistent differences at all, I would first examine write and read traces and consider the proposed local edits. If timing at the actual pilot geometry exceeds the budget, batch host collection first and check exact history parity. The current evidence gives little reason to spend the next experiment filling more VRAM.

## Verified desktop run

The [operator run](checkpoint-5-run.md) on robot1-x passed **12/12 tests and 46/46 jobs**. Docker exited 0 without an out-of-memory kill. The container ran from 09:28:12 to 09:30:28 UTC on 2026-12-14, including build and tests. The supervisor recorded 135.69 s through measurement. No arms were missing. No progress samples were dropped across 3,200 timed population records.

- The clean detached source, launch record, frozen matrix and device reports agreed on the pins. Docker inspection confirmed image `sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b`. The executable extracted from the exited container matched the recorded SHA-256 `1dae30159085782e0ee8404c0499b926e06372728e1a93e0577f19db3c5798ce`.
- Both machines used Release, SM 89, CUDA 13.5.79, GCC 13.3.0 and driver 621.47. The local images have different IDs. Both summaries pin the respective binaries, images and device plans.
- The [offline command](checkpoint-5-run.md#read-the-result) verified the original SHA-256, matrix, index and completed folders. Regenerating from the pinned checkout reproduced the JSON, Markdown and checksum files byte for byte. Desktop JSON SHA-256 is `434f3b3c1b436091d2a8241fc3dd76144ebc0da4d2bd6274b2b174d3e0d78c66`. All 46 job configurations matched the frozen plan. The archived samples reproduce all 18 timing distributions.
- The baseline paused after six scored population records at width 3, slice 64. A fresh process resumed at width 1, slice 7. All four [archived history digests](results/checkpoint-3/measurements.json) matched. Each timed group's ten histories were identical across save settings and repetitions. The four common 256-member replicates also matched at widths 4 and 32.

## What the learner saw

The evaluator owns the [39-row program](fixtures/platform-v1.json), labels and schedule. The VM receives only four words. The program is absent from the founder and edit catalogs. Recall, fitness, inheritance, pricing and snapshot formats are unchanged. This experiment used only task domain 2 with seed 1, generation 0, replicates 0–15 and entities 0–15. Domain 6 remains unused.

| Arm | Correct queries | Mean | SD across 16 replicates |
|---|---:|---:|---:|
| True feedback | 7,539 / 8,192 | 92.03% | 2.05 pp |
| Zero feedback | 4,102 / 8,192 | 50.07% | 3.78 pp |
| Paired difference | +3,437 / 8,192 | +41.96 pp | 3.76 pp |

Every replicate improved with true feedback. Each arm cost 696,320 primitives, or 2,720 per lifetime. The four-frame fixture ran first. The signed learner, scalar VM and GPU agreed at all 49,152 frame boundaries across both arms, including update and fuel checks. The evaluator compared full VM state across slices. Replacing the query key with its complement changed no state or predictions. A restored pre-query copy matched uninterrupted execution. Clearing just the three learned words made every query class 1, exactly 16/32 in each of 512 lifetimes. Zero teaching labels still cause updates.

FLEXO evaluated one replicate at a time. The desktop evaluated five batches of three and one final replicate. Both GPUs produced byte-identical schedules and representative traces in both arms. Sorting by replicate and arm gave identical results for every lifetime, including predictions and final weights. The agreement tests the supplied learner and evaluator. It gives no estimate of how often evolution would discover a learner.

For a hand check, the first line has normal (0, 1), offset −4 and flipped labels. The generator excludes y = 4. The first teaching point (−5, 8) has label 0. Predicting 1 from zero weights gives a first update to (5, −8, −1). At the true-feedback query boundary the words are (1, −4, 4) after 1,952 work units. The first query (4, 5) gives −12 and class 0. The saved schedules contain the signed points, per-stream draw counts and hashes. The full traces contain the ports, key, registers, words, status and fuel across all 96 frames for this lifetime in both arms.

**Exploratory probe.** After reproducing all VM query predictions offline from the signed words, we cleared the final bias alone. The intact bias helped on 88 queries and hurt on 43. Lines through the origin scored 889/928 intact and 890/928 with bias cleared. For lines farther than one grid unit from the origin, the figures were 2,635/2,944 and 2,612/2,944. This suggests most of the final predictive signal is in the two coordinate weights. The bias may still have influenced which updates occurred during teaching. These are post hoc development comparisons with no change to training, scoring or selection.

## Where the 4090 spent time

The [desktop preset](../configs/empty-desktop.json) used seed 1, empty-library VM founders, 16 private words, eight recall cases per slot and eight evaluated generations. Replicate IDs start at 0. Each size ran five pairs with alternating order. Both arms report each generation and publish a final frontier. The periodic arm also saves every two generations. Wall time includes process startup, collecting every scored population, durable publication and teardown. Event time spans compute and breeding only. Each rate is a median of five equal-work measurements.

| Replicates × slots, width | Periodic | Wall ms | Event ms | Completed/s | Wall primitives/s (range) |
|---|---|---:|---:|---:|---:|
| 4 × 32, 3 | Off | 373.2 | 8.51 | 21,652 | 416,191 (370,363–437,094) |
| 4 × 32, 3 | On | 513.0 | 9.08 | 15,749 | 302,732 (299,726–310,642) |
| 4 × 256, 4 | Off | 814.4 | 8.14 | 79,908 | 1,523,173 (1,484,310–1,591,605) |
| 4 × 256, 4 | On | 907.8 | 8.06 | 71,690 | 1,366,517 (1,309,306–1,376,279) |
| 32 × 256, 32 | Off | 4,236.2 | 14.57 | 122,969 | 2,395,907 (2,173,850–2,421,540) |
| 32 × 256, 32 | On | 5,675.8 | 14.17 | 91,780 | 1,788,229 (1,663,841–1,881,094) |

| Per repetition | Attempted | Completed | VM faults | Fuel stops | Scoring misses | Primitives |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 8,192 | 8,080 | 56 | 56 | 4,759 | 155,316 |
| Medium | 65,536 | 65,080 | 152 | 304 | 38,181 | 1,240,524 |
| Wide | 524,288 | 520,924 | 1,136 | 2,228 | 307,903 | 10,149,620 |

Faults and fuel stops count as misses. These are candidate outcomes. All attempts remained in the scoring denominator. The desktop baseline processed four replicates in 513 ms with saves versus one in 407 ms on FLEXO. The shared replicate reproduced the same history. Different batch sizes and startup amortization preclude a direct GPU speedup claim.

**The bottleneck is getting scored populations to the host and preserving their evidence.** In the wide periodic runs the median per-run share of those two phases was 91.6% (90.7–92.3%). Compute and breeding together took 0.27%. Collection and evidence still took 90.0% with periodic saves disabled.

- The periodic medians were 288 ms for founder generation and upload, 13.1 ms compute, 2.2 ms breeding, 2,163 ms collection, 3,077 ms evidence and 178 ms elsewhere including startup and final publication. Evidence includes 1,179 ms of required record writes, 1,040 ms of periodic writes and 2.6 ms of progress offers. Medians are independent. The nested measurements and CUDA events overlap those phases.
- Each wide run moved 8.69 MiB up and 75.19 MiB down. Synchronous copies, including waits, took a median 2.10 s with saves. [Collection](../src/cuda/batch.cpp) reads a program per slot, 65,536 individual program copies per wide process, plus scores and receipts. A useful next engineering test would batch those copies and require identical history hashes. These timings do not isolate SSD bandwidth or PCIe bandwidth.
- Periodic saves added a paired median 145 ms, 112 ms and 1,421 ms respectively. The wide penalty ranged from 1,007 to 1,595 ms. Retain recovery for the pilot and price it into the budget. Compare cadence separately if needed.

## Kernel and capacity measurements

Each kernel world has 256 members and eight lanes per member. The fixed programs and ring rules are described [below](#underfilled-flexo-measurements). Every timed lane completed without a fault. Values are median billions of primitives or cell updates per second across five warmed repetitions. Wall ranges, trial counts, event rates and regression flags for every width are in the [desktop summary](results/checkpoint-5/robot1-x.json).

| Workload | Width 4 wall | Width 64 wall | Width 64 event |
|---|---:|---:|---:|
| Light VM | 1.986 | 3.374 | 3.418 |
| Bounded divergent VM | 2.401 | 3.821 | 3.844 |
| 5 sites | 0.496 | 2.166 | 2.250 |
| 256 sites | 18.276 | 52.063 | 53.126 |
| 4,096 sites | 74.773 | 82.137 | 82.473 |

The 4,096-site kernel reached 88.903 G updates/s at width 256 and 89.726 G at width 934 (87.295–89.808 G). Widening the batch by 3.65× bought just 0.93% more throughput. The largest batch completed 1,912,832 trials and 31,339,839,488 cell updates per repetition in a median 349.28 ms wall and 349.09 ms event time. The process took 19.15 s overall, including 16.51 s of material preparation and upload outside those intervals. This is a kernel capacity test. The durable laboratory rate is the appropriate planning measure.

| Device memory in MiB | Live payload | Arena and used pool high | Reserved peak | Estimated peak |
|---|---:|---:|---:|---:|
| Wide recall, periodic sample 0 | 13.66 | 30.76 | 32 | 544 |
| 4,096 sites, width 256 | 4,668 | 5,188 | 5,216 | 5,728 |
| 4,096 sites, width 934 | 17,031 | 18,928 | 18,944 | 19,456 |

The 934-world run reached a **19 GiB estimated peak** under the 20 GiB ceiling with 16.63 GiB of live payload. The arena already budgets the parent and offspring banks, episode state, signal banks, receipts, scratch and aligned padding. Device checkpoint staging and application-pinned staging were zero. The 512 MiB allowance covers the primary-context probe's 386 MiB free-memory change and zero measured warmup delta. External headroom is 1 GiB.

CUDA reported 22,988 MiB free before allocation, 4,044 immediately after and 3,808 at the final sample. The last 236 MiB decrease is unattributed. Charging it all to this process would bring the estimate to 19.23 GiB. Sampling cannot exclude a higher transient. Width 934 actually ran. The planner projects 985 worlds and rejects 986 at 20,512 MiB. Avoid relying on the last projected world. Wide recall was underfilled on device even as host work dominated.

Peak measured child RSS was 140.6 MiB. The host staging projection was 32.3 MiB within the 8 GiB host ceiling. Completed job files totalled 380.2 MiB and the evidence directory occupied 398 MiB. Preflight projected 11.67 GiB against a 128 GiB quota and 432.6 GiB available. The widest periodic run retained 33.2 MiB per sample.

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

## Proposed discovery budget

Keep the [first dictionary comparison](evolution-experiments.md#implementation-and-review-boundaries) small enough to replay. Compare baseline and eligible edits only. Use the planned **eight independent replicate pairs, 64 slots and 32 evaluated generations**, width eight per arm. Each arm gets 16,384 candidate evaluations and 15,624 non-elite proposals (8 × 31 × 63). The paired replicate is the statistical unit.

The following numbers are a proposal for development review. They do not change the laboratory or authorize search.

| Per arm | Traces | Primitive ceiling |
|---|---:|---:|
| 12 development traces per candidate | 196,608 | 805,306,368 |
| Up to two diagnostic traces each for parent and child per proposal | 62,496 | 255,983,616 |
| Total including diagnostics | 259,104 | 1,061,289,984 |

One possible panel crosses two prices, two query patterns and three wallet settings (generous and the two constrained budgets). Keep training exposure identical between arms. Use 16 words, 256 primitives/frame and 4,096/trace. Record actual primitive work and tariff bills separately. Reserve the diagnostic allowance for matched replays and never recycle unused work into additional births. Freeze the diagnostic panel before the comparison. Separately budget any extra replays or confirmatory evaluation.

**Plan at 1 million metered primitives per wall second** with durable records, about 60% of the slowest wide periodic recall measurement. At that assumed rate, exhausting both caps takes 35.4 minutes, or 0.59 GPU-hours on one device. Aim for 45 minutes including preparation and reporting with a one-hour hard stop. Reserve at least 1 GiB of free evidence space for the pilot, then recheck the projected bytes with its actual record format. Retain the desktop ceilings and one GiB of external VRAM headroom.

This is a planning allowance. Wide recall averaged only 19.36 primitives per attempted episode. The dictionary has longer schedules, a different cost ledger and more diagnostics. Before search, replay both supplied dictionary controls and the ledger edge cases, then time five fixed development batches at the pilot geometry with reporting and saves every two generations. Check work/s, host time per generation, bytes per record and restart equality. Revisit the budget before freezing if projected duration exceeds 45 minutes. At a timeout preserve both frontiers and report any incomplete pair. For comparable hardware repeats, flag a median below 80% of the matched baseline (1.431 M primitives/s for wide periodic recall) for investigation.

Freeze the manifests, hardware and image, paired seeds and founder bytes, stage exposure, prices, wallets, proposals, work caps, sampling and save intervals, success and failure criteria, diagnostic interventions and held-out cases before opening any held-out stream. Keep all misses. If more precision is needed after review, prioritize independent pairs over widening the ring benchmark. No scientific success threshold was tested here.

## Reproduction

```sh
python3 tools/checkpoint5.py launch --machine laptop --mode smoke --seconds 420 --revision d4f08a0703b433f2647d2c9bb20552ee001a809c --image-id sha256:d4d41f53b7cf00b37b34bc4ee2253a21eaa252f3bf45bed78cc64ac13e97b2f2 --out "$HOME/cp5-smoke-d4f08a0"
```

This is the command used on FLEXO under Ubuntu WSL. Choose a fresh output path for a repeat. Docker exited 0 with 12/12 CTest checks and 19/19 jobs in 80.29 seconds through measurement. Running the offline verifier on the laptop evidence reproduced SHA-256 `d78a22544bbe51e6ce81dc5495995a6e56aa1194f146a930f49a2d71ad69fa6f`. The recovery tests checked every one of the 32 archived generation records after changing width and slice. Rehashing those records reproduced all four [Checkpoint 3 digests](results/checkpoint-3/measurements.json). The unattended tests reject missing feedback arms, mixed hashes, interrupted jobs and resource shortfalls.

On robot1-x the pinned Docker image passed 6/6 reference-only tests with `cmake -S . -B /tmp/reference -DCMAKE_BUILD_TYPE=Release && cmake --build /tmp/reference --parallel 5 && ctest --test-dir /tmp/reference --output-on-failure`. The development control with `--backend reference --config configs/empty-desktop.json` reproduced both scores and the full FLEXO schedule digest.

The initial desktop preflight stopped for low VRAM. The completed run used a fresh destination, `~/algo-evolve-cp5-9JhYDAEJ/full-2/evidence`. See the [operator guide](checkpoint-5-run.md) for the exact pins and offline reproduction. All requested hardware checks are complete. A continuous hour of load and dictionary-specific performance remain unmeasured.
