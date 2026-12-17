# Current state

**Last completed** · [Checkpoint 19 — Controlled Research](checkpoint-19-review.md). All 32,000 pairs verified. The original analysis and evidence are closed.

**Active** · [Checkpoint 20 — Algorithm Discovery](checkpoint-20-handoff.md) is ready for operator review. **No scientific launch or budget approval.** The operator owns the decision on a 3,600-second total allowance. If approved, use the [staged robot1-x command](checkpoint-20-run.md#operator-commands) at [3030c9f](https://github.com/brifl/algo-evolve/commit/3030c9f3bca0b4b3d6ea2f6df3b110e68a8dac10). Expect 18–20 minutes at the fixture rate or about 57 minutes in the slower planning case including shutdown reserve. On return Codex verifies the archived evidence, publishes the scientific review and hands off to 21. The discovery milestone remains open.

| Next | Track | Decision to bring back |
| --- | --- | --- |
| 21 | Engineering and Optimization | Which measured limit most restricts verified deep exploration on the 4090? |
| 22 | Controlled Research | Which observation from 20 most changes what we should try in 23? |
| 23 | Algorithm Discovery | Launch the next substantial search using that evidence. |
| 24 | Engineering and Optimization | Remove the leading measured limit of 23. |
| 25 | Controlled Research | Test a mechanism behind the discoveries or failures of 23. |

[Strategy and separate backlogs](research-roadmap.md) · [Platform](platform-v1.md) · [Experiment index](evolution-experiments.md) · [Working agreement](../AGENTS.md)

## Evidence worth carrying forward

- A [five-cell circuit](recall-probe.md) retained two bits before learning to read both. Reverting an earlier score-neutral edit broke the later solution. Fixed input wiring helped.
- [Two unseeded VM lineages](checkpoint-8-review.md) protected values through interfering writes. Both failed retrieval. [Later repairs](checkpoint-10-review.md) reused a supplied comparison. [A library edit](library-access.md) changed where a future mutation landed.
- Among 32,000 paired **partial-reader** starts, Spread found a tested repair in 919 and Repeat in 597. Only two Repeat populations lost all repairs. Of 255 Spread populations observable eight generations later, all retained a continuously passing line and one retained a byte-identical path. [Timing and ancestry](checkpoint-19-review.md) · [Election versus availability](checkpoint-17-review.md) · [Cost ties](checkpoint-18-review.md)

## What we still need to learn

Can a lineage starting with random code acquire a second service while preserving the first? Does ordering identical examples change that yield? Later, can a mature representation accelerate adaptation on a genuinely new task?

The [full-depth engineering check](results/checkpoint-20/engineering.json) ran four independent engineering pairs through 4,096 births per path. Cold restart reproduced the search, nomination and study digests. The scalar VM and both GPUs passed the directed checks and a synthetic cumulative chain. These fixtures validate the instrument. Only the proposed [64-pair campaign](channel-memory-v1.md) can answer the new question on the fixed search keys. Retention is observed every 64 births. Direct channel labels limit the claim to stream memory. There is no evidence yet of a competitive novel algorithm.

Update this page on every handoff and completion. Replace the status in place. Keep detailed findings and blocked work in the linked review and track backlog.
