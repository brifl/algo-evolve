# Current state

**Last completed** · [Checkpoint 26 — Algorithm Discovery](checkpoint-26-review.md). The operator reported verified joint ABC in four independent starts out of 512. The two-origin milestone passed. Each schedule produced two successes and every verified first ABC passed all 128 boundary traces. Direction remains unresolved. Preserve the completed robot1-x campaign read-only.

**Active** · The operator can now [inspect the four archived solutions](checkpoint-26-review.md#run-the-archive-reader) and return the short output. No GPU job is active or needed. The maintainer owns interpretation and the Checkpoint 27 — Engineering and Optimization design. Inspect the separate memory peaks and the 1,008.5 seconds spent screening and confirming before choosing a change.

For the next archive reader, the discovery protocols use [`nomination_path`](../tools/discovery_lineage.py). A choice's `slots` encodes every generation from the founder onward. Its `samples` lists only the slots at 64-generation intervals. The [slot-switching fixture](../tests/test_zero_write.py) checks both against a hand-traced path.

Keep the releases and archives from [20](checkpoint-20-run.md#operator-commands), [22](checkpoint-22-run.md#rebuild-the-compact-results), [23](checkpoint-23-run.md#operator-commands) and [25](checkpoint-25-run.md#rebuild-the-compact-results) read-only on robot1-x.

| Next | Track | Decision to bring back |
| --- | --- | --- |
| 26 | Algorithm Discovery | Campaign complete. Inspect programs, matched costs and persistence from the sealed archive. |
| 27 | Engineering and Optimization | Measure the assessment bottleneck on engineering keys with host memory pressure telemetry. |
| 28 | Controlled Research | Test mechanism convergence or the route into verified two-channel service. |

[Strategy and separate backlogs](research-roadmap.md) · [Platform](platform-v1.md) · [Experiment index](evolution-experiments.md) · [Working agreement](../AGENTS.md)

## Evidence worth carrying forward

- A [five-cell circuit](recall-probe.md) retained two bits before learning to read both. Reverting an earlier score-neutral edit broke the later solution. Fixed input wiring helped.
- [Two unseeded VM lineages](checkpoint-8-review.md) protected values through interfering writes. Both failed retrieval. [Later repairs](checkpoint-10-review.md) reused a supplied comparison. [A library edit](library-access.md) changed where a future mutation landed.
- Among 32,000 paired **partial-reader** starts, Spread found a tested repair in 919 and Repeat in 597. Only two Repeat populations lost all repairs. Of 255 Spread populations observable eight generations later, all retained a continuously passing line and one retained a byte-identical path. [Timing and ancestry](checkpoint-19-review.md) · [Election versus availability](checkpoint-17-review.md) · [Cost ties](checkpoint-18-review.md)
- The [first discovery milestone](checkpoint-20-review.md) passed. Seven of 64 independent starts confirmed sampled cumulative memory and clean private-state interventions. Each schedule yielded four qualifying islands. Four islands from three starts produced executables passing all three tasks and the tested transfer bank.
- [Checkpoint 23 — Algorithm Discovery](checkpoint-23-review.md) verified joint ABC in one of 256 independent starts. Island 241 matched direct indexing on tested work and bills. This fell short of the two-origin threshold in that campaign. Ordinary ABC occurred in 13 Nonzero and one Zero island. [Brief](results/checkpoint-23/summary.md) · [Programs and results](results/checkpoint-23/review.json) · [Case lookup](checkpoint-23-run.md#verified-completion)
- [Four programs from pair 120](checkpoint-23-rank-probe.md) reversed order on matched requests. On Nonzero the two-channel shortcut saved 32 credits per panel at equal accuracy. On Zero the earlier operation-aware one-word program outranked that shortcut. These archived programs did not necessarily compete.
- [Checkpoint 24 — Engineering and Optimization](checkpoint-24-review.md) adopted four threads per discovery breeding block. Verified throughput rose from 68,009 to 143,333 proposals/s on the fixed RTX 4090 engineering workload. Full campaign speedup remains unmeasured.

## What we still need to learn

Do the four independently evolved programs use the same mechanism? How do their costs compare to direct indexing? Which solutions survived? [Pair 120](checkpoint-25-review.md) illustrates one loss with delayed savings. Whether changing the timing of zero requests protects a lineage remains open. Retrieval by opaque keys is the next capability to consider.

Update this page on every handoff and completion. Replace the status in place. Keep detailed findings and blocked work in the linked review and track backlog.
