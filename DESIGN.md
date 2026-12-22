# algo-evolve design

The first platform version is specified for implementation. Supplied sequencing and an initial instruction library are independent choices. Both supplied sequencing and local updates have a concrete execution profile, with bounded state and GPU work. A proposed future world becomes a requirement only when selected for a versioned experiment.

## Research direction

Use the [current state](docs/current-state.md) for live ownership and the [roadmap](docs/research-roadmap.md) for rotation, claim standards and deferred questions. Keep the controlled laboratory for reproducible comparisons. Add a discovery mode for long-lived independent populations. They share VM, charging, variation, evidence and replay contracts. The scientific unit in a matched discovery run is the independent starting pair. Track improvement of seeded material and transfer separately from unseeded origins.

[Checkpoint 19 — Controlled Research](docs/checkpoint-19-review.md) localized almost all of the final repair gap to first appearance. [Checkpoint 20 — Algorithm Discovery](docs/checkpoint-20-review.md) demonstrated sampled accumulation in seven of 64 independent starts. [Checkpoint 21 — Engineering and Optimization](docs/checkpoint-21-review.md) verified concurrent windows on separate fixtures. Use its measured schedule for compatible desktop workloads. [Checkpoint 22 — Controlled Research](docs/checkpoint-22-review.md) traced one first reread edit to a branch essential for writing. Two edits entered factored code and one arrived with two-channel service. Keep specific reuse, general dependence and unresolved ancestry separate.

[Checkpoint 23 — Algorithm Discovery](docs/checkpoint-23-handoff.md) keeps direct addresses and changes which replacement values occur during search. Compare paired starts with nonzero replacements alone or with zero included. Both arms face identical transfer cases and histories that differ only in the operation bit. Track whether a channel was written separately from its last value. A correct zero can mean either an unwritten channel or a successful replacement. Test each case explicitly.

