# algo-evolve design

This working draft covers the research goals, the proposed simulation, and the evidence a run should produce. The target workstation, configurable resource budgets, GPU-resident simulation, and CPU-managed reporting are project requirements. The substrate, experimental protocols, and numerical targets below are proposals. Record each adopted decision here with its rationale and a way to test it. The implementation plan follows the design review.

## The first design decision

**What does an organism get for free?** The proposed starting point is a small, fixed instruction set with scalar arithmetic, comparison, branching, and indexed memory reads and writes. A candidate could build a weighted sum or maintain a table from those operations. We could inspect the program and count what it spends to do either.

The alternative is to define local update rules over memory cells and let instruction sequencing itself evolve. That makes the origin of execution an experimental question. It also changes how we identify an organism, a generation, and an executable discovery. The choice is open. The program model below describes the fixed-instruction proposal.

## Organisms, worlds, and inheritance

An organism has an inherited instruction sequence, an instruction pointer, bounded writable memory, and counters for execution and resource use. Its memory persists between observations within a lifetime. The world owns inputs, permitted actions, resource supplies, and feedback timing. Each run specifies the initial population, what a newborn inherits, and which state resets. Mutation can replace, insert, delete, or duplicate instruction sequences within a configured size limit.

Two experimental modes would share execution and accounting rules.

| Mode | Source of selection | What we can learn |
| --- | --- | --- |
| Laboratory | The simulator evaluates variants on controlled tasks and copies selected programs. | Isolate a capability, replay one genome across many lifetimes, and compare it with a known algorithm. |
| Ecology | Organisms acquire finite resources and spend them to construct offspring in a shared world. | Observe which replication, harvesting, and competitive strategies sustain a lineage. |

In the ecology, a parent would be able to read its representation and write a candidate offspring. The world defines when the offspring can run. Starting with a viable replicator tests improvements to reproduction. Starting with random material lets us study how replication first arises. For an origin claim, trace the first copying lineage back to its founders and check what they could already do.

## Capabilities and selection pressures

These are candidate task families. Each rewards an observable outcome and leaves the internal representation up to evolution.

| Capability | Example task | Evidence to collect |
| --- | --- | --- |
| Information storage | Recall key–value pairs after delays and intervening writes. | Retrieval accuracy, bytes used, and steps per lookup as the number of keys increases. |
| Knowledge encoding | Answer relationship queries about fresh examples under a shrinking memory budget. | Accuracy on unseen combinations at each byte budget. |
| Computation applying knowledge | Classify fresh points using feedback from earlier points. | Prediction accuracy as teaching examples accumulate. |
| Strategic learning | Choose whether to buy feedback in a world whose rules occasionally change. | Reward after feedback costs and time to adapt after a change. |
| Reproduction | Construct offspring capable of producing another generation. | Viable descendants and cost per successful birth. |
| Resource exploitation | Harvest from patches with different replenishment rates. | Net resources gained per unit of effort under new patch conditions. |
| Algorithm execution | Run a short sequence supplied as data and return its result. | Correct outputs for unseen instruction combinations and steps per result. |
| Competition strategy | Contest scarce resources against present and archived opponents. | Outcomes across opponents and starting positions. |

Retain successful lineages with different behaviors or cost profiles. A fast solution and a memory-efficient solution can both be worth preserving. A lineage archive also lets us replay intermediates that later acquired a more complex behavior.

## Calibration experiment — learning a hidden boundary

1. **Start a lifetime.** Reset working memory, sample a new line in two dimensions, and randomly assign the two class labels to its sides. Keep the line and random-generator state private to the world.
2. **Teach and evaluate.** During teaching, reveal a point's label after the program predicts. Then score predictions on fresh points with balanced classes and withhold their labels. Evaluate the same genome over many lines. Reserve separate seeds for final evaluation of extracted programs.
3. **Measure the controls.** Run a hand-written online perceptron built from the candidate primitives through the same interface and budgets. Keep its code in the evaluator's reference suite. Repeat candidate trials with teaching labels withheld to measure dependence on feedback. Compare evolutionary search with random program search at the same search budget. Record held-out accuracy, labels consumed, peak working bytes, and executed instructions.
4. **Test the mechanism.** Inspect high-performing programs for learned coefficients, a bias, and a thresholded weighted sum. Perturb a coefficient or disable the suspected update and replay the same inputs. A claim about rediscovering the classic perceptron learning rule also requires identifying its mistake-driven update. Preserve other mechanisms that generalize and compare their costs at matched accuracy.

