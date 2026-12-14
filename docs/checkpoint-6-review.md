# Checkpoint 6 review · What the extra improvements bought

**Eligible edits improved the registered service measure in seven of eight pairs. All 54 gains across both policies were transitions from silence to answering zero.** Every final winner was a single `OUT` instruction reading a zero-initialized register. Across 16 winners, all 41,312 transfer responses were zero. No program in search or transfer answered even one present query correctly.

The [frozen pilot](dictionary-pilot-v1.md) supplied the VM, empty-library founder generator, schedules, tariff and two mutation policies. It supplied no dictionary code to these populations. Both arms evolved cheap service for missing keys. A few lineages wrote input-dependent data. The next unrelated write erased the evidence before any query could use it.

[Original summary](results/checkpoint-6/pilot.json) · [Parent, replay and transfer audit](results/checkpoint-6/audit.json) · [Run and verification instructions](checkpoint-6-run.md)

## Paired result

Each arm evaluated 16,384 slots, including founders and elites, across eight replicates of 64 slots and 32 generations. Each pair shares its founders, draws and panels. A gain requires two complete four-history panels, improvement in at least one query class and no loss in the other. Each replicate supplied 1,953 non-elite attempts. Eligible minus baseline averaged **+2.048 gains per 1,000 attempts** with a paired standard error of **0.556**. There were seven wins, zero ties and one loss. The eight pairs are the units of uncertainty.

| Replicate | Baseline gains | Eligible gains | Difference per 1,000 |
|---:|---:|---:|---:|
| 0 | 1 | 6 | +2.560 |
| 1 | 1 | 2 | +0.512 |
| 2 | 1 | 4 | +1.536 |
| 3 | 2 | 10 | +4.096 |
| 4 | 1 | 8 | +3.584 |
| 5 | 1 | 7 | +3.072 |
| 6 | 0 | 3 | +1.536 |
| 7 | 4 | 3 | −0.512 |

| Outcome | Baseline | Eligible |
|---|---:|---:|
| Attempts | 15,624 | 15,624 |
| Deliberate copies / fallback | 2,224 / 0 | 2,224 / 0 |
| Structurally impossible / invalid at a possible site | 7,296 / 6 | 0 / 81 |
| Unchanged / changed bytes | 9,569 / 6,055 | 2,375 / 13,249 |
| Viable changed programs | 6,030 | 13,189 |
| Faulted attempts | 25 | 50 |
| Changed diagnostic behavior / changed output vector | 1,379 / 1,379 | 2,140 / 2,139 |
| Changed an already delivered word | 36 | 51 |
| Status changes / completion gains | 21 / 0 | 42 / 0 |
| Improved service / worse service on complete panels | 11 / 1,345 | 43 / 2,053 |
| Cheaper identical answers / cheaper perfect service | 447 / 0 | 1,116 / 0 |
| Distinct genomes / behaviors summed across replicates | 5,816 / 55 | 12,208 / 60 |
| Selection present correct out of 393,216 | 0 | 0 |
| Selection absent correct out of 393,216 | 338,268 (86.0%) | 314,580 (80.0%) |
| Search traces complete / fault / frame limit | 261,226 / 678 / 240 | 260,818 / 958 / 368 |
| Search primitives / actual credits | 5,120,388 / 6,121,882 | 5,622,516 / 6,900,328 |

Rows overlap. Viable means changed bytes, all four diagnostics complete and no VM fault in the 16 trials. A behavior includes stops and silence. A change in a delivered word requires two actual deliveries. The reverse of the gain rule defines worse service. Actual credits exclude the opening-wallet substitution used to rank stopped traces.

**Why the positive effect is easy to misread.** Eligible produced more than twice as many viable changes but also disrupted working answers more often. In 33 of its 43 gains, an earlier ancestor on the same path had already answered every diagnostic absence correctly on a complete panel. Baseline regained that service in 6 of 11 gains. Thus 27 of the 32 extra gains were restorations. Eligible had 878 attempts with a complete parent missing at least one absence, versus 593 for baseline. The opportunities themselves depend on the treatment. These are descriptive checks on the original endpoint. They explain why more gains can coexist with less aggregate service. They do not establish a better search policy for binding.

## What the lineages did

