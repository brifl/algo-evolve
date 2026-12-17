# Knowledge transformation as a long-term research objective

**Status — future experimental treatment.** The current roadmap, baseline tasks, instruction sets, variation rules, resource schedules and selection criteria stand. The early dictionary baselines remain intact. [Checkpoint 20 — Algorithm Discovery](channel-memory-v1.md) begins the deep search with channel memory. This question can initially be investigated by reexamining saved runs. It adds no online detector, transformation opcode, mutation operator, fitness bonus or checkpoint gate. [Research priorities](evolution-experiments.md) · [Current research rotation](research-roadmap.md)

## What would count as knowledge transformation?

Suppose two histories contain the same useful facts. In one history an organism spends work rearranging what it knows. Can it subsequently answer more queries, adapt to a changed demand, or express a relation that previously exceeded its budget? To establish a benefit, charge the rearrangement, any temporary storage, maintenance and the later use. Specify the facts that should be preserved and measure any losses on held-out queries.

Encoding concerns how knowledge is stored. Utilization concerns how it is used. Transformation concerns a change from one usable representation to another. Those roles may overlap. A useful candidate might reorganize, compress, decompose, compose or generalize an existing representation. These are descriptions an investigator might apply after an experiment. Evolution chooses the mechanism.

| Level of claim | What changes | Evidence needed |
| --- | --- | --- |
| Across generations | Inherited material changes how descendants represent or operate on the same information. | Reconstruct the parent, intermediate births and descendant. Give each the same facts from fresh state. Identify the inherited change and show what breaks when it is reverted or transferred into a compatible background. |
| Within a lifetime | A fixed genome reorganizes information already available to that individual. | Reproduce the same history up to the suspected change, hold new information constant and follow the same subsequent requests. Show a change in storage or interpretation that matters to later behavior. |
| Reusable discovery of representations | A heritable procedure repeatedly finds or constructs useful encodings for unfamiliar workloads. | Transfer the procedure across unseen problem families and show that disrupting how it tries, compares or revises representations impairs adaptation. Verify that the chosen representations vary with the problem and outperform plausible fixed strategies after paying for exploration. |

A lineage may evolve a procedure that individuals then use during life. Trace the two claims independently. In the current VM, acquired private words reset at birth. An inherited routine can rebuild a representation from new evidence in each descendant. The current laboratory's FACTOR operator is supplied by the experimenter. Its appearance documents a change in code organization. Evidence of an organism discovering how to reorganize knowledge requires an additional behavioral demonstration.

## Heritable changes to future search

[Hierarchical composition](hierarchical-composition.md) is a candidate mechanism for changing the representation of a solution across generations. Its value might appear only in later descendants. A matched-parent comparison should measure present behavior, compression, the distribution of nearby edits and later adaptation separately. An [unused argument in an evolved caller](vocabulary-probe.md) already illustrates why two currently equivalent parents can respond differently to the same edit. No improvement in service was observed in that example.

## An eventual environment that makes the question testable

A future treatment could reuse dictionary operations. Give the organism a set of facts, then vary which facts are requested together, the frequency of updates and the duration of each workload. Repeat some workloads long enough for an investment to pay off. Switch others before that point. Keep labels, ordering and switch times unpredictable on held-out trials. Include a period with no new facts, where only the demand for earlier facts changes. Programs receive ordinary requests and the resource signals declared by that experiment. The evaluator keeps the hidden workload state and future requests private.

For example, if reorganizing consumes 60 extra work units and saves three per later query, 20 queries recover the investment at equal memory and maintenance cost. Compare behavior on both sides of that horizon. A fixed scan, a cache, a fixed layout selected at birth, and a policy that switches among pre-existing routines are useful explanations to test. For an expressiveness claim compare which held-out relations are computable at the same total budget. For adaptability measure the service lost after a change and the cost and time to recover.

The world values useful answers under scarcity. An investigator can compare net work, storage, adaptation and transfer after a run. A candidate receives no credit for resembling a known transformation. A cheaper constant answer, deletion of unreachable code, a renamed address, or filling a cache once can serve as negative or limited-scope controls.

## Causal test on a saved history

1. **Locate a candidate.** Compare responses, work and access patterns before and after a change. Track the physical words and the code that reads them. When a lookup becomes cheaper, determine whether the same facts are still available. Hold out independent histories for confirmation.
2. **Establish the replay.** Identify the exact parentage, executable, task and observation prefix. Restore or deterministically reconstruct the state just before the event. Repeat the untouched continuation and match the original state digest, output sequence, costs and stopping reasons. Use the same external events and relevant random draws across alternatives.
3. **Perturb one cause.** In a separate evaluator replay, suppress a suspected update, revert an inherited change, or restore an earlier coherent representation. Use a matched unrelated change and an untouched control. Where possible, restore the transformed state or routine to rescue the effect. Keep the interface between the data and its reader valid. A broken pointer or mismatched reader can destroy performance regardless of the representation's merit.
4. **Measure the consequence.** Test old facts, new combinations and future demands. Compare full histories from the common starting point, including conversion and temporary costs. A free state transplant can locate a mechanism. Use a normal paid execution to establish its economic value. Report failed replays and cases where simple caching, additional learning, fixed switching or a favorable input order explain the result.
5. **Test reuse separately.** Freeze the extracted procedure, clear instance-specific state and change more than key names. Change the relation, access pattern or task family. Compare with equally funded fixed and switching controls. A mechanism that produces its own candidates, tests them using available evidence and revises its choice supports a stronger claim than one that always applies the same encoding.

## What the platform will need

The [Checkpoint 4 ring probe](recall-probe.md) reconstructed inherited changes and tested memory by replaying individual episodes from their initial signals. This demonstrated a separation between storage and use. It supplies no evidence that reorganizing an existing representation improved subsequent computation. Live v1 saves cover the first founder frame. For a later within-lifetime intervention, reproduce the prefix from a verified starting point and compare the unchanged continuation before interpreting a branch.

The existing state model covers the ingredients for deterministic reconstruction. A checkpoint captures a moment. The history of writes, reads and control decisions between two moments may have to be regenerated. Link a selected birth and episode to a recoverable starting state, exact heritable material, task history or reproducible generator, relevant stream positions and metering. Keep stable logical coordinates across different GPU batches. Preserve the canonical state at test boundaries so an offline replay can verify that it reached the same point.

| Question | Evidence already available or planned | What a later investigator would add |
| --- | --- | --- |
| Where did the mechanism originate? | Founder material, parent IDs, hashes and edit receipts record the lineage. | Reconstruct candidate ancestors, verify intermediate hashes and test the first useful change against its parent and an appropriate neutral control. |
| When did the representation change? | A resumable frontier includes executable position, private words or ring signals, task cursor and counters. | Replay a selected interval with the responsible instruction or local update, addresses or sites read and written, old and new contents, and work deltas. A first-touch bitmap alone loses order and reuse. |
| Did that change help? | The original input sequence, budget and state digest provide the comparison point. | Keep an unchanged continuation, a targeted intervention and a matched control as separate analysis artifacts. Compare retained facts, future answers and total costs over identical horizons. |

Detailed access tracing, experimental branches, sham edits and rescues belong to future offline analysis. A later analysis record should point back to its source run, state digest and intervention, and preserve both trajectories. Populate traces from bounded, selected replays where possible. Full-population per-instruction logs would consume resources and distort the throughput we want to measure. Checkpoint 4 supplies the ordinary recovery and inspection foundation. [Snapshot contract](platform-v1.md#run-configuration-randomness-and-replay)
