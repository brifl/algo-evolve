# Current state

**Last completed** · [Checkpoint 29 — Algorithm Discovery](checkpoint-29-review.md). Offline verification passed after one resume on robot1-x. The recurrence milestone failed. Neither arm nominated a joint ABF passer in 512 matched starts. Opaque 377 retained the last value through rereads and handled zero writes but ignored the key. Its slot lost all four tournaments to programs that erased the value on reads. They got one more zero right despite six fewer correct answers overall. This single event cannot establish an effect on discovery rates. [Programs and draws](results/checkpoint-29/review.json) · [Run record](checkpoint-29-run.md#verified-completion)

**Discovery evidence** · [Checkpoint 26 — Algorithm Discovery](checkpoint-26-review.md). Four of 512 independent starts verified joint ABC. Two matched the direct-index control on work and bill. [Reference probes](../tests/test_spacing_paths.py) showed that 307 wrote on every request and restored the old word on reads. The two passing terminal populations were both Spaced. None of the 74 final screened carriers descended from the precise first nominated slot. The order contrast remains unresolved.

**Active** · [Checkpoint 29.1 — Algorithm Discovery](checkpoint-29-1-run.md) is ready for operator review ahead of 30. Brian owns the [combined three-hour budget and launch decision](checkpoint-29-1-run.md#operator-commands). Release `39382c2` passed the 4090 engineering run and measured admission check. Typical time is 2 h 08 min and the conservative estimate is 4 h 02 min. The [saved baseline](results/checkpoint-29-1/baseline.json) contains one sampled Opaque AB island and no ABF carrier. Compare both new policies on these same starts. Any observed advantage will need independent confirmation. No measured job has been authorized or started.

**Operator preference** · Codex credits limit iteration speed. Start with compact receipts and targeted checks. Hand longer jobs to Brian with a tested detached command when that saves significant agent time.

For the next archive reader, the discovery protocols use [`nomination_path`](../tools/discovery_lineage.py). A choice's `slots` encodes every generation from the founder onward. Its `samples` lists only the slots at 64-generation intervals. The [slot-switching fixture](../tests/test_zero_write.py) checks both against a hand-traced path.

Keep the releases and archives from [20](checkpoint-20-run.md#operator-commands), [22](checkpoint-22-run.md#rebuild-the-compact-results), [23](checkpoint-23-run.md#operator-commands), [25](checkpoint-25-run.md#rebuild-the-compact-results), [26](checkpoint-26-review.md), [27](checkpoint-27-review.md) and [29](checkpoint-29-run.md#verified-completion) read-only on robot1-x.

| Next | Track | Decision to bring back |
| --- | --- | --- |
| 29.1 | Algorithm Discovery | [On operator return](checkpoint-29-1-run.md#operator-commands), read and verify both archives, compare gains and losses by encoding and inspect selected lineages. Stop for review. |
| 30 | Engineering and Optimization | [Test the verdict tally](checkpoint-30-handoff.md). Decide on reliability and speed separately. |
| 31 | Controlled Research | [Proposed archive test](checkpoint-30-handoff.md#decision-after-engineering) of minimum hit rates in the same four-way draws. Keep availability separate from selection. |

[Strategy and separate backlogs](research-roadmap.md) · [Platform](platform-v1.md) · [Experiment index](evolution-experiments.md) · [Working agreement](../AGENTS.md)

## Evidence worth carrying forward

- In a [post hoc comparison](checkpoint-29-cycle.md), removing two lines from 377 slot 21 yielded winning slot 13 exactly. Reusing one definition twice preserved the value. The current rule ranked retention lower on 84/96 engineering panels despite higher accuracy on all 96. The hypothetical minimum-rate rule reversed those losses. These are comparisons between fixed programs.
- [Checkpoint 28 — Controlled Research](checkpoint-28-review.md) found that a spare argument changed whether a particular mutation repaired indexed storage. Its parent won three of eight [actual draws](checkpoint-28-review.md#read-the-actual-tournament).
- A [five-cell circuit](recall-probe.md) retained two bits before learning to read both. Reverting an earlier score-neutral edit broke the later solution. Fixed input wiring helped.
- [Two unseeded VM lineages](checkpoint-8-review.md) protected values through interfering writes. Both failed retrieval. [Later repairs](checkpoint-10-review.md) reused a supplied comparison. [A library edit](library-access.md) changed where a future mutation landed.
- Among 32,000 paired **partial-reader** starts, Spread found a tested repair in 919 and Repeat in 597. Only two Repeat populations lost all repairs. Of 255 Spread populations observable eight generations later, all retained a continuously passing line and one retained a byte-identical path. [Timing and ancestry](checkpoint-19-review.md) · [Election versus availability](checkpoint-17-review.md) · [Cost ties](checkpoint-18-review.md)
- The [first discovery milestone](checkpoint-20-review.md) passed. Seven of 64 independent starts confirmed sampled cumulative memory and clean private-state interventions. Each schedule yielded four qualifying islands. Four islands from three starts produced executables passing all three tasks and the tested transfer bank.
- [Checkpoint 23 — Algorithm Discovery](checkpoint-23-review.md) verified joint ABC in one of 256 independent starts. Island 241 matched direct indexing on tested work and bills. This fell short of the two-origin threshold in that campaign. Ordinary ABC occurred in 13 Nonzero and one Zero island. [Brief](results/checkpoint-23/summary.md) · [Programs and results](results/checkpoint-23/review.json) · [Case lookup](checkpoint-23-run.md#verified-completion)
- [Four programs from pair 120](checkpoint-23-rank-probe.md) reversed order on matched requests. On Nonzero the two-channel shortcut saved 32 credits per panel at equal accuracy. On Zero the earlier operation-aware one-word program outranked that shortcut. These archived programs did not necessarily compete.
- [Checkpoint 24 — Engineering and Optimization](checkpoint-24-review.md) adopted four threads per discovery breeding block. Verified throughput rose from 68,009 to 143,333 proposals/s on the fixed RTX 4090 engineering workload. Full campaign speedup remains unmeasured.

## What we still need to learn

Does a change in selection improve first recall, retention across repeated reads or rejection of an unfamiliar key? It could also entrench a reader that ignores keys. Sparse appearances and selection losses require different responses. A benefit to discovery rate requires prospective evidence across fresh starts.

Update this page on every handoff and completion. Replace the status in place. Keep detailed findings and blocked work in the linked review and track backlog.