Before a discovery run, use development trials to set the success threshold, the limits per lifetime, and the search budget. Report how often independent runs meet that threshold and how many GPU-hours they consume. A claim of novelty also needs a comparison of the extracted mechanism with known methods.

## Execution and hardware budgets

| Resource | Planned responsibility | Measurement |
| --- | --- | --- |
| NVIDIA RTX 4090 | Execute organisms, advance worlds, score trials, and apply selection and variation in batches on the GPU. | Completed trials per second for a stated workload and instruction limit. |
| 24 GB VRAM | Keep active worlds, genomes, working memory, random state, offspring, and temporary buffers on the device. | Live simulation bytes, total reserved bytes, and peak usage against the configured ceiling. |
| Intel Core i7-13700 | Configure runs, launch batches, log sampled results, and prepare visualizations. | Host work and transfer time per reporting interval. |
| 64 GB RAM | Hold bounded queues for metrics, analysis, and checkpoint staging. | Peak host memory and staging backlog. |
| 4 TB SSD | Store versioned checkpoints, lineage records, and extracted programs. | Checkpoint size, write time, and usage against a configurable retention quota. |

The proposed interpretation of the VRAM goal is **90–100% of the configured ceiling at full load**. A 20 GiB ceiling would target 18–20 GiB. Choose the ceiling from available memory after reserving headroom for other device users. Include runtime overhead attributable to the simulation, temporary workspaces, and checkpoint peaks in the ceiling. Scale the number of independent trials to fit. If a single specified world exceeds the ceiling, report the required memory before starting. Report useful live state separately from reserved capacity. A candidate's virtual memory and instruction costs are independent of how much space the GPU allocator reserves.

For laboratory trials, batch independent lifetimes of the same genome so adjacent GPU threads often encounter the same instructions. Bound the work in each execution interval so one looping organism cannot stall the population. Profile both uniform and branch-heavy workloads before choosing a population size or a scheduling scheme. The CPU can consume summaries between batches while the active worlds stay in VRAM.

## Run controls, snapshots, and replay

A run configuration records the substrate and world versions, seed, evolutionary settings, and resource budgets. A checkpoint at a defined simulation boundary captures the live population, world and organism state, pending events, counters, random-generator positions, and any archive that influences selection. Verify restore by comparing a resumed run with an uninterrupted run on the same recorded configuration and backend. Visualization should consume sampled data on the CPU with its own sampling state.

For an extracted discovery, save the genome, ancestry, execution rules, evaluation seeds, and resource measurements together. That record should let a later investigator replay the behavior, change one instruction, and measure the effect without rerunning the evolutionary search.

## Design review order

1. Settle the execution substrate, organism boundary, and inheritance rules.
2. Specify world interactions, selection and mutation, and the controls for the first experiment.
3. Settle GPU scheduling, memory accounting, and the throughput benchmarks for the target workstation.
4. Specify settings, observation, and checkpoint contents, then turn the reviewed decisions into an implementation plan.

## Research precedents

- Real et al. evolved a two-layer network and its backpropagation training procedure from mathematical operations. Their choice of primitives is a reference point for our substrate decision. [AutoML-Zero, ICML 2020](https://proceedings.mlr.press/v119/real20a.html)
- Agüera y Arcas et al. observed self-replicators emerge in several computational substrates. In one tested language, a replicator could be written but none emerged in the reported runs. This motivates measuring the frequency of discovery under a fixed budget. [Computational Life, 2024](https://arxiv.org/abs/2406.19108)
