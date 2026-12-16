# Checkpoint 11 · Will competition keep a useful first edit alive?

**Completed and verified.** The [review](checkpoint-11-review.md) reports +4.785 subsequent opportunities for reader 14 SLT-first, with a 95% interval of [4.184, 5.430]. Both passing choices came from one lineage in block 132. The [archive](checkpoint-11-run.md) stays on robot1-x. Do not relaunch. The original assignment below is preserved for provenance. Work has stopped for design review.

**Run a scaled, matched GPU experiment.** The [Checkpoint 10 review](checkpoint-10-review.md) found two repairs by enumeration. A reference replay of [64779e8](https://github.com/brifl/algo-evolve/commit/64779e8620542306b620c41cc26e96f7904e6c74) reproduced both committed files byte for byte across 669,348 proposals and 1,425,875 traces. The independent checks passed on all 64,512 fresh traces. The first [proposal and timing check](repair-access.md) suggests a much cheaper way to estimate the opportunity for each repair than waiting for two rare insertions to coincide.

**Hypothesis.** With all reads after the second write, selection gives reader 14's SLT intermediate more subsequent chances to reproduce than when one read occurs earlier. This effect should exceed the corresponding difference under neutral reproduction. Track reader 56, both IN intermediates and alternative solutions separately. The supplied readers already have hand-written key comparisons. This is a study of adaptation from known programs.

## Freeze one comparison

Use 24 populations per independent block. Cross all four factors. Give each population 64 slots, 16 scored generations numbered 0–15 and 15 transitions of 63 mutation opportunities each. Every generation starts fresh episodes. Restrict sharing across populations to matched external inputs and random draws.

| Factor | Levels |
| --- | --- |
| Supplied reader | 14 or 56, the protected full Checkpoint 9 reader |
| Starting bank | 64 copies of that reader, or 63 copies plus one IN-only intermediate, or 63 copies plus one consumer-only intermediate (SLT or JNZ) |
| Read timing | Late or early |
| Reproduction | [Policy P](slot-priority-v1.md) or neutral |

Reconstruct starts with [variants](../tools/replacement_review.py) from the locked [selection](results/checkpoint-10/selection.json). Verify hashes and the reverse-order jump target. Fix the marked founder at slot 63 before the first independent priority permutation. Never supply the completed repair, an instruction hint, a diagnostic score or a survival bonus to a population. The reader-only banks test what appears without supplying a first edit.

Keep P's eligible mutation, local operand rule, bills, wallet limits, deferred rank and shuffled priorities intact. In neutral banks copy the highest-priority slot to slot 0 regardless of score. For every other destination draw the same two contestants and always use the first. Use the same mutation streams. No neutral parent choice uses service, ancestry or cost. Given identical starts, early and late neutral banks must have identical material, parents and edits throughout. Verify this as a negative control.

As a first-generation check, one strictly superior intermediate among 63 identical readers wins a given P tournament with probability 127/4,096. A strictly inferior one wins only on a self-draw, with probability 1/4,096. Neutral probability is 1/64 in either case. Do not include the unmutated slot in these counts.

## Put pressure on timing

For each block and generation generate distinct 16-bit keys A, B, X, Y and different 16-bit payloads u and v. Use new streams, common across the 24 populations. Include zero and maximum keys and values in varied roles on a frozen schedule. Avoid constant ranges for live and absent keys. Retain ordinary randomized cases.

Begin with PUT A→u. The second PUT is B→v in one history and A→v in the other. Issue GETs in order A, X, A, Y. In late, place the second PUT before all GETs. In early, place it just after the first GET. Cross the two histories with the existing two tariffs and three wallets for 12 selection traces. Keep the two query classes balanced. This changes which answer is due on the first GET of the update history. Normal dictionary semantics determine every answer. No B query occurs here.

## Count opportunities even if neither exact repair appears

Track a mark only along descendants of the designated founder whose material has remained byte-identical to that intermediate at every generation. Copies, rejected edits and unchanged proposals can transmit the mark. Never restore it after a change. Track changed descendants separately. Neither mark affects breeding.

- **Primary outcome.** Count non-elite proposals from marked parents over transitions starting at generations 1–14. Exclude the initial transition to measure persistence beyond the first contest. Include all blocks, with zero after extinction. For 14 SLT-first report the blockwise difference (P late − P early) − (neutral late − neutral early). Report mean, paired SE, block bootstrap 95% interval with a frozen seed, signs, quantiles and extinction curves. Support the directional hypothesis only if the lower endpoint exceeds zero. Require complete blocks and neutral identity. The other contrasts are descriptive.
- **Direct completion.** Separately count the same opportunities from generation 0 onward up to and including the first exact completion from a marked parent. Order simultaneous proposals by destination. Let T be that count, including all eligible attempts when no hit occurs. Let q be the [completing proposal probability](repair-access.md#two-guaranteed-mutation-opportunities). Record actual hits per population and, under the independent uniform draw model, estimate the probability of at least one direct completion with q times the mean T. Before each included draw the conditional chance is q. Stopping this counter at the first hit makes the summed expected count a probability. Continue the population for its full budget. Unit-test this accounting against a tiny enumerable process with extinction, copies and two hits in one generation.
- **Scope.** Weight each conditional estimate by its exact first-proposal probability and sum the two orders per reader and treatment. This models one initial proposal admitted into the specified resident population on a match, followed by its measured opportunities. Report uncertainty by resampling whole matched blocks. Keep estimates, actual hits, byte-identical arrivals from other paths and functional discoveries distinct. A zero observed count cannot establish impossibility.
- **Look beyond known bytes.** Seal one candidate per population by best intrinsic rank in the final bank with the same reporting tie-break for both arms. Also retain the first perfect non-founder material if present, with a deterministic tie rule. Challenge the sealed choices on fresh, disjoint cases covering both read schedules, repeated and unrelated writes, extreme inputs, query permutations and ordinary one-key service. Require complete correct service on all required cases. Log deletion and second-key retrieval separately. Verify the two known repairs as evaluator controls. Replay and perturb any new successful mechanism. Separate supplied ancestry from unaided changes in reader-only banks.

## Scale on robot1-x

Use the [Docker workflow](checkpoint-8-run.md) with new paths and identities. Test the laptop profile first. Compare CPU, CUDA and independent host counts, tournament decisions, mark inheritance and replay across a width and slice change. Include a scripted exact hit, an unmarked hit, identical copies, extinction, failed edits and a corrupt checkpoint. Save the mark, counters, ordering of hits, lineage and RNG state needed to continue exactly. Preserve the previous checkpoints.

Keep hot banks, execution, mutation and bounded counters on device. Drain compact records to the host for audit, snapshots and summary. Checkpoint 8 spent only 2.84 seconds on GPU computation and breeding in a 374.74-second run. Measure host parsing, copies and evidence costs separately. Avoid serializing every trial as JSON in the hot loop. Preserve independently checkable receipts, digests and replayable selected histories. Report logical work, useful throughput, RAM, disk and live, reserved and peak VRAM against the desktop limits.

| Matched blocks | Populations | Scored slots | Proposals | Selection traces |
| ---: | ---: | ---: | ---: | ---: |
| 256 | 6,144 | 6,291,456 | 5,806,080 | 75,497,472 |
| 128 | 3,072 | 3,145,728 | 2,903,040 | 37,748,736 |
| 64 | 1,536 | 1,572,864 | 1,451,520 | 18,874,368 |

Use separate engineering streams and the desktop preset to calibrate. Select the largest listed size with a conservative end-to-end projection under 45 minutes including setup, worst-case sealed challenges, verification, evidence and a 180-second reserve. Set explicit checked 64-bit budgets for those additional traces, work and storage before freezing. If none fits, profile and fix the bottleneck before launch. Freeze size, cases, analysis, manifests, source, executable and image before the measured run. No resizing after results. Use a one-hour hard cap and preserve partial evidence.

Provide one tested detached command and a resume prompt. End the session while the operator runs it. On return verify the archive, rebuild the summary without simulating again, push compact evidence and recommend one next step. Stop for design review before changing mutation, ranking, composition or scale again.

## Original launch request (completed)

> Pull main in brifl/algo-evolve. Follow AGENTS.md and docs/checkpoint-11-handoff.md. Implement and verify the matched GPU experiment. Calibrate on engineering inputs and freeze the largest listed scale that fits. Give me one tested detached Docker command for robot1-x with a one-hour cap and a resume prompt. End the session while I run it. On return verify and push the compact results and your recommendation. Stop for design review.
