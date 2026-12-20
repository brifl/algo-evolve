# Checkpoint 29.1 — Algorithm Discovery · Run record

**Completed in one attempt on robot1-x.** Brian ran both policies within the combined 10,800-second allowance. Preserve the release and evidence read-only. [Verified completion](#verified-completion) · [Scientific review](checkpoint-29-1-review.md) · [Compact results](results/checkpoint-29-1/review.json)

[Handoff](checkpoint-29-1-handoff.md) · [Selection contract](../configs/discovery/association-selection-v1.json) · [Association protocol](association-v1.md) · [Baseline](results/checkpoint-29-1/baseline.json) · [Desktop](results/checkpoint-29-1/desktop.json) · [Laptop](results/checkpoint-29-1/laptop.json)

## Operator commands

Historical commands under Ubuntu on robot1-x with Docker Desktop. The clean [release](https://github.com/brifl/algo-evolve/commit/39382c20e2080b4add52fd3f09b9e88d5a7b700c) at `39382c2` pins the source, policy identities and baseline. Leave that directory unchanged. **Do not launch or resume this completed run.**

```sh
cd ~/algo-evolve-cp291-pR37714Q/release && python3 -B tools/discovery_selection.py launch --budget-seconds 10800
```

The launcher starts one detached Docker container. It runs minimum rate followed by total accuracy. Checkpoint 29 stays read-only. The following commands assume the same release directory. To validate admission alone, append `--check` to the launch command. That check passed and created no campaign directory.

Read current policy, phase, recent rate, phase ETA, time remaining, resource use and durable rounds with a single snapshot.

```sh
python3 -B tools/discovery_selection.py status
```

After an interruption, retain the stopped container, source and both policy directories. Resume only after the previous container exits. The runner charges the earlier attempt, checks the original pins, skips a sealed first result after checking its digest and continues the unfinished policy. Fewer than 300 seconds remaining requires a new budget decision. No extension is authorized.

```sh
python3 -B tools/discovery_selection.py launch --resume
```

After success, read the short receipt first. Offline verification checks both sealed stores and regenerates the comparison. It can take several minutes and requires no new evolution.

```sh
python3 -B tools/discovery_selection.py read
python3 -B tools/discovery_selection.py verify
```

Inspect one island with its policy name. The example uses a guaranteed terminal slot. Replace the policy by `total-accuracy-v1` for its matched alternative. Use `near_miss` or `first_joint_ABF` only when listed in the case. Export to a fresh filename. Replay only when investigating a specific result.

```sh
policy=minimum-rate-v1
python3 -B tools/discovery_selection.py case 15 --policy "$policy"
out=$(mktemp -d)
python3 -B tools/discovery_selection.py export 15 terminal_champion "$out/case.json" --policy "$policy"
install -m 700 ~/algo-evolve-runs/cp29-1-d-v1-campaign/data/engine "$out/engine"
python3 -B tools/discovery_selection.py replay "$out/case.json" --policy "$policy" --exe "$out/engine"
```

The local evidence belongs under `~/algo-evolve-runs/cp29-1-d-v1-campaign`. Each `data/<policy>/` has its own sealed `result.json`, identity, SQLite history and caches. Attempt directories hold the shared time ledger, progress and compact comparison. Keep the raw folders on robot1-x. After the operator run, compare the verified outcomes and failed gates, inspect selected cases, publish compact evidence and stop for design review.

## The comparison

This is exploratory. The same 512 founder banks have already been examined. Count each start once per policy and encoding. The raw-minimum arm is the [archived study](checkpoint-29-review.md). Each alternative runs 512 starts × 2 encodings × 4,096 transitions × 63 nonelite proposals. Total new work is **528,482,304 proposals**. No control search is repeated.

Let p and z count correct nonzero and zero answers. P and Z count all offered answers of each type, even after a fault or other stop. All contestants in a panel face the same denominators. The original rule uses the smaller raw hit count. Minimum rate compares `min(p*Z, z*P)` exactly. Total accuracy compares `p+z`. On ties, compare total hits, completed traces, then coverage of both answer classes. With coverage on both sides, prefer lower expense, fewer bytes and finally existing shuffled priority. When neither contestant has coverage, go directly to priority. The elite and every stage of the four-way tournament use this ordering. Production remains on raw counts.

All treatments keep the original program grammar, founder generation, histories, prices, queries, mutation and priority streams. The private oracle distinguishes an unwritten entry from an explicit zero. A policy changes which parent supplies a child. Subsequent material and data-dependent draws can diverge. Both new runs must match the original ordered founder-bank commitment, training schedule and assessment pools. A changed policy, schedule or origin fails validation. The [receipt check](../src/discovery.inc) reconstructs costs and scores, regenerates draws and edits, and checks the elite and both tournament stages against a separate ordering.

The original [first nominee and independent validation](association-v1.md#seal-before-confirmation) remain primary. Each arm retains the first eligible joint ABF screen passer, checks the founder, confirmation, transfer, diagnostic pairs and state swaps, and permits no substitute. Within each new policy recurrence requires two independent verified Opaque origins. Keep two-key C among verified origins separate. An advantage requires confirmation on fresh starts.

The [analysis](../tools/selection_metrics.py) checks all slots at generations 0, 64, …, 4,096. A, AB and ABF require one slot passing all ordinary and zero versions in that prefix. First appearance includes founders. A missing first generation means never observed. Terminal availability means some final slot passes, regardless of ancestry or an intervening loss. Terminal nonzero hits, decoy false hits and missed rereads refer to slot 0 on confirmation. The comparison includes first-generation histograms, never and lost counts, per-arm costs and proposals, and matched gains, losses, both and neither for every pair of policies. These screen outcomes cannot replace sealed verification.

### Archived baseline

Before extracting the missing metrics, the reader verified the publication receipt, report, canonical study and full archive SHA-256 against the [original review](results/checkpoint-29/review.json). SQLite was opened read-only. It joined slots to the sealed screens by exact program bytes and encoding, checked pair order and reconciled the per-arm cost ledger. There was no VM or breeding. Row `2*i` is Addressed and `2*i+1` Opaque for pair `i`. The file lists column names. Null first generations are retained.

| Raw minimum · 512 starts each | Joint A ever / terminal | Joint AB ever / terminal | Joint ABF ever / terminal | Terminal slot 0 with no nonzero hit | Decoy false hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Addressed | 175 / 175 | 0 / 0 | 0 / 0 | 337 | 9,216 |
| Opaque | 173 / 173 | 1 / 0 | 0 / 0 | 339 | 24,912 |

The only sampled joint AB island was Opaque 377 at 1,984. Every island with sampled joint A still had a carrier at the end. That does not establish continuous descent. The contrast of particular readers on 96 panels cannot predict whether either policy helps a population discover the missing key filter.

To reproduce the baseline only if needed, use `python3 -B tools/selection_metrics.py > "$out"` with a fresh output file on robot1-x. Compare it to `docs/results/checkpoint-29-1/baseline.json` in the Linux checkout. The canonical digest without the trailing newline is `22c970ee52c77a54c83cdbfc81f14611e8c7aab31520b938014a218544417aa5`.

## Engineering measurements

The desktop used the RTX 4090, Docker image `algo-evolve-cp2:cuda13.5.1`, NVCC 13.5.79 and driver 621.47. The receipts include image and binary hashes. Each policy used engineering seed 290001, 24 pairs, 1,024 transitions, 16-round windows, five search workers with eight islands per batch and six schedule workers. The combined run finished in **152.93 s** through worker exit including compilation and tests. It sustained 124,701 proposals/s in the two search intervals and 40,496/s through exit.

| Stage | Minimum rate seconds | Total accuracy seconds |
| --- | ---: | ---: |
| Resolve | 1.43 | 1.36 |
| Search | 24.68 | 24.98 |
| Screen | 11.09 | 11.28 |
| Confirmation, transfer and probes | 13.52 | 13.16 |
| Check archive | 0.31 | 0.31 |
| Reduction including verdict accounting | 2.23 | 2.32 |

The final search monitor retained the second interval's 61% GPU activity over 12 samples and 4.51 CPU cores. It does not aggregate the two intervals. Both archives together used about 0.36 GiB. The aggregate device bounds were 45.0 MiB live and 192 MiB reserved and peak reserved. With six context allowances the bound was 3,264 MiB against 20 GiB. The host peaked at 1.85 GiB, with 1.50 GiB sampled process-tree RSS. Keep the 8 GiB container limit, 256 MiB staging limit and 1 GiB external GPU headroom. The previous full campaign reached the host limit. File cache can grow with the records.

The [projection](../tools/association_selection.py) scales each policy's schedule, search, screen, verification and reduction by 85⅓, and confirmation by 21⅓. It includes one setup and a 240-second reserve. The typical total is **2 h 08 min 06 s**. At 1.75× scaled work and 4× endpoint time the conservative total is **4 h 01 min 59 s**. The three-hour allowance leaves 3,114 seconds over typical. Deeper programs, more candidates and host pressure can lengthen the run. No fixture yielded a primary nomination. Use the synthetic successful checks for validation only.

Plan for **31.01 GiB** of SQLite evidence, 66.03 GiB with the projection margin. The two 48 GiB quotas require at least 97 GiB free at admission. The desktop had 377 GiB free. Only one policy runs at a time.

## Verification and reproduction

On the pinned Linux checkout, `cmake -S . -B ../refbuild`, `cmake --build ../refbuild --parallel 3` and `ctest --test-dir ../refbuild --output-on-failure -j3` passed all 34 checks. The single-policy follow-up also passed `python3 -B tests/test_discovery.py ../refbuild/algo-evolve reference`. Ruff checks and formatting passed on the changed Python files.

The [selection fixtures](../tests/test_selection.py) compare each winner with an independent fraction-based ranking. Both new policies chose the reader with 46 hits over the one with 40. The archived rule favored the latter. The tests also cover mixed panels, all-zero guesses, faults, equal totals with different coverage, deferred costs and slot priority. The original association, spacing, zero-write and channel-memory CUDA checks passed on the laptop with the same C++ sources.

Both GPUs agreed with the reference backend on the same one-pair, 64-transition studies. Serial and grouped confirmation agreed. A preliminary laptop job exposed a missing grouped-confirmation declaration on the individual policies before search. Both policies now explicitly declare support and the test checks each one. On the desktop, targeted export and replay of the island 15 near miss checked 640 births under each policy. A changed policy failed verification.

Each cold restart stopped after sealing minimum rate and committing one total-accuracy window. Both recovered runs reproduced the uninterrupted study, search and nomination hashes for **each** policy. The second attempt deducted the first container's elapsed time from the original allowance.

| Fixture | Durable island rounds at pause | Seconds charged / remaining on resume | Verified island rounds per policy |
| --- | ---: | ---: | ---: |
| RTX 4060 laptop | 160 | 136 / 764 | 128 |
| RTX 4090 desktop | 49,280 | 101 / 1,099 | 49,152 |

Verdict accounting reports progress after checking and charging each 4,096 rows and at each pool's final partial batch. A 4,097-row fixture reported 0, 4,096 and 4,097. Damaging the final proof prevented completion. The watchdog is unchanged. The desktop checked 48,454 verdicts per policy. The millions of rows expected at full scale remain untested.

The following engineering invocations ran in separate fixture directories. For reproduction use a clean release and a fresh run root. Wait for the detached job to exit before issuing the next command. The pause fixture exits after its first window in the second policy. The laptop used `--machine laptop` and 900 seconds.

```sh
python3 -B tools/discovery_selection.py launch --engineering --budget-seconds 1200
python3 -B tools/discovery_selection.py verify --engineering
python3 -B tools/discovery_selection.py launch --pause-test --budget-seconds 1200
python3 -B tools/discovery_selection.py launch --pause-test --resume
python3 -B tools/discovery_selection.py verify --pause-test
```

To regenerate the compact checks from existing engineering evidence, run the [receipt tool](../tools/selection_receipt.py) from current main on the corresponding machine. It compares the resumed study with the uninterrupted one and rechecks both archives offline. The laptop used a separate home to preserve the earlier failed setup.

```sh
python3 -B tools/selection_receipt.py desktop
HOME=/home/brifl/algo-evolve-cp291-GN1W2nW9/verification python3 -B tools/selection_receipt.py laptop
```

Keep `39382c2` for this two-policy launch. For earlier single-policy runners use their original releases or main with [the pause correction](https://github.com/brifl/algo-evolve/commit/933b7d4). A worker test reproduced a closed-database error and then verified the 48-round pause receipt after the fix. The two-policy worker uses its own pause handler.

## Verified completion

The fixed sample ended after **8,029.97 seconds** (2 h 13 min 50 s), 344 seconds above the typical estimate. No restart or extension was needed. The two stores used 30.22 GiB. The same 4090, driver, Docker image, source, CUDA binary and schedule as the engineering admission ran 8,388,608 scored island rounds at 65,814 proposals/s through worker exit. The host cgroup reached its 8 GiB limit, with sampled process-tree RSS peaking at 1.56 GiB. The GPU bounds remained 45.0 MiB live and 192 MiB reserved and peak reserved, or 3,264 MiB with the context allowances. The final search interval averaged 68.2% GPU activity over 980 samples and 4.57 CPU cores.

| Stage | Minimum rate seconds | Total accuracy seconds |
| --- | ---: | ---: |
| Resolve | 105.4 | 105.8 |
| Search | 2,049.3 | 2,025.7 |
| Screen | 1,131.4 | 1,264.0 |
| Confirmation, transfer and probes | 321.2 | 328.0 |
| Check archive | 24.1 | 44.6 |
| Reduction including accounting | 280.5 | 329.5 |

Search occupied 50.7% of elapsed time and screening 29.8%. The verified progress callbacks covered 3,704,293 and 3,706,855 verdicts respectively. Both reductions completed under the existing watchdog. These intervals include other work and give no isolated tally speed estimate.

The operator archive is `~/algo-evolve-runs/cp29-1-d-v1-campaign`, attempt 0001. The publication SHA-256 is `de2d90df4aed8a6250227a3dfb59d640eb446ceeb0e167a0fa26534c881c1c40`. The [compact record](results/checkpoint-29-1/review.json) includes source, engine, archive, study, search, nomination and ordered founder commitments. Offline verification reconstructed both studies and the comparison from the sealed stores. Each policy verified 4,194,304 island rounds. The study hashes begin `c62efbb2fede` and `04270462d251` in policy order. The check took 9 min 52 s while a second read-only verifier was also running. For future reviews keep the JSON output of one completed verify command. The archived raw-minimum baseline remained unchanged.

For an independent check on robot1-x, run the first block in the pinned release. Use the second from a main checkout containing the review tool. The latter verifies the publication and archive hashes, rebuilds paired counts, reads selected banks and edges, and runs the separate label diagnostic in a temporary copy of the pinned scalar engine. Neither block breeds or changes the archives.

```sh
cd ~/algo-evolve-cp291-pR37714Q/release
python3 -B tools/discovery_selection.py read
python3 -B tools/discovery_selection.py verify
```

```sh
out=$(mktemp)
python3 -B tools/selection_review.py > "$out" && cmp "$out" docs/results/checkpoint-29-1/review.json
```

Without the archives, `ctest --test-dir build --output-on-failure -R '^(association_review|selection_review)_reference$'` passed both tests. The [new test](../tests/test_selection_review.py) checks the matched draws, hashes, key-blind replies and label-zero exception with the scalar VM.