[Checkpoint 24 — Engineering and Optimization](docs/checkpoint-24-review.md) adopts four threads per breeding block for discovery windows. Breeding accounted for 92% of measured CUDA spans. Distribute independent child edits across more blocks while preserving the generation-wide rank boundary, destination order and random streams. The [matched check](docs/checkpoint-24-review.md#matched-confirmation) requires unchanged scientific commitments, restart parity, bounded resources, higher verified throughput in both pairs, at least 5% pooled improvement and no increase in pipeline time.

[Checkpoint 25 — Controlled Research](docs/checkpoint-25-review.md) isolated the [pair 120 loss](docs/checkpoint-23-rank-probe.md). The [frozen adjacent edit](docs/results/checkpoint-25/plan.json) tied on ordinary bills and rank. Net savings appeared 20 births later. Attribute immediate effects by reversing and restoring the actual edit, comparing complete query vectors and reconciling each common panel across the path. A later saving alone cannot establish that the loss enabled it.

[Checkpoint 26 — Algorithm Discovery](docs/checkpoint-26-handoff.md) varies only panel order within matched 128-generation blocks. Use the same ordered lists of ordinary and zero-write panels. Alternate them or present them in two groups of 64, balancing the initial phases across fresh starts. Keep mutation coordinates tied to absolute generation. Separate availability on a sampled bank from retention in actual descendants and verified recurrence across independent starts. The [new recipe](configs/discovery/zero-spacing-v1.json) inherits the Checkpoint 23 assessment and adds descriptive operation twins covering all 16 addresses. [Four independent starts passed](docs/checkpoint-26-review.md). Keep first discovery, persistence of equivalent service and survival of the exact nominated lineage separate when comparing the solutions.

[Checkpoint 27 — Engineering and Optimization](docs/checkpoint-27-review.md) adopted grouped CPU confirmation for zero-spacing after exact scientific and restart parity and a 7.7% engineering pipeline saving. Opt in per protocol. Freeze the choice at launch and require matching admission and restart settings. Preserve every occurrence, cost and comparison. Commit one island at a time and recompute only pending checks on resume.

[Checkpoint 28 — Controlled Research](docs/checkpoint-28-review.md) demonstrated a useful dependence on the binding of a previously unused argument. Keep the exact call, operand aliases and primitive expansion in lineage evidence even when the final program is flat. Count equivalent spellings separately from distinct repairs. An intervention on one selected mutation cannot establish faster population adaptation.

[Checkpoint 29 — Algorithm Discovery](docs/association-v1.md) pairs addressable and opaque labels on identical operation and value histories. The private oracle tracks two external keys and explicit writes. Organisms see the raw key. Require independent joint ABF confirmation, transfer, changed-key and private-state interventions because a one-word reader can pass a decoy after zero replacement. Keep C out of search and nomination. Count distinct verified Opaque origins and report the paired contrast separately. [Engineering evidence](docs/checkpoint-29-run.md) supports grouped checks with independent arm caches.

[Checkpoint 29.1 — Algorithm Discovery](docs/checkpoint-29-1-handoff.md) tests minimum hit rates and total accuracy on the original matched starts. Reuse the archived minimum-count control. Keep zero frequency, key regimes and qualification fixed. [The pinned policies](configs/discovery/association-selection-v1.json) share an ordering for elites and tournaments. Count all offered answers, including those after a stop. Resolve equal hits and completion by coverage before deferred costs so the preference between a one-class and a two-class answer is symmetric. [Check the winners independently](tests/test_selection.py) and compare the same sampled banks. These comparisons are exploratory and leave production defaults intact.

[Checkpoint 30 — Engineering and Optimization](docs/checkpoint-30-handoff.md) retains verified progress from 29.1 and checks stalls and recovery. The [profile](docs/checkpoint-30-run.md#baseline-profile-and-target) found VM exchange dominated screening. The [benchmark](configs/benchmarks/screen-v1.json) overlaps two independent blocks within one scoped lookup and preserves the coordinator's original commit order. Require identical studies, scoped proofs and replay, both paired screen improvements, at least 10% pooled savings and no post-search regression before adoption. Production still uses serial screening.

The [matched 377 contest](docs/checkpoint-29-1-review.md#where-selection-changed-the-outcome) confirmed a survival difference. Neither new ordering established an Opaque association. The [memory probe](docs/checkpoint-29-1-memory.md) shows why future tests must distinguish information present in state from information that changes behavior. Vary written and queried keys independently, compare matched states and answers, and count actual opportunities to reproduce. Keep the existing production rule pending fresh evidence.

| Implementation question | Governing document |
| --- | --- |
| What state changes, what is charged, what fits on the device, and how does a run resume? | [Platform contract v1](docs/platform-v1.md) |
| How do founders, mutation, selection, seed transfer, and the first research protocol work? | [Laboratory and evolutionary experiments v1](docs/laboratory-v1.md) |
| How will we measure resourcefulness, useful mutations, constructed memory and autonomous reproduction? | [Experiments after the scalar checkpoint](docs/evolution-experiments.md) |
| What exact outputs should Codex reproduce, and in what build order? | [Conformance and implementation handoff](docs/conformance-v1.md) · [Test vectors](docs/fixtures/platform-v1.json) · [Example run configuration](docs/fixtures/recall-run-v1.json) |

The versioned contracts govern the first build. The sections below explain the research intent and the larger set of experiments. The selected defaults are specific to v1 and can be varied in a separately identified treatment.

## Starting conditions

A run declares its primitive rules, how control advances, and the material given to its founders. The primitive rules and their costs have fixed meanings during that run. Seeds are ordinary, heritable material that a lineage may use, change, or lose. The two settings below can vary independently.

| How execution proceeds | Empty instruction library | Seeded start |
| --- | --- | --- |
| Supplied sequencer | A small machine orders primitive operations. The population can evolve its first callable composites. | Founders receive named compositions of those primitives. Descendants can edit them and invent others. |
| Local updates | Cells follow the specified neighborhood and update rules. Any ordering of operations must arise through their interactions. | Founders receive patterns encoded in the same cells, possibly including a sequencer. A pattern takes effect through ordinary local updates. |

In a sequenced experiment, a fixed-vocabulary control can freeze changes to instruction definitions while the rest of the genome evolves. Record the founder material separately from the random-number seed so we can reproduce exactly what was supplied.

## Small instructions and tiers of composition

In a sequenced world, a composite instruction has operands, a body, and observable effects on outputs and memory. Mutations can factor a fragment into a callable definition, invoke it from a new site, copy and edit it, or inline it again. A post-run analysis can suggest a useful fragment for a future seed. To count it as an instruction the population evolved, look for the lineage that actually built and invoked it.

**First sequenced profile.** Primitives occupy tier 0. A definition sits one tier above its highest-tier constituent and may invoke only lower tiers. Its minimum two-constituent body excludes single-call forwarding aliases. An experiment can impose a maximum number of direct constituents per tier, a size-dependent price, or both. A bound on depth, stored definitions, and primitive work per execution interval keeps the GPU workload bounded. The program can still repeat a small instruction many times.

| What incurs a cost | Proposed accounting |
| --- | --- |
| Carrying code | Count the encoded program, each retained definition and dependency once per genome, and the references at its call sites. Founders and descendants use the same prices. |
| Running code | Charge every primitive actually executed, including work inside nested calls. Check the remaining execution budget inside a composite. A fused GPU implementation must preserve the observable effects and logical charges. |
| Using a large definition | An optional tier-specific surcharge can be assessed when a genome acquires the definition (including inheritance) or on every invocation. The run configuration specifies the timing and the curve. |

The configurable v1 surcharge for tier $t$ is $P_t(n) = a_t(2^{\max(0,n-k_t)}-1)$. Here $n$ counts primitive occurrences in the definition after substituting lower-tier bodies, $k_t$ is the preferred size, and $a_t$ sets the price. With $k_t=4$ and $a_t=1$, sizes 4, 5, 6, and 7 add 0, 1, 3, and 7 units. Repeated loop iterations consume primitive work each time. For the first comparison, use size limits and ordinary storage and execution charges as the baseline, then vary the surcharge independently.

For example, in a world with scalar multiply and add, an evolved multiply–add body has two operations. Eight uses execute sixteen primitives. Under a one-token-per-operation-or-reference encoding, the shared version occupies ten tokens (two for the body and eight calls) before operands and metadata. Reuse can save heritable space and let a single mutation introduce the whole operation at a new site.

In a pure local-update world, charge cell updates and occupied state directly. An observer may identify repeated effects after the run. A claim of an emergent instruction requires showing how the system itself triggers and reuses the transformation. Attaching a name during analysis has no effect on world dynamics.

### Extending the vocabulary

The three composite tiers above tier 0 are a v1 implementation limit. The [long-term study](docs/hierarchical-composition.md) will test whether lineages can evolve better ways to change themselves. Deeper profiles may permit any mixture of lower tiers without assigning meanings to levels. Count unique definitions, static references and dynamic invocations separately. Compare descendants of behaviorally equivalent flat, single-tier and hierarchical programs on unseen changes. Charge work and report storage differences explicitly.

The [argument-binding probe](docs/vocabulary-probe.md) illustrates why present behavior can miss a difference in the available mutations. It supplies a control for future research. The ongoing dictionary experiment keeps the v1 limits and scoring contract.

## Independent rediscovery and seed utility

1. **Count independent origins.** Run isolated populations from primitives with fresh random seeds, the same primitive and cost profiles, and no imported definitions or migration. Trace each candidate back to its first appearance and check whether it was already available as a primitive or seed. Count the fraction of independent runs that evolved it. A neutral-selection control with the same mutations, resource limits, and search budget estimates how often it appears without the task reward.
2. **Decide what counts as the same instruction.** Normalize private names while preserving argument positions and aliasing, then compare bodies. For different bodies, probe outputs, memory and control changes, actions, and termination from varied initial states. Keep their cost measurements even when their results agree. Sampled matches suggest equivalence. Exhaustively checking all observable effects can establish it on a small finite domain.
3. **Test the head start.** On fresh tasks, compare founders with an empty library, the recurrent instruction, or a usable, unrelated seed matched for size, tier, and operand count. Keep the primitive rules, cost policy, and search budget fixed. Measure the fraction reaching a predeclared quality target, work to reach it, and the cost of the resulting solutions. Record the source run and dependencies when a discovery becomes a seed. Its adoption by seeded descendants belongs to the transfer result. Recurrence measures how readily an operation arises under a particular set of rules. Transfer measures its value to subsequent search.

## First primitive profiles

The first build supplies two independently testable profiles. Their operand rules, visibility, budget boundaries, and stop conditions are defined in the [platform contract](docs/platform-v1.md).

- **Sequenced learner.** Give the first hidden-boundary experiment a program counter, private indexed memory, and 32-bit words. Provide scalar add, multiply, signed comparison, conditional branch, load, and store. Arithmetic wraps modulo $2^{32}$. Read observations through input ports and emit responses through write-only output ports. One primitive takes effect before the next one reads state, including inside a composite. For this experiment, let evolution edit the genome and callable definitions at reproduction. Each newborn starts with fresh working memory, which it can change throughout teaching and evaluation.
- **Local-rule world.** Start with a one-dimensional ring. Each cell reads its own state and its two neighbors from the previous tick and writes only its own next state. All new values become visible together. A tick on a ring of $N$ cells consumes $N$ cell updates. Admit a tick only when its full cost fits the remaining budget. A seed occupies ordinary cells and obeys the same update rule as its surroundings.

**First check by hand.** Present two independent bits in sequence, clear the external input and output ports, wait, then ask for one bit by index. For the pair (1, 0), fork the state immediately before the query. Index 0 must produce 1 and index 1 must produce 0. Cover all four bit pairs this way. For each profile, trace where the information persists, when the response becomes visible, and the work consumed. The five-site bit ring, its input wiring, and the expected intermediate states are specified alongside the VM trace. [Two-bit recall fixtures](docs/conformance-v1.md#two-bit-recall)

## Organisms, worlds, and inheritance

With supplied sequencing, an organism has a heritable program and instruction definitions, an instruction pointer, bounded writable memory, and resource counters. Its memory persists between observations within a lifetime. For local updates, the world specification describes which region can interact, what gets copied, and how observers identify a lineage. The world owns inputs, permitted actions, resource supplies, and feedback timing. Each run specifies the initial population, what a newborn inherits, and which state resets. Sequenced genomes can undergo instruction edits and duplications within their size limits. Local worlds instead specify heritable changes to cell state.

Laboratory and ecology describe how selection works. Either can use the declared sequencing and seeding settings.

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

## Long-term objective — knowledge transformation

Can a population discover ways of changing how existing knowledge is represented so that later computation becomes cheaper, more adaptable or more expressive? A lineage may evolve a different organization across generations. An individual with a fixed genome may reorganize its knowledge during its lifetime. A further question is whether evolution can produce a reusable procedure for discovering advantageous representations in unfamiliar tasks.

Treat representational adaptability as a future experiment. Ordinary resource scarcity, changing demand and opportunities for reuse can make an investment worthwhile. Keep the candidate's primitives and rewards independent of our ideas about how it might transform knowledge. Attribute a mechanism through lineage reconstruction, matched lifetime replays and interventions, including the cost of making the change. [Research questions and causal tests](docs/knowledge-transformation.md)

## Long-term objective — evolving training environments

A slower search could vary conditions across populations and across generations within a run. Compare environments by how often fresh populations discover a target capability under a common evaluation and budget. Test whether small trials predict large runs before using them to eliminate settings. Keep tuning separate from fixed experiments and reserve unseen task families for confirmation. [Environment tournaments and scale tests](docs/environment-search.md)

## Calibration experiment — learning a hidden boundary

1. **Start a lifetime.** Reset working memory, sample a new line in two dimensions, and randomly assign the two class labels to its sides. Keep the line and random-generator state private to the world.
2. **Teach and evaluate.** During teaching, reveal a point's label after the program predicts. Then score predictions on fresh points with balanced classes and withhold their labels. Evaluate the same genome over many lines. Reserve separate seeds for final evaluation of extracted programs.
3. **Measure the controls.** Run a hand-written online perceptron built from the candidate primitives through the same interface and budgets. Keep its code in the evaluator's reference suite. Repeat candidate trials with teaching labels withheld to measure dependence on feedback. Compare evolutionary search with random program search at the same search budget. Record held-out accuracy, labels consumed, peak working bytes, and executed primitive work. Record all founder instructions when assessing independent rediscovery.
4. **Test the mechanism.** Inspect high-performing programs for learned coefficients, a bias, and a thresholded weighted sum. Perturb a coefficient or disable the suspected update and replay the same inputs. A claim about rediscovering the classic perceptron learning rule also requires identifying its mistake-driven update. Preserve other mechanisms that generalize and compare their costs at matched accuracy.

Before a discovery run, use development trials to set the success threshold, the limits per lifetime, and the search budget. Report how often independent runs meet that threshold and how many GPU-hours they consume. A claim of novelty also needs a comparison of the extracted mechanism with known methods.

## Execution and hardware budgets

Target the latest stable CUDA Toolkit available for the RTX 4090 when building and running the simulator. Record the exact build toolkit and NVIDIA driver versions with each benchmark and replay record. [NVIDIA CUDA Toolkit](https://developer.nvidia.com/cuda-downloads)

| Resource | Planned responsibility | Measurement |
| --- | --- | --- |
| NVIDIA RTX 4090 | Execute organisms, advance worlds, score trials, and apply selection and variation in batches on the GPU. | Completed trials per second for a stated workload and primitive-work limit. |
| 24 GB VRAM | Keep active worlds, genomes, reachable instruction definitions, working memory, random state, offspring, and temporary buffers on the device. | Live simulation bytes, total reserved bytes, and peak usage against the configured ceiling. |
| Intel Core i7-13700 | Configure runs, launch batches, log sampled results, and prepare visualizations. | Host work and transfer time per reporting interval. |
| 64 GB RAM | Hold bounded queues for metrics, analysis, and checkpoint staging. | Peak host memory and staging backlog. |
| 4 TB SSD | Store versioned checkpoints, lineage records, and extracted programs. | Checkpoint size, write time, and usage against a configurable retention quota. |

The v1 interpretation of the VRAM goal is **90–100% of the configured ceiling at full load**. A 20 GiB ceiling would target 18–20 GiB. Choose the ceiling from available memory after reserving headroom for other device users. Include runtime overhead attributable to the simulation, temporary workspaces, and checkpoint peaks in the ceiling. Scale the number of independent trials to fit. If a single specified world exceeds the ceiling, report the required memory before starting. Report useful live state separately from reserved capacity. A candidate's virtual memory and instruction costs are independent of how much space the GPU allocator reserves.

For sequenced laboratory trials, batch independent lifetimes of the same genome so adjacent GPU threads often encounter the same instructions. For local updates, batch worlds with the same neighborhood rules. Measure primitive operations or cell updates within each profile and use GPU time to compare the cost of reaching the same outcome across profiles. Profile both uniform and branch-heavy workloads before choosing a population size or a scheduling scheme. The CPU can consume summaries between batches while the active worlds stay in VRAM.

## Run controls, snapshots, and replay

A run configuration records the primitive and world versions, sequencing model, founder material and its provenance, random seed, evolutionary settings, tier limits, cost schedule, and resource budgets. A checkpoint at a defined simulation boundary captures the live population and its exact instruction definitions and dependencies, world and organism state, pending events, counters, random-generator positions, and any archive that influences selection. Verify restore by comparing a resumed run with an uninterrupted run on the same recorded configuration and backend. Visualization should consume sampled data on the CPU with its own sampling state.

Checkpoint 4 uses the scored parent bank as its regular durable breeding boundary. Each replicate records its next phase and a digest chain over acknowledged generations and their material. The next tournament and mutation streams start at draw zero under their existing replicate, generation, slot and domain keys. A live first-frame save instead carries the committed per-episode state and pending delivery cursor. Only logical values cross a restart. Fresh-process tests change slice and batch width, compare all subsequent receipts and material, and interrupt directory publication before updating the latest pointer. [Snapshot contract](docs/platform-v1.md#run-configuration-randomness-and-replay)

For an extracted discovery, save the genome or local pattern, its required definitions or initial surroundings, ancestry, execution rules, evaluation seeds, and resource measurements together. That record should let a later investigator replay the behavior, change one instruction, and measure the effect without rerunning the evolutionary search.

For Checkpoint 17, check the entire validation family for duplicate port histories and overlap with training, prior tests and elections before scoring. A shared input at a different wallet still counts as overlap. The [v2 amendment](docs/checkpoint-17-run.md#validation-amendment-before-opening-outcomes) keeps the elections because the new test had never been opened and the election inputs did not change. Reproduce the outcome-independent seed choice with `python3 -B tools/bank_preflight.py`.

## Historical design decisions through Checkpoint 18

Checkpoints 1–4 passed reference, bounded CUDA, population replay and [recovery review](docs/checkpoint-4-review.md). In a [five-cell lineage](docs/recall-probe.md), a mutation added accessible state seven generations before the next score improvement. Preserve ancestry for equal-score edits so that later replay can test their contribution. [Checkpoint 5](docs/checkpoint-5-review.md) measured throughput with durable evidence and validated the supplied learner on unseen development queries. In [Checkpoint 6](docs/checkpoint-6-review.md) all 16 winners returned zero. Crossed histories exposed transient writes that disappeared before retrieval. A [control study](docs/value-pressure.md) found that cost competition can eliminate a working precursor. [Checkpoint 7](docs/checkpoint-7-review.md) retained some writers across generations. Every observed difference after PUT two disappeared at PUT three. [Checkpoint 8](docs/checkpoint-8-review.md) found two independent ways to protect a first nonzero value under shuffled priority. Neither program distinguished an update from an unrelated write. The [readout test](docs/retention-probe.md) separated returning a value from recognizing its key. [Checkpoint 9](docs/checkpoint-9-review.md) measured a one-edit head start on two supplied repair routes. The complete readers protected stale values on every update. A [key-role test](docs/key-role-probe.md) showed why exposing a shortcut and making its correction accessible require separate checks. [Checkpoint 10](docs/checkpoint-10-review.md) automatically repaired updates in both readers. Each repair reused the supplied key comparison. [Proposal odds](docs/repair-access.md) make waiting for exact rediscovery expensive. In [Checkpoint 11](docs/checkpoint-11-review.md), later reads prolonged one supplied SLT intermediate under competition. An operation-code read restored updates in one changed descendant. Its earlier library deletion had already ended the continuous mark. Preserve both exact material continuity and ancestry when auditing repair opportunities. [Replaying the opening contests](docs/first-touch-probe.md) showed that the successful family needed credit for memory savings to survive the first round. In [Checkpoint 12](docs/checkpoint-12-review.md), counting first-touch expense in both opening and later contests increased the late-read advantage. The one repair arose after three edits to unused definitions, while the supplied main program remained intact. [Replaying the winning draw](docs/library-access.md) showed that an unused row changed where the next edit landed even as it slightly reduced the chance of a repair on a fresh draw. [Checkpoint 13](docs/checkpoint-13-review.md) found that the number of opportunities accounted for most of the difference in repair accessibility. The observed libraries also changed the odds per proposal. Neither quantity establishes a repair rate. [Checkpoint 14](docs/checkpoint-14-review.md) favored four contestants on fresh cases. A cheaper winner could still discard a working repair. [Checkpoint 15](docs/checkpoint-15-review.md) doubled confirmed final yield by spreading the same examples over different generations. Use Spread as the next reader baseline. [Checkpoint 16](docs/checkpoint-16-review.md) improved verified throughput by 23% on the paired engineering workload. Keep automatic selection between serial and overlapped verification, with parity checks and a schedule frozen before measurement. [Checkpoint 17](docs/checkpoint-17-review.md) found that Spread both increased final availability and elected more working programs from the same candidates. Keep Spread and full pricing as the reader baseline. [Checkpoint 18](docs/checkpoint-18-review.md) found that removing cost from final ties gained 297 winners net on Repeat panels and zero on Spread. [Checkpoint 19](docs/checkpoint-19-handoff.md) tracks the first working repairs and their descendants in all 16 saved generations. Verify every complete loss against the unchanged elite and distinguish a continuous working lineage from a later replacement. Separate recipes, admission, simulation, evidence and analysis so that a new comparison can reuse the same runner and an existing result can answer new questions offline. The later reproduction experiment requires paid construction, a balanced world ledger and independently reproducing descendants. [Research gates](docs/evolution-experiments.md#implementation-and-review-boundaries)

## Research precedents

- Real et al. evolved a two-layer network and its backpropagation training procedure from mathematical operations. Their choice of primitives is a reference point for our first sequenced profile. [AutoML-Zero, ICML 2020](https://proceedings.mlr.press/v119/real20a.html)
- Agüera y Arcas et al. observed self-replicators emerge in several computational substrates. In one tested language, a replicator could be written but none emerged in the reported runs. This motivates measuring the frequency of discovery under a fixed budget. [Computational Life, 2024](https://arxiv.org/abs/2406.19108)
- Koza evolved reusable subroutines that could call lower-level evolved subroutines. This gives us a precedent for the sequenced, tiered experiment. [Hierarchical Automatic Function Definition in Genetic Programming](https://www.genetic-programming.com/jkpdf/foga1992.pdf)
- Ellis et al. extracted libraries of reusable fragments from solved programs and used those libraries to guide later searches. This is a reference for the seed-transfer experiment. [DreamCoder, PLDI 2021](https://doi.org/10.1145/3453483.3454080)
