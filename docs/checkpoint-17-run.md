# Checkpoint 17 · Final-bank analysis on robot1-x

**Ready for the first v2 invocation.** The original run stopped after 590 pairs. The corrected copy preserves those elections. Allow about **35 minutes** at the engineering rate. A more conservative planning estimate is **74 minutes**, so budget for a possible second invocation. Each invocation has a hard one-hour ceiling. The fixed sample stays at 32,000 matched pairs.

## Operator command

Run this once in Ubuntu on **robot1-x**. This checkout is already present at the tested [implementation revision](https://github.com/brifl/algo-evolve/commit/6f2c39127f1aa9d36cd6bbfdad0ad5a8b9cfd309). It uses the pinned image and starts Docker detached.

```sh
cd ~/algo-evolve-runs/final-banks-v2/source && python3 -B tools/final_banks.py launch
```

The command mounts `~/algo-evolve-runs/panel-diversity/evidence` read-only, uses the prepared `~/algo-evolve-runs/final-banks-v2` directory, and prints a container name and receipt path. Use plain `launch` for this first v2 invocation. It checks the entire input set before continuing at zero-based pair 590. The old v1 directory is retained for reference. Leave the container and its source clone in place.

From the same working directory, check progress without reading outcomes.

```sh
python3 -B tools/final_banks.py status
```

The progress file reports the current pass, completed pairs or programs, rate, resources, elapsed time and remaining budget. ETA refers to the current pass. `stale` is distinct from a confirmed Docker exit. The worker stops between checked batches when it reaches its time reserve. On `paused`, use the same checkout and resume with the next bounded invocation.

```sh
python3 -B tools/final_banks.py launch --resume
```

After a failed invocation, inspect its `worker.log` first. Resume requires the prior container to have exited, unchanged pins and no completion receipt. An interrupted transaction rolls back. A pin or integrity failure needs investigation. Never remove the database to force continuation.

When status shows `success`, read the checksummed brief. The optional second command inspects one zero-based pair and checks its record against the completed case index.

```sh
python3 -B tools/final_banks.py read
python3 -B tools/final_banks.py case 0
```

Each arm's six flags and counts are availability, original winner pass, fresh Repeat pass, fresh Spread pass, passing slots and distinct passing programs. The three slot numbers and program IDs follow the same winner order. The latest `attempt-XXXX/report.json` includes histograms, paired statistics, work, charges, provenance and checksums. The local SQLite store retains material, bank maps, verdicts and batch timings. Keep all raw files local.

## Validation amendment before opening outcomes

Container `ae-cp17-71111267bd92` stopped at the input disjointness check. Validation case 61 (zero-based) shared its port history with original selection traces in pairs 595 and 13,624. Each match occurred at three wallets in each arm. The previous incremental check had reached only the first collision. No controls, validation verdicts or global election seal had been written.

The [v2 configuration](../configs/analyses/final-banks-v2.json) binds [v1](../configs/analyses/final-banks-v1.json) and replaces the entire validation family. Starting at 170021, the [preflight](../tools/bank_preflight.py) advances by three so the generator's two substreams never overlap another candidate family. It takes the first family with 160 unique port histories disjoint from all training, prior test and fresh election inputs. Selection uses no candidate outcomes. Seed **170024** passed, retaining 96 service and 64 confirmation cases. The sample, archived populations, election seed 170011, ranking and test are unchanged.

Run `python3 -B tools/bank_preflight.py` to reproduce the input certificate without an archive or VM. The scan uses Repeat for training because Spread permutes those same traces. An independent scan checked both arms explicitly, all 32,000 source panel digests, 192 prior test inputs and both elections per pair. No new history matched. The operator worker repeats preflight on every invocation. Allow about half a minute for this step.

The [offline recovery](../tools/bank_recovery.py) has already run on robot1-x. It checked the exact stopped snapshot, original executable, source identity, program bytes, slot maps, winner IDs and original and fresh panel bindings before publishing a separate copy. All 59 batches and 48,318 program rows matched byte for byte. Both verdict tables were empty. The [recovery receipt](results/checkpoint-17/recovery.json) records both database hashes and the revised pins. The original executable passed all 33 tests in the recovery checkout on the RTX 4090. The laptop suite passed 33/33, including imported versus uninterrupted fixture execution. The v2 command was assembled against the prepared files with Docker launch disabled.

## RTX 4090 engineering estimate

The [original engineering report](results/checkpoint-17/engineering.json) comes from container `ae-cp17-07cbe2a146d3` on robot1-x, NVIDIA driver 621.47, CUDA 13.5.79, GCC 13.3.0, image `sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b`. The report SHA-256 is `01ae00c4d87e5d4da1bd774f382b5eaadfc788a9b8433ae2033b465df1743362`. The engineering command used `launch --engineering` in an isolated home with no archive mount. The full-mode command and read-only mount were checked with a simulated source. These timings precede the added input preflight.

The benchmark used 31 pairs in batches of 10, 10, 10 and 1. It built the fixture from engineering key 150001 and used election key 170000 and validation key 170001. Its outcomes serve only as software checks. Both the RTX 4060 laptop and RTX 4090 passed all 33 CTest checks, including the pinned CPU/CUDA digests.

| Interval | Seconds |
| --- | ---: |
| Build, tests and preflight | 75.079 |
| Fixture creation and source setup | 2.080 |
| Recovery, registration and panel checks | 1.273 |
| Fresh election scoring and winner lookup | 0.323 |
| Classification of distinct programs | 0.205 |
| Reduction and store closure | 0.079 |
| Entire analysis including transactions, seals and controls | 1.964 |
| Launch through worker exit | 79.167 |

The analysis interval includes the four preceding analysis components. At 15.79 verified pairs/s, scaling that interval gives 2,027 s plus setup. Doubling the scaled interval and adding setup and the 300 s reserve gives 4,430 s. This is a planning scenario. The fixture cannot bound the survival fraction, large-index latency or SSD contention. Before each new batch the worker checks remaining time against the reserve plus four times the longest observed work interval. If necessary it pauses without issuing a scientific result. A new container incurs setup time again.

| Work | Slot-level traces | Actual VM traces | Actual primitive work | Actual bill |
| --- | ---: | ---: | ---: | ---: |
| Two fresh elections | 95,232 | 77,496 | 7,007,132 | 14,637,866 |
| Validation with early rejection | 25,064 | 18,060 | 1,804,860 | 2,693,573 |
| Five exhaustive controls | 800 | 800 | 91,484 | 185,084 |

The 3,968 eligible slot occurrences contained 2,913 distinct programs. The exhaustive ceiling was 634,880 validation traces. Sharing identical programs removed 1,055 classifications and early rejection skipped 448,020 of the remaining traces. Election caching reused 1,478 program-panel scores. The report separates actual charges from the cost of replaying each occurrence.

The 2.094 MiB fixture database scales linearly to **2.11 GiB** before other evidence. Allow extra space for SQLite journaling, plans, the pinned executable and per-invocation files. The launcher budgets **48 GiB** and preflight requires **49 GiB free**. The engineering host peak was 1,504.3 MiB by combined resident memory and 1,387.9 MiB by cgroup, including setup. The limits remain 6 GiB at admission and 8 GiB hard. Across fixture creation and evaluation, peak live GPU payload was 7.51 MiB, reserved and peak reserved were 32 MiB, and estimated attributable peak including the context allowance was 544 MiB. Peak request traffic was 6.91 MiB of 256 MiB. Batching was deliberately bounded, well below the 18–20 GiB full-load target under the 20 GiB device ceiling.

## Restart test

A clean CUDA rebuild of an identical checkout produced a different binary hash. The launcher now saves the tested executable and verifies it against the original build identity **before** testing or executing it on resume. Every new container reruns the reference and CUDA tests. The durable pins also cover the revision, image, inputs, physical plan, GPU, driver, source receipt, selection seals, validation hash and budget.

On robot1-x, `launch --engineering --pause-test` stopped container `ae-cp17-44b403603582` after the first 1,024 of 2,913 programs. Status reported `paused` and no completion receipt existed. `launch --engineering --resume` in the same isolated engineering home started `ae-cp17-2fbedb01522a`. The pins matched byte for byte, including executable SHA-256 `758110e3ee68bff6a2cf07458df2057cb1096af0edf5eb3c66cbc256e483ac4d`. The restored result matched uninterrupted execution on every program, bank map, priority, panel digest, winner, verdict, cost, pair flag and statistical total. All 31 indexed case lookups passed.

The [tests](../tests/test_final_banks.py) also interrupt election and validation separately, recover a bank's original ranks and winner from its original panel, compare early rejection with exhaustive classification, and exercise both directions of an election change. They cover duplicate slots, hidden passes, supplied winners, tie-breaking, source and checkpoint corruption, partial batches and the detached full-mode arguments with a simulated archive. The [synthetic receipt test](../tests/test_checkpoint13.py) checks all 64 restored programs against known bytes. The [publication tests](../tests/test_campaign_pipeline.py) interrupt issuance before the completion marker.

## What the runner checks

The [amended configuration](../configs/analyses/final-banks-v2.json) fixes the sample, seeds, required-case hashes and sole test. [Source validation](../tools/bank_rules.py) binds the original receipt checksums, launch, binary and input identities, recipe, founders, manifest, pair file and recorded inventory digest. The worker consumes only the selection batches it needs, checking each ordered commitment. It never calls the old audit or performs measured evolution. It checks validation histories against the prior test, original selection and both fresh election panels.

- **Recovery.** [Recorded edits](../src/access.inc) reconstruct all 64 slots per population, including copies. The worker checks generation-15 ledger totals, independently ranks all archived slots using the stored priority permutation and verifies the winner's exact material. Each pair receives the same fresh Repeat and Spread panels in both arms.
- **Elections.** Within a ten-pair batch the score cache includes the full panel digest and canonical program identity. Slot priority enters only when ranking candidates. Every slot competes, including supplied material. A supplied winner fails without replacement.
- **Validation.** [Transactional storage](../tools/bank_store.py) keeps the program table on disk, compares material bytes on reuse, and seals the entire ordered map of slots, priorities, panel hashes and winner IDs before controls or validation. Only the two supplied starts are excluded. Each distinct eligible program faces four cases first, followed by chunks of up to 16 while it survives. Any failure is conclusive. A pass requires normal completion and every correct answer on all 160 cases. All five controls run exhaustively. Requests contain at most eight worlds of 64 programs. The VM uses a separate state per trace.
- **Reporting.** The [reducer](../tools/bank_report.py) maps verdicts back to each occurrence. It checks winner containment and the availability-plus-misses identity for all three winner rules. The only inferential comparison is the two-sided exact paired availability test at 0.05. The other contrasts describe these same 32,000 pairs. A bank's final contents cannot establish how often evolution invented a repair.

The original campaign's 457 and 919 refer to its own test. Do not combine them with the new validation results.
