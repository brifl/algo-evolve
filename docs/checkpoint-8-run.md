# Checkpoint 8 operator run

The [analysis plan](slot-priority-v1.md) and [16 ordered manifests](../configs/slot-priority-v1.json) are frozen at [054b3e4](https://github.com/brifl/algo-evolve/commit/054b3e48929ee800e22765d48b3d8e93a0d23e4b). The desktop checkout stays on that revision. Its executable embeds the Git revision, so the release binary is pinned from a separate desktop smoke after the calibration freeze.

## Run once in Ubuntu WSL on robot1-x

```sh
cd ~/algo-evolve-cp8-gnqpg1lK/source && python3 -B tools/checkpoint8.py launch --machine desktop --mode experiment --seconds 3600 --revision 054b3e48929ee800e22765d48b3d8e93a0d23e4b --image-id sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b --binary-sha256 55d34ee8109959a642215fef54f79986409488ad49877fa2ae21edebce5eb683 --out "$HOME/algo-evolve-cp8-gnqpg1lK/experiment"
```

The launcher checks the revision, inputs, image and calibration. It creates a read-only source checkout, starts a detached container and prints its name and summary path. The worker builds and tests the release and checks the binary hash before the comparison. It runs 64 matched pairs, seals all 128 winners and both same-bank choices, evaluates only the assigned winners and writes local summaries. The hour includes setup, analysis and shutdown with a 180-second reserve. No additional treatment can use spare time.

Leave the output in place. On failure keep the log, status and partial frontiers under `evidence/raw/run/BATCH/latest.json`. Report incomplete work without reopening transfer or launching a replacement.

## Verify on return

Read `~/algo-evolve-cp8-gnqpg1lK/experiment/evidence/summary.md` first. Preserve and check the four original digests. Regenerate from the sealed files in the pinned checkout.

```sh
cd ~/algo-evolve-cp8-gnqpg1lK/experiment/evidence &&
sha256sum -c summary.sha256 &&
digest=$(sha256sum summary.sha256) &&
python3 -B ../source/tools/checkpoint8.py summarize . &&
sha256sum -c summary.sha256 &&
echo "$digest" | sha256sum -c -
```

Check the exit status, image, executable, source, original inventory, launch and freeze. Recompute the contrasts and exact discordance from `blocks.csv`. Verify all matched banks, priority keys, inverses, draws, ancestry, alternate choices and the transfer seal. Use `raw/run/analysis.json.gz` for each cohort's counts, per-generation founder shares, survival and read paths. Inspect selected examples and misses with CPU replay using the recorded cases. Keep raw records on robot1-x. Commit the compact report and block table, include the strongest competing explanation and recommendations, push main and stop for design review.

## Engineering evidence

- FLEXO passed `ctest --test-dir /tmp/build --output-on-failure` (20/20). A clean [Checkpoint 7 build](https://github.com/brifl/algo-evolve/commit/2ad82dde25ded0e2a85e5d7d26778ce7d31d686a) produced the same complete D engineering history as the new CPU and CUDA selectors. Both arms matched uninterrupted reference histories after a fresh process changed width from 2 to 1 and slice from 7 to 3 across the load 1 to 2 transition. A second resume was identical. [Tests](../tests/test_priority.py) check fixed priority vectors, changed and reversed contests, mutations, path and priority corruption, missing and mismatched banks, shadow immutability, GET data flow, seals and sparse inference.
- [Calibration](results/checkpoint-8/calibration.json) used [590fef3](https://github.com/brifl/algo-evolve/commit/590fef380bec122ba927b52981c2233a5a044e22) on robot1-x, driver 621.47, nvcc 13.5.79 and g++ 13.3.0, width 8, slice 64, saving every two generations. The RTX 4090 processed 4,032 short-batch proposals in 4.42 s. Five long batches reproduced one analysis digest and 41,726,679 primitives each. Each took 5.20–5.33 s with median throughput 575 proposals/s including restart, dummy transfer and analysis. Median backend and protocol time was 1.709 s and analysis took 1.702 s, compared with 0.355 s GPU compute and 0.156 s copies.
- Peak live device payload was 5,318,060 bytes, arena 6,123,776 bytes and reserved memory 32 MiB. Estimated peak with context allowance was 544 MiB against 20 GiB. Measured context delta was 384 MiB. Largest upload plus download was 7,809,152 bytes. Worker RSS peaked at 467,562,496 bytes and cgroup peak through worker exit was 1,457,274,880 bytes against 8 GiB. Raw calibration used 18,420,680 bytes. Allow 1 GiB of evidence and another GiB free.
- Project 341.1 s from measured batches, 114.5 s for another verification and 148.7 s for extra GPU work at the cap. With 25% margin, 45.9 s setup and 180 s reserve the ceiling estimate is **982 s**, below 2,700 s. Retain exhaustive evidence.
- [Detached smoke](results/checkpoint-8/smoke.json) used seed 808, IDs 101–108 and dummy evaluation seed 908 in domain 2. FLEXO at width one and robot1-x at width eight matched both histories and the full analysis digest `5acbee4c730cdd311566696fd80f68d4d5caa5f19a14adeb20374044393726e7`. The 5,120 scored slots and dummy transfer consumed 4,715,209 primitives. All four outputs regenerated byte-for-byte on both hosts. CPU replay of 0P [101, 0, 3], case 12 reproduced eight frames. The program loaded word zero before overwriting it and delivered zero, illustrating why a data path alone gives no evidence of successful retrieval.
- On the frozen desktop revision a second clean build matched the executable pin and reproduced the entire engineering analysis under the one-hour envelope. The experiment arguments and freeze passed checks through the launch boundary. No seed-8 population or transfer case was run during preparation.