IDs below are **[replicate, generation, slot]**. CPU replay of the recorded binary checked the first service gain, first loss of transient key sensitivity and first newly acquired value sensitivity in each arm. That covered 12 parent or child programs × four fixed histories, including all private words after each PUT.

- The earliest gain was eligible [0, 1, 11]. It inserted `OUT 2` before the initial `END` of [0, 0, 5]. The parent's four histories finished silently. The child answered all eight absences and zero of eight presences. Its actual bill rose from 32 to 64.
- Both arms started with key sensitivity at [0, 0, 18] and value sensitivity at [1, 0, 17]. These were random founders. The earliest lost key example in generation, replicate, slot and arm order was eligible [4, 2, 14]. Parent [4, 1, 41] wrote the current key to word 0. Inserting `IN 7, 0` immediately before the store replaced the key with the operation code. The child wrote 1 on every PUT. Both continued answering zero.
- The first new value-sensitive child was eligible [6, 11, 40]. Replacing the second row of [6, 10, 13] from `END` to `IN 5, 2` exposed a store that had been unreachable. It still emitted zero before reading the value. The diagnostic bill went from 64 to 196. It lost both tournaments to programs with the same class scores and completions, costing 168 selection credits versus its 894. It left no child.
- Baseline [6, 22, 20] changed [6, 21, 4] from `IN 1, 2` followed by a comparison to `IN 1, 2` followed by `ST 4, 1`. It recorded the value and stayed silent. It had one child. Both value-sensitive acquisitions occurred in replicate 6, which shares inputs across arms.

The two newly sensitive programs had the same word 0 trace on the fixed panel.

| History | PUT A | PUT B | PUT C | PUT D |
|---|---:|---:|---:|---:|
| Original | 28,270 | 17,217 | 17,125 | 811 |
| Values swapped | 17,217 | 28,270 | 17,125 | 811 |

Across all slots, 23 baseline and 13 eligible evaluations showed key sensitivity, and 6 and 5 showed value sensitivity. These include inherited copies. **Every observed difference vanished by PUT C.** No slot showed sensitivity after the common suffix, changed delivered answers across a single swap, or passed all 16 diagnostic queries. Storage comparisons were unavailable for 54 and 75 slots respectively, and delivery comparisons were incomplete for 2,244 and 3,202. No storage-to-use delay can be estimated. Neither arm had a binding lead in any of its eight runs.

## Transfer

The selection-only winners all occupied [replicate, 31, 0] with rank [0, 24, 12, 72, 12]. The audit checked their executable material, the seal linking both final banks to the transfer index and the answer keys rebuilt from recorded operations. All 2,608 traces per arm completed, costing 61,848 primitives per arm. Both arms passed **0/48 directed histories**, **0/8 one-key winners** and **0/8 full winners**.

| Fresh peak load | Baseline present | Baseline absent | Eligible present | Eligible absent |
|---:|---:|---:|---:|---:|
| 1 | 0/2,048 | 2,048/2,048 | 0/2,048 | 2,048/2,048 |
| 2 | 0/2,048 | 2,048/2,048 | 0/2,048 | 2,048/2,048 |
| 4 | 0/2,048 | 2,048/2,048 | 0/2,048 | 2,048/2,048 |
| 5 | 0/2,048 | 2,048/2,048 | 0/2,048 | 2,048/2,048 |
| 7 | 0/2,048 | 2,048/2,048 | 0/2,048 | 2,048/2,048 |

Each winner needed at least 244/256 in each class at every load plus all directed cases. The constant-zero shortcut explains every winner completely. Treat this transfer bank as consumed.

## What limits scale

