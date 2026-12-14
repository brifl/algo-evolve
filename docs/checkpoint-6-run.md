# Checkpoint 6 operator run

The [paired protocol](dictionary-pilot-v1.md) was frozen at [2ad3d52](https://github.com/brifl/algo-evolve/commit/2ad3d521f75287cea706183b7464b7fb584a7bf5). The operator's [completed pilot and review](checkpoint-6-review.md) are verified. For inspection, skip to the [offline checks](#verify-on-return). The [engineering smoke checks](results/checkpoint-6/smoke.json) and [calibration](results/checkpoint-6/calibration.json) used separate populations and a dummy transfer bank.

## Recorded launch on robot1-x

The operator ran this command in Ubuntu WSL on the PC. The output path is occupied and the transfer bank is consumed. Keep the original checkout pinned.

```sh
cd ~/algo-evolve-cp6-TAhrxbYG/source && python3 -B tools/checkpoint6.py launch --machine desktop --mode pilot --seconds 3600 --revision 2ad3d521f75287cea706183b7464b7fb584a7bf5 --image-id sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b --out "$HOME/algo-evolve-cp6-TAhrxbYG/pilot"
```

The command checks the frozen inputs and image, creates a new output directory, clones the pinned tree and runs Docker detached with a read-only source mount. It prints the container name, summary location and an optional wait command. A second invocation at the same path fails. Do not create a replacement run for disappointing or incomplete results.

Docker uses the desktop `--gpus all` path, an 8 GiB host memory limit, and a timeout with a five-second kill grace inside 3,600 seconds. The clock includes the build, tests, analysis and shutdown. The supervisor reserves 180 seconds for a final frontier and reporting. On an interrupted run read the recorded error, `worker.log` and each available `raw/pair-0/ARM/latest.json`. A hard kill may leave only a frontier. Never infer a zero effect from incomplete arms.

## Verify on return

Read `~/algo-evolve-cp6-TAhrxbYG/pilot/evidence/summary.md` first. Check the original files before regenerating them. Use Python 3.12 in WSL. The following uses only local archives and the standard library.

```sh
cd ~/algo-evolve-cp6-TAhrxbYG/pilot/evidence &&
sha256sum -c summary.sha256 &&
digest=$(sha256sum summary.sha256) &&
python3 -B ../source/tools/checkpoint6.py summarize . &&
sha256sum -c summary.sha256 &&
echo "$digest" | sha256sum -c -
```

Check `launch.json` against the frozen revision and image, and compare `raw/inputs.json`, `raw/identity.json`, `status.json` and the retained container binary against their recorded hashes. The [freeze record](../configs/dictionary-pilot-v1.json) links both manifests and the five samples. `raw/preset.json` supplies physical resource bounds only. The two arm manifests define the logical dictionary workload. The offline pass hashes the raw directory, checks generation chains, regenerates the development panels, verifies the ledger and class counts, joins each child to its actual parent, recomputes the winners and verifies the recorded transfer results. It never schedules another evaluation.

For a frame replay from the stopped container, use this example and substitute an ID from the report. IDs are replicate, generation and slot. Cases 0–11 are selection, 12–15 are the four crossed diagnostics. The CPU replay checks the recorded result and exposes private state at each frame.

```sh
cd ~/algo-evolve-cp6-TAhrxbYG/pilot
cid=$(python3 -c 'import json; print(json.load(open("evidence/launch.json"))["container"])')
image=$(python3 -c 'import json; print(json.load(open("evidence/launch.json"))["image_id"])')
docker cp "$cid:/tmp/build/algo-evolve" ./replay-vm
docker run --rm --network none -v "$PWD:/archive:ro" -w /archive/source "$image" python3 -B tools/checkpoint6.py replay /archive/evidence --exe /archive/replay-vm --arm baseline --replicate 0 --generation 0 --slot 0 --case 12
```

The supplemental review uses the current [audit script](../tools/checkpoint6_review.py) with the original binary. From a separate checkout containing this review, the following rebuilds the [audit](results/checkpoint-6/audit.json) on robot1-x without a GPU or new simulation. It replays only archived development cases.

```sh
repo=$PWD
pilot=~/algo-evolve-cp6-TAhrxbYG/pilot
audit=$(mktemp -d)
cp "$repo/tools/checkpoint6_review.py" "$audit/"
docker cp ae-cp6-b5e0e095793f:/tmp/build/algo-evolve "$audit/replay-vm"
img=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["image_id"])' "$pilot/evidence/launch.json")
docker run --rm --network none -v "$pilot:/archive:ro" -v "$audit:/review" -w /archive/source -e PYTHONPATH=tools "$img" python3 -B /review/checkpoint6_review.py /archive/evidence /review/checked.json --exe /review/replay-vm &&
cmp "$audit/checked.json" "$repo/docs/results/checkpoint-6/audit.json"
```

## Read the evidence

- The two [baseline](../configs/dictionary-baseline-v1.json) and [eligible](../configs/dictionary-eligible-v1.json) arms run in that order. Each uses eight populations, 64 slots, 32 generations, 15,624 non-elite attempts, 262,144 search traces and 2,608 winner traces. Each arm has a cap of 1,084,424,192 primitives. Short lifetimes buy no extra proposals.
- `summary.json` carries per-pair improvements, effect and standard error, histories, first events and transfer counts. A positive difference favors eligible. Each replicate supplies one difference based on 1,953 proposals. A tie on a tiny engineering population tests the null reporting path.
- `raw/pair-0/analysis.json.gz` holds the full local statistics. Selection keys are load / word price / pattern / wallet. “Impossible” includes fallback when no structural choice exists. “Invalid” covers rejected attempts at structural sites. Unchanged bytes include copies and rejections. Viable counts changed genomes that completed the diagnostic panel and had no VM fault in the 16 trials. Counts overlap. A changed response requires two delivered words for the delivered-change column. The behavior signature also distinguishes silence and stop status. Savings require cheaper identical delivered answers with both panels complete.
- For each lineage follow the actual parent in the preceding generation's `children` array. Each `gNNN.json.gz` retains the exact programs, panels, words after normally completed diagnostic PUTs, GETs, stops and receipts. A store signal is sensitivity after the fourth PUT. A use signal is a changed delivered response. Delay counts generations along a continuously observed storage path. Missing evidence breaks the path. Loss on an observed child and having no offspring are reported separately. Raw entries preserve every miss, including stopped traces.
- Both final banks are sealed in `winners.json` by selection rank before opening domain 6. `transfer/index.json` binds the results to that seal. Per-winner counts use 256 GETs of each class per load including stops. Full transfer requires all six directed histories, normal completion and at least 244 in each class at each load. Even a pass needs a separate causal test before a discovery claim.

## Engineering checks

The [instrument](https://github.com/brifl/algo-evolve/commit/45f69be7e03a8fbcd273288c9998288d5473924f) uses the existing VM. `ctest --test-dir /tmp/build --output-on-failure` passed 16/16 on both GPUs, including the archived recall histories. Scalar and CUDA agreed on frame prefixes at slices 1, 7 and 64, prices, actual debits and adjusted ranking. The hot-key crossover, eight-credit frontier, denied touches, exact exhaustion, faults, pending nested calls, yields and ordinary work limits passed. Changing the private answer key left state and delivered outputs unchanged.

The two scans each scored 16/16. The first-key shortcut passed the original 8/8 but only 12/16 after adding value-only and joint reversals. Last-value scored 0/16, explicit zero 8/16 and silence 0/16. All supplied material stays outside the pilot founders.

`tools/checkpoint6.py launch --mode smoke` ran inside both Docker environments with seed 606, IDs 101–103, eight slots and loads 1, 1, 2, 4, 1. The dummy transfer bank used seed 706 in domain 2. The desktop used width two with a short final batch. FLEXO used width one. Both recorded the same 381,834 primitives, histories and full analysis digest `ce086a13682155971bc868274960c6a289fd17f3dca8d4d3008530b3eb1b6f77`. The three null differences are engineering checks. Both summaries regenerated byte-for-byte. The desktop replay of baseline [101, 2, 2], case 12 matched all eight frames. Tests also checked a fresh process across the load change, restart of a complete arm, diagnostics off, an incomplete pair and corrupt checksums.

## Measured budget

The [calibration revision](https://github.com/brifl/algo-evolve/commit/16e8142ca91b528f444f998c304ee4f39f83812f) ran `--mode calibrate --machine desktop --seconds 600` on the RTX 4090, driver 621.47, nvcc 13.5.79 and g++ 13.3.0. The archived [measurements and provenance](results/checkpoint-6/calibration.json) include the image, binary, input and raw evidence digests. The five samples used seed 606, IDs 101–108, 64 slots, 16 traces and four generations per arm with load four. The initial bank repeated a long loop, both supplied scans and a fault. Each sample included breeding, saves every two generations, a fresh backend and restore after generation two, both winner lists, dummy transfer and local analysis.

| Measurement | Observed |
|---|---|
| Work per paired sample | 43,639,175 primitives, identical analysis in all five |
| Wall time | 3.93–3.99 s per pair, 37.29 s initial setup including tests |
| End-to-end rate | 10,971,779 median and 10,935,344 minimum primitives/s |
| Median disjoint intervals | 1.59 s backend and protocol, 0.73 s report, 0.70 s other host work, 0.38 s GPU compute and breeding, 0.30 s evidence, 0.16 s copies, 0.12 s restore |
| Device | 4,969,864 live bytes, 5,779,712 arena bytes, 32 MiB peak reserved, 544 MiB estimated peak including a 512 MiB context allowance, 20 GiB ceiling |
| Headroom | 384 MiB measured context delta, over 22 GiB free at allocation, 1 GiB external reserve |
| Host | 7,121,024 bytes largest combined upload and download, 467,464,192 bytes peak worker RSS, 1,687,851,008 bytes cgroup peak through worker exit |
| Disk | 13,914,698 raw bytes across five samples, 1 GiB pilot evidence allowance plus 1 GiB free margin, 128 GiB preset quota |

The largest interval is the remainder of synchronous engine requests after measured GPU compute and blocking copies. It includes protocol conversion, VM setup and host processing. These measurements do not isolate a single function. The workload fits without another occupancy study.

The projection uses the larger of the combined 2,168,848,384 primitive cap divided by the slowest rate and eight times the longest sample. Add 25% margin, measured setup and 180 seconds of reserve. The projected duration is **466 seconds** against the 2,700-second gate. The frozen job records its own build, binary and actual resource use.
