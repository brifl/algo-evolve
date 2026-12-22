# algo-evolve

Could a population of small programs discover a perceptron if its world supplied only arithmetic, memory, and examples? The aim of **algo-evolve** is to discover algorithms and data structures through evolution on a single GPU. A useful discovery is something we can extract, run on fresh inputs, and explain well enough to tell what it does and what it costs.

**[Current state](docs/current-state.md) · [Research rotation and backlogs](docs/research-roadmap.md) · [Checkpoint 30 — Engineering and Optimization](docs/checkpoint-30-review.md)**

The first unseeded discovery campaign reached its milestone. In 64 matched pairs, seven independent starts produced a lineage that kept an earlier memory ability while gaining another at sampled generations. [One six-instruction program](docs/checkpoint-20-review.md#the-four-full-service-islands) handled two interleaved channels. The controlled laboratory now lets us test how that behavior arose.

An experiment can supply an initial instruction library, start with primitives and let a vocabulary evolve, or even let execution order emerge from local updates. Seed instructions can change or disappear in descendants. We want to see which small operations arise independently and whether giving them to a fresh population helps it solve a new task sooner.

Checkpoint 4 passed recovery and inspection checks on the RTX 4060 Laptop GPU and RTX 4090. In a separate CPU experiment, 17 of 32 selected five-cell populations evolved perfect recall on the trained schedule, compared with 1 of 32 under neutral breeding. Only three of the 17 first solutions stayed perfect when we varied the delay. [See how one lineage acquired memory before its score improved](docs/recall-probe.md)

Both GPUs reproduced the supplied learner's 7,539 correct answers out of 8,192 development queries with true feedback and 4,102 with all-zero feedback. The RTX 4090 delivered 91,780 completed recall episodes/s with full history and periodic saves in the widest test. [Checkpoint 5 review](docs/checkpoint-5-review.md) · [Recommended next experiment](docs/checkpoint-5-review.md#my-recommendation-for-the-next-experiment) · [Proposed pilot budget](docs/checkpoint-5-review.md#proposed-discovery-budget) · [Reproduce the desktop report](docs/checkpoint-5-run.md#read-the-result)

**[Checkpoint 6](docs/checkpoint-6-review.md)**. Eligible mutations produced 43 service gains versus 11 for baseline in the [paired dictionary pilot](docs/dictionary-pilot-v1.md). Every gain changed silence to zero. Two edits made memory sensitive to values, but the next unrelated write erased the difference. None of the 16 winners retrieved a present value. [Inspect the verified run](docs/checkpoint-6-run.md#verify-on-return) · [Recommendations for scaling and search](docs/checkpoint-6-review.md#my-recommendation)

**[Checkpoint 7](docs/checkpoint-7-review.md)** found a branch that kept writing incoming values for 14 generations. Within each lifetime the next unrelated write erased the difference. None of the four arms produced a verified origin in 32 matched starts. Deferring cost kept more writers in play, but every deferred champion remained the initial winner. [Review the evidence](docs/checkpoint-7-run.md#verify-the-completed-run) · [Proposed next comparison](docs/checkpoint-7-review.md#my-recommendation)

**[Checkpoint 8](docs/checkpoint-8-review.md)** found two ways to protect a first value across later writes. Both arose under shuffled slot priority, in 2 of 64 starts versus 0 of 64 with fixed priority. Neither program used the value to answer a query. [Frozen analysis plan](docs/slot-priority-v1.md) · [Verification and costs](docs/checkpoint-8-run.md#completed-run) · [Why a one-edit read scored worse](docs/retention-probe.md) · [Checkpoint 9 handoff](docs/checkpoint-9-handoff.md)

**[Checkpoint 9](docs/checkpoint-9-review.md)** found a one-edit lead for each child on two hand-written repair routes. Both shortest repairs passed the birth panel and failed on fresh keys. Both full readers passed all 6,912 one-key traces each, then returned stale values on every update. [Frozen comparison](docs/repair-v1.md) · [Evidence](docs/results/checkpoint-9/study.json) · [Why one shortcut beat a full reader on 896 panels](docs/key-role-probe.md) · [Checkpoint 10 handoff](docs/checkpoint-10-handoff.md)

**[Checkpoint 10](docs/checkpoint-10-review.md)** automatically found two-edit repairs for both supplied readers. Each passed 4,608/4,608 fresh retention, update and one-key traces. Both still failed live deletion and retrieval of the second key. [Frozen protocol](docs/replacement-v1.md) · [Selected programs](docs/results/checkpoint-10/selection.json) · [Fresh results](docs/results/checkpoint-10/challenge.json) · [Proposal odds and read timing](docs/repair-access.md)

**[Checkpoint 11](docs/checkpoint-11-review.md)** found that delaying the first read gave one supplied intermediate 4.785 more mutation opportunities on average. A mutation let one lineage update a value when its key matched. A later edit saved one primitive per frame. Both passing choices shared that origin. [Paired results](docs/results/checkpoint-11/blocks.csv) · [Archive verification](docs/checkpoint-11-run.md) · [Why the winning family survived](docs/first-touch-probe.md) · [Checkpoint 12 GPU experiment](docs/checkpoint-12-handoff.md)

**[Checkpoint 12](docs/checkpoint-12-review.md)** found that rewarding memory savings increased the late-read advantage by 3.408 mutation opportunities per population. Both the opening and later contests mattered. One family repaired updates after three changes to unused code. [Paired results](docs/results/checkpoint-12/blocks.csv) · [Passing lineage](docs/results/checkpoint-12/reader-229.json) · [Archive verification](docs/checkpoint-12-run.md) · [Replay of the two repairs](docs/library-access.md) · [Checkpoint 13 archive study](docs/checkpoint-13-handoff.md)

**[Checkpoint 13](docs/checkpoint-13-review.md)** found that parent availability accounted for 84% of the difference in access to a useful edit at the original mutation odds. Library changes accounted for the rest. Three near misses had just 16 distinct chances to correct an input port. [Offline verification](docs/checkpoint-13-run.md) · [Tournament replay](docs/checkpoint-13-review.md#independent-design-review) · [Checkpoint 14 GPU experiment](docs/checkpoint-14-handoff.md)

[Measurement contract](docs/checkpoint-5-handoff.md) · [Recovery results](docs/checkpoint-4-review.md) · [Generation results, extracted child and replay](docs/checkpoint-3-review.md) · [RTX 4090 results](docs/checkpoint-2-review.md) · [Reference review](docs/checkpoint-1-review.md) · [Research design](DESIGN.md) · [Platform contract](docs/platform-v1.md)

**[Checkpoint 14](docs/checkpoint-14-review.md)** confirmed repairs in 47 of 2,560 populations with four contestants and 9 with two. In ten cases a cheaper final winner lost behavior its parent had already mastered. [Paired results](docs/results/checkpoint-14/pairs.csv) · [CPU replay](docs/checkpoint-14-run.md) · [Elapsed time and scale limits](docs/checkpoint-14-scale.md)

**[Checkpoint 15](docs/checkpoint-15-review.md)** found 919 confirmed final winners under Spread versus 457 under Repeat in 32,000 fresh pairs. Among final winners with a perfect selection score, 99.78% passed fresh cases under Spread versus 52.17% under Repeat. [Ancestry audit](docs/checkpoint-15-review.md#what-survived-an-earlier-success) · [Checkpoint 16 throughput and progress](docs/checkpoint-16-handoff.md)

**[Checkpoint 16](docs/checkpoint-16-review.md)** overlapped CPU verification with GPU challenges. Verified throughput rose 23.45% and 23.09% on the RTX 4090, with identical engineering results. [Benchmark and live status commands](docs/checkpoint-16-review.md#reproduce-the-engineering-check) · [Hardware report](docs/results/checkpoint-16/benchmark.json)

**[Checkpoint 17](docs/checkpoint-17-review.md)** found working programs in 919 Spread-trained final banks versus 595 Repeat-trained banks. A fresh Spread election chose a working program in 1,513 of the 1,514 banks containing one. [Verified report](docs/results/checkpoint-17/report.json) · [Validation amendment and run record](docs/checkpoint-17-run.md)

**[Checkpoint 18](docs/checkpoint-18-review.md)** found that removing the final cost tie-breaks rescued 318 passing winners and lost 21 on Repeat panels. Spread panels gained one and lost one, with cheaper winners under full pricing. [Verified brief](docs/results/checkpoint-18/summary.md) · [Offline verification and costs](docs/checkpoint-18-run.md) · [Discovery and survival proposal](docs/checkpoint-18-review.md#recommendation-for-distinguishing-discovery-from-survival)

**[Checkpoint 19 — Controlled Research](docs/checkpoint-19-review.md)** found that 919 Spread populations and 597 Repeat populations ever contained a repair. Only two Repeat populations lost all repairs. First appearance accounted for 322 of the 324 additional final successes. [Verified brief](docs/results/checkpoint-19/summary.md) · [Offline verification](docs/checkpoint-19-run.md#results)

**[Checkpoint 20 — Algorithm Discovery](docs/checkpoint-20-review.md)** confirmed cumulative memory on actual parent paths from seven of 64 independent starts. Four islands produced programs handling interleaved channel updates. Retention was checked every 64 births. [Protocol](docs/channel-memory-v1.md) · [Design recipe](configs/discovery/channel-memory-v1.json) · [Executables and compact results](docs/results/checkpoint-20/review.json)

**[Checkpoint 21 — Engineering and Optimization](docs/checkpoint-21-review.md)** verified overlapped search and restart parity. Five search workers on the 4090 improved verified throughput by 12.2% over four on the same 512-round fixture.

**[Checkpoint 22 — Controlled Research](docs/checkpoint-22-review.md)** confirmed four first reread gains. Removing the one traceable earlier edit broke writing in general. Two edits entered factored code and one arrived with two-channel service. [Brief](docs/results/checkpoint-22/summary.md) · [Offline verification](docs/checkpoint-22-run.md)

**[Checkpoint 23 — Algorithm Discovery](docs/checkpoint-23-review.md)** found one unseeded origin for two-channel storage with zero replacement in 256 independent starts. Island 241 matched the direct-index control's work and bill. That campaign fell short of two origins. [Verified brief](docs/results/checkpoint-23/summary.md) · [Programs and evidence](docs/results/checkpoint-23/review.json) · [Offline verification](docs/checkpoint-23-run.md#verified-completion) · [How the two environments rank four programs](docs/checkpoint-23-rank-probe.md)

**[Checkpoint 24 — Engineering and Optimization](docs/checkpoint-24-review.md)** doubled verified search throughput on the fixed RTX 4090 engineering workload. Smaller CUDA breeding blocks cut pipeline time by 37.47% with matching effort, scientific records and cold recovery. [Compact results](docs/results/checkpoint-24/comparison.json) · [Reproduction](docs/checkpoint-24-review.md#reproduce-and-verify)

**[Checkpoint 25 — Controlled Research](docs/checkpoint-25-review.md)** found that switching from operation to payload at birth 2,000 lost zero replacement with no immediate saving. Ordinary service first became 32 credits cheaper at 2,020. [Decoded edits and costs](docs/results/checkpoint-25/ledger.md) · [Offline verification](docs/checkpoint-25-run.md)

**[Checkpoint 26 — Algorithm Discovery](docs/checkpoint-26-review.md)** verified four independent origins of operation-sensitive two-channel storage in 512 fresh starts. Two matched the direct-index control’s work and bill. A third stored the incoming payload on every request and restored the old word on reads. [Read-and-restore test](tests/test_spacing_paths.py)

**[Checkpoint 27 — Engineering and Optimization](docs/checkpoint-27-review.md)** grouped independent CPU checks. Confirmation time fell 36.6% and timed pipeline cost fell 7.7% on the engineering fixture. All four trials and a cold restart matched the original study.

**[Checkpoint 28 — Controlled Research](docs/checkpoint-28-review.md)** found that an unused argument in a temporary definition changed the effect of the next mutation. The observed insertion repaired all 240 address pairs. Changing only that argument in the parent left at most 16 pairs correct after the same insertion.

**[Checkpoint 29 — Algorithm Discovery](docs/checkpoint-29-review.md)** found no one-entry nominee in either arm across 512 matched starts. Opaque 377 retained values but ignored the key. It lost all four tournaments it entered despite answering 46 of 48 queries correctly. [Programs and draws](docs/results/checkpoint-29/review.json) · [Archive verification](docs/checkpoint-29-run.md#verified-completion)

**[Checkpoint 29.1 — Algorithm Discovery](docs/checkpoint-29-1-review.md)** tested minimum rates and total accuracy against that archived control. Each rule produced five verified Addressed successes. Both preserved repeated recall in Opaque 377, but neither produced a verified Opaque association. [Compact evidence](docs/results/checkpoint-29-1/review.json) · [Run record](docs/checkpoint-29-1-run.md#verified-completion)

A [look inside the rereaders](docs/checkpoint-29-1-memory.md) found that ten of 14 selected programs still held the previous value after overwriting it. Another held the sum of the two values. The next answer depended on the current value in the tested histories. [Checkpoint 30](docs/checkpoint-30-review.md) reduced screening time by 35.91% on engineering inputs.

## Run an experiment

From Ubuntu on robot1-x, use one command to launch a detached Docker job, follow an active one or print a completed report. This example reads the completed benchmark without running it again.

```sh
cd ~/src/algo-evolve && ./run 30
```

The monitor prints elapsed time, current phase, percentage and counts every 30 seconds. Percentages refer to the current phase. The benchmark also shows completed steps across trials. On success the runner verifies the receipt and prints the report. A missing or invalid receipt cannot produce a successful completion.

- **Reconnect** by repeating the command. Ctrl+C disconnects the monitor and leaves Docker running.
- **Resume** a stopped job by adding `--resume` with the same mode and machine, for example `./run 30 --resume`. The runner uses the original release and remaining budget. A failed job prints the resume command and a command for the last log lines.
- **Choose a run** with `./run --help`. Checkpoints 20, 23, 26, 29 and 29.1 share discovery options, for example `./run 29.1 --engineering`. A fresh scientific run requires an operator-approved `--budget-seconds`. Checkpoint 30 uses a fixed engineering budget and supports `--smoke` for the restart fixture.

For a new discovery protocol, register its launcher and task in [`DISCOVERY`](tools/run_experiment.py). For a different archive layout, adapt `Run` to the existing launcher and receipt reader. Exercise launch, reconnect, failure and resume in the [operator tests](tests/test_run_experiment.py) before handoff.

## Run the reference checks

From the repository root on Linux or Ubuntu under WSL2, use a C++20 compiler, CMake 3.24 or newer, and the OpenSSL development package. CMake uses an installed nlohmann_json 3.11 package or fetches a hash-pinned release. Python 3 enables additional CLI regression checks in CTest.

```sh
cmake -S . -B build -DALGO_EVOLVE_CUDA=OFF
cmake --build build
build/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend reference
ctest --test-dir build --output-on-failure
build/algo-evolve plan --config docs/fixtures/recall-run-v1.json --backend reference
```

`conform` reports the first differing case and field and exits nonzero. It exercises the supplied programs and rings, the evaluator-only perceptron trace, and the synthetic capacity vector. It also verifies scripted and seed-1 breeding, branch rebasing, offspring hashes and independent replay.

`plan` prints the resolved reference manifest and logical SHA-256. Redirect stdout to save it. Explicit catalog founders are resolved relative to the manifest and hashed in slot order. A founder object of `{"generator":"lab-v1"}` generates the initial population from each replicate's domain-1 stream. For VM tier pricing, `a` and `k` are parallel arrays beginning at tier 1. Omitted trailing tiers have zero scale and preferred size. For the five-site recall ring, `max_ring_length` defaults to five.

## Run the bounded CUDA workload

The CUDA build targets compute capability 8.9 by default. It uses CUDA 13.2 or newer for the driver-reported memory pool limit. The container recipe supplies the CUDA 13.5.1 compiler and build dependencies. [Dockerfile](docker/cuda.Dockerfile)

```sh
cmake -S . -B build-cuda -DALGO_EVOLVE_CUDA=ON
cmake --build build-cuda --parallel
build-cuda/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend cuda
build-cuda/algo-evolve plan --config docs/fixtures/recall-run-v1.json --backend cuda
build-cuda/algo-evolve smoke --config docs/fixtures/recall-run-v1.json --backend cuda --out runs/cp2-vm
```

`plan` warms the kernels, admits complete replicates, reserves their arena, initializes the episode lanes, and releases the reservation on exit. Its JSON gives the live payload, arena request, measured current and peak pool backing, and estimated attributable peak including the context allowance. The estimate uses 512 MiB for the primary context plus any free-memory decrease during kernel warmup. A separate free-memory check protects external headroom.

`smoke` evaluates the explicit founders on the eight recall episodes in every requested replicate. It saves the resolved manifest in a fresh output directory before stepping. Genomes, episode state, inputs and scoring stay on the GPU across slices. The host reads a continuation flag and the completed batch counters. The CUDA conformance path additionally copies individual logical frontiers for comparison.

## Run a population and replay a child

```sh
build-cuda/algo-evolve run --config configs/recall-laptop.json --backend cuda --out runs/seed1
build-cuda/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend cuda --out runs/factored
build-cuda/algo-evolve replay --candidate runs/factored/child.json
```

Use a fresh output path. Each replicate directory holds one versioned JSON record per evaluated generation, including per-slot costs, parentage, edits and material hashes. The result file reports totals and measured device plans. Both profiles support `--backend reference` for population runs. [Empty-library laptop preset](configs/empty-laptop.json) · [Desktop preset](configs/empty-desktop.json)

## Pause, resume and inspect a run

```sh
exe=build-cuda/algo-evolve
"$exe" run --config configs/empty-laptop.json --backend cuda --out runs/cp4 --pause-after-generations 2
"$exe" resume --checkpoint runs/cp4/checkpoints/latest --backend cuda --slice-work 7 --batch-cap 1
"$exe" inspect --run runs/cp4 --format text
"$exe" inspect --run runs/cp4 --select 0,7,30
```

`--pause-after-generations N` counts scored replicate-generation records in this process. SIGINT and SIGTERM request a save at the next such boundary. A normal exit publishes a final checkpoint. The observation interval controls additional periodic saves. Resume verifies the manifest, founder material, acknowledged outputs and chunks, and re-admits work on the recorded backend. A completed resume returns its stored result. If a chunk fails verification, the error identifies the section. A retained checkpoint can be selected by its directory under `checkpoints/`. After a quota refusal, `resume --disk-quota-bytes N` can raise the physical allowance.

For a live boundary use `run --pause-at-work N`. This offers N units in the first frame to each episode of the first founder world. On resume a larger N advances to that absolute work position within the frame. A completed tick or primitive that closes the frame leaves the next input pending. Inspect the paused state with `inspect --run DIR --select REP,0,SLOT --episode E`.

The terminal view shows the winner and population means for each generation. JSON inspection includes the selected material, parent, edit, costs and scalar replay. The observation setting `trace_episode_ids` can additionally retain actual backend observations for selected lanes (`8 * slot + recall case` within each replicate and generation). Progress samples go to stderr through a one-entry queue. The result records delivered and dropped counts for the finishing process. [Checkpoint 4 review and reproduction](docs/checkpoint-4-review.md)

## Research goals

- **Storage and knowledge encoding.** Evolve ways to retain observations, retrieve them later, and represent relationships in limited memory. An embedding is one possible outcome.
- **Computation and algorithm execution.** Evolve procedures that apply stored knowledge to new inputs, or that interpret and execute another procedure supplied as data.
- **Knowledge transformation (long term).** Study whether lineages or individual programs reorganize existing knowledge to make later computation cheaper or more adaptable. A further question is whether they can evolve reusable ways of discovering better representations. [Future experiment](docs/knowledge-transformation.md)
- **[Hierarchical composition and evolvability](docs/hierarchical-composition.md)** (long term). Can inherited components make useful future mutations more likely? In an [offline probe](docs/vocabulary-probe.md), changing an unused argument left current performance intact but changed which mutations could double an input.
- **[Evolving environments](docs/environment-search.md)** (long term). Can small tournaments identify pressures and schedules that help fresh populations discover useful algorithms at larger scales?
- **Strategic learning.** Discover when to request information, update a belief, or act using what has already been learned.
- **Reproduction, resource use, and competition.** Study digital organisms that construct viable descendants and compete for the resources needed to keep a lineage alive.

## Discovery experiments

Our first search asked programs to build a dictionary in blank memory. On a fixed workload, a supplied program with a one-entry cache saved 55 primitives and touched two additional words. Changing the price of memory reverses which program is cheaper. The first pilot used fresh keys and empty-library founders under a fixed search budget. Seed transfer is a later comparison. A later habitat tests whether a digital organism can pay to construct descendants that go on to reproduce. [Experiment designs and controls](docs/evolution-experiments.md)

The hidden-boundary experiment draws a different line for each lifetime. A program sees points on a plane, guesses which side they fall on, and receives the correct answers during teaching. It then classifies fresh points without feedback. Evolution can pass a learning procedure to the next generation. Each newborn must learn its own line.

A hand-written perceptron gives us a reference for accuracy, examples consumed, memory, and execution cost. An evolved program that performs well could have rediscovered a perceptron or found another way to solve the task. Replaying the program and changing its learned state lets us investigate which happened.

## Development and target machines

Use the same Linux CUDA development image on the RTX 4060 Laptop GPU (32 GB system RAM) and the RTX 4090 workstation. The laptop example starts at a 4 GiB VRAM ceiling with 1 GiB of external headroom. It runs the same four founders and seed as the desktop example. Scale independent replicates on the desktop once the small run agrees. [Laptop manifest](configs/recall-laptop.json) · [Docker workflow](docs/checkpoint-3-handoff.md#one-docker-toolchain-two-run-sizes)

The NVIDIA RTX 4090 will run the simulation with a configurable budget inside its 24 GB of VRAM. The Intel Core i7-13700 will manage experiments, logging, and visualization. The 64 GB of system RAM will support analysis and checkpoint staging, and the 4 TB SSD will store snapshots and discoveries.

## License

[MIT License](LICENSE).
