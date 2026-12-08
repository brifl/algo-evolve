# Checkpoint 3 handoff — the first reproducing laboratory population

**Decision.** Accept Checkpoint 2 for bounded execution. The next milestone is a complete `lab-v1` generation. A normal operator run must evaluate the parents, select and mutate the children, evaluate them, and export enough material to replay one child independently. Use the 4060 Laptop GPU for short development runs and the 4090 for target verification and larger batches. Visualization enters at Checkpoint 4 through the output of this core loop.

## What passed at Checkpoint 2

The committed robot1-x report records four passing CUDA-build CTest entries in Docker with CUDA Toolkit 13.5.1. Both GPU profiles matched the reference on 8/8 witness cases, including intermediate-state comparisons across slices and physical batch widths. The stock VM smoke evaluated 32 episodes at generation zero, scoring 16 correct with 24 completions and eight expected faults from the supplied bad-address founder. The ring witness scored 8/8. The VM run reserved 32 MiB of device pool backing for a 15,616-byte arena. Adding the 512 MiB context allowance gives an estimated 544 MiB attributable peak. Full-load throughput and occupancy are Checkpoint 5 measurements. [Target measurements and reproduction commands](checkpoint-2-review.md)

For this review the reference-only build at `932dc3d` passed both CTest entries and the conformance command again. The laptop example and stock manifest resolved to identical logical objects and the same SHA-256, `c923ac90c18f2457c48948666c0be7d2f466a18acec670c741532660c87eeb8b`. The hardware figures above come from the committed target report. The new laptop preset has been checked with the host resolver; record its first actual device plan on the laptop.

## One Docker toolchain, two run sizes

