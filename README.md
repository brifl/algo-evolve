# algo-evolve

Could a population of small programs discover a perceptron if its world supplied only arithmetic, memory, and examples? The aim of **algo-evolve** is to discover algorithms and data structures through evolution on a single GPU. A useful discovery is something we can extract, run on fresh inputs, and explain well enough to tell what it does and what it costs.

An experiment can supply an initial instruction library, start with primitives and let a vocabulary evolve, or even let execution order emerge from local updates. Seed instructions can change or disappear in descendants. We want to see which small operations arise independently and whether giving them to a fresh population helps it solve a new task sooner.

Checkpoint 1 implements the scalar reference for both execution profiles. Both passed the eight recall cases. The next checkpoint compares CUDA execution against this reference on the RTX 4090. [Checkpoint review and Codex handoff](docs/checkpoint-1-review.md) · [Research design](DESIGN.md) · [Platform contract](docs/platform-v1.md)

## Run the reference checks

From the repository root on Linux or Ubuntu under WSL2, use a C++20 compiler, CMake 3.24 or newer, and the OpenSSL development package. CMake uses an installed nlohmann_json 3.11 package or fetches a hash-pinned release. Python 3 enables additional CLI regression checks in CTest.

```sh
cmake -S . -B build -DALGO_EVOLVE_CUDA=OFF
cmake --build build
build/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend reference
ctest --test-dir build --output-on-failure
build/algo-evolve plan --config docs/fixtures/recall-run-v1.json --backend reference
```

`conform` reports the first differing case and field and exits nonzero. It exercises the supplied programs and rings, including the evaluator-only scalar trace. Population breeding and device admission have later checkpoints.

`plan` prints the resolved reference manifest and logical SHA-256. Redirect stdout to save it. This checkpoint accepts explicit catalog founders in slot order, resolves their paths relative to the manifest and hashes the canonical bytes of each founder. For VM tier pricing, `a` and `k` are parallel arrays beginning at tier 1. Omitted trailing tiers have zero scale and preferred size. For the five-site recall ring, `max_ring_length` defaults to five.

## Research goals

- **Storage and knowledge encoding.** Evolve ways to retain observations, retrieve them later, and represent relationships in limited memory. An embedding is one possible outcome.
- **Computation and algorithm execution.** Evolve procedures that apply stored knowledge to new inputs, or that interpret and execute another procedure supplied as data.
- **Strategic learning.** Discover when to request information, update a belief, or act using what has already been learned.
- **Reproduction, resource use, and competition.** Study digital organisms that construct viable descendants and compete for the resources needed to keep a lineage alive.

## Discovery experiments

The first search will ask programs to build a dictionary in blank memory. On a fixed workload, a supplied program with a one-entry cache saved 55 primitives and touched two additional words. Changing the price of memory reverses which program is cheaper. Evolution will face the same choice with fresh keys, empty-library and seeded founders, and a fixed search budget. A later habitat tests whether a digital organism can pay to construct descendants that go on to reproduce. [Experiment designs and controls](docs/evolution-experiments.md)

The hidden-boundary experiment draws a different line for each lifetime. A program sees points on a plane, guesses which side they fall on, and receives the correct answers during teaching. It then classifies fresh points without feedback. Evolution can pass a learning procedure to the next generation. Each newborn must learn its own line.

A hand-written perceptron gives us a reference for accuracy, examples consumed, memory, and execution cost. An evolved program that performs well could have rediscovered a perceptron or found another way to solve the task. Replaying the program and changing its learned state lets us investigate which happened.

## Target workstation

The NVIDIA RTX 4090 will run the simulation with a configurable budget inside its 24 GB of VRAM. The Intel Core i7-13700 will manage experiments, logging, and visualization. The 64 GB of system RAM will support analysis and checkpoint staging, and the 4 TB SSD will store snapshots and discoveries.

## License

[MIT License](LICENSE).
