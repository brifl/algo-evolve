# Current state

**Last completed** · [Checkpoint 24 — Engineering and Optimization](checkpoint-24-review.md). Adopted four threads per discovery breeding block. On the fixed 4090 engineering workload, verified throughput rose from 68,009 to 143,333 proposals/s and pipeline time fell 37.47%. Both pairs and cold recovery matched all scientific commitments. No full campaign speedup has been measured. [Comparison](results/checkpoint-24/comparison.json) · [Reproduce and verify](checkpoint-24-review.md#reproduce-and-verify)

**Active** · [Checkpoint 25 — Controlled Research](checkpoint-25-handoff.md). Design complete. Codex owns the [fixed archive analysis](../configs/analyses/zero-loss-v1.json). Verify the [constructed controls](fixtures/zero-loss-v1.json), reconstruct the two paths and commit the event and inverse before testing costs. Use the existing read-only archive on robot1-x. No job is active and no new campaign is approved.

For the next archive reader, both discovery protocols use [`nomination_path`](../tools/discovery_lineage.py). A choice's `slots` encodes every generation from the founder onward. Its `samples` lists only the slots at 64-generation intervals. The [slot-switching fixture](../tests/test_zero_write.py) checks both against a hand-traced path.

Keep the releases and archives from [20](checkpoint-20-run.md#operator-commands), [22](checkpoint-22-run.md#rebuild-the-compact-results) and [23](checkpoint-23-run.md#operator-commands) read-only on robot1-x.

| Next | Track | Decision to bring back |
| --- | --- | --- |
| 25 | Controlled Research | Report the direct cost of the final loss in the 1,984–2,048 interval and reconcile all 64 changes. Compare island 241. |
| 26 | Algorithm Discovery | Use the timing of the cost change to decide when to expose new populations to zero writes. Keep the two-origin test and address coverage. |

[Strategy and separate backlogs](research-roadmap.md) · [Platform](platform-v1.md) · [Experiment index](evolution-experiments.md) · [Working agreement](../AGENTS.md)

## Evidence worth carrying forward

- A [five-cell circuit](recall-probe.md) retained two bits before learning to read both. Reverting an earlier score-neutral edit broke the later solution. Fixed input wiring helped.
- [Two unseeded VM lineages](checkpoint-8-review.md) protected values through interfering writes. Both failed retrieval. [Later repairs](checkpoint-10-review.md) reused a supplied comparison. [A library edit](library-access.md) changed where a future mutation landed.
- Among 32,000 paired **partial-reader** starts, Spread found a tested repair in 919 and Repeat in 597. Only two Repeat populations lost all repairs. Of 255 Spread populations observable eight generations later, all retained a continuously passing line and one retained a byte-identical path. [Timing and ancestry](checkpoint-19-review.md) · [Election versus availability](checkpoint-17-review.md) · [Cost ties](checkpoint-18-review.md)
- The [first discovery milestone](checkpoint-20-review.md) passed. Seven of 64 independent starts confirmed sampled cumulative memory and clean private-state interventions. Each schedule yielded four qualifying islands. Four islands from three starts produced executables passing all three tasks and the tested transfer bank.
- [Checkpoint 23 — Algorithm Discovery](checkpoint-23-review.md) verified joint ABC in one of 256 independent starts. Island 241 matched direct indexing on tested work and bills. The two-origin milestone remains open. Ordinary ABC occurred in 13 Nonzero and one Zero island. [Brief](results/checkpoint-23/summary.md) · [Programs and results](results/checkpoint-23/review.json) · [Case lookup](checkpoint-23-run.md#verified-completion)
- [Four programs from pair 120](checkpoint-23-rank-probe.md) reversed order on matched requests. On Nonzero the two-channel shortcut saved 32 credits per panel at equal accuracy. On Zero the earlier operation-aware one-word program outranked that shortcut. These archived programs did not necessarily compete.

## What we still need to learn

Can operation-sensitive storage recur independently? [Pair 120](checkpoint-23-review.md#pair-120-took-two-routes) lost the distinction on the Nonzero branch and retained it at every later sample on Zero. Ancestry between samples, causal facilitation, reuse after factoring, general association and competitive novelty remain open.

Update this page on every handoff and completion. Replace the status in place. Keep detailed findings and blocked work in the linked review and track backlog.
