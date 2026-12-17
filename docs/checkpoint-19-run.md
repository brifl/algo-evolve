# Checkpoint 19 — Controlled Research · Operator handoff for robot1-x

**Completed in one invocation.** All 32,000 pairs verified in 46 min 16 s on robot1-x. [Study and recommendation](checkpoint-19-review.md) · [Read or verify the saved result](#results). The launch and resume instructions below are historical. Do not relaunch.

[Implementation 7f85a02](https://github.com/brifl/algo-evolve/commit/7f85a0252f6abb657589c66b43473d2bd74a118e) · [Engineering measurements](results/checkpoint-19/engineering.json) · [Frozen configuration](../configs/analyses/repair-history-v1.json)

## Launch once

Use Ubuntu on **robot1-x** with Docker running. The tested checkout is already staged. Keep it at this revision through completion. Allow **about 47 minutes** at the engineering rate, or **93 minutes** if the variable work takes twice as long. The launcher requires **97 GiB free**. The database estimate is **8.4 GiB**. About 425 GiB was free at handoff.

```sh
cd ~/algo-evolve-cp19-3KqJpwi4/ready && python3 -B tools/repair_history.py launch --hours 6
```

This starts one detached Docker container. The shell may close. Keep Docker and the machine running. The command prints the container name and attempt directory. The default is one hour. This command explicitly sets a six-hour ceiling for the invocation.

## Progress

```sh
cd ~/algo-evolve-cp19-3KqJpwi4/ready && python3 -B tools/repair_history.py status
```

The status includes phase, elapsed and remaining budget, recent pairs/s, phase ETA, CPU and GPU utilization and peak memory. The first few batches may have insufficient data for an ETA. Checking a saved prefix, processing histories, reduction and verification have separate counters. **Success** requires a valid receipt for all 32,000 pairs. A Docker exit alone is insufficient.

## Resume after a pause

The worker reserves five minutes for closing and publishing. It checks remaining time before each batch, allowing extra time for slow batches. A planned pause closes the database at a committed boundary and withholds scientific results. If status shows `paused`, use the same checkout and time allowance.

```sh
cd ~/algo-evolve-cp19-3KqJpwi4/ready && python3 -B tools/repair_history.py launch --resume --hours 6
```

Each requested resume has its own cap. No automatic relaunch occurs. A killed or failed container may show `exited without valid receipt`. Inspect the latest attempt's `worker.log` and `status.json` before resuming. Resolve any failed integrity or resource check first. A running or completed container, changed pins or a broken checkpoint prevents continuation. Keep the entire `~/algo-evolve-runs/repair-history-v1` directory, including the SQLite journal, original binary, attempts and source.

## Results

```sh
cd ~/algo-evolve-cp19-3KqJpwi4/ready && python3 -B tools/repair_history.py read
```

Read verifies the compact receipt and prints the brief. The corresponding `report.json` includes the paired test, endpoint decomposition, timing of first successes, follow-up cohorts, terminal partition, complete losses, work and pins. Rows of the first-generation matrix are Repeat, columns Spread. Index zero denotes never. Generation counts include all populations. Losses and returns in a generation row refer to entry into that generation.

Two optional checks run offline from the same checkout. The first hashes the database and reconstructs the tables without the VM. The second verifies and reads one indexed batch for a zero-based pair ID from 0 to 31,999.

```sh
python3 -B tools/repair_history.py verify
python3 -B tools/repair_history.py case 30765
```

Each generation in `counts` gives passing slots overall, in the first family, on continuous passing paths, on unchanged paths, and outside the family. A loss event names the parent generation, the first filter that removed the last repair, and whether any nonelite child selected a passing parent. The primary comparison is exploratory. The two terms of the final gap are descriptive and can depend on one another.

## Engineering evidence

The reference suite passed all 19 tests with `ctest --test-dir build --output-on-failure -j 3`. The [fixtures](../tests/test_repair_history.py) compared both banks across 16 directly captured generations against replay and checked every verdict for one pair against exhaustive reference evaluation. Other checks covered copies across slots, simultaneous successes, late starts, recovery after failure, unrelated replacement, both routes to complete loss, supplied starts, rejected edits, the protected elite, corruption and short batches. Tracing passing descendants backward independently reproduced the forward membership counts.

The following commands ran only on engineering inputs. The fixture directories already exist on robot1-x.

```sh
python3 -B tools/repair_history.py launch --engineering --hours 6
python3 -B tools/repair_history.py verify --engineering
python3 -B tools/repair_history.py launch --pause-test --hours 6
python3 -B tools/repair_history.py status --pause-test
python3 -B tools/repair_history.py launch --pause-test --resume --hours 6
python3 -B tools/repair_history.py verify --pause-test
```

The RTX 4090 used CUDA 13.5.79 and driver 621.47. The image, scalar replay, historical evaluator, fixture and receipt hashes are in the [engineering record](results/checkpoint-19/engineering.json). CPU and CUDA agreed on the 11-pair fixture. The detached 41-pair restart stopped after 10 pairs with no completion receipt. A changed budget was rejected. Resuming recovered all 35,788 cache rows, ordered masks and edges, and the same scientific digest as the uninterrupted job. An independent backward check reproduced the generation, follow-up, loss and endpoint tables from both stores. Both final receipts passed offline verification. Resuming a completed run was rejected.

| Uninterrupted engineering measurement | Observed |
| --- | ---: |
| Setup, including build, tests and fixture preparation | 29.075 s |
| Analysis of 41 pairs, including batch commits | 3.457 s at 11.86 pairs/s |
| Reduction and verification | 0.091 s |
| Launch through worker exit | 32.656 s |
| Slot observations / nonelite proposals | 83,968 / 77,490 |
| Intermediate slots excluded / reused / newly classified | 1,154 / 36,530 / 35,788 |
| VM traces / primitive work / bill | 168,964 / 16,193,217 / 20,103,914 |
| Database | 11,587,584 bytes |

The estimate scales analysis, reduction and verification by 32,000 / 41 and adds setup once. The planning allowance doubles those variable times. The large index, reuse fraction, survival past the four-case screen and SSD contention could change throughput. Neither estimate is a bound. The 96 GiB output allowance leaves room for growth, and preflight requires another GiB free.

Peak host usage was 1.49 GiB against 8 GiB. Eight-world calls reached 1.27 MiB live GPU payload, 32 MiB reserved and peak reserved, and 544 MiB estimated attributable peak against 20 GiB. This small fixture stayed below the full-load target. GPU compute took 0.072 s and blocking copies 0.176 s during analysis. Replay took 0.917 s and verdict lookup and evaluation took 2.346 s, including GPU work. Resource and wall-time figures in a resumed report cover the last invocation. Work and verdict charges cover every committed batch.

## Evidence and restart contract

- [Replay](../src/access.inc) applies the saved edits on the CPU. It keeps material references for copies and exports canonical bytes for changed programs. Original fingerprints, lengths, continuity masks, saved choices and edit results are checked. Each selection commitment must match both the original seal and its saved bank source.
- [Storage](../tools/history_store.py) checks material bytes on hash reuse and excludes both exact supplied programs. Only previously unseen intermediate material goes to the pinned Checkpoint 17 evaluator. The 160 required cases and early rejection order are unchanged. The final hashes, priorities and pass masks must agree slot by slot with the verified endpoint.
- Each ten-pair transaction commits new verdicts and the ordered history together. A resume rechecks the cache ranges, commitments and continuity of the prefix. The local evidence stores pass masks, child-to-parent indices with byte-identity bits, ordered material digests and historical rank rows for occupied nonterminal generations. A separate checksum index supports bounded lookup.
- [Lineage reduction](../tools/lineage.py) starts at all earliest passing slots. It never restores a broken continuous path. Every occupied transition checks the original elite rank and copy. The fixed-sample publication checks 65,536,000 slots, 60,480,000 proposals, 57,344,000 intermediate observations and the full paired endpoint table.
