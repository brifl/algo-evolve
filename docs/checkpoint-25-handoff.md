# Checkpoint 25 — Controlled Research · Did losing zero replacement pay immediately?

**Question.** Did the particular edit that lost the ability to write zero on island 240 also reduce the cost of ordinary service? Separate the direct effect of one edit from the net change across 64 births. Compare the same ages on 241. One matched start can establish a mechanism in that lineage. It cannot estimate a population effect, show why a child survived or establish that losing a capability accelerated evolution.

[Fixed plan](../configs/analyses/zero-loss-v1.json) · [Controls](fixtures/zero-loss-v1.json) · [Original result](checkpoint-23-review.md#pair-120-took-two-routes) · [Endpoint comparison](checkpoint-23-rank-probe.md) · [Operator archive](checkpoint-23-run.md#verified-completion)

## Why adjacent births matter

A requires immediate recall. B adds rereading and replacement. Joint AB means both tasks pass with ordinary and zero replacements. At bank 1,984 the Nonzero path supported joint AB. At 2,048 it still supported ordinary AB but had lost zero replacement. On the matched ordinary panels, the bill fell from 758 to 726 credits. Program size fell from 96 to 44 bytes. Those are separate outcomes.

A **constructed control** starts from the published 1,984 program. This is a way to produce the observed bill difference. The actual intermediate programs are in the desktop archive.

| Step | Change in the control | Final reads after writing zero over 41 | Ordinary credits per panel |
| --- | --- | --- | ---: |
| Starting program | Branch on operation | 0, 0 | 758 |
| 1 | Read payload instead of operation into register 3 | 41, 41 | 758 |
| 2 | Store the payload directly from register 3 | 41, 41 | 758 |
| 3 | Remove the redundant payload input into register 2 | 41, 41 | 726 |

The first edit loses the distinction while leaving the ordinary answers, charges and size unchanged. Only the deletion saves a primitive on each of 32 writes. This last program still occupies 88 bytes. A separate constructed example loses the ability and saves 80 credits in the **same** edit. The analysis must tell these cases apart.

## Freeze the history before comparing costs

1. Read only the completed [23 archive](checkpoint-23-run.md#operator-commands) on robot1-x. Pin the review, study, report, database, v2 pools, release and original executable. Verify source identities once, using a read-only mount and a separate writable study directory. Refuse a partial job, engineering receipt, unexpected journal or changed source. No new births, population search, rescreening the campaign or modification of the archive.
2. Use [the artifact reader](../tools/discovery_report.py) and [path records](../tools/discovery_store.py). For pair 120 take 240's `first_ordinary_ABC` at 2,112 and 241's `first_joint_ABC` at 3,776. Both end in slot 0 and originate in founder slot 23. Verify all 5,888 recorded edges, all 94 stored path samples including founders, exact endpoint bytes and proof hashes. Follow real parent slots. The first AB nominations and terminal champions are different paths.
3. Reconstruct only banks 1,984–2,048 inclusive at single-birth resolution for analysis. Start at each authenticated 1,984 sample, apply its 64 recorded edits and require the exact 2,048 sample. Reuse [edit reconstruction and inverses](../tools/reread_edits.py). For birth t, row t−1 at the **destination** slot identifies the edit and selected parent. The score in that row belongs to the prior occupant of that slot. Never use it as the child's performance or as the selected parent's cost.
4. Use the [v2 screen](../tools/discovery_eval.py) and [joint flags](../tools/zero_eval.py) only. Check the endpoint masks against the plan. For each material record whether ordinary and joint A and B both pass. A skipped zero task is untested. Cache by exact bytes, evaluator and pool. Preserve every exit and recovery on both paths. At this stage keep the selector blind to charges, rank differences, new confirmation outcomes and intervention results.
5. **Primary event** is the last transition on 240 from joint AB pass to failure in the fixed interval. This selects the loss still visible at 2,048 even if there were earlier recoveries. Do not filter on retained ordinary performance. A broad regression, a complicated edit or a failed confirmation cannot be replaced by an earlier, cleaner loss. Record the first exit separately if different. A missing 240 exit contradicts the pinned endpoint masks and must halt analysis. For 241 report any transient exits and the state at the primary birth on 240. It supplies a same-age comparison from the same start, not an independent replicate.
6. Before testing, commit the frozen event manifest with both paths' identities, interval slot and material hashes, screen transitions, parent, child, edit coordinates, exact inverse, restored program, panel and probe identities, tool revision and exclusions. Bind the local evidence by digest. Recheck those commitments when opening outcomes. A mismatch in ancestry, bytes or replay is an integrity failure.

## Intervene on the actual change

Use the parent, child, sham reserialization of the child, child with just the recorded edit undone, and that reverted program with the edit reapplied. Recover parent and child bytes exactly, including jump targets, bindings, definitions and affected references. Record the before/after listing. Use only the recorded change, even when the final champion contains similar instructions. A factor or inline event can be tested across its own adjacent edge without tracking it through later mutations. Do not claim a local mechanism when an inverse cannot be verified.

Use the archived scalar VM, policy P for panel ranking and no breeding. Require matching outputs, validity, status, work, charges and touches on each equivalent variant. Reuse a canonical result only after verifying material identity. Keep confirmation separate from the event-selection screen.

- **Confirm the loss.** Use the four original v2 confirmation banks A, B, zero A and zero B, 192 traces each. Parent must pass all 768. Child must pass all 384 ordinary traces and fail at least one zero trace. For a selective loss require normal completions and errors confined to queries whose last write was zero. Report wrong old values, other wrong answers, silence and stops separately.
- **Check the operation.** Use the 12 [B operation twins](../tools/zero_write.py) with their original price and wallet. Only the operation bit differs at the fork. Require the parent to pass both sides, the child to retain all read sides and at least one child zero side to return the old value where zero is required. Require no earlier errors on that witness. Report every discordance and the first counterexample. Treat failure of this narrower test separately from a confirmed behavioral loss.
- **Check the boundary.** For each address 0–15 and x in {1, 2, 41, 65535}, use the B1 history R(a), W(a,x), R(a), then W(a,0) or R(a), then R(a), R(a). Price 64, wallet 5,120. Compare the final pair 0,0 against x,x. These 64 designed pairs probe address collisions and small values. They are descriptive and cannot rescue a failed primary result. Use the generic evaluator for five-read histories.

## Account for every credit

Recreate the 64 matched training panel pairs for pair 120, generations 1,984 through 2,047. Use [the original generator](../tools/zero_write.py) and verify the four 16-round seals per arm against the archived schedule. Use exactly these same panels for every program at all 65 ages on each path. This holds requests, prices and wallets constant across births. It is a head-to-head comparison, not a reconstruction of the tournament. Batch unique materials, retain identities, and keep compact per-panel evidence locally.

**Primary quantity** is the parent's actual bill minus the child's on each Nonzero panel at the frozen event. Report the signed sum, mean, range and counts cheaper, equal and dearer. Compare complete query vectors including wrong answers on interleaved C, not just hit totals. Require identical validity and answers on every ordinary query, normal completion throughout, and intact ordinary AB for equal service. Do not require these single-word programs to solve C. Separate read and write work, first-touch charges, storage bytes, adjusted expense and the priority-free [rank](../src/dictionary_rules.hpp). Repeat on Zero to show how the ranking changes, keeping unequal service explicit.

| Evidence | Interpretation |
| --- | --- |
| Confirmed selective loss, equal ordinary service, positive savings on some panels and no increase on any | The loss edit itself bought a consistent immediate saving. State whether the operation test supports the proposed mechanism. |
| Same behavior conditions, all ordinary bills equal | No immediate credit saving. Report any size or rank advantage separately. |
| Higher costs or mixed signs | Report a penalty or input-dependent effect with its distribution. |
| Ordinary behavior changed, a stop, or loss failed to confirm | Keep the observed regression or uncertainty. Lower cost cannot establish matched efficiency. |

Make a separate chronological ledger of the 64 signed adjacent changes per path, including copies. For each common Nonzero panel the 240 differences must sum to **32 credits**, or **2,048 credits across all 64 panels**. The signed size changes must sum to 52 bytes. Split totals before, at and after the event. Show where savings and reversals occurred, flag changes of service and retain them in the arithmetic. On 241 reconcile against its own endpoints and show the same ages. If a saving came later, chronology alone cannot establish that the earlier loss enabled it.

## Implementation and review boundary

Use the [fixture](fixtures/zero-loss-v1.json) with the six specified engineering rotations, both arms, the [B examples](fixtures/zero-write-v1.json) and scalar slices 1, 7 and 64. Check exact material, inverses, normal completion, ordinary response equality and charges. Also test transient losses, a final broad exit, no loss on 241, corrupted parent or digest, a failed restoration, changed C answers at equal hit count, mixed credit signs and reduction without a VM. Keep v1 studies unchanged. Share the [22 reader](../tools/reread.py) where appropriate, supplying v2 pins and roles explicitly.

Stop after one bounded offline study. Keep full records on SSD. Publish a compact track-labeled review, frozen plan, JSON, reproduction commands, a decoded parent/child comparison and a per-edit ledger. Separate constructed controls from observations. If the archive is unavailable, finish fixtures and give the operator one read-only command with an estimate. Update [current state](current-state.md), [the experiment index](evolution-experiments.md) and [backlogs](research-roadmap.md). Push and verify. Stop for **Checkpoint 26 — Algorithm Discovery** design review.

If the loss paid immediately, consider varying when zero writes enter training, with matched total exposure. If the saving came later, consider testing whether recurring zero requests preserve a distinction through the intervening births. A broad or unconfirmed loss calls for a better diagnostic before changing pressure. Preserve the two-origin milestone and seek separate operator approval for any future campaign.
