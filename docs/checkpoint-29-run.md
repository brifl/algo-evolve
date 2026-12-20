# Checkpoint 29 — Algorithm Discovery · Engineering readiness

**Ready for Brian's design and budget review. No measured campaign has been launched.** I recommend 512 matched starts with a 10,800-second cap on robot1-x. The fixed sample ends the job even if time remains. Keep the one-entry milestone separate from the two-key challenge. A passing result warrants inspection of the executable before attributing a particular algorithm.

[Protocol](association-v1.md) · [Recipe](../configs/discovery/association-v1.json) · [RTX 4090 receipt](results/checkpoint-29/desktop.json) · [RTX 4060 receipt](results/checkpoint-29/laptop.json) · [Verified implementation](https://github.com/brifl/algo-evolve/commit/226e5c2180ad82c184a6e912d554b9669bc25efc)

## Operator commands

Use Ubuntu under WSL on robot1-x. The clean `release` directory below pins the exact engineering revision, `226e5c2`. Leave it unchanged. Publication files are on main. The measured invocation checks the successful engineering receipt, image, binary, revision, design and resource plan. The detached engineering launches and the measured command's `--check` admission path passed. Docker Desktop had been stuck starting with its Linux engine stopped. Restarting Docker restored WSL integration. Keep Docker and the machine running.

**Launch once after approval** with the three-hour allowance.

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
