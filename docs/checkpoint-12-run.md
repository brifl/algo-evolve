# Checkpoint 12 operator run

The [memory-cost protocol](memory-cost-v1.md) and [512-block manifest](../configs/memory-cost-v1.json) are frozen at [aaaf070](https://github.com/brifl/algo-evolve/commit/aaaf07009bf57b3f56a0a8e466445c5d9a858bf7). **Completed and verified. Do not relaunch.** See the [review and recommendation](checkpoint-12-review.md). Leave the robot1-x checkout on this revision. The release embeds its commit.

## Completed run on robot1-x

Container `ae-cp12-45058b5b3421` exited zero. The clean source, 118 input hashes, binary, image, manifest and freeze digest matched the pins below. The worker log recorded all 24 tests passing. Raw evidence stays on robot1-x under `~/algo-evolve-cp12-R4aCSyj4/experiment/evidence/raw`.

| Measured interval or quantity | Result |
| --- | --- |
| Hardware and build | RTX 4090, driver 621.47, nvcc 13.5.79, g++ 13.3.0, width 24, slice 64 |
| Container including original summary | 2026-12-16 08:08:16–08:18:46 UTC, 629.90 s, 18,435 proposals/s |
| Through worker exit including 65.12 s setup | 541.96 s, 21,426 proposals/s |
| Selection including reconstruction and writes | 285.58 s, 40,662 proposals/s |
| Selection cost | 14,331,176,006 primitives and 17,798,747,375 first-touch credits, 32,129,923,381 credits total |
| Selection completions | 144,522,990 of 150,994,944 traces |
| Parent comparisons, challenges, controls and replays | 101.34 s, 6,302,532 traces, 636,137,033 primitives, 1,413,873,632 credits |
| Worker verification | 85.90 s |
| Steady live GPU payload and arena in all 512 selection batches | 23,603,960 and 23,808,256 bytes including both banks, ledger, temporary state and checkpoints |
| Reserved and peak reserved | 32 MiB each, 384 MiB measured context delta, 544 MiB estimated peak with allowance |
| Host peak and worker RSS through worker exit | 1,755,701,248 and 475,779,072 bytes against 8 GiB |
| Raw evidence | 752,854,611 bytes against 17 GiB |

The workload stayed far below the 18–20 GiB full-load target. [Measured timers](results/checkpoint-12/experiment.json) include 52.07 s CUDA compute and breeding, 19.86 s blocking copies, 4.41 s parsing selection requests, 100.80 s reconstructing receipts and 28.54 s writing selection and challenge records. These overlap the phase totals.

## Recorded launch (already consumed)

```sh
cd ~/algo-evolve-cp12-R4aCSyj4/source && python3 -B tools/checkpoint12.py launch --machine desktop --mode experiment --seconds 3600 --revision aaaf07009bf57b3f56a0a8e466445c5d9a858bf7 --image-id sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b --binary-sha256 33378cd21dfe9f95c40f75ef2113e77d8cb1c3e119e227a8fb67073de508fc70 --out "$HOME/algo-evolve-cp12-R4aCSyj4/experiment"
```

The detached job used an isolated read-only checkout, a one-hour hard limit and a 180-second reserve. The output directory is occupied.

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

## Offline verification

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

All [five checksums](results/checkpoint-12/summary.sha256) passed before and after regeneration. The files and digest list matched the copies in `~/algo-evolve-cp12-R4aCSyj4/return-AgViG5iN` byte for byte. The list hashes to `2911f79afba23bf55a3045a97fff4a11e02995aff2d95bc810a195223952d4bc`. The original raw inventory hashes to `5c535dacb8037af713cd1dbc5c5ba976bfb45c2fb38221f8452f01f997bf0659`.

The [archive audit](../tools/checkpoint12_review.py) verified file order and all 512 commitments. The selection files preceded the seal, the challenge manifest bound it and the controls preceded the challenge batches. It independently followed parent links, reconciled all three masks, repeated all nine paired estimates with 4,096 whole-block resamples on seed 120099 and checked both paths in every block. It rebuilt challenge answers from ports and checked all 12,314 choices, last distinct parents, first service gains and recorded interventions. The five compact outputs matched their copies in `~/algo-evolve-cp12-R4aCSyj4/review-TFo19yND`.

To reproduce those outputs from the updated repository, run the following in Bash with SSH access to robot1-x. It reads the pinned tools and archive and writes a new review directory outside the evidence.

```sh
{
  echo 'set -e'
  echo 'cd ~/algo-evolve-cp12-R4aCSyj4/experiment/evidence'
  echo 'out=$(mktemp -d ../../review-XXXXXXXX)'
  echo 'echo "$out"'
  echo "PYTHONPATH=../source/tools python3 -B - . \"\$out\" <<'CODE'"
  cat tools/checkpoint12_review.py
  echo
  echo CODE
  echo 'sha256sum "$out"/*'
} | ssh -T -o BatchMode=yes robot1-x
sha256sum docs/results/checkpoint-12/{audit.json,blocks.csv,experiment.json,generations.csv,reader-229.json}
```
