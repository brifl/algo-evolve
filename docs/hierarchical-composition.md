# Hierarchical composition and the evolution of evolvability

**Long-term research objective.** Can a lineage accumulate knowledge in the way it makes future changes? Two organisms might solve the same problems at the same cost today. We want to know whether descendants of one are more likely to solve unfamiliar problems tomorrow because of how its inherited code is organized.

Start with offline study of real lineages. The [Checkpoint 7 argument experiment](vocabulary-probe.md) found that even an unused argument can change how often an edit has a particular internal effect. The current dictionary experiments retain their own tasks, prices, depth limits, proposal rules and endpoints. This objective adds no complexity bonus, required hierarchy, new primitive or online instrumentation to them.

[Checkpoint 28](checkpoint-28-review.md) supplies a stronger case. The unused argument affected a mutation that repaired retrieval, and the definition disappeared before the next sampled success. Preserve the entire edit history when testing representation. A census at one site can expose an effect even when the final program contains no call. This example had one live caller. Shared reuse, deeper hierarchy and faster adaptation still require separate tests.

## Separate four claims

| Claim | Evidence required | Important alternative |
| --- | --- | --- |
| A population constructed reusable structure | Trace its origin from ordinary material, identify distinct live callers and intervene on the shared body. | One call repeated in a loop, a dead definition or supplied code. |
| It compressed a solution | Compare complete carried bytes and executed work against a verified expansion with equal service. | Sharing can save bytes while increasing execution overhead. |
| It made useful changes easier | Compare the probability and diversity of improvements from one proposal on matched parents and independently chosen challenges. | Aliases can give one effect many spellings. A larger change can also break more behavior. |
| It improved subsequent evolution | Compare adaptation of independent descendant populations on unseen goals at equal opportunity and measured resource budgets. | A better starting solution, task leakage, privileged edits or a favorable cost schedule. |

A useful component may satisfy any subset. A stronger claim, **evolution of evolvability**, requires evidence that heritable changes repeatedly alter future adaptive capacity along evolving lineages. An engineered example can establish a mechanism. To argue that selection favored it for future usefulness, compare its origin and persistence across histories with different recurring demands, control present performance and drift, and intervene on the component before a withheld change.

## A vocabulary without assigned meanings