Use the existing Linux development image on both machines. Under Windows, Docker Desktop exposes NVIDIA GPUs to Linux containers through its WSL 2 backend and a compatible Windows NVIDIA driver. Start by checking the device from **inside** the container. An existing image can be moved with `docker image save` and `docker image load`. Record its image ID on both hosts. The recipe builds a toolchain, so also record the mounted source commit and the binary hash used for a comparison. [Build recipe](../docker/cuda.Dockerfile) · [Docker GPU setup](https://docs.docker.com/desktop/features/gpu/) · [Save](https://docs.docker.com/reference/cli/docker/image/save/) · [Load](https://docs.docker.com/reference/cli/docker/image/load/)

| Physical setting | Laptop development (32 GB RAM) | Desktop target (24 GB VRAM, 64 GB RAM) |
| --- | ---: | ---: |
| Starting simulation VRAM ceiling | 4 GiB | 20 GiB |
| External VRAM headroom | 1 GiB | 1 GiB |
| Simulation host RAM / pinned staging within it | 4 GiB / 128 MiB | 8 GiB / 256 MiB |
| Run disk quota | 8 GiB | 128 GiB |
| Initial physical batch | 1 complete replicate | 1 for the golden comparison, then raise the cap for queued replicates |

The laptop values are conservative starting settings. Use the observed device model, free VRAM and planner result to tune them. The planner must honor both the ceiling and free space after headroom. The small fixture can legitimately leave most VRAM free. Altering a physical cap or slice preserves the logical run. Adding replicate IDs, increasing population or requesting more generations creates a new logical run. Keep replicate 0 in a larger desktop batch so its lineage can be compared directly. [Laptop manifest](../configs/recall-laptop.json) · [Stock manifest](fixtures/recall-run-v1.json)

**A check you can run today.** From a WSL Bash shell at the root of a checkout on either machine, use the existing image if it is present and build it otherwise. The source mount provides Git provenance. The build and each fresh results directory survive container exit.

```sh
image=algo-evolve-cp2:cuda13.5.1
docker image inspect "$image" >/dev/null 2>&1 || docker build -t "$image" -f docker/cuda.Dockerfile docker
docker image inspect --format '{{.Id}}' "$image"
docker run --rm --gpus all "$image" nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
mkdir -p build/docker-cuda runs
docker run --rm --gpus all --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$PWD,dst=/work" --workdir /work "$image" sh -eu -c '
    cmake -S . -B build/docker-cuda -DALGO_EVOLVE_CUDA=ON
    cmake --build build/docker-cuda --parallel 4
    ctest --test-dir build/docker-cuda --output-on-failure
    result=$(mktemp -d /work/runs/cp2-XXXXXXXX)
    exe=build/docker-cuda/algo-evolve
    cfg=configs/recall-laptop.json
    "$exe" plan --config "$cfg" --backend cuda > "$result/plan.json"
    "$exe" smoke --config "$cfg" --backend cuda --out "$result/vm" > "$result/smoke.json"
    cat "$result/smoke.json"
    echo "$result"
  '
```

Expect 32 episodes, 24 completions, 16 correct, eight faults and 568 primitives. Running this same small preset on the desktop is an intentional portability check. The checked-in stock manifest provides the desktop ceilings for subsequent larger runs.

## What Codex should implement

1. **A scalar generation through `run`.** Follow the existing laboratory contract for scoring by slot, deterministic ranking, elite copy, tournament selection, bounded variation and newborn state for both VM and ring. With one evaluated generation, emit founders and zero births. With two, breed once and evaluate the children. Preserve the specified Philox streams keyed by logical identities. Exercise all baseline edit operators and a rejected edit. [Laboratory rules](laboratory-v1.md) · [Golden generation vectors](fixtures/platform-v1.json)
2. **The same generation on CUDA.** Extend the existing per-replicate layout and parent/offspring banks. Today's smoke path reduces a whole batch to counters. Selection needs per-parent scores inside each replicate. Keep both scoring and breeding on-device, publish the offspring bank only after the generation is complete, and include score tables, edit scratch and bounded lineage staging in admission. Verify that copy/reject outcomes get distinct birth IDs and that a failed reservation leaves no partially published generation.
3. **Headless evidence.** Persist the resolved manifest, per-generation correctness/completion/work distributions, deliberate copies, accepted changes and rejection reasons, and bounded lineage receipts with IDs and material hashes. Export a parent and an executable child with its dependencies, then replay the child from fresh state outside the breeding loop. Use the same compact, versioned records later for a CPU visualization. Checkpoint 3 examples can disable periodic snapshots via the observation setting, as the laptop preset does. Resumable state and its viewer belong to Checkpoint 4.

## Return here when these checks pass

| Evidence | Expected result |
| --- | --- |
| Scripted VM generation | Parent slots `[1,0,1,2]`, child correct `[8,4,8,4]`, work `[360,96,360,96]`. FACTOR creates a 152-byte child with the rebased target 12. The attempted INLINE of a literal records `NOT_CALL`. Extract and replay the factored child for 8/8 and 360 primitives. |
| Real seed-1 generation through the CLI | All four children descend from parent 1. Correct `[8,8,8,6]`, work `[360,392,360,360]`, and all four per-slot canonical SHA-256 values match the fixture, including the identical hashes of two separate births. |
| Ring and bank reuse | Flipping gate bit 2 at site 2 produces table 188 and 7/8 correct. Run ordinary ring breeding as well. For both profiles run at least three evaluated generations, comparing the second bank swap to scalar results. |
| Device portability and limits | Compare normalized logical results, receipts and offspring hashes for the same fixture on reference and CUDA. Exercise four stable replicate IDs at physical widths 1 and 3 (including the tail) and legal alternate slice sizes. Report plans including breeding scratch, actual pool peaks and a one-world refusal. Run the small case on the laptop and the wider case on the 4090 when accessible. Identify any machine still awaiting verification. |

After the fixtures pass, exercise the normal founder generator once. Use 32 eight-row VM founders with empty instruction libraries, seed 1, eight evaluated generations and eight recall episodes per candidate. That is 2,048 episodes for laptop replicate 0. On the desktop, run IDs 0–3 (8,192 episodes) at widths 1 and 3. Compare replicate 0 by logical birth ID with the laptop run and save its best score and mutation counts per generation. Publish the number of misses even if fitness stays flat. The acceptance criterion is a reproducible trajectory. The supplied recall witness is already a solver in the golden run.

The operator entry point to deliver is `algo-evolve run --config configs/recall-laptop.json --backend reference|cuda --out FRESH_DIR`, selecting one backend per invocation. Keep `smoke` useful as a generation-zero diagnostic. Bring back the verified commit, exact commands, hardware and image IDs, logical digest, both generation scorecards and the extracted child with its independent replay result. Stop here for review. The dictionary search and mutation-policy comparisons follow this baseline.

## Copy-ready kickoff prompt

> In brifl/algo-evolve, implement Checkpoint 3 as specified in docs/checkpoint-3-handoff.md. Read AGENTS.md and docs/laboratory-v1.md. Build the first complete, deterministic lab-v1 generation on reference and CUDA for both the VM and the ring. Use the existing Docker toolchain, the laptop preset for short runs, and the RTX 4090 for the wider batch check. Pass the scripted and real-seed fixtures, verify per-child hashes across batch widths, export and independently replay the factored child, and run the short empty-library comparison. Keep execution headless and include the new memory and lineage costs in the planner and report. If a GPU is unavailable, finish all accessible checks and give the exact remaining command. Push the verified checkpoint to main, verify its SHA, and stop for review before starting visualization, snapshots or the dictionary search.
