# Checkpoint 14 operator run

**Completed and verified. Do not relaunch.** The [protocol](tournament-v1.md) and [2,560-pair manifest](../configs/tournament-v1.json) are pinned at [e01cbdf](https://github.com/brifl/algo-evolve/commit/e01cbdfa3a2bd2e51cc03b69ce87bbeffe182070). Keep the robot1-x source checkout there. See the [results and recommendation](checkpoint-14-review.md) and [measured time and scale limits](checkpoint-14-scale.md).

## Recorded operator command

Container `ae-cp14-cbe92d091433` exited zero on robot1-x in 393.27 s under the one-hour cap. The image, executable, clean source, input hashes, manifest and freeze digest matched the pins. All 27 tests passed. The destination is occupied.

```sh
cd ~/algo-evolve-cp14-QsJy1dcF/source && python3 -B tools/checkpoint14.py launch --machine desktop --mode experiment --seconds 3600 --revision e01cbdfa3a2bd2e51cc03b69ce87bbeffe182070 --image-id sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b --binary-sha256 ec226e123449792961515403624de22db8427637baad6abd8c82c963f114362a --out "$HOME/algo-evolve-cp14-QsJy1dcF/experiment"
```

## Why 2,560 pairs

[Calibration](results/checkpoint-14/calibration.json) used [309aa39](https://github.com/brifl/algo-evolve/commit/309aa39164193ccd8ce1f6adb33cca02ebf086e9) on robot1-x with the image pinned in the command, RTX 4090, driver 621.47, nvcc 13.5.79 and g++ 13.3.0. Container `ae-cp14-ff71d92773e2` ran from 19:32:33 to 19:33:58 UTC on December 16, 2026. Six batches of ten matched engineering pairs used width 20, slice 64 and every parent and fresh evaluation slot. The same 60 pairs repeated to length 5,120 supplied a full-size timing check for the analysis.

| Engineering interval or resource | Observed |
| --- | --- |
| Worker through exit, including 64.20 s setup | 82.83 s, 1,369 nonelite proposals/s |
| Selection including reconstruction and writes | 2.696 s, 113,400 proposals, 42,060 proposals/s |
| Selection costs | 1,474,560 traces, 140,360,876 primitives, 303,207,143 credits |
| Ancestors, controls, challenges, reversions, replays and interventions | 2.866 s, 228,480 traces, 22,772,631 primitives, 46,872,257 credits |
| Worker verification and full-size analysis | 1.492 s and 11.316 s |
| Live GPU payload and arena at width 20 | 19,675,256 and 19,845,376 bytes including both banks, scratch, receipts and checkpoint state |
| Steady and peak GPU reservation | 32 MiB each, estimated 544 MiB with allowance against 20 GiB |
| Context delta and largest combined transfer | 384 MiB and 7,030,400 bytes against 256 MiB staging for transfers |
| Host peak and worker RSS | 1,453,531,136 and 467,591,168 bytes against 8 GiB |
| Raw calibration files | 8,357,029 bytes |

The batch size leaves the device well below the 18–20 GiB full-load target. Overlapping timers include 0.647 s in GPU computation and breeding, 0.315 s in blocking copies, 1.013 s in host reconstruction and 0.441 s writing batch evidence.

The [frozen calculation](../configs/tournament-v1.json) uses the slowest selection and challenge batches, two slowest-batch verifications and two manifest builds. It adds another 1.908 s per batch by scaling observed GPU time to the primitive caps. The resulting 3.501 s per batch gets a 35% margin. Add 114 s for setup, 16 s for analysis and 180 s reserve.

| Matched pairs | Selection batches | Projected seconds | Admission below 2,700 s |
| ---: | ---: | ---: | --- |
| 5,120 | 512 | 2,730 | Exceeds limit by 30 s |
| 2,560 | 256 | 1,520 | Largest admitted |
| 1,280 | 128 | 915 | Smaller |

The freeze covers 5,120 populations, 5,242,880 scored slots, 4,838,400 proposals and 62,914,560 selection traces capped at 96,636,764,160 primitives. Reconstruction checks 4,915,200 edges and up to 153,600 changed path steps. The 1,843,200 parent and 7,865,280 fresh trace ceilings allow 35,047,342,080 additional primitives. Budget 512 batch snapshots and 9 GiB of raw evidence plus 1 GiB free.

## Engineering checks

The [tests](../tests/test_tournament.py) compare complete reference and CUDA receipts with reversed order, regrouped batches, width one and restarts after generations 1 and 8 with changed slices. The T2 engineering fixture matches both Checkpoint 12 archive hashes. Tests cover duplicates, priority and deferral, an extra winner, extinction, two direct insertions and a later correction. They reject wrong widths and keys, a changed extra slot or parent and a broken selection seal. All 27 tests passed with `ctest --test-dir /tmp/build --output-on-failure -j2` on the laptop and in the detached builds.

Exact test fixtures include no discordances, five and six unanimous discordances, 7 vs 3, and a balanced 5,120. Direct binomial sums checked 861 tables up to 40 discordances. A separate calculation resampled the 60 calibration pairs 4,096 times and reproduced both endpoints for the later opportunity difference. The two locked repairs and both block 132 controls passed 96 and 64. The payload control scored 84 and 48 and failed both gates.

The [laptop smoke](results/checkpoint-14/laptop.json) at width one and [desktop smoke](results/checkpoint-14/desktop.json) at width 20 produced byte-identical selection, challenge, control, count and seal files. The [pinned desktop smoke](results/checkpoint-14/pinned.json) repeated this with the exact executable and 3,600-second cap. Container `ae-cp14-a4b092bc7151` exited zero. All five summary checksums survived offline regeneration on a separate copy in `~/algo-evolve-cp14-QsJy1dcF/return-MUfB1tDK`. The checksum list hashes to `35992ded37639a6c5bd2bdbdb24fff107915ccfc2f2c67e7bfe510ec3caf460a`.

The 132 inputs hash to `d9b2baccd49fbdce2cbeb6b8650f689dd5a60cc3007e1d7eea4ac153e9150867`. The freeze file hashes to `1840feda22421cda3d8610b90e5f2f316b14d6b8a968c66044c798e0d6c0e5a8`. The experiment arguments passed freeze validation with the Docker launch intercepted. The destination was unused at handoff.

## Verify the completed archive

The raw evidence stays on robot1-x. Verify the original checksums and regenerate in a separate copy.

```sh
set -e
cd ~/algo-evolve-cp14-QsJy1dcF/experiment/evidence
test "$(docker inspect --format '{{.State.Status}} {{.State.ExitCode}}' ae-cp14-cbe92d091433)" = 'exited 0'
sha256sum -c summary.sha256
review=$(mktemp -d ../../return-XXXXXXXX)
echo "$review"
cp -a --reflink=auto . "$review/"
python3 -B ../source/tools/checkpoint14.py summarize "$review"
(cd "$review" && sha256sum -c summary.sha256)
cmp summary.sha256 "$review/summary.sha256"
```

All 2,560 pair seals and 512 batch files checked out. The last selection snapshot preceded the seal, followed by the bound challenge manifest, controls and the first challenge snapshot. The [original checksum list](results/checkpoint-14/summary.sha256) hashes to `a2ca0e999c440325155457ebafae35099963318620c5e782e1664a500c915d13`. The raw inventory hashes to `a88a65a48da8bee61fd685bf54896d2fd1fd1a38b8d735472714e7fd29fdda59`. Regeneration took 96.28 s on the separate WSL copy `~/algo-evolve-cp14-QsJy1dcF/return-MnMkbAZG`. All five files and the digest list matched byte for byte. This return check is outside the original elapsed time.

## Reproduce the independent checks

Use Bash in the updated repository with SSH access to robot1-x. Run the [review tools from ca8934b](https://github.com/brifl/algo-evolve/commit/ca8934b33cc9ff2efe35486aa82ebadf7bff570b) with the pinned modules from the experiment. The [archive reader](../tools/checkpoint14_review.py) checks the first two slots and all four recorded contestants on both banks, independently follows the three masks, reconstructs fresh answers from ports and checks all choice paths and same-panel gains. It repeats the exact tails, substitutes the interval endpoints back into the binomial and resamples both diagnostic paths with the frozen 4,096 whole-pair draws. The eight file hashes matched the outputs in `~/algo-evolve-cp14-QsJy1dcF/review-cg7U39m1/results`.

```sh
set -eo pipefail
{
  echo 'set -e'
  echo 'cd ~/algo-evolve-cp14-QsJy1dcF/experiment/evidence'
  echo 'out=$(mktemp -d ../../review-XXXXXXXX)/results'
  echo 'echo "$out"'
  echo "PYTHONPATH=../source/tools python3 -B - . \"\$out\" <<'CODE'"
  cat tools/checkpoint14_review.py
  echo
  echo CODE
  echo 'sha256sum "$out"/*'
} | ssh -T -o BatchMode=yes robot1-x
(cd docs/results/checkpoint-14 && sha256sum audit.json generations.csv losses.csv pairs.csv passes.csv programs.json routes.csv summary.sha256)
```

For [independent CPU replay](../tools/checkpoint14_replay.py), build the original source on Linux with g++ 13.3.0 and send that executable to a fresh directory. The following keeps the raw archive and its source unchanged.

```sh
set -e
work=$(mktemp -d ~/cp14-review-XXXXXXXX)
git clone -q --no-hardlinks --no-checkout "$PWD" "$work/source"
git -C "$work/source" checkout -q --detach e01cbdfa3a2bd2e51cc03b69ce87bbeffe182070
cpu="$work/cpu"
cmake -S "$work/source" -B "$cpu" -DALGO_EVOLVE_CUDA=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$cpu" --parallel 4
ctest --test-dir "$cpu" --output-on-failure -j2
set -eo pipefail
{
  echo 'set -e'
  echo 'cd ~/algo-evolve-cp14-QsJy1dcF/experiment/evidence'
  echo 'work=$(mktemp -d ../../replay-XXXXXXXX)'
  echo 'echo "$work"'
  echo "base64 -d <<'BIN' | tar xzf - -C \"\$work\""
  tar -C "$cpu" -czf - algo-evolve | base64
  echo BIN
  echo "PYTHONPATH=../source/tools python3 -B - \"\$work/algo-evolve\" raw <<'CODE'"
  cat tools/checkpoint14_replay.py
  echo
  echo CODE
  echo 'sha256sum -c summary.sha256'
} | ssh -T -o BatchMode=yes robot1-x
```

All 14 CPU tests passed. Binary SHA-256 `f9d649b7b6e44231dad5e1b98e2bf73b216fea1b03eaa1065f19be6c4eb08925` ran under `~/algo-evolve-cp14-QsJy1dcF/replay-Nll7jJhk`. Applying saved edits without breeding checked 4,915,200 edges, 63,869 saved material comparisons and 301,337 eligible proposals across 26,290 distinct programs. The reference VM at slice seven matched the 2,064,192 archived fresh trials, including outputs, completion, work and bills, plus the 639,852 parent traces at the stored rank and aggregate cost level. All five checksums still passed. No new population, challenge panel or transfer was opened.
