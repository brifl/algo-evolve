# Checkpoint 7 operator run

The [four-arm design](pressure-v1.md) and [16 cohort manifests](../configs/pressure-v1.json) were frozen at [2ad82dd](https://github.com/brifl/algo-evolve/commit/2ad82dde25ded0e2a85e5d7d26778ce7d31d686a). The [completed experiment](checkpoint-7-review.md) passed verification. Keep the original launch and transfer bank closed.

## Recorded launch on robot1-x

The operator ran this command in Ubuntu WSL on the PC. The output directory is occupied and the source checkout remains pinned.

```sh
cd ~/algo-evolve-cp7-tQSVGIGT/source && python3 -B tools/checkpoint7.py launch --machine desktop --mode experiment --seconds 3600 --revision 2ad82dde25ded0e2a85e5d7d26778ce7d31d686a --image-id sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b --out "$HOME/algo-evolve-cp7-tQSVGIGT/experiment"
```

The launcher verifies the revision, image, inputs and calibration, clones the pinned source and mounts it read-only. It prints the container name, summary location and an optional wait command. The detached run includes the build, tests, all 32 matched blocks, final evaluation, automatic summaries and shutdown within 3,600 seconds. The supervisor reserves 180 seconds for reporting and shutdown. No unused budget buys further evaluations.

On a failure, preserve the directory and read `evidence/worker.log`, `status.json` and any `raw/run/BATCH/latest.json` files. Each batch commits a frontier every two generations. Never treat a partial comparison as a null result or launch a replacement to change an outcome.

## Verify the completed run

Read `~/algo-evolve-cp7-tQSVGIGT/experiment/evidence/summary.md` first. The four digested outputs are the Markdown overview, compact JSON, paired block table and example ancestry. Save the original digests before regeneration. This check runs entirely offline with the pinned Python code.

```sh
cd ~/algo-evolve-cp7-tQSVGIGT/experiment/evidence &&
sha256sum -c summary.sha256 &&
digest=$(sha256sum summary.sha256) &&
python3 -B ../source/tools/checkpoint7.py summarize . &&
sha256sum -c summary.sha256 &&
echo "$digest" | sha256sum -c -
```

Check the Docker exit status, image ID, Git revision, binary, `launch.json`, `raw/identity.json`, `raw/inputs.json` and raw inventory against the freeze and original hashes. Compare all four final banks in `raw/run/winners.json` to the history and the seal in `raw/run/transfer/index.json`. Recompute the block estimates from `blocks.csv`. Review all 32 outcomes per arm, retaining missed and ambiguous searches. The local `raw/run/analysis.json.gz` contains generation histograms, first hits, origin descendants, losses and transfer results. Use the full records only for specific questions. Never regenerate transfer inputs for tuning.

The following Bash example replays the reported program on the CPU from the stopped container. Compare case 12 with 14 for the value swap. The program hash, work, charges, delivery and stop must match the archived trial.

```sh
cd ~/algo-evolve-cp7-tQSVGIGT/experiment
cid=$(python3 -c 'import json; print(json.load(open("evidence/launch.json"))["container"])')
image=$(python3 -c 'import json; print(json.load(open("evidence/launch.json"))["image_id"])')
docker cp "$cid:/tmp/build/algo-evolve" ./replay-vm
read batch r g slot < <(python3 -c 'import json; e=json.load(open("evidence/ancestry.json")); print(e["batch"], *e["id"])')
docker run --rm --network none -v "$PWD:/archive:ro" -w /archive/source "$image" python3 -B tools/checkpoint7.py replay /archive/evidence --exe /archive/replay-vm --batch "$batch" --replicate "$r" --generation "$g" --slot "$slot" --case 12
```

## Checks and measured budget

- The [instrument](https://github.com/brifl/algo-evolve/commit/5f84a5ad881bbc71b39a1aa9f76b4f945b2cb189) preserves actual expense and size in all arms. Local mutation uses domain 7 only on eligible REPLACE in B and D. C and D defer expense and size when the weaker query class has zero correct. The [controls](fixtures/pressure-v1.json) include fixed stream receipts, wrapped literals, all CALL operands, comparator edges and the seven-row reader. The impaired scan's one-field repair restored 20 present answers. The existing `tools/value_pressure.py` probe reproduced 480 of 720 all-tied construction paths under deferral and zero under ordinary ranking.
- `ctest --test-dir /tmp/build --output-on-failure` passed 18/18 on both machines. The engineering test compared complete CPU and CUDA archives, parent receipts, first events, winners and analysis. A new process restored across the load change using width 2 then 1 and slices 7 then 3, including a short batch. Duplicate restoration did not add work. Tests covered missing arms, changed parent links, missing transfer records, unknown ancestry, restorations and zero-event inference. Earlier replay remains available from the original pinned Checkpoint 6 checkout.
- The [detached smoke records](results/checkpoint-7/smoke.json) used seed 707 and IDs 101–108. Dummy transfer used seed 807 in domain 2. FLEXO at width 1 and robot1-x at width 8 matched all four histories and the complete analysis digest `f8056f592919a35493e9e8cd744b9d538ff2e94146a10e66d8c68fa7fb14e50a`. All four outputs regenerated byte-for-byte on each machine. The pinned desktop smoke used the one-hour envelope, exited 0 and reproduced eight frames of case 12 for 0A [101, 4, 0] on CPU. The experiment command passed the pin and argument checks up to the Docker launch boundary.
- The [calibration](results/checkpoint-7/calibration.json) ran [967ba18](https://github.com/brifl/algo-evolve/commit/967ba18c988beca8a54410f06acb7d98991c2e03) on the RTX 4090, driver 621.47, nvcc 13.5.79 and g++ 13.3.0. The short batch processed 8,064 proposals in 6.90 seconds, 1,169 attempts/s and 560 bytes/attempt. Each of five identical long batches processed 6,048 attempts and 83,559,818 primitives in 7.50–7.70 seconds. The median was 798 attempts/s and about 915 bytes/attempt. Each batch included all four policies, split runs with restore, dummy transfer and first analysis. The desktop calibration report regenerated exactly.
- Median long-batch times were 2.926 s for remaining backend and protocol work, 1.658 s for analysis, 1.350 s for other host work, 0.667 s for evidence, 0.539 s for GPU compute and breeding, 0.264 s for restore and 0.182 s for copies. These are engineering workloads. The full run will record its own timings.
- Maximum live device payload was 5,321,292 bytes, peak arena 6,121,728 bytes and peak reserved 32 MiB. A 512 MiB context allowance gives a 544 MiB estimated peak against 20 GiB. The observed context delta was 384 MiB. Largest combined upload and download was 7,805,056 bytes, peak worker RSS 467,689,472 bytes and cgroup peak through worker exit 1,467,174,912 bytes against 8 GiB. Raw calibration evidence used 32,199,813 bytes. Preflight requires a 1 GiB evidence allowance plus a further 1 GiB free.
- The conservative projection charges 246.3 s for measured batch overhead and work, 53.5 s for verification and an additional 113.9 s for long-program GPU work at the cap. With 25% margin, 43.6 s setup and 180 s reserve the projected total is **741 seconds**, below the 2,700-second gate. This supports keeping exhaustive records at the specified scale. No routine traces are sampled.

## Reproduce the supplemental audit

Start in a separate checkout containing the review on robot1-x. The commands use the original executable on CPU, pinned modules and a read-only experiment mount. The [original digests](results/checkpoint-7/summary.sha256) cover the four files in the operator directory. [experiment.json](results/checkpoint-7/experiment.json) is a compact extract with aggregate counts, first and last generation measurements and Docker elapsed time.

```sh
repo=$PWD
exp=~/algo-evolve-cp7-tQSVGIGT/experiment
audit=$(mktemp -d)
cp "$repo/tools/checkpoint7_review.py" "$audit/"
docker cp ae-cp7-693db2a33c06:/tmp/build/algo-evolve "$audit/replay-vm"
img=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["image_id"])' "$exp/evidence/launch.json")
(cd "$exp/evidence" && sha256sum -c "$repo/docs/results/checkpoint-7/summary.sha256") &&
docker run --rm --network none -v "$exp:/archive:ro" -v "$audit:/review" -w /archive/source -e PYTHONPATH=tools "$img" python3 -B /review/checkpoint7_review.py /archive/evidence /review/replay-vm /review/checked.json &&
cmp "$audit/checked.json" "$repo/docs/results/checkpoint-7/audit.json"
```

The exploratory two-PUT counts compare exact private words with all four prefixes complete. A branch starts when a positive slot has no continuously positive predecessor. It includes that slot and every descendant connected through positive parents. A new transition specifically requires an observed negative parent. A branch can expand through many copies. The registered fourth-PUT outcome uses the stricter complete negative ancestry rule.