The [frozen source](https://github.com/brifl/algo-evolve/commit/2ad3d521f75287cea706183b7464b7fb584a7bf5) ran in the pinned Docker image on robot1-x, RTX 4090, driver 621.47, nvcc 13.5.79 and g++ 13.3.0. The 8-wide batches used 64 slots, 16 traces, slice 64 and saves every two generations. Docker recorded **59.03 seconds** from start to exit, including 38.98 seconds of setup and tests. The worker finished at 53.89 seconds. The remainder includes the independent summary pass and shutdown.

The measured pair, including both searches, transfer, evidence and first analysis, took **14.867 seconds** for 529,504 traces and 10,866,600 primitives. That is 35,616 traces/s, 2,102 non-elite proposals/s and 730,914 primitives/s. Programs spent just 0.50% of the work cap. Long calibration programs amortized fixed costs over many more primitives, so their 10.97M primitives/s is a poor forecast for short evolved programs.

| Disjoint interval within the pair | Seconds | Share |
|---|---:|---:|
| First local report | 5.125 | 34.47% |
| Synchronous backend requests after subtracting measured compute and copies | 4.769 | 32.08% |
| Other host work | 2.597 | 17.47% |
| Generation evidence and frontier publication | 2.002 | 13.47% |
| Blocking device copies | 0.278 | 1.87% |
| GPU computation and breeding | 0.091 | 0.61% |
| Frontier initialization | 0.005 | 0.03% |

The backend residual includes serialization, process communication and setup. We cannot assign it all to one function. A separate CPU profile of the archived analysis reproduced its digest. JSON decoding, comparing diagnostic words, counting panel cells and verifying 529,504 trials were prominent costs. The profile is diagnostic only. Transfer overlapped the categories above and took 2.28 seconds in 168 small batches.

Raw evidence occupied **9,520,341 bytes**. The 64 compressed generation files accounted for 8,544,430 bytes and expanded to 138,180,452 bytes of JSON. Device copies totaled 580,609,536 bytes. The largest combined batch upload and download was 7,121,024 bytes. Peak worker RSS was 467,304,448 bytes and cgroup peak through worker exit was 1,448,628,224 bytes against 8 GiB. The device carried 4,605,168 live bytes, a 5,779,712-byte peak arena including scratch and offspring, and 32 MiB reserved. Including the 512 MiB context allowance gives a 544 MiB peak estimate against 20 GiB. The observed context delta was 384 MiB. No additional on-device checkpoint staging was allocated.

## My recommendation

**Keep exact counts and sample routine detail.** Dropping the entire measured evidence-writing interval would save at most about 13.5% of this pair if everything else stayed fixed. The greater opportunity is to avoid moving, expanding and re-counting every trial on the host.

1. Amortize setup over many independent pairs. Keep the population on device across generations. Reduce outcomes there into exact per-replicate counts, comparisons with actual parents, and first-event records. Retain deterministic restart snapshots, draw positions, compact birth receipts, hashes, and executable paths to first hits, losses and winners. Preserve all rare-event records and transfer misses. Sample ordinary full traces by a deterministic hash of birth ID outside the evolutionary RNG. A uniform 1% sample alone would be very likely to miss both new value-sensitive births.
2. Validate that mode against complete engineering archives before scaling. Require identical decisions, histories, counts, selected events and fresh-process recovery. Benchmark paired attempts/s and bytes per attempt, including verification. Keep the original exhaustive path as the reference.
3. For the next research comparison I would test the [proposed one-field local edits](evolution-experiments.md#2-spend-mutation-opportunities-where-they-can-do-work) against eligible edits alone. Hold the task, credit ledger and founder distribution fixed. Prioritize more independent origins, initially targeting 64 fresh pairs at the same depth after calibration. Pre-register how often a non-founder first retains a difference through the common suffix and subsequently changes a correct present answer on the same path. Keep those measures outside selection. Count restorations separately from first service and use a fresh transfer bank.

The attractive alternative is to protect neutral changes. The lost tournaments show how cost can remove a writer. But even the writers we found were overwriting their only evidence on the next PUT. I would first test whether narrower edits can preserve useful code while changing what gets written or when. If sustained storage appears repeatedly and its descendants disappear before use, I would prioritize neutral retention then. This is a proposal for review. No follow-up treatment was run.

## Verification record

The operator container `ae-cp6-b5e0e095793f` exited 0 with 16/16 tests passing. All 16 runs finished at the specified cap with no incomplete arm. The original JSON SHA-256 is `a5bc68af02b3dc69511d0e0e454c4e07ca2724a421893d8b5a147e1a076cded5`. The original Markdown SHA-256 is `86752766ed34e75947f42406b652d90423bf5b43c24c4ff0cff0658cf9b5cabf`. Both checked before regeneration and matched byte-for-byte afterward. Source, image, binary, freeze file, generator, manifests, input hashes, launch record, raw inventory and generation chains matched. The original summary contains their run-specific identifiers. The [supplemental audit](../tools/checkpoint6_review.py) independently counted the gains and regressions, verified the paired estimate and transfer labels, and replayed 48 archived diagnostics on CPU. No new bank or search was generated.
