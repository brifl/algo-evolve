# Checkpoint 20 — Algorithm Discovery · Operator review

**Engineering ready. The scientific campaign has not started. No budget has been approved.** The decision is whether to authorize one 3,600-second campaign on robot1-x. The fixed sample is 64 pairs and 4,096 breeding rounds per island. Expect about **18–20 minutes** at the fixture rate. The conservative planning case takes **57 minutes including shutdown reserve**. It can take longer. The runner pauses and retains the full sample.

[Protocol](channel-memory-v1.md) · [Acceptance criteria](checkpoint-20-handoff.md) · [Calibration and hashes](results/checkpoint-20/engineering.json) · [Tested source 3030c9f](https://github.com/brifl/algo-evolve/commit/3030c9f3bca0b4b3d6ea2f6df3b110e68a8dac10)

## Operator commands

Use Ubuntu on robot1-x. Keep this staged checkout and the engineering receipt through verification. It contains the exact runner, VM and generator tested before handoff. Pulling into this directory would change the revision. The launcher requires a clean tree, the engineering binary and image, at least 33 GiB free on the run filesystem and an explicit budget.

After approving an hour, launch once. Docker runs detached. The command prints the container and attempt directory. The shell can close.

```sh
cd ~/algo-evolve-cp20-JkQunsQK/release && python3 -B tools/discovery.py launch --budget-seconds 3600
```

The campaign form passed host preflight with `--check`. An isolated dry run checked the exact command, time cap, image and binary with Docker startup disabled. The same detached launcher, worker, VM, publication and recovery paths ran with `--engineering` and `--pause-test`. Only the operator should run the command above.

From that directory use the following commands as needed.

| Action | Command |
| --- | --- |
| Check progress and current phase ETA | `python3 -B tools/discovery.py status` |
| Resume using only the balance | `python3 -B tools/discovery.py launch --resume` |
| Read the verified brief | `python3 -B tools/discovery.py read` |
| Rebuild and verify from local evidence | `python3 -B tools/discovery.py verify` |
| Inspect one island's catalog | `python3 -B tools/discovery.py case 0` |
| Export its terminal champion | `python3 -B tools/discovery.py export 0 champion ~/channel-0.json` |
| Replay an export on the scalar VM from a built checkout | `python3 -B tools/discovery.py replay ~/channel-0.json --exe build/algo-evolve` |

An island index is twice the pair ID plus zero for Progressive or one for Mixed. Export accepts `chain`, `A`, `AB`, `ABC` or `champion` when present. Pick a new path for each export. A package includes the program and definitions, founder, full slot path, edit receipts, assessment cases, costs and witness evidence. To replay on robot1-x without a separate build, copy the archived engine into a temporary executable file.

```sh
engine=$(mktemp) && install -m 755 ~/algo-evolve-runs/cp20-desktop-campaign/data/engine "$engine" && python3 -B tools/discovery.py replay ~/channel-0.json --exe "$engine"
```

Progress counts **island rounds** during search. Each adds 63 proposals and 768 traces. The phase ETA resets on entering a new phase. Use `durable_rounds`, `proposals` and `traces` for the work completed. During assessment the progress axis is islands. Require a valid receipt and successful `verify` after container exit. If paused, read the remaining allowance first. Only with additional approval, use `launch --resume --extend-seconds N` with the authorized increment in seconds. The recipe budget remains null. Do not delete the previous container before resumption.

Local evidence lives under `~/algo-evolve-runs/cp20-desktop-campaign`. On return use the staged checkout for the commands above. Keep raw data local.

## Engineering measurements

On robot1-x the i7-13700 and RTX 4090 ran the pinned CUDA 13.5.79 build under driver 621.47. Docker image `sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b` supplied the build. The [receipt extract](results/checkpoint-20/engineering.json) records the binary and test identities. All calibration used engineering keys, with four pairs at full depth. The population width, window length and task arithmetic matched the proposed run. No engineering outcomes were used to choose the tasks or budget.

| Phase | Wall seconds | Measurement |
| --- | ---: | --- |
| Startup, build and tests | 23.27 | Cold engineering invocation. The campaign reuses the tested binary. |
| Resolve schedules and assessment | 4.14 | Includes overlap rejection and schedule commitments |
| Search and transactional writes | 55.94 | 32,768 island rounds, 2,064,384 proposals, 25,165,824 traces |
| Screen | 3.90 | 33,280 sampled slots, 19,404 distinct materials |
| Confirmation, transfer, path checks and controls | 1.45 | Includes 40,128 replayed edges |
| Verify and reduce | 1.07 | Checks ordered commitments and rebuilds tables offline |
| Launch through worker exit | 90.70 | Includes calibration, control parity and publication overhead |

Search sustained **36,905 proposals/s**, **449,890 traces/s** and 586 island rounds/s. Within 55.94 seconds of search, GPU computation and breeding took 23.24 s, blocking copies 0.69 s, host regeneration and bank verification 10.43 s, input preparation 5.44 s and commits 3.67 s. These are nested measurements. The verification interval also includes serialization of receipts. The container used 56.18 CPU seconds during search. The data identify the largest measured operation. They do not establish which kernel or VM instruction dominates.

**For Checkpoint 21 — Engineering and Optimization**, profile the training and breeding kernels separately at the same depth and width. Also measure window serialization and verification against that baseline. Keep all logical receipts and use proposals per verified second as the criterion. The 4090 had ample memory, and blocking copies accounted for only about 1% of search. Enlarging the scientific sample or adding dummy work for utilization would change the experiment.

Across all 256 training windows and the stress window, live payload stayed at 7.51 MiB and both reserved and peak reserved GPU memory stayed at 32 MiB. The estimated peak was 544 MiB including context allowance against the 20 GiB ceiling. Both program banks, trial lanes, scratch and receipts are in the layout. The 6.91 MiB peak request traffic stayed within the 256 MiB staging limit. The workload falls far below the 90–100% full-load VRAM target. The sampled process tree peaked at 1.48 GiB and the cgroup at 1.37 GiB. The store used 109.9 MiB. Linear projection gives about 1.72 GiB for the full database. Compression and verdict reuse will vary.

### Runtime estimate

Multiply the five variable phases by 16 and retain the measured setup cost once to get 1,087 seconds. Four more minutes of budget are reserved for stopping. Full-depth engineering inputs covered all epoch transitions. The fixture cannot predict how many programs on independent starts will survive assessment or run to a fuel limit.

For a deliberately slower case the mixed 64-row, looping and faulting fixture took 0.567 s per eight-island window. Applying that to all 4,096 window requests gives 2,321 s. Allow 146 s for preparation and writes, 119 s for screening at the all-pass control rate, another 128 s for cache and screen overhead, 240 s for confirmation, transfer and scalar checks, 168 s for schedules and reduction, 60 s for setup and 240 s of reserve. This totals about 3,422 s. Those allowances are planning assumptions. Sparse and dense fixtures took 0.029 and 0.114 s for 512 candidates respectively. Larger programs or slower storage could take longer.

### What passed

- `ctest --test-dir build --output-on-failure -j 3` passed all 20 reference checks. In Docker on the RTX 4060 laptop with driver 621.47 and CUDA 13.5.79, `ctest --test-dir /build --output-on-failure -R "cuda|discovery_reference"` passed all 20 selected checks. Laptop image `sha256:d4d41f53b7cf00b37b34bc4ee2253a21eaa252f3bf45bed78cc64ac13e97b2f2`.
- [Discovery fixtures](../tests/test_discovery.py) compared unsegmented and segmented CPU/CUDA windows, including 15→16, 1,023→1,024, 2,047→2,048, 3,071→3,072 and 4,095→4,096. Reference and both GPUs produced `f117eae86a85b50c3d0e6fb803a5d62f0d5421b15d3ef244a61cc61e35ba451c` on the short restart test. The [additional positive fixture](https://github.com/brifl/algo-evolve/commit/e5a408c3f84db0a37d3f87b0f0dae000f028b46b) exercised two recorded edits, sampled A then AB, 24 intervention forks and one shared origin on both GPUs. Its constructed programs are test-only.
- `launch --engineering`, `read --engineering`, `case --engineering 0`, `export --engineering 0 champion` with an output file, scalar replay and `verify --engineering` passed. The terminal export replayed all 4,096 edges. The detached `launch --pause-test` paused after 128 island rounds. The next `launch --resume --pause-test` debited 29 of 900 seconds, completed, passed `verify --pause-test` and refused a second resume. The two full-depth fixtures matched on search, nominations and study digest `9d0351c15542a8fc471866dffa4f6c6f23c0df4c1ec00581a8b4c8ec1a4d06a1`. No partial result was published.
- In the staged checkout, the [receipt reader](../tools/discovery_calibration.py) command `python3 -B tools/discovery_calibration.py ~/cp20-calibration.json` extracts the compact comparison from the two engineering receipts without rerunning the VM.

## Frozen execution rules

The [design](channel-memory-v1.md), [recipe](../configs/discovery/channel-memory-v1.json) and [directed vectors](fixtures/channel-memory-v1.json) remain unchanged. The operator supplies the time allowance on the command line. The receipt binds it to the revision and image. The study digest excludes hardware timing and restart count.

- [Panels](../tools/channel_memory.py) use the prescribed task identities. Within a 16-round window the schedule commitment hashes each trace in order as little-endian wallet (16 bits), price (8 bits) and unpriced requests (8-bit operation, 8-bit channel, 16-bit payload). The raw last-write oracle determines labels. Both generators check the read answers. The preflight builds a set of full unpriced histories and rejects any assessment collision, including a history with a different price or wallet. It retries the entire conflicting bundle on the same stream. Each assessment is frozen before the first training score.
- Assessment draws use domain 6, replicate 100 through 103 in screen, confirmation, transfer, diagnostic order, generation `6 × task + cell` and bundle ordinal from zero. Diagnostics use the confirmation seed at replicate 103. The engineering fixture substitutes seed 200001 throughout. A and B cycle channels from offset eight times the cell and alternate the reread on successive cycles. Confirmation swaps x and y. For C confirmation each cell takes one of the six unordered pairs in lexicographic order, with both orientations and both payload assignments per combination. For other C panels choose consecutive ordered distinct pairs from offset eight times the cell. The report lists tested and uncovered transfer pairs. The first trace per screen task supplies the descriptive response and stop probe.
- [Continuation](../src/discovery.inc) uses the unchanged lab founders, policy P, four contestants, FF and absolute generations. Physical width is eight islands on the desktop and two on the laptop. Each window scores 16 rounds and breeds 16 times. In each round a separate host check derives ranks from the trial ledger, regenerates priorities and births and checks receipts. It compares every row of the resulting live bank with the GPU before committing. The unscored bank at 4,096 supplies the terminal sample.
- [SQLite](../tools/discovery_store.py) commits compressed binary turns, trial ledgers, ancestry, counters, positions and bank hashes together. The rolling restart pair supplements immutable 64-birth anchors. Read-only verification checks the ordered prefix, all anchors, cache bytes, verdicts and seals and derives the nominations and tables without invoking the VM. Keep the entire local directory including snapshots, SQLite journals, binary, source and all attempts. Never copy a live database in isolation.
- [Assessment](../tools/discovery_eval.py) begins after search closes. Each task rejects independently at the first failing 16-case block. A passing flag requires all 48 or 192 cases. A failure stores its index, status, completed frames, response-validity mask, four responses, work and bill. The nomination seal includes the search digest, exact slot paths and claims for all islands. No failed witness is replaced. The [reducer](../tools/discovery_lineage.py) reports the gain on the same sampled ancestry, the two schedules and the independent pair count. A prefix is the number of consecutive tasks passed starting at A. Masks use A = 1, B = 2, C = 4.
- The two witnesses use the last task of each claimed prefix. Diagnostics change only the first written payload. They use price 64, wallet 5,120 and zero-based read frames 2 for A, 3 for the second consecutive read in B and 5 for the untouched channel in C. Both original traces must pass. A zeroed private memory must lose the answer and swapped memory must deliver the donor answer normally in both directions. Frame charges and stops remain visible. Only private words move. The purchase mask and wallet stay with the recipient.
- The result covers **sampled** retention. Two independent pair IDs with confirmed buildup, executable replay and clean interventions are required for the campaign milestone. Training perfection, an engineering example, a direct leap or two arms of one pair cannot establish that milestone. A completed campaign can be a valid null result.

## Capacity and recovery limits

The desktop reserves 32 GiB of evidence capacity and requires another 1 GiB free at preflight. The 5.52 GiB of uncompressed turns and ledgers dominate the fixed record. The maximum canonical program is 1,060 bytes. All 532,480 sampled slots plus two rolling banks per island take under 1.1 GiB even as uncompressed hex with delimiters. Allow 5 GiB for cache rows and their indices, 3 GiB for SQLite page overhead, logs, schedules, progress, binary and journals, and 2 GiB for exports. The working directory has a separate 1 GiB stop margin. Keep operator exports outside the run. The largest local job uses one active GPU VM at a time under Docker's 8 GiB host limit. Laptop limits are 4 GiB host, 4 GiB GPU and 8 GiB disk.

The watchdog reserves four minutes for a safe stop. No sample is shortened. A pause with less than five minutes left requires an explicit extension to resume. Previous time is charged through Docker's exit timestamp rounded up, excluding time waiting for the operator. A hard kill can leave the last incomplete transaction for SQLite recovery. After an unexpected exit, inspect only the last lines of `worker.log`, `status.json` and the Docker exit code. A stale progress pulse and an exited container are different conditions. Preserve the original attempt. A changed checkout, binary, device, protocol, broken prefix or completed receipt prevents continuation.
