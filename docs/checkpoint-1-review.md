# Checkpoint 1 review

**Accepted for reference execution.** Reviewed `634e56b1bc9903fe5c4490865880bf52f3eaeef9` on Linux x86-64 with GCC 14.2 and CUDA disabled. This is the scalar oracle for Checkpoint 2. The design review also uses it to test two new evaluator-only dictionary programs. Population evolution, durable restoration and target GPU performance have their own acceptance gates. [Reviewed implementation](https://github.com/brifl/algo-evolve/commit/634e56b1bc9903fe5c4490865880bf52f3eaeef9) · [Revised research design](evolution-experiments.md)

| Check | Observed result |
| --- | --- |
| `conform --backend reference` | 8/8 supplied recall cases on each substrate. Each VM case used 45 primitives across slices 1, 2, 3, 4, 7 and 64. Each ring case used 20 cell updates. The five-cell short-slice case yielded without committing a tick. |
| Call state, charges and faults | The nested call paused at work 4 with r3=12 and active positions (1,1), (0,1). An in-memory copy resumed to output 22 at work 8. Exact-fuel completion, faulted staged output, argument aliasing, tier charges and Philox vectors passed. Fresh-process restore remains a Checkpoint 4 test. |
| CLI and resolver | Both CTest entries passed, including all seven Python CLI cases. The example plan resolved to logical SHA-256 `c923ac90c18f2457c48948666c0be7d2f466a18acec670c741532660c87eeb8b`. |
| Deliberately wrong expectation | In a temporary copy of the vector, changed the first expected VM charge from 45 to 46. The CLI exited 1 at `recall[0,0,0].vm slice=1 vm_work: expected 46, actual 45`. |
| Scope of these results | The supplied recall programs and four-frame perceptron trace executed. The CLI explicitly skips generation and device capacity at this checkpoint. Actual mutation yields, autonomous births and 4090 measurements are still open. |

## Replay the dictionary controls

The new design fixture contains ordinary bytecode under `evaluator_only` and six directed histories. Both programs construct a mutable dictionary from sixteen initially zero words. The standalone review probe links the same scalar engine used by the CLI. From the repository root, run the normal reference checks followed by the probe. The include flag supports the CMake-fetched headers as well as a standard system installation.

```sh
cmake -S . -B build -DALGO_EVOLVE_CUDA=OFF
cmake --build build
ctest --test-dir build --output-on-failure
build/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend reference
build/algo-evolve plan --config docs/fixtures/recall-run-v1.json --backend reference
c++ -O2 -std=c++20 -Isrc -Ibuild/_deps/nlohmann_json-src/include \
  tests/dictionary_witness.cpp src/data.cpp src/genome.cpp src/engine.cpp \
  -lcrypto -o build/dictionary-witness
build/dictionary-witness docs/fixtures/dictionary-v1.json
```

Both controls passed all six directed histories at all six VM slice sizes, including branches copied from the same two-insert state. A cold GET of key 4097 returned 0. The same GET after the prefix returned 8, encoding the stored value 7. Both also agreed with an independent evaluator map on all 1,728 length-three histories over three keys and four actions per key (GET, DELETE, PUT zero, PUT 65,535). The longer traces cover full capacity, an interior hole, overwrite, delete, reinsertion, and cache invalidation. The hot-key trace consumed 490 primitives and 11 distinct words for scanning and 435 primitives and 13 words with caching. An independent per-primitive budget calculation found 3 versus 4 affordable reads at the low price and 4 versus 1 at the high price (plain versus cached). This replay checks the expected behavior for a future budget enforcer. These are feasibility and pressure controls. A discovery result additionally requires lineage provenance, held-out transfer and a causal state intervention. [Fixture](fixtures/dictionary-v1.json) · [Review probe](../tests/dictionary_witness.cpp)

## Next Codex checkpoint

> Implement Checkpoint 2 only on the current main branch. Read AGENTS.md, docs/platform-v1.md, and the Checkpoint 2 row of docs/conformance-v1.md. Use the accepted scalar implementation as the comparison oracle. Implement bounded CUDA execution and device admission for both existing profiles. Exercise the recall, nested-yield, exact-fuel, fault, ring short-slice and pricing cases on both backends. Compare sampled logical states and counters across legal slices and physical batch sizes. Run the synthetic admission examples, then the real device planner and a bounded smoke workload on the RTX 4090 with the latest supported stable toolkit. Preserve the v1 fixture and the example manifest’s logical SHA-256. Commit the verified checkpoint and return for review before starting Checkpoint 3.

On the target machine, run the following after the CUDA backend exists.

```sh
cmake -S . -B build-cuda -DALGO_EVOLVE_CUDA=ON
cmake --build build-cuda --parallel
build-cuda/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend reference
build-cuda/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend cuda
build-cuda/algo-evolve plan --config docs/fixtures/recall-run-v1.json --backend cuda
```

Return with the commit and exact commands, the driver/toolkit, the CPU/CUDA comparison and first divergence if any, and the actual device plan including batch chosen, live/reserved/peak bytes and configured ceiling. Include the synthetic boundary (266 fit, 267 exceed the example ceiling), a workload-limited plan, and the one-world refusal. The synthetic allocations are test inputs. Characterize full-load throughput at Checkpoint 5. If the implementation environment lacks the 4090, complete and mark the host checks, then identify the exact target command and missing measurements. The hardware gate closes when those outputs have been reviewed. [Checkpoint definitions and sizing example](conformance-v1.md#capacity-and-performance)
