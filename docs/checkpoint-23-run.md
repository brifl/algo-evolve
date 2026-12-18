# Checkpoint 23 — Algorithm Discovery · Operator handoff

**Engineering verified. The scientific sample is unopened and awaits operator approval.** The [recipe](../configs/discovery/zero-write-v1.json) fixes 256 independent pairs, 512 isolated islands, 64 slots each and 4,096 scored banks per island. The runner stops after the final unscored bank, assessment and publication. The proposed **three-hour cap** allows for an estimated **45 minutes typical, 79 minutes conservative**, including shutdown reserve.

[Design and pair 30](checkpoint-23-handoff.md) · [Tested source 6a57381](https://github.com/brifl/algo-evolve/commit/6a5738103abb30234c9015121b84bc5a3e0023a0) · [Engineering receipt](results/checkpoint-23/engineering.json) · [Current state](current-state.md)

## Operator commands

Use Ubuntu on **robot1-x**. Keep the clean staged release at `6a57381` and the engineering receipt in place. Pull updates into the ordinary development checkout only. The commands below use a fresh destination, `~/algo-evolve-runs/cp23-d-v1-campaign`. All older releases and archives stay separate.

Preflight is safe before approval. It validates the proposed allowance, checkout, engineering receipt, tested engine, Docker image, estimate and destination without opening a run.

```sh
cd ~/algo-evolve-cp23-JqFylfzg/release && python3 -B tools/discovery_zero.py launch --budget-seconds 10800 --check
```

**Operator launch template.** Run once only if approving up to 10,800 seconds for this sample. The runner records the actual allowance in the launch receipt. It pins the checkout and tested binary, starts Docker detached and prints the container name and summary path. The same launcher completed the detached engineering and restart runs. The campaign form passed preflight and an isolated dry run with Docker startup disabled.

```sh
cd ~/algo-evolve-cp23-JqFylfzg/release && python3 -B tools/discovery_zero.py launch --budget-seconds 10800
```

From that release directory use the following commands as needed.

| Action | Command |
| --- | --- |
| Read progress and resources | `python3 -B tools/discovery_zero.py status` |
| Resume an exited, incomplete attempt | `python3 -B tools/discovery_zero.py launch --resume` |
| Read the verified brief | `python3 -B tools/discovery_zero.py read` |
| Recompute the report offline and check hashes | `python3 -B tools/discovery_zero.py verify` |
| Inspect one island, here 0 | `python3 -B tools/discovery_zero.py case 0` |
| Export its terminal program and path | `python3 -B tools/discovery_zero.py export 0 terminal_champion ~/cp23-terminal-0.json` |

Status reports the current phase, recent rate, phase ETA, resource samples, durable rounds and remaining allowance. Docker's `exited` describes the process. Check the reported state and use `read` for a verified completion. A paused job has no scientific result. An incomplete job has no valid completion receipt. Preserve the container, the entire campaign directory and all attempts. Check the latest attempt's `summary.md` and end of `worker.log` for the cause before resuming. Stop for review on integrity failures, changed pins, exhausted allowance or insufficient disk.

Resume uses the previous container's finish time, charges all prior attempts and keeps only the balance. At least 300 seconds must remain. The runner checks the committed prefix, each island's next unscored bank and the previous snapshot. A partial window can be recomputed. A completed job cannot resume. Leave the sample size, cases, depth and seeds fixed.

On return start with `read`, then `verify`. The latter checks the archive and regenerates the study without executing the VM. The first-hit roles are `first_ordinary_ABC`, `first_joint_AB` and `first_joint_ABC`. Choose a recorded island and role for targeted inspection. A package contains its actual founder, executable, path, assessment cases and evidence. Use `python3 -B tools/discovery_zero.py replay PACKAGE.json --exe build/algo-evolve` with a compatible scalar build for a specific discrepancy. Keep packages and raw evidence on the operator SSD.

## What the checks establish

- The [paired generator](../tools/zero_write.py) uses disjoint first-payload partitions, excludes 41, draws base histories from absolute coordinates and seals both schedules before selection. Between arms, only the specified replacement payloads change. Held-out answers are outside breeding. A test altered them and compared all banks, edges and charge receipts.
- The [versioned parser](../src/discovery.inc) verifies rank hits against each trace's oracle. The rank counts correct nonzero and zero answers. The separate semantic counts use write history, output validity and actual answers. The order is **written nonzero, written zero, unwritten**. Per panel the counts are **36 / 0 / 12** and **29 / 7 / 12**. A silent response earns nothing. Written zero and unwritten memory can require identical answers.
- The [directed examples](fixtures/zero-write-v1.json) reproduced all 54 trials at each of slices 1, 7 and 64 on scalar and CUDA. Pair 30's early gains distinguished the two requests. Its later exports missed zero replacement. This is one shared origin. The old payload shortcut passed ordinary transfer and the private memory test but failed all 12 operation pairs on each task. The direct index passed all of them. These controls stay outside search.
- The [engineering tests](../tests/test_zero_write.py) exercised both arms for pair IDs 63, 64 and 255 through bank 4,096. Segmented and uninterrupted receipts matched, including ledger bytes, parent edges, genetic records and final programs. A synthetic one-edit gain tested successful nomination, scalar replay and the signed contrast. Other checks covered false positives, lucky founders, skipped zero banks, loss and recovery, tampered cache rows and a passing runner-up after a failed first choice.
- [Assessment](../tools/zero_lineage.py) screens each distinct material within the sealed evaluator and pool. It stops a failing task after the first failing block of at most 16 traces and records the first failure. A skipped zero bank has no verdict. All choices are sealed before confirmation. Every selected endpoint, including the terminal champion, receives both versions, all 132 ordered channel pairs × 8 patterns for transfer C, five-query operation diagnostics and private-word forks. Full scalar trace digests cover outputs, validity, status, work, wallet and touches. The terminal role contributes no independent discovery.
- Each endpoint's transfer C pass mask indexes the report's `transfer_C_order` by bit position, starting at zero. Each entry gives economic cell, first and second channel and the three-bit pattern. Only independent pair IDs count toward the two-origin milestone. The Zero minus Nonzero contrast includes changes in answer frequencies. Report recurrence and evidence of an arm advantage separately.

## Measured engineering envelope

All measurements below used engineering seed `230001`. The [compact evidence](results/checkpoint-23/engineering.json) pins both reports, source, engine, image, hardware, phase times and device plan. The desktop used the i7-13700, RTX 4090, CUDA 13.5.79 and driver 621.47. Five search workers processed eight islands per batch in 16-round windows. Six workers generated schedules. The engineering run covered 24 pairs × 2 arms × 1,024 rounds, or 3,096,576 proposals. Worker exit took 92.34 seconds from launch. Docker exited successfully.

| Stage | Measured wall seconds | Typical full sample seconds |
| --- | ---: | ---: |
| Setup including engineering build and checks, plus directed controls | 27.66 | 28 |
| Input schedules and pools | 0.97 | 42 |
| Artificial engineering stress | 0.92 | 0 |
| Search including durable commits | 45.46 | 1,940 |
| Screen and nomination | 6.07 | 259 |
| Confirmation, transfer, interventions and scalar checks | 9.18 | 98 |
| Archive commitment verification | 0.35 | 16 |
| Evidence reduction | 1.55 | 67 |
| Publication and shutdown allowance | Included in elapsed time through worker exit | 240 |

Search sustained **68,114 proposals/s** and 830,347 selection traces/s. Mean device activity was 88.6% across 22 search samples with 4.52 CPU cores. Search used 206.25 CPU seconds. Summed worker intervals included 149.70 seconds in GPU computation and breeding, 0.86 in blocking copies, 17.96 in genetic verification, 9.69 preparing windows and 4.92 packing evidence. The coordinator committed windows in 1.32 seconds. Worker intervals overlap. Track whole-run time and verified output in the measured job before selecting the next optimization.

The [projection](../tools/zero_write.py) scales window and sampled-bank phases by 42⅔ and endpoint checks by 256/24. It retains setup and 240 seconds of shutdown reserve. The typical total is 2,690 seconds. The conservative scenario multiplies window and sampled-bank time by 1.75 and endpoint time by four for 4,727 seconds. These are scenarios. All engineering islands supplied terminal checks, with no extra first-hit nominations in the 1,024-round timing run. Deeper lineages, more passing tasks, disk contention and a larger cache may change the rates.

| Resource | Measured or estimated | Limit |
| --- | --- | --- |
| Per-context live / reserved / peak reserved | 7,870,136 / 33,554,432 / 33,554,432 bytes | Aggregate below |
| Six-context upper bound, live / peak reserved / attributable | 45.0 MiB / 192 MiB / 3.19 GiB | 20 GiB attributable |
| Staging upper bound | 41.45 MiB | 256 MiB |
| Host process tree / cgroup peak | 1.50 / 1.37 GiB | 8 GiB |
| Compressed engineering database | 176,623,616 bytes | 32 GiB new evidence |
| Projected database / doubled plus 2 GiB scratch | 7.02 / 16.04 GiB | 32 GiB new evidence |

Allow at least **33 GiB free** before launch. The runner checks the projection and resource envelope, bounds in-flight batches and reserves disk headroom at runtime. The [laptop preset](results/checkpoint-23/laptop.json) completed one pair × 64 rounds, including scalar and CUDA tests, on the RTX 4060 Laptop GPU with the same toolkit and driver. Its search root `e25c55b2…` matched the desktop fixture.

## Verification record

The CPU build passed all 22 tests with `ctest --test-dir build -j 3 --output-on-failure`. The desktop also passed the original discovery CUDA fixture with the new binary. The following engineering commands have already been exercised. Retain the receipts.

| Check | Observed outcome |
| --- | --- |
| `python3 -B tools/discovery_zero.py launch --engineering --budget-seconds 600` | Detached success on the 4090. Adding `--machine laptop` also completed on the 4060. |
| `python3 -B tools/discovery_zero.py launch --pause-test --budget-seconds 600` | Safe exit after the first 128 island rounds. |
| `python3 -B tools/discovery_zero.py launch --pause-test --resume` | Charged 32 seconds, resumed with 568 seconds, completed all 49,152 island rounds. |
| `python3 -B tools/discovery_zero.py verify --engineering` and `verify --pause-test` | Identical search, nomination and study hashes. The complete reduced study matched byte for byte in canonical JSON. |
| Engineering `case`, `export` and `replay` | Island 0's terminal package reproduced the 1,024 edges, endpoint and probes. |

The [calibration reader](../tools/discovery_calibration.py) on main can regenerate the compact comparison on robot1-x with `python3 -B tools/discovery_calibration.py --zero-write NEW.json` from a separate up-to-date checkout. The pinned launch release predates that reporting-only addition.
