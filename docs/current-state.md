# Current state

**Last completed** · [Checkpoint 25 — Controlled Research](checkpoint-25-review.md). Verified offline on robot1-x. On island 240 the loss at birth 2,000 tied its parent on all 64 ordinary panels. The first net saving came at 2,020. Island 241 retained joint AB throughout the interval. These paths share one start. [Frozen event](results/checkpoint-25/plan.json) · [Ledger](results/checkpoint-25/ledger.md) · [Results](results/checkpoint-25/results.json) · [Rebuild without a VM](checkpoint-25-run.md)

**Active** · [Checkpoint 26 — Algorithm Discovery](checkpoint-26-handoff.md). Operator preflight on robot1-x is next. The design and reference tests are complete. Docker and CUDA verification run before the measured campaign. The operator selected 512 fresh matched starts with a three-hour target. No job has been launched here. Use the [desktop command and progress reader](checkpoint-26-handoff.md#run-on-the-desktop) and return the short report. Does regular exposure preserve operation-sensitive service better than long gaps at equal total exposure? The two-origin milestone remains open.

For the next archive reader, both discovery protocols use [`nomination_path`](../tools/discovery_lineage.py). A choice's `slots` encodes every generation from the founder onward. Its `samples` lists only the slots at 64-generation intervals. The [slot-switching fixture](../tests/test_zero_write.py) checks both against a hand-traced path.

Keep the releases and archives from [20](checkpoint-20-run.md#operator-commands), [22](checkpoint-22-run.md#rebuild-the-compact-results), [23](checkpoint-23-run.md#operator-commands) and [25](checkpoint-25-run.md#rebuild-the-compact-results) read-only on robot1-x.

| Next | Track | Decision to bring back |
| --- | --- | --- |
| 26 | Algorithm Discovery | Review the verified paired results, sampled AB losses, two-channel progression and independent origins. |
| 27 | Engineering and Optimization | Use the next campaign's phase times to choose a measured bottleneck. |
| 28 | Controlled Research | Choose one mechanistic question from the discovery archives after review. |

[Strategy and separate backlogs](research-roadmap.md) · [Platform](platform-v1.md) · [Experiment index](evolution-experiments.md) · [Working agreement](../AGENTS.md)

## Evidence worth carrying forward

- A [five-cell circuit](recall-probe.md) retained two bits before learning to read both. Reverting an earlier score-neutral edit broke the later solution. Fixed input wiring helped.
- [Two unseeded VM lineages](checkpoint-8-review.md) protected values through interfering writes. Both failed retrieval. [Later repairs](checkpoint-10-review.md) reused a supplied comparison. [A library edit](library-access.md) changed where a future mutation landed.
- Among 32,000 paired **partial-reader** starts, Spread found a tested repair in 919 and Repeat in 597. Only two Repeat populations lost all repairs. Of 255 Spread populations observable eight generations later, all retained a continuously passing line and one retained a byte-identical path. [Timing and ancestry](checkpoint-19-review.md) · [Election versus availability](checkpoint-17-review.md) · [Cost ties](checkpoint-18-review.md)
- The [first discovery milestone](checkpoint-20-review.md) passed. Seven of 64 independent starts confirmed sampled cumulative memory and clean private-state interventions. Each schedule yielded four qualifying islands. Four islands from three starts produced executables passing all three tasks and the tested transfer bank.
- [Checkpoint 23 — Algorithm Discovery](checkpoint-23-review.md) verified joint ABC in one of 256 independent starts. Island 241 matched direct indexing on tested work and bills. The two-origin milestone remains open. Ordinary ABC occurred in 13 Nonzero and one Zero island. [Brief](results/checkpoint-23/summary.md) · [Programs and results](results/checkpoint-23/review.json) · [Case lookup](checkpoint-23-run.md#verified-completion)
- [Four programs from pair 120](checkpoint-23-rank-probe.md) reversed order on matched requests. On Nonzero the two-channel shortcut saved 32 credits per panel at equal accuracy. On Zero the earlier operation-aware one-word program outranked that shortcut. These archived programs did not necessarily compete.
- [Checkpoint 24 — Engineering and Optimization](checkpoint-24-review.md) adopted four threads per discovery breeding block. Verified throughput rose from 68,009 to 143,333 proposals/s on the fixed RTX 4090 engineering workload. Full campaign speedup remains unmeasured.

## What we still need to learn

Can operation-sensitive storage recur independently? Can recurring zero requests preserve it while a lineage acquires two-channel service? [Pair 120](checkpoint-25-review.md) establishes the immediate effect of one loss. Why it survived and whether it helped later simplification remain open, as do reuse after factoring, general association and competitive novelty.

Update this page on every handoff and completion. Replace the status in place. Keep detailed findings and blocked work in the linked review and track backlog.
