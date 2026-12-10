# Checkpoint 3 review — reference and CUDA generations

The headless `run` command evaluated, selected and bred complete VM and ring populations. CUDA ranked parents by per-slot scores and wrote proposals into a separate offspring bank. The bank switched after all destinations finished. The scalar oracle, FLEXO and robot1-x produced the same generation records for every shared logical birth. [Tested implementation cb4bc50](https://github.com/brifl/algo-evolve/commit/cb4bc504b231cd5d450e4fec81cb9adc8537785c)

## Supplied founders and extracted child

The stock logical manifest SHA-256 was `c923ac90c18f2457c48948666c0be7d2f466a18acec670c741532660c87eeb8b`. Parents in slot order scored 4, 8, 4 and 0 out of eight, completed 8, 8, 8 and 0 episodes, and used 96, 360, 96 and 16 primitives.

| Generation 1, by destination slot | Parents | Operations | Correct out of eight | Primitives | Canonical bytes |
| --- | --- | --- | --- | --- | --- |
| Scripted | 1, 0, 1, 2 | ELITE, REPLACE, FACTOR, INLINE | 8, 4, 8, 4 | 360, 96, 360, 96 | 140, 28, 152, 28 |
| Seed 1, ordinary CLI | 1, 1, 1, 1 | ELITE, INSERT, COPY, REPLACE | 8, 8, 8, 6 | 360, 392, 360, 360 | 140, 148, 140, 140 |

All four seed-1 SHA-256 values matched the fixture. The elite and the copy have identical material and distinct birth IDs. The scripted INLINE returned `NOT_CALL` and kept its selected parent's bytes. Flipping gate bit 2 at ring site 2 changed table 184 to 188 and gave 7/8. The CLI tests also bred ordinary VM and ring populations for four evaluated generations, compared all scores and receipts across four stable IDs at widths 1 and 3, and varied the slice from 64 to 5. A one-generation run emitted zero births. A one-world reservation refusal left the requested output path absent. [Generation fixtures](fixtures/platform-v1.json)

The scripted child `[0,1,2]` inherited the supplied recall solution from parent `[0,0,1]`. Its edit moved the LD and ADD at rows 4–5 into definition 0 and inserted `CALL 0,3,1,2,3`. The branch at row 1 moved from target 13 to 12. A separate replay process loaded the exported material and initialized eight fresh lifetimes. Each completed with its expected answer in 45 primitives, for 8/8, 360 primitives and zero faults. The child's canonical SHA-256 is `2ac25e6d1dd71134539b09c431446f2646cdf0403183a84ab3c0083ebbb74471`. [Parent](results/checkpoint-3/factored-parent.json) · [Executable child](results/checkpoint-3/factored-child.json) · [Per-case replay](results/checkpoint-3/factored-replay.json)

Conformance ran the recall cases and fork, all specified VM slices, nested calls, aliases, budget and fault edges, ring tick boundaries, pricing, invalid founders, canonical genome hash, Philox vector, evaluator-only perceptron trace, capacity and generation groups. Additional edit checks covered nested CALL substitution, aliasing, insertion/deletion target rebasing, an introduced cycle, and dropping unused and referenced definitions. Raising the factored child's expected work to 361 in a temporary fixture produced exit 1 and `FAIL generation.scripted.g1.slot2.work: expected 361, actual 360`.

## Empty-library experiment

Each replicate started with 32 generated eight-row programs, no definitions, master seed 1, eight evaluated generations, and all eight recall episodes. Each generation therefore scored 256 queries per replicate. The 4090 ran the four IDs at both widths. The width-3 execution admitted three worlds followed by one. The experiment's criterion was exact reproduction of the records. All four replicates peaked at 4/8 individual recall.

| Machine and IDs | Births | Episodes | Correct | Misses | VM primitives |
| --- | ---: | ---: | ---: | ---: | ---: |
| FLEXO, 0 | 224 | 2,048 | 859 | 1,189 | 46,376 |
| robot1-x, 0–3, each width | 896 | 8,192 | 3,433 | 4,759 | 155,316 |

The table follows replicate 0 across both machines. Each generation's best individual completed all eight episodes and answered four correctly. The work and bytes columns show how selection broke those fitness ties. Deliberate copies exclude the one elite born in each generation after generation zero.

| Generation | Replicate 0 correct / 256 | Best work | Best bytes | Applied | Deliberate copies | Rejected | Desktop IDs 0–3 correct / 1,024 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 59 | 160 | 68 | 0 | 0 | 0 | 227 |
| 1 | 84 | 160 | 60 | 14 | 4 | 13 | 348 |
| 2 | 116 | 128 | 52 | 15 | 7 | 9 | 454 |
| 3 | 116 | 96 | 44 | 18 | 4 | 9 | 492 |
| 4 | 124 | 96 | 44 | 19 | 3 | 9 | 480 |
| 5 | 128 | 96 | 36 | 15 | 1 | 15 | 488 |
| 6 | 120 | 96 | 36 | 15 | 5 | 11 | 464 |
| 7 | 112 | 64 | 36 | 17 | 5 | 9 | 480 |

The laptop's logical digest was `ccb3e3e490b441e0a3157254ec86251f78eb5708e15ed3d14b83ce318b7dfacd`. Adding replicate IDs 1–3 gave the desktop logical digest `3311e8b19bbc39ec8e75cb5ffc1520feafa7dff281c7be1ec0526988ce329d9d`. Comparison by birth ID matched the founders and all 224 offspring of replicate 0, including hashes, parent IDs, tournaments, edit arguments, outcomes, scores, material sizes and charges. Its eight complete generation records hashed to `f632d71c00bb37500208a28153727736d75c9e2127fa9319808e8ecec721c8f3` on both GPUs and the scalar backend. The archive contains the full records for all four replicates in replicate/generation order, one JSON object per line. [Per-generation scorecards and mutation counts](results/checkpoint-3/scorecards.json) · [Compressed lineage records](results/checkpoint-3/empty-library-lineages.jsonl.gz)

## Device measurements

Both hosts used the existing `algo-evolve-cp2:cuda13.5.1` Linux image tag, Ubuntu 24.04, GCC 13.3, nvcc 13.5.79 and Windows driver 621.47. Both mounted implementation commit `cb4bc50`. The independently installed images and resulting executables have distinct hashes. Full image IDs, binary SHA-256 values, free-memory samples and wave plans are recorded with the results. [Measurements and provenance](results/checkpoint-3/measurements.json)

| Measured device allocation in bytes | FLEXO 4060 Laptop, width 1 | robot1-x 4090, width 1 | robot1-x 4090, width 3 |
| --- | ---: | ---: | ---: |
| Configured VRAM ceiling | 4,294,967,296 | 21,474,836,480 | 21,474,836,480 |
| Arena in use, current and peak | 126,464 | 126,464 | 378,880 |
| Private pool backing, current and peak | 33,554,432 | 33,554,432 | 33,554,432 |
| Estimated attributable peak including context allowance | 570,425,344 | 570,425,344 | 570,425,344 |

The allocator measured the arena and its rounded backing. WSL attribution uses a separate 536,870,912-byte primary-context allowance. Each 32-slot world reserves 35,584 bytes per genome bank, 1,792 bytes for scores, 2,560 bytes for edit scratch, 1,280 bytes for receipts and 1,024 bytes for decoded-script staging. The small four-founder laptop preset used a 16,384-byte arena and 33,554,432-byte backing. Both machines reported a one-world minimum of 570,425,344 bytes and refused the capacity test one byte below it.

One additional launch-to-exit `run` on each machine included CUDA startup and writing generation records. FLEXO executed 46,376 primitives in 0.759 s (61,079/s, peak host RSS 150,232 KiB). The 4090 executed 155,316 primitives in 0.603 s (257,563/s, 150,292 KiB). The extra runs reproduced their saved records. These measurements describe the small operator workload. Full-load characterization is a later checkpoint.

## Reproduce

Use fresh output directories. Run these commands in the existing image with the checkout mounted at `/work` and its GPU exposed. FLEXO used `--device=/dev/dxg`, a read-only `/usr/lib/wsl` bind and `LD_LIBRARY_PATH=/usr/lib/wsl/lib`. Docker Desktop on robot1-x used `--gpus all`. Set Git's `safe.directory=/work` inside the container when mount ownership differs.

```sh
cmake -S . -B build-cuda -DALGO_EVOLVE_CUDA=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build-cuda --parallel 4
ctest --test-dir build-cuda --output-on-failure
# FLEXO
python3 tools/checkpoint3.py run --machine laptop --exe build-cuda/algo-evolve --out build/laptop-review
# robot1-x
python3 tools/checkpoint3.py run --machine desktop --exe build-cuda/algo-evolve --out build/desktop-review
# With both result directories present
python3 tools/checkpoint3.py compare build/laptop-review/cuda-width1 build/desktop-review/cuda-width3 --ids 0
build-cuda/algo-evolve replay --candidate docs/results/checkpoint-3/factored-child.json
```

Both Docker CUDA builds passed 6/6 CTest entries. On FLEXO the reference-only configuration passed 3/3. The driver script calls the ordinary `run` command with the supplied and generated presets, compares every requested width against a scalar run, and invokes `conform --out` and `replay` in separate processes.

```sh
cmake -S . -B build/cp3-reference -DALGO_EVOLVE_CUDA=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build build/cp3-reference --parallel 2
ctest --test-dir build/cp3-reference --output-on-failure
build-cuda/algo-evolve run --config configs/recall-laptop.json --backend cuda --out runs/seed1
build-cuda/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend cuda --out runs/factored
build-cuda/algo-evolve replay --candidate runs/factored/child.json
```

The founder generator uses the host's logical domain-1 stream before upload. During simulation, CUDA owns episode state, per-parent scores, parent selection, edits and both material banks. Host observation drains one world at a time and computes canonical hashes for the exported receipts. Normal runs export the first non-elite child and its parent when the population has multiple slots. Conformance exports the specified factored child. The examples disable periodic snapshots. Checkpoint 4 remains the review boundary for resumable state and visualization.

## What the empty-library programs did

**Review decision.** Checkpoint 3 passed the engineering criteria. A fresh reference build at `3eea4c3` passed 3/3 CTest entries, regenerated the eight laptop and 32 desktop generation records exactly, and reproduced the archived factored-child replay. The GPU results come from the two recorded Docker runs above. [Checkpoint 4 handoff](checkpoint-4-handoff.md)

An offline audit reevaluated all 1,024 program instances in the four desktop replicates, including repeated genomes. It verified each birth's material hash and score against the archive. **All 32 generation winners returned zero for all eight queries.** The four final winners each executed OUT on a zero-initialized register followed by END. Two primitives per frame × four frames × eight episodes explains the 64-unit cost. The winner in replicate 0 went from 160 to 64 primitives while retaining 4/8 accuracy. The task is balanced, so a constant response can reach that score.

To test sensitivity to the information requested, pair cases with the same query and the same unrequested bit, changing just the earlier bit that should determine the answer. The two correct answers must differ. Four comparisons per program gave 4,096 pairs. Both responses were complete and binary in 3,427 pairs. **Zero of those pairs changed their answer.** The other 669 had at least one invalid or incomplete response. The supplied recall witness would pass all four comparisons. This checks observable retrieval on the tested schedule. A program may still write private state it never uses to answer.

| Parent-relative observation | Count | Interpretation |
| --- | ---: | --- |
| Non-elite opportunities | 868 | 896 births less 28 elites. Of these, 125 were intentional copies, 348 were rejected and 395 were applied. |
| Two common rejection reasons | 231 | 131 selected a non-call for INLINE and 100 requested DROP_DEF on an empty library. These give the planned eligibility comparison a measured baseline. |
| Applied edits | 395 | 394 changed the bytes. None improved the parent's number correct, 348 tied and 47 reduced it. |
| Same eight output/status pairs as parent | 345 | Compare actual responses as well as scores. Three of the 348 accuracy ties changed behavior on this panel. |
| Higher rank before slot tie-break | 112 | At unchanged responses, 43 used less work and 69 used equal work with fewer bytes. DELETE accounted for 110 of the 112. |
| Applied FACTOR edits | 27 | All 27 preserved the tested responses and work and added 12 bytes each. The laboratory supplied the edit. Future utility requires evidence that descendants reuse the definition. |

These are correlated observations from four short trajectories with one master seed. The population can spread an existing answer and remove expense without discovering recall. Keep the baseline. For the already planned mutation comparison, report rejected attempts, score improvements, paired response sensitivity and equal-service cost reductions separately. For dictionary results, compare the same query after two histories that require different answers. Compute these diagnostics offline. The original fitness and held-out gates stand.

### Reproduce the behavioral audit

From the repository root in Bash, use the reference build above with CMake's Makefiles or Ninja object layout. The review utility links the reference objects and reads the original archived records in replicate and generation order. It uses fresh scalar evaluations and writes only an aggregate report to stdout. [Audit source](../tools/checkpoint3_audit.cpp)

```bash
review_build=build/cp3-reference
c++ -std=c++20 -O2 -Isrc -I"$review_build/_deps/nlohmann_json-src/include" \
  tools/checkpoint3_audit.cpp \
  "$review_build"/CMakeFiles/algo-evolve.dir/src/{laboratory,lab_output,manifest,data,engine,genome,checkpoint,progress,frontier}.cpp.o \
  -lcrypto -o "$review_build/checkpoint3-audit"
gzip -dc docs/results/checkpoint-3/empty-library-lineages.jsonl.gz | "$review_build/checkpoint3-audit"
```
