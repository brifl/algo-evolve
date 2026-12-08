# Checkpoint 2 review handoff

The RTX 4090 on robot1-x matched the scalar oracle at every sampled boundary. The device planner admitted complete replicates for both profiles, and the target built and ran the bounded smoke workload from the verified source. The review accepted this checkpoint for bounded execution. [Next Codex handoff](checkpoint-3-handoff.md) [Implementation commit](https://github.com/brifl/algo-evolve/commit/0e339043584f498c98cad04c8180e7c9956c1ad3)

## Execution evidence

| Check on robot1-x | Observed result |
| --- | --- |
| Supplied recall witnesses | 8/8 on each backend and profile. Each VM lifetime consumed 45 primitives at slices 1, 2, 3, 4, 7 and 64. Each ring lifetime consumed 20 cell updates. |
| Nested pause and resume | At work 4, main's continuation was 4, the active definition positions were (1,1) and (0,1), and r3 was 12. The resumed inner add produced 17, then the outer add produced 22. The frame delivered 22 at work 8. |
| Frame and state edges | Exact-fuel completion, lifetime and frame exhaustion, faulting loads and stores, staged-response discard, alias binding, wrap, signed comparison, carry and invocation pricing, ring short-slice yield, and the four-frame perceptron trace passed. Canonical encoding, founder validation and the Philox block check ran on the host. |
| Batch comparison | Four logical replicates at physical widths 1 and 3, including a one-replicate tail. The suite compared the device registers, stack bindings and cursors, memory and first-touch bits, ring signals, frame ports and outputs, status, fuel and work with the scalar state after each offered slice. The extra matrix used VM slices 1, 4 and 64 and ring slices 5, 7 and 64. |
| Stock VM smoke | Four supplied founders × eight episodes. Of 32 episodes, 24 completed, 16 answered correctly and the dynamic-load founder faulted eight times. Total work was 568 primitives. |
| Recall ring smoke | One supplied five-site recall founder. All eight episodes completed correctly in 160 total cell updates. |
| Error detection | Increasing the first expected VM charge to 46 in a temporary vector produced a nonzero CUDA conformance exit with `FAIL recall[0,0,0].vm slice=1 vm_work: expected 46, actual 45`. |

The stock manifest resolved to logical SHA-256 `c923ac90c18f2457c48948666c0be7d2f466a18acec670c741532660c87eeb8b`. Both v1 input files are byte-identical to the Checkpoint 1 review revision. All four CUDA-build CTest entries passed on robot1-x and FLEXO. The reference-only build passed both of its CTest entries on FLEXO. Its standalone dictionary probe also passed six directed traces at six slice sizes and 1,728 short histories for each control.

## Device admission

| Actual device plan, bytes unless indicated | Sample VM | Sample ring |
| --- | ---: | ---: |
| Requested / admitted replicates | 1 / 1 | 1 / 1 |
| Active episode lanes | 32 | 8 |
| Live payload | 6,632 | 1,106 |
| Arena request including offspring capacity and alignment | 15,616 | 2,048 |
| Pool backing, current / peak | 33,554,432 / 33,554,432 | 33,554,432 / 33,554,432 |
| Primary-context allowance | 536,870,912 | 536,870,912 |
| Estimated attributable peak | 570,425,344 | 570,425,344 |
| Configured ceiling | 21,474,836,480 | 21,474,836,480 |
| External headroom | 1,073,741,824 | 1,073,741,824 |

CUDA reported a 32 MiB pool granularity. The stock VM plan observed 23,272,718,332 free bytes before allocation and 23,239,163,900 after allocation. The difference matched the private pool's measured backing. The 512 MiB context allowance is a planning assumption because the first CUDA free-memory query already owns a context. The additional free-memory decrease during kernel warmup was zero. The smoke run used one physical wave and zero allocation retries. It reserved an offspring bank. Selection and checkpoint staging have zero device scratch in this checkpoint.

The synthetic 20,480 MiB example admitted 266 worlds at 20,432 MiB. World 267 would require 20,504 MiB. Four queued worlds admitted four, and a ceiling of 1,351 MiB refused the 1,352 MiB one-world minimum. Separately, a device test sized the ring capacity so only one of four requested replicates fit at 570,425,344 bytes. Lowering that ceiling by one byte refused admission. The stock CLI plan with a one-byte ceiling reported the same one-world minimum.

## Reproduce the target checks

The target used Docker Desktop's Linux engine, an RTX 4090 with compute capability 8.9, driver 621.47, CUDA Toolkit 13.5.1 (nvcc 13.5.79), and GCC 13.3.0 on Ubuntu 24.04. The target binary recorded the implementation commit above and had SHA-256 `3c56f112d63acb6a85707f91c1e518e9f9e79b8280fd2d1c10bb11051d3546f6`. The target image ID was `sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b`. [Build recipe](../docker/cuda.Dockerfile) · [NVIDIA CUDA Toolkit archive](https://developer.nvidia.com/cuda-toolkit-archive)

Build the image with `docker build -t algo-evolve-cp2:cuda13.5.1 -f docker/cuda.Dockerfile docker`. Run these commands from the repository root inside the image with GPU access and a writable checkout mounted at `/work`.

```sh
cmake -S . -B build-cuda -DALGO_EVOLVE_CUDA=ON
cmake --build build-cuda --parallel 6
ctest --test-dir build-cuda --output-on-failure
build-cuda/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend reference
build-cuda/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend cuda
build-cuda/algo-evolve plan --config docs/fixtures/recall-run-v1.json --backend cuda
build-cuda/algo-evolve smoke --config docs/fixtures/recall-run-v1.json --backend cuda --out measurement-0e33904/vm
build-cuda/algo-evolve smoke --config measurement-0e33904/ring.json --backend cuda --out measurement-0e33904/ring
```

For the ring command, the run used a copy of the stock manifest with profile `ring-lut-v1`, population 1, founder names `["recall"]`, catalog `../docs/fixtures/platform-v1.json`, and the VM-only `private_words` field removed. Use fresh smoke output directories for each replay. The `cuda_cli` CTest entry creates both profile configurations automatically.

The target measurement interval was 2026-12-08 21:59:22.514–21:59:27.361 UTC, covering both conformance commands, planning, both smoke commands and the two refusal checks. The raw plans, resolved manifests, smoke summaries, hashes and diagnostics are retained under `~/.cache/algo-evolve/checkpoint-2.kbVH3CnE/measurement-0e33904/` in robot1-x's Ubuntu WSL environment. Full-load throughput characterization belongs to Checkpoint 5.
