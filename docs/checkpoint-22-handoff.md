# Checkpoint 22 — Controlled Research · Did the first reread mechanism survive?

**Complete and verified.** [Review](checkpoint-22-review.md) · [Brief](results/checkpoint-22/summary.md) · [Frozen events](results/checkpoint-22/plan.json) · [Rebuild from local evidence](checkpoint-22-run.md). The design below governed the completed study.

**Decision.** Test the four actual branches leading to the first observed two-channel programs. Use [this fixed plan](../configs/analyses/reread-reuse-v1.json), [the existing experiment](channel-memory-v1.md) and [the operator archive](checkpoint-20-run.md#operator-commands). No breeding, new campaign, training changes or renewed search. Preserve failures and unmappable edits.

## Why these four

[Checkpoint 20](checkpoint-20-review.md) met its sampled accumulation milestone. Across 128 islands the first observed A appeared at 128 births, AB at 1,280 and ABC at 2,240. A means immediate recall, B adds repeated reading and replacement, C interleaves two channels. A program passing all three tasks can rely on an older mechanism, replace it or acquire more than one ability together.

| Island | Pair | First observed ABC | Last shared birth with the nominated path | Observed screen history on the ABC path |
| ---: | ---: | ---: | ---: | --- |
| 60 | 30 | 2,304 | 1,377 | none → A → AB → none → A → ABC |
| 61 | 30 | 3,136 | 1,377 | none → A → AB → A → ABC |
| 71 | 35 | 4,032 | 4,032 | none → A → ABC |
| 76 | 38 | 2,240 | 1,262 | none → A → AB → ABC |

Only 71's nominated endpoint is the ABC export itself. The other nominated paths diverged before the nominated finish. All four terminal champions diverged from the exact first ABC slot. Matching bytes cannot resolve that difference. Keep all four branches in the report and group them by **three starting pairs**.

A separate scalar check against the original assessment hashes reproduced all four exports and the direct-index control on 576 confirmation and 144 transfer traces apiece, including their work and bills. On 76, a zero payload means read. It loads the value, outputs it, then stores it back. A nonzero payload skips straight to that same store. Both programs spend six operations per read. Each of 1,536 writes costs four operations on 76 versus five on the control. That explains the full 1,536-work gap. This depends on the supplied payload convention. It says nothing about whether an earlier edit was retained.

## Freeze the path evidence

1. Verify the pinned review hash, completed report, study, archive digest, engine, assessment pools and input pins. Use the read-only [export and replay](../tools/discovery_report.py) path and [stored records](../tools/discovery_store.py). Bind island, pair, founder, generation, slot, material, edge path and evidence hash for each ABC export. Reject partial or engineering receipts. Leave the staged campaign release untouched.
2. Extend [replay_path](../src/discovery.inc) or use an equivalent offline reader to expose canonical material and edit coordinates after each birth. Check all 11,712 edges, every stored sample hash and the 4 endpoints. A record identifies the parent of the destination slot for the next bank. Include the founders for 11,716 path observations. Do not substitute the island's best program at any earlier age.
3. Resolve A, B and C separately at each birth on the original screen. Reuse bound verdicts by exact material, pool and evaluator identity. Evaluate only missing rows with [early rejection](../tools/discovery_eval.py). Compare every 64th verdict against the saved screen. Report exact first B, first AB, first ABC, losses and recoveries **on this branch**. Do not infer first discovery elsewhere in the population. A program first exported at 2,240 may have appeared earlier between samples.
4. Primary event is the first B transition from failing parent to passing child. Record whether A already worked. A B-positive founder has no first gain. If the first B and first ABC arrive together, report simultaneous acquisition. Separately inspect the last distinct B gain through the export to diagnose replacement after loss. Never promote the secondary event when the primary fails. Hold the endpoint fixed at the original export. Commit the event list, edits, mappings, proposed reversions and exclusions before opening intervention outcomes.

## Test the edit in two backgrounds

First reproduce each parent and gain child on the original confirmation task bank. Require B failure then success on those cases. Reversing the edit in the gain child must reproduce the exact parent. Reapplying it must reproduce the child. Keep any disagreement as an unconfirmed transition. A B pass after a parent that already failed A is broader than a selective reread gain.

For a prior gain, use the receipts to track the affected site through later edits. Carry row identities through shifts. Bind jumps to their target identities, including the end sentinel. A local operand change can survive unrelated operand changes. A whole-row change requires the changed row to survive. Undo an insertion by deleting its tracked row. Undo a deletion only at a uniquely preserved gap. Rebase jumps by the [existing edit rules](../src/lab_rules.hpp). For a factored, inlined or dropped body require an unambiguous inverse, including bindings, or report it separately. Mark overwritten, deleted, ambiguous, structurally invalid and untraceable reversions explicitly. Do not choose a similar-looking instruction, change unrelated rows or search for a successful intervention.

Compare the unmodified ABC export, a sham serialization through the same reader, the locally reverted export, and the restored export. Restoration means applying the inverse of the intervention and recovering the original bytes. Require exact original, sham and restored outputs, stops and charges. A mismatch is an integrity failure. **Do not require the reverted program to perform well.** Report complete per-task counts, work, actual bill, bytes, first touches, faults and first counterexample on the same 192 confirmation traces per task. Reversion here tests the necessity of a particular surviving change in today's background. It does not estimate whether evolution would have found another path.

## A control for repeated reading

Use each of the 192 original C confirmation traces as a template. The first write is to a, the second to b. The last write updates u. Derive exactly two versions by changing only the channel of the intervening read at zero-based frame 3. Recompute expected responses with the [channel oracle](../tools/channel_memory.py). Keep both initial writes, the absent probe, the last write, query order, payloads, price and wallet fixed. The original must equal one member.

| Version | Intervening read | Consequence at the final two reads |
| --- | --- | --- |
| Repeated | Read the channel other than u | The untouched payload must survive a previous read. |
| Overwritten | Read u | A later write replaces the read payload before it is requested again. |

For example, write 41 to channel 2, read empty channel 0, write 83 to 0, then read 2 or 0. Replace 0 with 7 and read 0 then 2. Both versions must finish with 7 and 41. A destructive read can erase 41 only in the first version. These are paired diagnostics derived from known cases. They are not new independent confirmations. Count both directions of discordance and compare the untouched channel specifically. Keep a fault, an earlier wrong answer and an incorrect replacement separate from a selective failure.

**Primary evidence of specific reuse** requires a confirmed prior gain, an unambiguous surviving edit, restored controls, and a reversion that keeps A perfect, loses B and C, and fails at least one normally completed repeated case only at the final untouched value while its overwritten partner passes. Require zero reverse discordances for this label. Report the actual counts and all other failure types too. A broad A regression shows general dependence. B lost with C intact supports separate mechanisms on the tested cases. An unchanged behavior after reversion shows dispensability in this background. An unmappable site cannot rule out reuse of the earlier strategy. Report descriptively by event and pair without a population-wide significance claim.

## Boundary and deliverable

Use engineering fixtures for shifted and overwritten rows, branch rebasing, a broken inverse, independent recovery, simultaneous acquisition and a destructive reader. Reproduce an intentionally selective loss and a broad failure. Bound work to four paths, at most two events per path, one local intervention per event and the fixed cases above. Keep canonical variants, receipts and results locally with a reusable reducer. No repeated full-archive analysis. Run a short read-only local pass only when requested. Otherwise give the operator one command and a runtime estimate. If the archive is missing, stop after fixture validation with the exact command for robot1-x.

Publish a track-labeled brief, JSON, commands and a compact before/after explanation for each branch. Record qualified, negative, simultaneous and unresolved outcomes with denominators. Push verified work, update [current state](current-state.md) and the [backlogs](research-roadmap.md), then stop for design review. For **Checkpoint 23 — Algorithm Discovery**, use the failure or reuse pattern to select one new pressure. The leading candidate is to make zero a legal write with an observable effect, retaining the operation port and an addressed control. Leave opaque-key association for a separate treatment.