The [current VM](platform-v1.md#sequenced-profile-vm32-v1) already has tier 0 primitives and up to three composite tiers. Its eight definition IDs, two to eight direct constituents and 64 expanded leaves per definition are engineering bounds. They are potential sources of censoring in a study of natural sizes.

For a future version, let the manifest bound depth D independently of definition count, direct arity, expanded work and call stack capacity. The first deeper comparison can use D = 1, 3 and 5 under comparable limits. Retain D = 0 as a primitive-only control. Treat these as experimental ceilings. A genome may use no definitions. Set each definition's tier to one plus its deepest direct dependency. Mix primitives and any lower tiers, allow sharing across parents in the call graph, reject cycles, and recompute affected depths and expansion bounds on edits. Higher tiers have no assigned purpose. Main is a client of the vocabulary.

Keep every vocabulary local to its genome unless a separately identified transfer experiment supplies material. Archive founder origin, seed library and dependencies, every birth and its edit, and exact bindings including aliases. Track identities across edits, duplication and ID reuse. A body can be acquired by factoring existing operations, called in a new context, rebound, edited in place, duplicated and specialized for one caller, assembled into a deeper definition, split, inlined or discarded. A shared edit can change several callers at once. A private copy can preserve unrelated behavior. Record both outcomes.

Keep typed limits explicit for any versioned extension. Bound the dependency graph, validate before publication, meter each executed primitive even inside nested calls, and reject overflow. The planner accounts for stack and scratch at peak live population. Pins, resumable state and CPU/CUDA parity must cover the new bounds. If a ceiling binds, rerun a controlled wider profile before interpreting piles of definitions at the limit as preferred sizes.

## What to count and price

Record by genome, definition and tier. Preserve counts of unused material as well as the reachable subset.

| Quantity | Count or meter |
| --- | --- |
| Definition inventory | Each retained definition ID once, plus distinct canonical bodies and distinct behaviors separately. Include dependencies, headers, dead material and specialized copies. |
| Static references | Encoded call sites in main and definitions, with caller, context and argument bindings. Count separate sites even if they call the same body. |
| Runtime invocations | Actual dynamic entries per site and task, including nested entries, hot loops, partial executions and unused sites. |
| Shape and reach | Direct constituents, expanded primitive occurrences, depth, callers, reachable call paths and distinct runtime contexts. |
| Consequences of edits | Changed expanded operations, affected callers, changed private state and output cases, losses of old service and gains on new tasks. |

For example, if main calls H from two sites, H contains one call to L, and each main site runs ten times, there are two retained definitions, three static references and forty runtime entries. A mutation in L may affect twenty calls. Those twenty executions need not produce twenty different behaviors.

Start with actual serialized storage, primitive execution and the opportunity cost of finite space. Count a stored call row once. Price the invocation separately only when that treatment is enabled. Compare independent changes to definition upkeep, reference storage, marginal cost of large bodies, and entry overhead that makes excessive fragmentation expensive. Contrast direct size with expanded size. Pricing the latter can penalize deep sharing twice when descendant definitions also pay. Report the separate ledgers and the [existing tariff](../DESIGN.md#small-instructions-and-tiers-of-composition) as one treatment.

First measure how much structure emerges under competing costs without a preferred size. Plot distributions by tier, proximity to bounds, reuses before deletion and time to a second useful context. If testing tier-specific prices later, tune them in a slower outer loop on disjoint development families. Freeze each schedule before inner runs and evaluate on fresh families at a fixed tuning budget. A size selected by the experimenter is distinct from a size independently rediscovered under several schedules.

## The decisive comparison

1. **Choose ancestors without seeing the challenge.** Archive multiple unrelated lineages at fixed ages, including early and late members. Include empty-library origins, explicitly supplied starts and a matched unrelated library. Keep the unit of independence at the source lineage or experimental block.
2. **Construct equivalent siblings.** Produce a fully inlined primitive program, a single-tier version sharing repeated primitive blocks, and a nested version reusing lower definitions. Use the same logical primitive sequence, argument substitutions, state effects and task inputs. Rebase branches, check aliases and verify work, traces, faults, outputs, memory and exhausted-fuel behavior. Use exact expansion where possible. If a flat version cannot fit, report a capacity difference separately or widen the common profile. Never count an inadmissible sibling as a search failure.
3. **Separate starting structure from allowed moves.** First let all siblings use the same subsequent grammar, including rebuilding hierarchy. Separately constrain maximum depth to test the value of the search language. In another control preserve depth and bytes while breaking sharing by duplicating sites where feasible, or change only unused bindings. Record any mismatch. Use both a common effective starting allowance for a structural comparison and full natural prices for the end-to-end comparison. Never erase actual storage or give one arm free execution.
4. **Measure one-step effects and descendant adaptation separately.** Enumerate small edit spaces or sample proposals under the real operator, site and operand probabilities. Include copies, invalid proposals and regressions in the denominator. Report distinct effects as well as probability mass. Then split independent descendant populations and measure success by a fixed cap, proposals and charged work to target, retention of old skills, and resource use. Report censored failures, paired differences and uncertainty. Repeat with matched work caps as well as equal proposal budgets. Do not select founders using these future scores.
5. **Test the causal mechanism.** Inline only the suspected component, split its callers, or swap an equally sized unrelated body. Include unchanged, sham and restored branches. Ask whether the same future gain disappears and returns. For shared edits measure coordinated improvements and collateral damage. A shared mechanism that helps when contexts change together should sometimes hurt when only one context changes.

A useful first world would repeatedly change which combinations of previously useful relations determine an output. For example, teach different input-to-output mappings on short symbol streams. Hold out combinations, then vary whether two uses of a relation must change together or independently. Supply only streams and externally scored answers. Keep role boundaries, intermediate values and decomposition private to the evaluator. Compare stationary, recombined and unrelated changes matched for exposure and baseline difficulty. Use a second task family before generalizing.

For each new abstraction, follow the first cost, time until a new caller, extinction, later savings and downstream adaptation. Compare ordinary selection with separately controlled periods of weaker cost competition or bounded neutral retention. No definition is protected just because it has a higher tier. For recurrence compare independent origins with neutral controls under the same mutation grammar. Test seed utility on unseen tasks against empty and unrelated libraries matched in cost, depth and operand count.

## Connection to knowledge transformation

Encoding determines what is represented. Utilization determines what computation can do with it. Transformation changes the representation. Evolvability asks how a heritable representation changes the distribution of subsequent adaptations. A conversion can improve current computation, future adaptation, both or neither.

Factoring and inheriting a body is an across-generation pathway. A VM with fixed code could separately reorganize data during a lifetime. Demonstrating that behavior requires [within-lifetime counterfactual replay](knowledge-transformation.md#causal-test-on-a-saved-history). A further test would ask whether an evolved procedure can discover better representations repeatedly on new tasks. Observing a nested call alone establishes none of these benefits.

## When to run this

Collect inexpensive evidence from existing archives now. Start the matched-sibling experiment once we have several independent programs with verified useful behavior and a transfer task whose difficulty leaves room for both success and failure. Test the present three composite tiers first. Extend the implementation only when limits truncate useful constructions or a registered depth comparison requires it. Keep the dictionary work and later autonomous reproduction study on their existing tracks.

Two research precedents motivate separate controls. [Kashtan and Alon (2005)](https://pmc.ncbi.nlm.nih.gov/articles/PMC1236541/) studied goals built from changing combinations of subgoals. [Clune, Mouret and Lipson (2013)](https://pubmed.ncbi.nlm.nih.gov/23363632/) studied connection costs in evolving networks. Their systems suggest distinct environmental and economic hypotheses to test in an executable vocabulary.
