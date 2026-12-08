# Laboratory and evolutionary experiments v1

The first platform release supports a deterministic laboratory generation on both execution profiles. This document defines the baseline search operator, the initial calibration protocol, and the boundary for the subsequent ecological experiment. [Engine contract](platform-v1.md) · [Generation fixture](conformance-v1.md#one-laboratory-generation)

Use this exact selection and mutation distribution as the control for later research. The checkpoint review specifies additional, versioned treatments for scarce work and memory, eligible mutations, constructed dictionaries and autonomous reproduction. [Follow-on experiments](evolution-experiments.md)

## Population, scores, and replacement

Use fixed-size, independent populations. The default population for a development run is 256. Population, positive generation count, replicate IDs, episodes, budgets and founder source are explicit in the resolved manifest. Generation 0 contains the founders. A run requesting one evaluated generation scores generation 0 and stops. A run requesting two scores generation 0, breeds once, then scores generation 1. Each genome sees the same declared set of episodes as the rest of its replicate in that generation. Each episode initializes fresh organism state.

The initial recall task uses eight episodes per genome, one for each ordered pair of bits and query index. A correct, valid binary response at the query earns one. A missing response, a nonbinary response, or an abnormal episode earns zero. Keep the full denominator. Outputs in nonscoring frames do not contribute. A successful episode closes all scheduled frames normally. Report actual work, including failed trials. The optional scientific tasks may specify more than one scored frame using the same episode rules.

Rank by the following lexicographic key, in order:

1. More correct scored queries, then more normally completed episodes.
2. Less total executed primitive work plus any invocation penalties across the evaluation.
3. Fewer carried genome bytes plus any acquisition penalties, counted once for this carrier.
4. Lower logical slot ID for exact ties. Log ties since slot order is a declared bias.

Wait for the whole logical population to finish evaluation. Copy the best parent unchanged into child slot 0. Use the parent generation number and destination slot as the generation and entity for breeding random draws. For each other slot, draw two parent slots with replacement using the slot's domain-3 stream and take the better-ranked parent. Make exactly one variation proposal per child from its domain-4 stream. Validate the resulting genome. An invalid or inapplicable proposal produces a copy of that parent, with the reason recorded. Give every child the ID `(replicate,generation+1,slot)` even if its bytes match an existing genome. Publish the new bank together. A child begins with cleared VM private memory or the inherited ring's initial bits. Parents' end-of-episode state is evaluation data.

Store parent ID, birth ID, operator, accepted or rejected edit and reason, old and new material hashes, and origin of supplied definitions. A bounded on-device buffer is sufficient to stage a generation's receipts. Drain required lineage records to the host/SSD before reusing that buffer. In the neutral control, draw every parent uniformly with domain 5, including slot 0. Copy slot 0's drawn parent unchanged and apply the usual variation distribution to the remaining slots. Keep viability rules, mutation opportunities, exposure and budgets equal.

## Founder and mutation grammar

A manifest can supply each founder, a shared seed library/pattern, or a generated population. Validate explicit material, copy it using logical slot order, and charge its full carried size. In an unseeded VM run, generate eight main rows and start with no definitions. With a supplied library, start with those retained definitions and generate the same eight main rows from the resulting legal vocabulary. Use domain 1 per founder. Explicit full programs override random main generation. In the unseeded ring baseline, each site takes a table drawn by `U(256)` and an initial signal drawn by `U(2)` in ascending site order. A seeded pattern specifies its sites and replaces those values after the draws. Validate all sites and uniqueness. Record this distribution when interpreting what arose independently.

**Instruction generator.** Sample uniformly from permitted opcodes in the numeric order in the engine contract. Main permits all opcodes. Definitions permit IMM, ADD, MUL, SLT, LD, ST and CALL. Include CALL only if some occupied ID is available. Generate used register fields in x,y,z order with `U(8)` in main or `U(4)` in a definition. For CALL then generate its fourth register the same way, and choose an occupied ID uniformly in ascending ID order. Validate the final call graph. For IMM pick uniformly from `[0,1,2,3,0xffffffff,0xfffffffe]`. Explicit seeds can contain any 32-bit literal. For IN draw `U(4)`, for JNZ draw `U(new_main_length+1)`. Zero unused fields. A founder's eight rows use final main length eight.

**VM variation.** Use `U(7)` to choose from the ordered operations below. When an operation needs a body, draw uniformly from main followed by occupied definition IDs in ascending order. When it needs a row, use `U(body_length)`. INSERT uses `U(body_length+1)`. Take draws in the order operator, body, position, new data. Check final static limits once, with a single proposal and no retry.

| Operator | Transformation |
| --- | --- |
| COPY | Preserve the parent bytes. |
| REPLACE | Replace a selected row with one from the instruction generator. |
| INSERT | Insert a generated row at the chosen boundary. |
| DELETE | Remove the selected row. An empty main or a definition with fewer than two constituents fails validation. |
| FACTOR | Select the two consecutive rows beginning at the chosen row. Both must be body-legal, use at most four distinct registers together, and have no main branch entering the second row. Rename registers to formals in first appearance order in the encoded operands, including the fourth argument of any CALL. Install the pair at the lowest free definition ID and replace it with a call. Pad unused actual arguments with the first used register. Reject on a missing row or ID, invalid depth, or another exceeded bound. |
| INLINE | At a CALL replace the row with the directly called body, substituting all four actual bindings, including aliases. Retain the stored definition. A selected non-call rejects with `NOT_CALL`. |
| DROP_DEF | Draw uniformly from occupied IDs. Remove the chosen definition if no main row or other retained definition references it. An empty library or a referenced choice rejects. |

Only main has branch targets. For insertions, existing targets follow the old row, including the one-past-end sentinel. For a replaced or deleted span, targets to the span start land on its first replacement or the next surviving row. Later targets shift by the length delta. FACTOR rejects any target to its interior. Generated branch targets already use the edited layout. Apply all rebasing, substitutions, graph validation, and charges to a private proposal before publishing a child.

**Ring variation.** Draw uniformly from COPY, flip one table bit, or flip one founder-signal bit. For a flip, draw the site by `U(N)`. For a table flip draw the low-to-high bit index by `U(8)`. The ring length and input wiring belong to the experiment. Every accepted pattern obeys the same cell update rule as its parent.

## Calibration and discovery

**Platform controls.** The recall circuit and VM program in the fixtures are supplied witnesses. They establish that the profile can store information and give it back with the predicted charges. The generational fixture injects decoded parent and edit draws to isolate selection, variation, and ancestry. A separate unscripted run exercises the actual Philox streams and must agree across legal batch sizes and backends.

**Hidden-boundary pilot.** Each VM lifetime samples nonzero integer normal `(u,v)` with each component in −3…3, offset in −4…4, and an independent label flip. Use points on the integer grid −8…8 in each coordinate. Exclude ties on the line. For coordinates (x,y), label class 1 when $u x + v y + \text{offset}$ is positive, then apply the flip. Enumerate points in increasing x then y order, split by resulting label, and shuffle class 0 then class 1 with the task stream. Use descending Fisher–Yates indices i with a swap partner U(i+1). Redraw a boundary with fewer than 32 members in either class. Take the first 16 points per class for teaching and the next 16 per class for queries. Concatenate class 0 then class 1 within each phase and shuffle the teaching phase followed by the query phase independently. Draw the normal components uniformly, resampling both if zero, then the offset and flip. All candidate slots in a generation see the same lines and schedules.

VM ports are `[x,y,label,phase]`, with signed coordinates encoded as words. A teaching prediction has phase 0 and label port 0. The next frame has phase 1, the same point, and its true 0/1 label. Queries have phase 2 and label port 0. Clear prior staged output and ports at each boundary. Score only query frames. In the no-feedback control, every phase-1 label is zero and the task otherwise follows the identical schedule. Use an initial lifetime allowance of 65,536 work units for this pilot and the usual 256-unit frame bound. The sequenced baseline can use all defined primitives. The evaluator-only reference bytecode and a four-frame signed-arithmetic trace are included in the conformance vectors.

Compare an external hand-written online perceptron, compute-matched random program search, and evolutionary search. Implement the reference as an ordinary program under the same primitive and I/O limits. Begin with zero coefficients and bias, predict class 1 on a nonnegative score, and on a teaching mistake update coefficients by the signed label times the point and update the bias by the signed label. Keep its bytecode out of de novo founders. Fix development vs held-out streams, exposure, precision, maximum search effort, target accuracy, and number of independent runs in the scientific manifest before discovery search. Select the accuracy threshold and repetition count from development measurements. They are experimental parameters and do not gate engine implementation.

For a novelty claim, extract the executable candidate with its dependencies, replay its behavior on held-out worlds, and intervene on the putative state or update rule. For recurrence, start isolated populations and compare first independent origins with the neutral control. Test head starts on fresh tasks using empty, recurrent, and unrelated matched seed libraries at equal budgets. Report counts and denominators, misses at the full budget, quality versus logical cost, and measured GPU-hours. Keep scientific success separate from conformance.

## Extension to a competitive ecology

The first build provides both substrates and the laboratory mode. Ecology is the next distinct world/evaluator contract. It will use the same stepping, cost, versioning, ancestry, and checkpoint interfaces. A concrete first extension is a finite habitat in which resources replenish and an organism spends stored material to write an offspring into available space.

Use tick phases of observe old state, emit bounded intents, resolve competition, commit debits and births, then replenish. A contested unit can have one winner. Derive deterministic priority from world, tick, site, and contender identity, with stable ID as a final tie-break. Treat movement, harvest, writing a word, and activating a completed birth as separately priced events. Track amounts gained, spent, stored, and regenerated. A seed for a replication study must do its own copying through ordinary world operations. Mark improvements to a supplied replicator separately from a first copying lineage traced back to initially nonreplicating material.

The ecology checkpoint should demonstrate two contenders for one resource, a resource ledger that balances, and a descendant that can itself produce viable offspring. The follow-on habitat design specifies its neighborhood, endowments, prices and activation rule. Knowledge encoding, feedback purchasing, program interpretation and cross-play can likewise be introduced as world/task profiles. [Habitat and viability assay](evolution-experiments.md#4-select-for-lineages-that-can-keep-reproducing)
