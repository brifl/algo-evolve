# Checkpoint 29 — Algorithm Discovery · Run record

**Complete and verified.** The operator finished the 512 matched starts on robot1-x within 10,800 seconds across two attempts. No nominee qualified. The [review](checkpoint-29-review.md) distinguishes the three observed failure modes. Preserve the release, both attempts and the archive read-only.

[Protocol](association-v1.md) · [Recipe](../configs/discovery/association-v1.json) · [RTX 4090 receipt](results/checkpoint-29/desktop.json) · [RTX 4060 receipt](results/checkpoint-29/laptop.json) · [Verified implementation](https://github.com/brifl/algo-evolve/commit/226e5c2180ad82c184a6e912d554b9669bc25efc)

## Verified completion

The measured run used [226e5c2](https://github.com/brifl/algo-evolve/commit/226e5c2180ad82c184a6e912d554b9669bc25efc), seed 290011, RTX 4090, CUDA compiler 13.5.79, driver 621.47 and the tested desktop image and binary. The [compact receipt](results/checkpoint-29/review.json) includes all pins, limits and the two attempts' resource counters. The measured configuration retained five search workers, six schedule workers, batches of eight, 16-round windows and grouped confirmation.

| Interval | Seconds | Interpretation |
| --- | ---: | --- |
| First launch through final durable search cursor | 2,724.2 | 96,997 proposals/s including setup and schedule generation |
| First launch through interrupted worker | 4,786.7 | All 4,194,304 rounds already durable |
| Resume through worker exit | 389.8 | Recovered the complete search prefix and checked the saved assessments |
| Combined worker intervals | 5,176.5 | 51,046 proposals/s including recovery, excluding time between attempts |

The first cursor and the first worker interval overlap. Resume charged 4,787 seconds and retained 6,013. On resume the reported phase seconds were 0.3 controls, 0.1 resolution, 24.3 search prefix checks, 116.5 screening, 5.6 confirmation, 21.2 archive checks and 212.1 reduction. The 24.3 seconds include **no new proposals**. The interrupted attempt did not publish a complete phase profile. Its search samples averaged 70.7% GPU activity over 1,249 samples and 4.68 CPU cores.

The first attempt reported aggregate device bounds of 45.0 MiB live, 192 MiB reserved and peak reserved, 3,264 MiB with context allowances against 20 GiB. The 8 GiB cgroup reached its limit while sampled process-tree RSS peaked at 1,447.5 MiB. These counters cannot attribute the gap to file cache or demonstrate an out-of-memory kill. SQLite occupied 15.09 GiB of the 48 GiB allowance.

**Interruption.** The last progress record said 1,024/1,024 islands and zero ETA, while [reduction](../tools/association_lineage.py) still had to check and total 3,697,195 cached verdicts. The traceback ends in decompression in [`charges`](../tools/zero_lineage.py). Its admission checks enforce time and disk limits without updating progress. The [watchdog](../tools/campaign_progress.py) reported `campaign stalled` with the pulse 120.13 seconds old. Give the remaining work a measured progress counter and test real stalls separately. Keep the original evidence intact.

Run the receipt and VM-free integrity checks from the pinned WSL release only when needed. Both passed. Offline verification regenerated the original study and brief, checked 4,194,304 rounds and returned study `ad593248ae02f35becd6aba3866736afe598f74643b746c2ba257c92b59a0ff7`. The archive SHA-256 is `92b81b97b90f54679a943aaae777456d4d57a639d8d51a03513082eb69f80af0`.

```sh
cd ~/algo-evolve-cp29-fCnjfk5V/release
python3 -B tools/discovery_association.py read
python3 -B tools/discovery_association.py verify
```

To reproduce only the compact JSON use a current main checkout on robot1-x. The reader checks the sealed database digest, published report and receipts. It reads stored scores and verdicts with no VM. Compare the emitted file with the committed one.

```sh
cd ~/src/algo-evolve
out=$(mktemp)
python3 -B tools/association_review.py > "$out" && cmp "$out" docs/results/checkpoint-29/review.json
```

The targeted commands below independently recovered the three selected near-miss paths, program hashes and scalar verdicts for 1,984, 2,048 and 2,560 births respectively. The [hand-traced requests](../tests/test_association_review.py) also passed locally for those three programs, both perfect training slots sampled on island 764 and the four winning slots on 377. On 377 the scalar VM reproduced the five scores and bills on the archived panel without breeding. Local checks used `cmake -S . -B build`, `cmake --build build --parallel 3` and `ctest --test-dir build --output-on-failure -j3` with 33/33 passing.

```sh
cd ~/algo-evolve-cp29-fCnjfk5V/release
out=$(mktemp -d)
install -m 700 ~/algo-evolve-runs/cp29-d-v1-campaign/data/engine "$out/engine"
for i in 377 620 750; do
  python3 -B tools/discovery_association.py export "$i" near_miss "$out/$i.json" &&
  python3 -B tools/discovery_association.py replay "$out/$i.json" --exe "$out/engine"
done
```

## Operator commands

The launch and recovery steps below are historical. Do not relaunch or resume this completed run.

Use Ubuntu under WSL on robot1-x. The clean `release` directory below pins the exact engineering revision, `226e5c2`. Leave it unchanged. Publication files are on main. The measured invocation checks the successful engineering receipt, image, binary, revision, design and resource plan. The detached engineering launches and the measured command's `--check` admission path passed. Docker Desktop had been stuck starting with its Linux engine stopped. Restarting Docker restored WSL integration. Keep Docker and the machine running.

The original launch used the three-hour allowance.

```sh
cd ~/algo-evolve-cp29-fCnjfk5V/release && python3 -B tools/discovery_association.py launch --budget-seconds 10800
```

The following commands assume the same directory. In a new terminal run `cd ~/algo-evolve-cp29-fCnjfk5V/release` first. Status reads a snapshot with phase, elapsed time, phase ETA, remaining allowance, durable progress and resource samples. No agent supervision is needed.

```sh
python3 -B tools/discovery_association.py status
```

Resume an interrupted attempt only after its container has exited. Keep the stopped container and evidence. Resume charges prior elapsed time and rejects changed pins or a completed campaign. If fewer than 300 seconds remain, return for a new budget decision. No extension is approved.

```sh
python3 -B tools/discovery_association.py launch --resume
```

After success, read the short receipt first. Verification checks archive integrity and recomputes the study offline.

```sh
python3 -B tools/discovery_association.py read
python3 -B tools/discovery_association.py verify
```

Inspect one island by ID from the brief. The example uses 15 and its guaranteed terminal role. For a nominated island use `first_joint_ABF`. The descriptive `near_miss` is also available where a sampled nonpasser exists. The export must go to a fresh file. The last command replays only the requested path and its tests.

```sh
python3 -B tools/discovery_association.py case 15
out=$(mktemp -d)
python3 -B tools/discovery_association.py export 15 terminal_champion "$out/case.json"
install -m 700 ~/algo-evolve-runs/cp29-d-v1-campaign/data/engine "$out/engine"
python3 -B tools/discovery_association.py replay "$out/case.json" --exe "$out/engine"
```

Raw SQLite evidence, engine, manifest, pinned source and attempt directories belong under `~/algo-evolve-runs/cp29-d-v1-campaign`. Do not edit evidence or relaunch completed work. On return use the verified brief, the nomination and search hashes, total costs, failures and selected case IDs. Keep partial results distinct from the complete denominator.

## What was measured

Both machines used image tag `algo-evolve-cp2:cuda13.5.1`, CUDA compiler 13.5.79 and driver 621.47. Each receipt records the local image ID, binary, source, limits, schedules and opportunity counts. The shared [runner](../tools/discovery.py) keeps the prior mutation policy, GPU interpreter, checkpointing and status interface. New protocol code supplies the histories, checks, qualification and reduction. The arm-specific caches use exact material and pool identity.

The laptop ran one pair × 64 transitions. The desktop ran 24 pairs × 1,024 transitions, five search workers with batches of eight islands, six schedule workers, and 16-round windows. All cases used engineering seed 290001. The desktop completed **3,096,576 proposals** including 2,622,578 material changes, 450,229 copies and 23,769 rejections. It offered 150,994,944 queries in 37,748,736 traces and charged 1,613,915,904 primitives and 2,372,102,751 credits. Of 18,874,368 traces per arm, Addressed completed 18,809,349 with 47,679 address faults and Opaque completed 18,788,270 with 69,137 address faults. The remaining stops are separate from address faults. These engineering counts have no discovery interpretation.

| Stage | Desktop fixture seconds | Typical full seconds |
| --- | ---: | ---: |
| Schedule and pool resolution | 2.63 | 225 |
| Search including genetic checks | 37.73 | 3,220 |
| Screening | 15.04 | 1,284 |
| Confirmation, transfer and probes | 16.90 | 361 |
| Archive verification | 0.47 | 40 |
| Reduction | 3.33 | 285 |
| Setup, controls and shutdown allowance | Engineering setup 63.79 | 305 |
| **Total** | **141.61 through worker exit** | **5,720 including reserve** |

The engineering total includes a build, both backend tests and stress calibration. Search sustained **82,080 proposals/s** and 21,868/s through worker exit. Mean GPU utilization during search was 72.4% over 18 samples with 4.61 CPU cores. Worker times overlap. Screening used 14.82 CPU seconds in 15.04 wall seconds. If this persists at depth, profile the host path through screening for the next engineering checkpoint.

| Resource | Measured desktop | Planning limit or projection |
| --- | ---: | ---: |
| Device live payload / reserved / peak reserved | 45 / 192 / 192 MiB | 20 GiB ceiling, 1 GiB external headroom |
| Device bound including six context allowances | 3,264 MiB | Includes simultaneous workers and scratch |
| Process tree / cgroup peak | 1.50 / 1.67 GiB | 8 GiB container, 256 MiB staging cap |
| Archive | 0.182 GiB | 15.51 GiB scaled, 33.02 GiB with margin, 48 GiB quota |

The launcher requires at least 49 GiB free. The desktop had roughly 393 GiB free before engineering. Host cache can grow with the database. The earlier [full campaign](checkpoint-26-review.md) approached the host ceiling. Device bounds describe the configured concurrent arena geometry. The laptop fixture had a 544 MiB device bound including context, 1.16 GiB host peak and 89.06 s through exit including compilation.

**Runtime uncertainty.** The [projection](../tools/zero_write.py) scales schedule, search, screen, verification and reduction by 85⅓ and endpoint work by 21⅓. It retains engineering startup time plus a 240-second reserve. The typical scenario is **1 h 35 min 20 s**. At 1.75× the scaled window and bank work and 4× endpoint time it reaches **2 h 56 min 34 s**, 206 seconds inside the proposed cap. Neither is a guarantee. Deeper programs, cache growth, nominations or other workloads can change costs. The short run had no primary nominations. The success path was checked on synthetic evidence. Do not extrapolate a discovery rate from it.

## Verification

- `cmake -S . -B build`, `cmake --build build --parallel 3` and `ctest --test-dir build --output-on-failure -j3` passed all 32 reference tests, including the older protocols. The [new fixture](../tests/test_association.py) checks the full balance cycle, pool isolation, synthetic positive and negative cases, lookup failures, corrupted answers, resumed records, final material and export. The two machines' reference and CUDA checks returned the same small-study digest `756ce5ff…`.
- The comparison-based control passed all 64 Addressed and 128 Opaque directed histories. The one-word control passed 16 and 32, including accidental zero successes. Direct indexing passed all Addressed histories and faulted on all 128 Opaque histories. Synthetic one-entry confirmation succeeded while joint C failed. A damaged state swap failed qualification.
- The pinned engineering binary also passed the historical CUDA fixtures for 20, 23 and 26 on robot1-x. Inside the same image, with the source mounted read-only and the binary copied to `/tmp/engine`, the commands were `python3 -B tests/test_discovery.py /tmp/engine cuda`, `python3 -B tests/test_zero_write.py /tmp/engine cuda` and `python3 -B tests/test_zero_spacing.py /tmp/engine cuda`.
- On the 4090, a fresh detached restart fixture paused at 128 island rounds, charged 63 of 900 seconds, then completed in another container. Across 49,152 island rounds the search root, nominations and canonical study matched the uninterrupted attempt. Independent builds had different binary hashes. Each attempt sequence used its own pinned binary throughout. The measured launcher uses the uninterrupted engineering binary.
- The [receipt tool](../tools/association_receipt.py) rebuilt all 48 islands' scalar confirmations serially on a private engineering copy using the original GPU verdicts. Serial, grouped and cold restart all returned study `647f175e7a98da7a26afa19f964f27c1bd3914f08b60c92365bb0c6fa9d83e87`. Keep grouping enabled. A separate interrupted confirmation fixture checked saved and pending islands. Targeted inspection and replay of engineering island 15's near miss recovered the same bytes across 640 births.
- From a current main checkout with the retained engineering data, reproduce the desktop receipt with `python3 -B tools/association_receipt.py desktop /tmp/cp29-desktop.json` using a fresh filename. Use `laptop` on the other machine. This requires no new evolution.

The bounded launch paths exercised on clean engineering destinations at `226e5c2` were `launch --engineering --machine laptop --budget-seconds 900`, `launch --engineering --budget-seconds 900`, `launch --pause-test --budget-seconds 900` and `launch --pause-test --resume` using `python3 -B tools/discovery_association.py`. Existing evidence remains in place. The operator can repeat admission alone with `python3 -B tools/discovery_association.py launch --budget-seconds 10800 --check`.
