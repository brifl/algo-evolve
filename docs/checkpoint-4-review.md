# Checkpoint 4 review — save, restore and inspect

**Verified on FLEXO and robot1-x.** The reference and CUDA backends resumed live episodes and scored populations in fresh processes. Both reproduced every generation in the Checkpoint 3 archive. The RTX 4090 reproduced all four FLEXO generation digests at both initial widths. [Simulator revision fb0f2eb](https://github.com/brifl/algo-evolve/commit/fb0f2eb32f6d29a05dffc1aafc7016775782c528) · [Recovery tests](../tests/test_recovery.py)

**Review decision.** Accept the recovery and inspection milestone. A fresh reference build of `01a0042` passed all four CTest entries. After pausing the desktop preset after five scored records and resuming with slice 7 and width 1, all 32 generation records matched the [Checkpoint 3 archive](results/checkpoint-3/empty-library-lineages.jsonl.gz). The completed history digests matched all corresponding baseline, periodic and resumed records in the three device reports. The GPU evidence comes from those reports. A separate [CPU recall probe](recall-probe.md) traced an evolved memory circuit. [Next handoff](checkpoint-5-handoff.md)

## What persisted

The run commits its resolved manifest, startup admission plan, and run-owned explicit founder catalog before stepping. Each scored generation commits exact material, scores and receipts. A checkpoint records how many generations each replicate has acknowledged, a digest chain over those records, totals, and the next phase. At a breeding boundary the saved scores and material are the frozen parent bank. Future Philox draws begin at the original logical keys. CUDA uploads the bank and scores into a newly admitted arena before breeding. This permits a different width, a short final wave, and a fresh slice allowance.

A live save covers the first founder world's first frame. It records all slots and episodes, their ports, pending frame positions, effective call bindings, registers, private words and touched flags or committed ring signals, delivered and staged responses, work, fuel, and invocation charges. At later generations SIGINT and SIGTERM request a scored-generation save. A process killed between boundaries restarts from the last published frontier.

Snapshot v1 contains the exact resolved JSON bytes and a little-endian BJData frontier. The writer sizes and hashes its sections, checks space for the replacement, and streams up to 64 KiB per chunk. It flushes the files and their directory, renames the complete checkpoint, then publishes `latest` and rotates retention. The lineage and material records referenced by the frontier share the run quota. A kernel-owned lock excludes a second writer. Restoring verifies the acknowledged history, checks identical tail records before reuse, and rejects a conflicting duplicate. [Storage implementation](../src/checkpoint.cpp) · [Operator commands](../README.md#pause-resume-and-inspect-a-run)

## Continuation and failures

| Check on FLEXO | Observed result |
| --- | --- |
| Nested VM call | At work 4, r3 was 12, the outer and inner positions were (1,1) and (0,1), and the invocation charge was 4. At work 8 each restored lane matched its direct-run state, with output 22 delivered, staging empty and frame 1 pending. All eight full lifetimes ended COMPLETE at work 32 and invocation charge 16. |
| Five-site recall ring | Episode 4 paused at work 5 with signals `[0,1,0,0,0]`, cleared ports and frame 1 pending. All eight final traces matched the uninterrupted case outputs, stop reasons, prices, work and state digests. |
| Population | Eight generations of 32 slots in each of four replicates produced 896 births, 8,192 evaluations, 3,433 correct responses and 155,316 primitives. Widths 1 and 3 matched the baseline. A width-3 run resumed at width 1 with slice 7. The regression suite also paused after the fifth replicate-generation record, when worlds had different cursors. |
| Writer interruption and duplicate resume | The test stopped the real directory rename after the replacement was flushed, tried a concurrent resume, then sent SIGKILL. The prior pointer survived. Replaying the tail reused identical records and refused a changed one. Two completed resumes returned the stored result. |
| Corruption and quota | A changed chunk failed checksum verification. An incompatible schema failed version validation. A retained older checkpoint recovered the full run with the newer chunk still damaged. With 129,296 bytes of committed data and that exact CUDA test quota, the writer reported a 4,564-byte shortfall for the replacement and preserved the pointer. |
| Slow CPU consumer | At a 60-second consumer delay, both backends delivered 2 of 32 optional samples and dropped 30. The disabled, enabled and slow runs had identical logical world digests. Required records and snapshots were synchronous. |

`ctest --test-dir /tmp/build --output-on-failure` passed **8/8** in the CUDA image. The reference-only build passed **4/4**. Replicate 0's eight generation records retained SHA-256 `f632d71c00bb37500208a28153727736d75c9e2127fa9319808e8ecec721c8f3`. The per-replicate digests for IDs 1–3 are in the four-replicate report. [Laptop measurements](results/checkpoint-4/flexo-laptop.json) · [Four-replicate measurements on FLEXO](results/checkpoint-4/flexo-four-replicates.json)

The same CTest command passed **8/8** on robot1-x in 16.86 s. The width-1 and width-3 runs both resumed at width 1 with slice 7. Each matched the uninterrupted desktop baseline and all four archived FLEXO digests, with 896 births, 8,192 evaluations, 3,433 correct responses and 155,316 primitives. [RTX 4090 run report](results/checkpoint-4/robot1-x-desktop.json)

## Inspection example

| Selected individual | Origin of the edit | Correct | Primitive work | Heritable bytes | Eight outputs in (a,b,q) order |
| --- | --- | ---: | ---: | ---: | --- |
| Empty-library [0,7,30], parent [0,6,10] | Applied DELETE | 4/8 | 64 | 36 | 0 0 0 0 0 0 0 0 |
| Factored control [0,1,2], parent [0,0,1] | Supplied scripted FACTOR | 8/8 | 360 | 152 | 0 0 0 1 1 0 1 1 |

Replicate 0's best score held at 4/8 while the winner's work fell from 160 to 64. The eight query responses expose the constant-answer behavior. The supplied control recalled the requested bit in every case. Both inspections include the executable material, its hash, the parent hash and the per-case replay. [Terminal output](results/checkpoint-4/terminal.txt) · [Empty-library inspection](results/checkpoint-4/empty-inspection.json) · [Scripted control inspection](results/checkpoint-4/factored-inspection.json)

## Resource measurements

FLEXO ran the existing CUDA 13.5.1 Docker image on the RTX 4060 Laptop GPU with nvcc 13.5.79, GCC 13.3.0 and Windows driver 621.47. The timed binary at `fb0f2eb` had SHA-256 `63fd87318457bc519a8d9f35f23e797017903cb223925f9b2a2525b4656382eb`. The reports record the image ID, UTC start of each process, elapsed time, resolved physical settings and complete device plans. Runs used the container filesystem for output. These are individual launch-to-exit operator measurements, including CUDA startup and required file writes.

| FLEXO workload | Width | Wall time | Useful work/s | End-of-wave live payload | Arena high water | Peak CUDA pool backing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Laptop baseline, periodic interval 0 | 1 | 509.0 ms | 91,114 | 55,316 B | 126,464 B | 33,554,432 B |
| Laptop, interval 2 and retention 2 | 1 | 511.2 ms | 90,713 | 55,316 B | 126,464 B | 33,554,432 B |
| Four replicates, interval 2 and retention 2 | 3 then 1 | 986.3 ms | 157,477 | 166,884 B on the first wave | 378,880 B | 33,554,432 B |

The estimated device peak including the 512 MiB context allowance was 570,425,344 B, or 13.3% of the laptop's 4 GiB ceiling. The arena includes both genotype banks, lane state, scores, receipts and edit scratch. Checkpoint copies used the resident arena and ordinary host memory. Application-owned device checkpoint scratch and pinned host staging were both zero. Full-load occupancy remains a later measurement.

On the laptop preset, stopping after two scored generations took 30.574 ms from the observer boundary through publication, including 17.910 ms publishing the 4,198-byte checkpoint. The resumed process spent 4.119 ms reading and validating the checkpoint and acknowledged history, then 281.589 ms on initial CUDA re-admission and parent-bank upload. It took 447.644 ms end to end to perform the remaining 30,976 primitives. Required generation and export writes blocked that process for 30.912 ms. Its maximum RSS was 154,603,520 B. The peak across all four laptop invocations was 154,693,632 B. The ordinary staging allowance computed for this run was 4,458,496 B. The finished split-run directory used 152,273 B of the 8 GiB run quota, including the retained checkpoints and complete material and lineage records.

On robot1-x, Docker Desktop used the existing CUDA image, nvcc 13.5.79, GCC 13.3.0 and Windows driver 621.47. The timed binary was built from `a2cf366`, which contains the same simulator source as `fb0f2eb`. The width-3 periodic run took 463.5 ms, or 335,114 primitives/s. Its first wave used 166,884 B of live payload, reached 378,880 B in the arena, and reserved 33,554,432 B of CUDA pool backing. The largest estimated device peak across the desktop runs was 571,023,360 B against the 20 GiB ceiling.

The width-3 pause took 13.889 ms, including 9.537 ms publishing a 4,499-byte checkpoint. Restart validated it in 4.208 ms and readmitted CUDA in 117.636 ms. The resumed process took 415.114 ms end to end, with 154,574,848 B peak RSS and zero application-owned pinned staging. The finished split-run directory used 577,816 B of its 128 GiB quota. [Desktop measurements and device plans](results/checkpoint-4/robot1-x-desktop.json)

## Reproduce the desktop check

Run the desktop workflow in Ubuntu WSL on **robot1-x**. From FLEXO, the interactive route `wsl -d Ubuntu -- ssh -tt robot1-x` opened that shell. Confirm the Docker daemon and GPU before running the workload.

```sh
hostname
docker info --format '{{.Name}} / {{.OperatingSystem}}'
docker run --rm --pull=never --gpus all algo-evolve-cp2:cuda13.5.1 \
  nvidia-smi --query-gpu=name,driver_version --format=csv,noheader
```

On robot1-x this reported `robot1-x`, `docker-desktop / Docker Desktop (containerized)`, and `NVIDIA GeForce RTX 4090, 621.47`. FLEXO's Ubuntu Docker daemon reproduced the CDI vendor error with `--gpus all`. Its direct WSL device mapping below reported the local RTX 4060.

Run the following in Bash at the repository root with the existing image installed. The desktop command assumes the Docker Desktop Linux engine is running on robot1-x. It saves the desktop measurements in a fresh directory under `build/`. For FLEXO, use `machine=laptop` and replace `--gpus all` with `--device=/dev/dxg -v /usr/lib/wsl:/usr/lib/wsl:ro -e LD_LIBRARY_PATH=/usr/lib/wsl/lib`.

```sh
machine=desktop
image=algo-evolve-cp2:cuda13.5.1
image_id=$(docker image inspect --format '{{.Id}}' "$image")
mkdir -p build
output=$(mktemp -d "$PWD/build/cp4-$machine-XXXXXXXX")
docker run --rm --gpus all -v "$PWD:/work:ro" -v "$output:/evidence" -w /work \
  -e REVIEW_MACHINE="$machine" -e REVIEW_IMAGE="$image_id" "$image" sh -ec '
    git config --global --add safe.directory /work
    cmake -S . -B /tmp/build -DALGO_EVOLVE_CUDA=ON -DCMAKE_BUILD_TYPE=Release
    cmake --build /tmp/build --parallel 4
    ctest --test-dir /tmp/build --output-on-failure
    python3 tools/checkpoint4.py --machine "$REVIEW_MACHINE" --exe /tmp/build/algo-evolve \
      --image-id "$REVIEW_IMAGE" --out /tmp/review
    cp -R /tmp/review/. /evidence/
  '
```

The target run retained its full output and test log under `/mnt/c/src/algo-evolve-cp4-PDYXmwrt/` on robot1-x. The expected signals on repeat are the RTX 4090 in the device plans, 8/8 passing tests, and the four recorded generation digests after resume.
