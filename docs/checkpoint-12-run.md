# Checkpoint 12 operator run

The [memory-cost protocol](memory-cost-v1.md) and [512-block manifest](../configs/memory-cost-v1.json) are frozen at [aaaf070](https://github.com/brifl/algo-evolve/commit/aaaf07009bf57b3f56a0a8e466445c5d9a858bf7). At handoff only engineering jobs have run. Leave the robot1-x checkout on this revision. The release embeds its commit.

## Run once on robot1-x

Sign in to Windows, start Docker Desktop and run this in the usual Ubuntu WSL shell. Keep the machine awake and Docker running. The temporary Docker Desktop instance used for engineering has been stopped.

```sh
cd ~/algo-evolve-cp12-R4aCSyj4/source && python3 -B tools/checkpoint12.py launch --machine desktop --mode experiment --seconds 3600 --revision aaaf07009bf57b3f56a0a8e466445c5d9a858bf7 --image-id sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b --binary-sha256 33378cd21dfe9f95c40f75ef2113e77d8cb1c3e119e227a8fb67073de508fc70 --out "$HOME/algo-evolve-cp12-R4aCSyj4/experiment"
```

Expect `Started ae-cp12-45058b5b3421`, a summary path and a wait command. The container detaches. It builds from an isolated read-only checkout, runs the tests and checks the executable pin before selection. The supervisor reserves 180 seconds inside the one-hour limit. A successful job exits zero and writes `experiment/evidence/summary.md` with 512 complete matched blocks. Preserve partial evidence on any failure. Do not retry or resize.

## Admission and limits

[Calibration](results/checkpoint-12/calibration.json) used the [implementation commit](https://github.com/brifl/algo-evolve/commit/ac0447c7729f52e64ec2c0f025463b328613674f) on the RTX 4090, driver 621.47, nvcc 13.5.79, g++ 13.3.0, selection width 24 and slice 64. The image ID is pinned in the launch command. Six engineering blocks on seed 120001 filled all challenge and ancestor slots.

| Calibration interval or quantity | Measurement |
| --- | --- |
| Worker through exit, including 56.79 s setup | 63.94 s, 2,128 proposals/s |
| Selection including reconstruction and writes | 3.358 s, about 40,520 proposals/s |
| Selection work | 136,080 proposals, 1,769,472 traces, 167,312,974 primitives |
| Challenges and parent comparisons | 2.736 s, 273,984 traces, 27,381,676 primitives |
| Worker verification | 0.915 s |
| GPU live payload and arena request at full width | 23,603,960 and 23,808,256 bytes including both banks, ledger and temporary and checkpoint records |
| GPU reserved and peak reserved | 32 MiB each, estimated 544 MiB with context allowance against 20 GiB |
| Context delta and maximum upload plus download per batch | 384 MiB and 8,302,080 bytes |
| Cgroup peak and worker RSS through exit | 1,786,978,304 and 475,922,432 bytes against 8 GiB |
| Raw calibration evidence | 9,236,319 bytes |

Overlapping timers include 0.594 s GPU compute and breeding, 0.174 s blocking copies, 0.054 s parsing selection requests, 1.160 s reconstructing and encoding receipts, and 0.416 s writing selection and challenge files. Offline regeneration is outside the worker interval.

The [projection](../configs/memory-cost-v1.json) uses the slowest block in each phase, two verifications, extra compute scaled to the work caps, 35% margin, setup and reserve. Estimates were **2,458 s for 512**, 1,371 s for 256 and 828 s for 128. The largest fits the 2,700 s admission limit. The estimate is conservative. Spare time cannot fund more trials.

- The freeze covers 12,288 populations, 12,582,912 scored slots, 11,612,160 proposals and 150,994,944 selection traces capped at 231,928,233,984 primitives.
- Allow up to 4,423,680 same-panel parent traces and 18,875,328 fresh traces including controls, reversions, replays and interventions. Their combined ceiling is 84,108,115,968 primitives. The 1,024 block snapshots and other raw files have 17 GiB plus a separate GiB free.
- The 118 inputs hash to `d75d45a08b431ed59e7bd0e29c86b1afb2edcc82fe642a061647a354a09ae614`. The freeze file hashes to `33027294245def598a0d6fc4baf8562001242d8c54550413e4156a153f2cbd4b`.

## Engineering checks

All 24 tests passed with `ctest --test-dir /tmp/build --output-on-failure -j2` on the RTX 4060 laptop and in the detached builds. [Directed checks](../tests/test_memory_cost.py) reproduced six Checkpoint 11 FF history digests, retained the neutral checks in the existing suite and matched reference and CUDA receipts across all 24 populations. They exercised the expensive fault, zero weaker class, equal costs, opening elite switch, both diagnostic sums, mask continuity, changed widths and slices across generations 1 and 8, and rejection of a wrong schedule, altered ledger and broken seal. A separate native check deleted a library definition, changed main and restored it. The exact, main and family marks went from (0, 1, 1) to (0, 0, 1) and stayed there.

The [laptop smoke](results/checkpoint-12/laptop.json) at width one and [desktop smoke](results/checkpoint-12/desktop.json) at width 24 produced byte-identical compressed selection, challenge, control and count files. The [second desktop smoke](results/checkpoint-12/pinned.json) ran detached with the target image, executable pin and 3,600-second cap. Container `ae-cp12-9ca0c071caab` exited zero and reproduced those files. All three shared the block seal `a71d7292ea871dcc2a204af545aa32168119d79d977fa007b924d69ba31df3bc`. The two locked repairs and both block 132 controls passed all 96 original and 64 confirmation cases. The payload shortcut passed 84 and 48 respectively and failed both gates.

All five checksums survived offline regeneration on the laptop, calibration and both desktop smokes. The second desktop digest list hashed to `e47b7b2bd57c4ca58c57bde1ecb2b9e90de25799c827ece24f89e577fc043da9`. The experiment arguments passed freeze validation with the launch call intercepted. The destination was unused at handoff.

## Verify on return

Inspect the container status, `experiment/evidence/summary.md`, `status.json` and provenance first. Wait for completion before touching the summary. For a complete archive, preserve the original files and regenerate offline in the pinned environment.

```sh
cd ~/algo-evolve-cp12-R4aCSyj4/experiment/evidence &&
sha256sum -c summary.sha256 &&
original=$(mktemp -d ../../return-XXXXXXXX) &&
cp summary.sha256 report.json evidence.json summary.md status.json launch.json "$original/" &&
digest=$(sha256sum summary.sha256) &&
python3 -B ../source/tools/checkpoint12.py summarize . &&
sha256sum -c summary.sha256 &&
echo "$digest" | sha256sum -c -
```

Check the inventory, launch, input hashes, binary, freeze file, budgets and tests. Verify all 512 selection archives preceded `raw/seal.json`, the challenge manifest binds that seal and the controls preceded challenge batches. Compare the rebuilt outputs with the original files. Treat any divergence or missing block as incomplete.

Recompute the within-block SLT-only late minus early values from parent links. Check the 4,096 whole-block resamples and both diagnostic sums through WF and FW. Only a strictly positive lower 95% endpoint for D(FF) − D(WW) supports the primary hypothesis. Inspect opening switches, extinction, the three descent masks and actual versus comparison costs across starts. Use `report.json` and `raw/counts.gz` first. Follow specific choices back through `raw/selection-NNN.gz` and `raw/challenge-NNN.gz`. Check the first service gain, original and stricter gates, last distinct parent, slice-seven replay, intervention and common origins. Exclude supplied materials. Keep raw data on robot1-x.

## Resume prompt

> Pull main in brifl/algo-evolve. Follow AGENTS.md, docs/checkpoint-12-handoff.md and docs/checkpoint-12-run.md. I started the frozen Checkpoint 12 run on robot1-x. Check the container and ~/algo-evolve-cp12-R4aCSyj4/experiment/evidence first. Preserve the pinned checkout. Verify the archive and regenerate the summary offline. Audit the paired D(FF) − D(WW) contrast, both opening-only and later-only paths, ancestry, controls, passes, last-change reversions and interventions. Commit and push the compact review and one recommendation. Keep raw data local. Do not relaunch, resize, tune or open transfer. Stop for design review.
