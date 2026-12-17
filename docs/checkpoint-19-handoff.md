# Checkpoint 19 · Did Spread help populations find repairs or keep them?

**Ready for the operator.** [Detached command, estimates and restart instructions](checkpoint-19-run.md) · [Engineering verification](results/checkpoint-19/engineering.json). The full analysis has not been launched.

**Keep Spread and full pricing.** A different final choice could rescue at most one available bank on the [fresh Spread panel](checkpoint-18-review.md). But **31,081 of 32,000** Spread populations finished without a verified repair. How many had one earlier? Find out from saved births. No new evolution, election or change to the reader.

[Fixed analysis](../configs/analyses/repair-history-v1.json) · [Original paired study](checkpoint-15-handoff.md#frozen-comparison) · [Verified endpoint](checkpoint-17-review.md) · [Checkpoint 18 proposal](checkpoint-18-review.md#recommendation-for-distinguishing-discovery-from-survival)

## One paired question

Take every original pair, including all 30,799 with no final repair on either side. In each generation 0–15 let the pass set contain **every slot** with eligible material that passes the same 96 service and 64 confirmation cases as Checkpoint 17 v2. Both exact supplied materials always count as failures. Apply no training-score filter. A repair means passing this test of a supplied partial reader. First appearance in one population does not establish a novel algorithm or independent invention.

**Primary outcome E** is whether a population ever contained a repair. Compare Spread minus Repeat on all 32,000 matched pairs with the [two-sided exact paired test](../tools/paired_stats.py) at 0.05. Give the four cells, both rates, delta per 1,000 and exact interval for Spread's share of discordances. This is an exploratory analysis of an existing archive with known endpoints. All other comparisons are descriptive. Inconclusive evidence does not establish equal discovery rates.

Let **F** mean any repair in generation 15 and **L** mean ever successful but empty at 15. Count each population once. Verify `F = E − L` per population, then report both terms of

```text
324 = (ever Spread − ever Repeat) + (lost Repeat − lost Spread)
```

Use the original 32,000 denominators for both differences, even when one term is negative. This accounts for the endpoint gap. Changing who first succeeds can change who is exposed to loss. The two terms need not represent independent causal effects.

**How soon?** Save the paired table of first generation 1–15 or never. For each generation show populations still searching at its start, new successes, cumulative successes, currently occupied populations, complete losses and returns after an empty generation. Include the never-successful in cumulative rates. Generation 0 contains only supplied starts. The bank at generation `g` follows `63 × g` nonelite proposals. Do not order simultaneous births by slot or compare average discovery times only among winners.

## Follow the earliest successful generation

For each population start three slot sets at **all** its first passing slots. Advance them along the [recorded parent edges](../src/opportunity.hpp). Row `s` of generation `g` scores current slot `s` but records the parent of **child** slot `s` at `g+1`. Follow that parent index, including elite child 0. The final rows have no children. Never infer kinship from matching bytes.

| Set | Keep a child when its parent is in this set and… |
| --- | --- |
| Family | The edge exists, regardless of either verdict |
| Continuous | The child passes |
| Unchanged | The child passes and its full canonical material equals the parent's |

Require Unchanged ⊆ Continuous ⊆ Family. A broken chain stays broken even if identical bytes return. For the terminal partition take the first matching row below. Also save the counts of passing slots in each set and outside Family so that coexistence remains visible.

| Outcome | Condition |
| --- | --- |
| Never | No passing slot at any generation |
| First at final | First success at 15, no follow-up |
| Lost all | First success before 15 and no final pass |
| Unchanged chain | At least one unchanged path survives |
| Edited passing chain | Continuous survives only through changed material |
| Recovered family | A passing descendant exists but every passing family path broke at least once |
| Outside first family | Every final pass comes from outside the first passing slots' descendants |

For follow-up after **1, 4 and 8 generations**, use only first appearances with that much observation left. Report denominators and counts for any pass, passing family, continuous and unchanged paths by first generation and arm. Compare common first-generation groups. Late starts have shorter exposure. A population can remain occupied throughout while all continuous paths die.

## Explain complete losses using recorded decisions

For every transition from a nonempty pass set to an empty one, the elite must have been a failing program. Check that the [original training rank](../tools/opportunity.py) picks the recorded parent of slot 0 and that the protected copy is byte-identical. A passing elite followed by an empty bank invalidates the analysis.

Use [the existing tie diagnosis](../tools/tie_report.py) on the 64 **historical training** rows, with their actual priority, score and charges. Count the first step that eliminated the last repair at each complete loss. Cross service, expense, size and priority with two possibilities for the other 63 children. Either no passing parent was selected, or at least one was selected and every such child failed. Report event counts and distinct populations, including temporary losses. Give all occupied nonterminal transitions as context. Do not substitute the fresh Checkpoint 17 panels or simulate alternative births.

## Recover only missing evidence

1. Mount `~/algo-evolve-runs/panel-diversity/evidence` and `~/algo-evolve-runs/final-banks-v2` read-only on robot1-x. Verify [source receipts](../tools/bank_rules.py), [v2 archive](../tools/bank_scores.py), manifest, sealed input identities, validation cases, VM and database. Check each selection commitment against the original seal and its saved bank source. The existing exhaustive overlap check covers all training generations. No fresh seed or test.
2. Stream the original ten-pair batches. Extend [edit replay](../src/access.inc) to expose compact per-generation material references, with bytes for changed programs. Carry unchanged children by reference. Keep fingerprint, length, continuity and saved-choice checks. Match all generation-15 slot hashes, priority permutations and pass flags to the [saved banks](../tools/bank_store.py). Require the exact final paired table. A matching aggregate alone is insufficient.
3. Reuse verdicts for matching [material bytes](../tools/replacement_plan.py) under the pinned validation contract across all arms and generations. Verify bytes on hash reuse. Classify only unseen eligible material with [the existing early rejection rule](../tools/bank_rules.py) and pinned v2 evaluation binary. Keep new replay code separate from the historical binary. A pass requires all 160 cases. No verdict may affect replay, eligibility or sampling.
4. Bound host memory and disk. Account for 65,536,000 slot observations and 60,480,000 nonelite proposals. Only generations 1–14 (57,344,000 slots) can need new verdicts. Log cache reuse, new unique programs, executed traces, work and bill. Preserve a restartable local verdict cache and a checksummed, ordered record of per-generation pass masks and enough parent, identity and rank evidence to reproduce the tables without the VM. The masks alone need 8,192,000 bytes before compression.
5. Use the existing Docker and desktop resource checks. Calibrate on engineering inputs, show rate, progress and budget, and resume at committed batch boundaries with unchanged pins. A timeout pauses the job. Never reduce the sample or publish partial scientific results. A one-hour invocation is the default. Support an explicit operator limit up to six hours and stop when complete.

## Acceptance and handoff

- Test simultaneous first passes, a late first pass, no pass, exact copying to another slot, an edited continuous path, and loss followed by same-family recovery. Include two decisive fixtures. A failing child later regaining its grandparent's exact bytes is recovered. An unrelated passing child appearing as the first family disappears keeps the population occupied but breaks continuity.
- Check a passing elite, both complete-loss routes, a rejected edit, supplied material reappearing, a broken edge or seal, short batches and restart parity. On small engineering data compare recovered banks to direct snapshots and cached verdicts to exhaustive reference evaluation. Check CPU/CUDA agreement and the generation-15 join. Reproduce all tables independently from the compact evidence.
- Verify and push the implementation, then **stop for the operator**. Give one tested detached launch command, estimate, status, resume and read commands. No agent polling. Publish a checksummed brief of about 2 KiB plus JSON totals, hashes and bounded pair lookup. Keep raw data on the SSD.

On review, more first successes would motivate examining access to useful edits. Frequent complete losses would point to the contests or offspring that broke continuity. If repair turnover dominates despite continuous occupancy, examine replacement before claiming that a lineage adapted. Keep the next intervention open until the evidence is in.
