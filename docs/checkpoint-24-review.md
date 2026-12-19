# Checkpoint 24 — Engineering and Optimization · Faster verified search

**Adopt four threads per breeding block for discovery windows.** On robot1-x, verified proposals rose from **68,009 to 143,333 per second**. Each full engineering pipeline took about **40.3 seconds**, down from 64.5. Both pairs passed the [frozen criteria](checkpoint-24-handoff.md#matched-comparison-on-robot1-x). All four trials and a cold restart reproduced the original scientific record. No discovery campaign ran.

[Comparison and recovery](results/checkpoint-24/comparison.json) · [Profile](results/checkpoint-24/profile.json) · [Single worker](results/checkpoint-24/diagnostic.json) · [32 threads](results/checkpoint-24/warp.json) · [4 threads](results/checkpoint-24/four.json) · [Laptop](results/checkpoint-24/laptop.json) · [Offline verifier](../tools/search_window.py)

## Where the time went

The [original loop](checkpoint-24-handoff.md#what-is-worth-improving) issued six kernels per round. Breeding dominated. This stage chooses parents, checks mutation sites and constructs children. Ranking had the same small launch geometry but took less than 1% of the measured spans. The VM took about 6%.

The baseline [profiler](../src/cuda/window_events.hpp) reused 81 events per worker for 16 rounds. It read them after the ordinary end-of-window wait. Detailed timing requires `AE_SEARCH_PROFILE=1` on engineering seed 230001. With it off, no extra events are allocated or recorded. The event spans live in the device plans, outside the scientific record.

The two matched pilots used 24 pairs, both arms and 256 rounds, with 96 windows of eight islands each. Search took 10.245 s with timers off and 10.277 s with them on, a 0.31% difference in this one comparison. Each stage has 1,536 observations per profiled pass. Durations below are median and 95th percentile in microseconds.

| Stage | Five workers | Share of spans | One worker | Share of spans |
| --- | ---: | ---: | ---: | ---: |
| Reset and panel setup | 26 / 1,052 | 0.65% | 18 / 62 | 0.49% |
| VM execution | 1,198 / 2,586 | 6.00% | 245 / 568 | 6.23% |
| Ranking and priority | 29 / 1,539 | 0.64% | 29 / 31 | 0.61% |
| Breeding | 19,348 / 36,013 | **92.09%** | 4,549 / 6,375 | **92.03%** |
| Receipts | 31 / 1,074 | 0.61% | 31 / 36 | 0.64% |

A CUDA span can include dispatch gaps and time while other contexts run. The long tails on small stages prompted a single-worker diagnostic on the same baseline panels. The tails shrank and breeding still dominated. Shares describe relative event durations. Adding them across simultaneous workers would overstate elapsed time.

The single worker also separated host work across 96 windows. Median / p95 milliseconds were 22.94 / 29.06 for panel and bank preparation, 1.46 / 1.73 for uploads, 1.72 / 1.95 for downloads, 41.67 / 60.45 for host genetics checks, 12.54 / 13.68 for packing and 1.39 / 9.56 for ordered commit. Transfers include blocking waits. The inclusive VM request contains its transfers and genetics checks.

## One change and two pilots

Each of 512 destinations reads the completed rank bank and has its own child, scratch space and random stream. [The change](../src/cuda/kernels.cu) spreads the irregular edit work over more blocks. Four threads use only part of a warp, which costs lanes but gives the device 128 independently schedulable blocks. This improves measured throughput here. The measurements cannot separate the effects of block scheduling and divergent edit paths. Execution, rank, receipt and bank ordering stay fixed. The separate rank kernel still finishes before any child reads its results. Non-continuation contests retain the old launch.

| Build | Breeding blocks × threads | Verified proposals/s | Relative |
| --- | ---: | ---: | ---: |
| Baseline with timers off · `cc69426` | 4 × 128 | 75,269 | 1.000× |
| First pilot · `b1e43a8` | 16 × 32 | 101,447 | 1.348× |
| Frozen candidate · `9a0185f` | 128 × 4 | 143,677 | 1.909× |

Each pilot verified 774,144 proposals and the same effort, schedules and search root `90f486791de2f8b690461fd9fcc9d9f3632c72cd971a8734ce8e39894fac3a43`. Only the faster candidate went to confirmation. Pilot rates have no weight in the adoption test.

## Matched confirmation

[Harness](https://github.com/brifl/algo-evolve/commit/4e4cc4f9d3767d4379a951a6490ce7d4a04233f6) on robot1-x, RTX 4090, driver 621.47, CUDA 13.5.79, Release build, image `algo-evolve-cp2:cuda13.5.1` with ID `sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b`. A was the exact [Checkpoint 23 engineering binary](results/checkpoint-23/engineering.json) at `6a57381`. B was the frozen pilot binary at `9a0185f`. The comparison receipt pins full revisions, binary hashes, resources and timestamps. The four containers ran between 01:00:41 and 01:04:16 UTC on 19 December 2026.

Each fresh database and process used seed 230001, 24 pairs × 2 arms × 1,024 rounds, 64 slots with one elite, 12 traces, 16 rounds per window and eight islands per batch. Six workers generated schedules and five handled search. The same directed controls and artificial warm-up ran in each container. Detailed timers were off. The primary interval charges search and archive verification once each. Pipeline time includes schedule generation, engineering calibration, search, screening, confirmation, verification and reduction. Setup covers controls and shutdown includes sealing and publication. Builds and Docker startup are outside these intervals.

| Trial | Setup s | Search s | Verify s | Verified proposals/s | Verified changes/s | Pipeline s | Shutdown s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 · A | 0.170 | 45.190 | 0.302 | 68,070 | 57,645 | 64.499 | 0.133 |
| 2 · B | 0.180 | 21.301 | 0.342 | 143,072 | 121,161 | 40.350 | 0.138 |
| 3 · B | 0.177 | 21.250 | 0.315 | 143,594 | 121,602 | 40.271 | 0.130 |
| 4 · A | 0.178 | 45.272 | 0.301 | 67,948 | 57,541 | 64.433 | 0.131 |

Trial 2 beat 1 by **2.102×** and 3 beat 4 by **2.113×**. Pooling 6,193,152 proposals per build over 91.064 s for A and 43.208 s for B gives **2.108×**, above the 1.05× threshold. Verified material changes rose from 57,593 to 121,381 per second. Pooled pipeline time fell **37.47%**, from 128.932 to 80.621 s. All four timed attempts are included. There were no failures, observed competing workloads or thermal interruptions.

Per trial, 384 batch windows covered 49,152 island rounds. The 3,096,576 proposals gave 2,622,332 changes, 450,638 copies and 23,606 rejections. All effort fields matched, including 37,748,736 traces, 150,994,944 scheduled queries, 1,420,928,843 primitives and 2,147,716,887 credits. Verified archive hashes below cover the scientific record. The SQLite files also contain build and launch metadata, so their file hashes are recorded separately.

| Commitment | SHA-256 shared by A, B, cold resume and the original fixture |
| --- | --- |
| Search | `b08960702b661741c7831b96cec57e97559bf17ace55c969172ed8dff40965e3` |
| Nominations | `be009d05729e33c51bcd19b215343d665ce23234384c02d206fdb80d8f2b9552` |
| Study | `14eb64ace2e7294e26cf3f2538514087e606bc34c30a6dfa025754bda74e543e` |

### Recovery and footprint

The interrupted B committed exactly one batch, 128 island rounds. Eight islands were at 16 and 40 at zero. A fresh container reopened the durable cursor, charged three seconds against the same 600-second allowance and finished the other 383 batches. It matched both uninterrupted B trials. The queue admits up to five independent search batches, so a pause can discard speculative work. Only ordered commits advance the cursor.

| Trial | Samples at 250 ms | Mean GPU activity | Mean power | GPU °C | Peak cgroup MiB | Evidence bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 · A | 258 | 64.5% | 80.1 W | 35.8–42.1 | 1,356 | 177,587,822 |
| 2 · B | 162 | 39.1% | 70.6 W | 38.6–43.5 | 1,360 | 177,586,837 |
| 3 · B | 162 | 37.2% | 71.5 W | 39.7–44.6 | 1,360 | 177,586,179 |
| 4 · A | 258 | 64.4% | 82.5 W | 40.8–46.6 | 1,361 | 177,586,430 |

- Host cgroup peak was 1.33 GiB of 8 GiB. Sampled anonymous and file-cache peaks were 717.7 and 628.0 MiB. Process-tree RSS peaked at 1,376.7 MiB and can count shared pages more than once. These maxima are independent. All recorded memory pressure totals, limit and OOM events were zero.
- Each steady window had 7,870,136 live bytes and 32 MiB reserved and peak reserved per context. The conservative six-context bound including the coordinator was 45.03 MiB live, 192 MiB reserved and 3,264 MiB attributable including context allowances, below 20 GiB. Staging was bounded at 41.45 MiB of 256 MiB. Whole-device usage peaked at 3,428 MiB.
- Each trial sealed a 176,623,616-byte database. The five desktop output directories together occupied 1.02 GiB of the 32 GiB allowance. Raw profiles and archives remain on robot1-x under `~/algo-evolve-cp24-tVfGOSEn/`. The earlier scientific archives stayed closed.
- The single-worker RTX 4060 laptop check used one pair, 64 rounds, width two, 4 GiB host and device ceilings and an 8 GiB evidence ceiling. Its 8,064 proposals reproduced the scalar/CUDA fixture root. Cgroup peak was 216,461,312 bytes and attributable device bound 570,425,344 bytes. No laptop speed comparison was made.

### What remains expensive

The two A trials had median device window spans of 412–417 ms and B had 109–110 ms. The inclusive host request averaged 492–493 ms per window on A and 207 ms on B. Host genetics checks still averaged 47–48.5 ms, preparation 26 ms, packing 13 ms and ordered commit 2.5–3.1 ms. These overlapping worker measurements are separate from elapsed pipeline time.

GPU activity averaged over the whole pipeline fell as the GPU-heavy phase shortened. Screening and confirmation still took about 15.4 s together, now 38% of the pipeline. For the next engineering turn, measure those phases and the cost of host genetics verification on representative engineering inputs before increasing concurrency. Keep independent verification intact. Four short trials say little about sustained clocks, large archive pressure or speed on a different population.

**Next decision · Checkpoint 25 — Controlled Research.** Locate the actual loss on island 240 of pair 120 between generations 1,984 and 2,048. Freeze the responsible change and its inverse before testing whether it lowered cost at equal ordinary performance. Compare island 241. The [32-credit ranking difference](checkpoint-23-rank-probe.md) spans multiple edits and cannot establish that tradeoff on its own. Stop for design review.

## Reproduce and verify

The [recipe](../configs/benchmarks/search-window-v1.json) and [reference](results/checkpoint-23/engineering.json) are pinned by content. Use a full Linux checkout on the idle desktop, the existing CUDA image and the original **engineering** binary at `~/algo-evolve-runs/cp23-d-v1-engineering/data/engine`. The harness refuses an occupied Docker host, a dirty checkout, existing output or a destination in the operator run tree. Use fresh directories. The two pilots below reproduce the two frozen candidates.

```bash
set -e
d=$(mktemp -d "$HOME/algo-evolve-cp24-XXXXXXXX")
for rev in cc69426 b1e43a8 9a0185f 4e4cc4f 6fc7d10; do
    git clone -q --no-local . "$d/$rev"
    git -C "$d/$rev" checkout -q --detach "$rev"
done
cd "$d"
python3 -B cc69426/tools/search_window.py profile cp24-profile
python3 -B b1e43a8/tools/search_window.py pilot cp24-warp
python3 -B 9a0185f/tools/search_window.py pilot cp24-four
python3 -B 4e4cc4f/tools/search_window.py compare cp24-gate --engine cp24-four/engine
python3 -B 6fc7d10/tools/search_window.py diagnostic cp24-single --engine cp24-profile/engine
```

The single `compare` command bounds the sequence at 900 seconds. It checks both builds, runs a separate interrupted B, then runs the four fresh pipelines. Each command writes `benchmark.json` inside its output directory. The compact reports here are copies of those files. For the laptop use `python3 -B tools/search_window.py laptop "$HOME/cp24-laptop"` from a clean Linux clone of `4e4cc4f` under WSL.

Both builds passed the scalar and CUDA dictionary, v1 and v2 checks on the 4090. The candidate also passed [partial batches and byte comparisons](../tests/test_search_window.py) with timers on and off. Fixtures cover nested calls, first-touch exhaustion, written zero, asymmetric arms, rejected edits, odd and even lengths, pair 255 and the 4,096 boundary. The laptop passed the same candidate checks.

From the current checkout, the following offline checks reproduced the decision and passed 23 of 23 reference tests in a clean Linux build. The verifier checks compact commitments and arithmetic. It needs no raw data or simulation. Tests also reject altered rejection counts, removed verification time and missing restart charges.

```bash
python3 -B tools/search_window.py verify docs/results/checkpoint-24
cmake -S . -B build
cmake --build build --parallel 3
ctest --test-dir build --output-on-failure -j3
```
