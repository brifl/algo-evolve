# Checkpoint 11 operator run

The [protocol](opportunity-v1.md) and [256-block manifest](../configs/opportunity-v1.json) are frozen at [5702dc3](https://github.com/brifl/algo-evolve/commit/5702dc3e0c8770c4e2687853c1895b985d9f0e0b). Leave the robot1-x checkout on that commit. The release embeds its source revision. The operator command pins the image and the binary measured on that revision.

## Completed run on robot1-x

Container `ae-cp11-acb242709557` exited zero. All 22 tests passed. Source, 110 input hashes, image, release binary and manifest matched the freeze. Keep the pinned checkout, raw evidence and original outputs on robot1-x. The [review](checkpoint-11-review.md) and [independent checks](first-touch-probe.md) are complete. Do not relaunch.

| Measured on the RTX 4090 | Result |
| --- | --- |
| Environment | Ubuntu WSL, driver 621.47, nvcc 13.5.79, g++ 13.3.0, width 24, slice 64 |
| Container lifetime | 2026-12-16 03:34:07–03:37:48 UTC, 221.37 s including original summary |
| Through worker exit | 204.47 s including 49.49 s setup, 28,396 proposals/s |
| Selection | 115.78 s including host checks and writes, 50,146 proposals/s |
| Selection work | 6,443,893,741 primitives, 12,788,145,326 credits, 67,825,888 of 75,497,472 traces completed normally |
| Challenges, reversions, controls and replays | 1,595,136 traces, 144,348,457 primitives and 277,756,941 credits |
| Steady selection payload and arena | 22,224,248 and 22,432,000 bytes in all 256 batches, including both banks, temporary and checkpoint records |
| GPU reserved and peak reserved | 32 MiB each, estimated peak 544 MiB with context allowance against 20 GiB |
| Cgroup peak and worker RSS through worker exit | 1,467,899,904 and 471,470,080 bytes against 8 GiB |
| Raw archive | 296,089,631 bytes against 7 GiB |

The [measured timers](results/checkpoint-11/experiment.json) include 26.16 s of CUDA computation and breeding, 3.51 s of blocking copies, 2.18 s parsing selection requests, 45.64 s reconstructing and encoding receipts, and 10.16 s writing selection and challenge evidence. Worker verification took 15.80 s. Intervals overlap the phase totals. The allocation stayed far below the preset VRAM ceiling.

## Recorded launch (already consumed)

```sh
cd ~/algo-evolve-cp11-TPqnpFhB/source && python3 -B tools/checkpoint11.py launch --machine desktop --mode experiment --seconds 3600 --revision 5702dc3e0c8770c4e2687853c1895b985d9f0e0b --image-id sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b --binary-sha256 baa9f18b65869ddc180354062f2075ec030f6a4e064218d9c902aa73f2b187c3 --out "$HOME/algo-evolve-cp11-TPqnpFhB/experiment"
```

The launcher used a fresh destination and an isolated read-only checkout. The detached job had a one-hour hard limit. It built, tested and checked the binary before using measured streams. All 256 selection archives preceded the seal. The seal hash matched the challenge manifest, and the evaluator controls preceded the first challenge batch. The raw archive remains in `experiment/evidence/raw`.

The 256 blocks contain 6,144 populations, 6,291,456 scored slots, 5,806,080 proposals and 75,497,472 selection traces. The checked selection work ceiling is 115,964,116,992 primitives. The additional ceiling covers 4,718,848 traces and 19,328,401,408 primitives. The evidence allowance is 7 GiB plus a separate GiB free. Spare time cannot fund extra trials.

## Verify offline

Start with `experiment/evidence/summary.md`, `status.json` and the container exit code. Preserve original digests before rebuilding. This command reads the sealed archive and runs no simulation.

```sh
cd ~/algo-evolve-cp11-TPqnpFhB/experiment/evidence &&
sha256sum -c summary.sha256 &&
digest=$(sha256sum summary.sha256) &&
python3 -B ../source/tools/checkpoint11.py summarize . &&
sha256sum -c summary.sha256 &&
echo "$digest" | sha256sum -c -
```

Inspect `report.json` and the compact per-block outcomes in `raw/counts.gz`. Per-population counts are ordered primary, T, direct hits and other changed arrivals. For specific hits or successful choices follow parent indices backward through `raw/selection-NNN.gz`. The corresponding challenge file lists final then first if present in manifest order. Replays follow passing entries in the same order. Inspect the prior program and its outputs before attributing a mechanism. Retain the full archive locally. Report incomplete work as such.

The [five checksums](results/checkpoint-11/summary.sha256) passed before and after regeneration. The digest list hashed to `68d2ef85b6c957543ce55db058f574b01d4923234ed693c8529ca5e9a70f0a0c`. All five files and the digest list matched the original copies in `~/algo-evolve-cp11-TPqnpFhB/return-eBY5yyEM` byte for byte.

The [read-only audit](../tools/checkpoint11_review.py) independently followed parent links without the device marks, recomputed the paired effect and bootstrap, rebuilt the challenge answers and reconstructed the passing lineage. To reproduce its four compact files from an updated checkout, pipe the script into the pinned environment. Run from Bash in the updated repository with SSH access to robot1-x. The audit uses a fresh output directory outside the archive.

```sh
{
  echo 'set -e'
  echo 'cd ~/algo-evolve-cp11-TPqnpFhB/experiment/evidence'
  echo 'out=$(mktemp -d ../../review-XXXXXXXX)'
  echo "PYTHONPATH=../source/tools python3 -B - . \"\$out\" <<'CODE'"
  cat tools/checkpoint11_review.py
  echo
  echo CODE
  echo 'sha256sum "$out"/*'
} | ssh -T robot1-x
sha256sum docs/results/checkpoint-11/{audit.json,blocks.csv,diagnostics.json,experiment.json}
```

## Engineering evidence

The [implementation](https://github.com/brifl/algo-evolve/commit/0f6ee2fc62ab8a421cce453f66bd5c6b795c2bb7) passed `ctest --test-dir /tmp/build --output-on-failure` on the RTX 4060 laptop. All 22 tests passed again in the detached runs. [Directed tests](../tests/test_opportunity.py) check the 127, 1 and 64 wins per 4,096 ordered pairs, scripted marked and unmarked arrivals, copies, failed edits, extinction, two simultaneous hits and corrupt checkpoints. The stopped estimate equals 60/81 by enumeration. A fresh process restored generation eight at width one and slice three after width two and slice seven, matching uninterrupted execution. Eligible sites reproduced the [four proposal weights](repair-access.md).

The [laptop](results/checkpoint-11/laptop.json) and [desktop](results/checkpoint-11/desktop.json) detached smokes used engineering seed 110001 and challenge seed 110002. Width one and width 24 produced identical compressed histories, challenge trials, controls and analysis. The block seal was `39a8b2bdb8a32c41e0a82592726d35cff5d7915b52a463501063766377cea859`. Reference execution at slice seven matched all 24 histories and slice three matched choices, reversions and both evaluator controls. Both known repairs passed all required cases and failed the separate deletion and second-key tests.

[Desktop calibration](results/checkpoint-11/calibration.json) on robot1-x used the RTX 4090, driver 621.47, nvcc 13.5.79, g++ 13.3.0 and slice 64. Six blocks exercised all 144 populations with neutral identity. The 136,080 proposals and 1,769,472 selection traces cost 152,281,477 primitives. A full 110,848 challenge traces including padding and controls cost 10,806,118 primitives. Selection took 2.830 s including audit and evidence, about 48,079 proposals/s. Through worker exit including the 48.67 s setup, the interval was 53.10 s or 2,563 proposals/s. The separate offline rebuild is outside that interval.

- GPU compute and breeding took 0.624 s and blocking copies took 0.065 s. Selection request parsing took 0.055 s. Host reconstruction and receipt encoding took 1.078 s. Selection and challenge evidence writes took 0.267 s. Worker verification took 0.403 s. These timers overlap the phase totals.
- Peak live payload including both fixed-capacity banks, temporary state and receipt storage was 22,224,248 bytes. The arena requested 22,432,000 bytes. Reserved and peak reserved were 32 MiB. With context allowance the estimate was 544 MiB against 20 GiB. Measured context delta was 384 MiB. The largest combined upload and download was 7,097,472 bytes.
- The cgroup peaked at 1,779,060,736 bytes through worker exit against 8 GiB. Worker RSS peaked at 471,588,864 bytes. Raw calibration occupied 7,189,126 bytes. The matched workload is small relative to the VRAM ceiling.
- The projection includes worst-case challenges, cap-scaled compute, two verifications, margin, setup and 180 s reserve. The estimates for 256, 128 and 64 blocks were 1,237, 756 and 515 seconds. All three fit the 2,700-second admission threshold. The largest is frozen.

Both clean builds at the freeze revision produced the binary pinned above. The second detached desktop smoke ran with that binary pin and the full hour limit, exited zero and reproduced the four engineering archives byte for byte. Offline regeneration preserved all five summary checksums on the laptop, calibration and both desktop smokes. The second desktop digest list hashed to `7eeff36f742f4d14ba5d4199c3656db99e82777d1c248957ba606a2cfe69bf35`.
