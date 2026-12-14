# A memory that appeared before it helped the score

In one five-cell ring lineage, a single mutation made the first input recoverable seven generations before the answers improved. Reversing that mutation in the final circuit cost two correct answers. The durable records from [Checkpoint 4](checkpoint-4-review.md) let us trace that history without changing what selection could see.

## Replicate 19, tournament selection

The task presents bit A, then bit B, then a blank tick. Finally it asks for A or B. Each candidate gets all eight combinations, starting fresh each time. We can check what survives to the query by varying one earlier input while holding everything else fixed.

| Generation, slot | What survived the blank | What the circuit answered | Correct |
| --- | --- | --- | ---: |
| 0, 13 | Neither bit | Always zero | 4/8 |
| 4, 16 | B | B for either question | 6/8 |
| 7, 6 | A and B | Still B for either question | 6/8 |
| 14, 24 | A and B | One error when asked for A | 7/8 |
| 17, 21 | A and B | The requested bit | 8/8 |

At generation 7, bit 0 of site 1's truth table changed from 1 to 0. Its parent and child gave identical answers at identical cost. The child now distinguished A=0 from A=1 internally. At generations 14 and 17, edits to site 2 changed the readout. Other mutations occurred along the path, including a change to the initial signal of site 1. This is a retrospective example selected for explanation.

**Counterfactual check.** In the generation 17 genome, change site 1's table from 30 back to 31, leaving every other bit alone. The score falls to 6/8. Separately undoing the site 3 edit from generation 4 gives 6/8. Reverting the change to site 0's table leaves 8/8 intact. These measurements establish dependence in the final genetic background. They do not establish that evolution had to take this path.

The design implication for the upcoming mutation comparison is simple. Count rejected proposals, byte-identical copies, equal-score edits and later useful changes separately. A filter that discards every edit with unchanged answers would have discarded the generation 7 child. Keep the existing comparison and reconstruct promising lineages offline. Do not reward state differences.

## How often did a population solve recall?

This exploratory CPU check used the existing [ring](platform-v1.md#local-profile-ring-lut-v1) and [laboratory](laboratory-v1.md) with generated tables and initial signals. No supplied circuit entered either population. We paired replicate IDs 0–31 on seed 1 and verified every founder slot matched between arms. Each arm evaluated 32 populations of 32 slots for generations 0–31, or 262,144 episodes, 31,744 births and 5,242,880 cell updates. All candidates cost 14 inherited bytes and 160 updates per eight cases. This assay gives no evidence of cost optimization.

The question was how often each arm would produce any 8/8 circuit by the last generation starting without a perfect founder. No founder solved it. We kept the first perfect slot in generation and slot order for each successful replicate, even when later lost.

| Outcome across 32 matched pairs | Tournament with elite | Neutral breeding |
| --- | ---: | ---: |
| Ever reached 8/8 | 17 | 1 |
| Never reached 8/8 | 15 | 31 |
| Still had a solution in generation 31 | 17 | 0 |
| First solution stayed perfect across all five tested delays | 3 | 0 |

Both arms succeeded in replicate 10. Sixteen pairs succeeded only under tournament selection and 15 in neither. The paired difference was +50 percentage points with estimated standard error 9 points across populations. The comparison combines tournament selection and elite retention. Neutral breeding includes drift and loss. These are exploratory results on one tiny task, not a comparison of general search algorithms.

**What the world supplied.** Input overlays replace reads at sites 0, 4 and 2 every tick, even on blanks. That leaves only site 1 able to carry A forward and site 3 able to carry B. Site 2 can select between their encodings. Of 1,024 random founders, 590 retained neither input at query time, 374 retained one, and 60 already retained both. Among the 17 first successful tournament lineages, the corresponding counts for their own founders were 2, 9 and 6. Fifteen of 17 final edits changed the readout table. Fixed wiring makes this a favorable environment for memory. The search found working rules within that structure.

## What the timing test exposed

In an independent scalar replay of each first solution, flip one committed bit just before the query. For all 18 solutions across the two arms, flipping site 1 changed exactly the four A answers. Flipping site 3 changed exactly the four B answers. Flipping site 0, 2 or 4 changed none. The unmodified replay matched all eight outputs, statuses and charges from the simulator's inspector for each candidate.

The delay was always one blank during selection. We varied it only in offline replay, without extra mutations. The table counts first solutions from the 17 successful tournament populations.

| Behavior while waiting | Count | 0 blanks | 1, trained | 2 | 3 | 4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Both bits stable | 3 | 8 | 8 | 8 | 8 | 8 |
| One bit alternates | 12 | 4 | 8 | 4 | 8 | 4 |
| Both bits alternate | 2 | 0 | 8 | 0 | 8 | 0 |

Each entry is correct answers out of eight. During a blank each memory site's two neighbors read zero, so only bits 0 and 2 of its truth table matter. Those two entries either preserve the signal or invert it on every tick in these solutions. The three stable circuits came from replicates 17, 26 and 28. The neutral solution had one alternating bit. Delay sensitivity was invisible to the original score. A timing challenge is useful as a separate test of generalization. The baseline stays fixed.

## Reproduce or summarize

[Simulator 01a0042](https://github.com/brifl/algo-evolve/commit/01a004282c3a43cf9599d7e41e7b1459e3b501f5) · [Probe](../tools/recall_probe.py) · [32 paired records](results/checkpoint-4/ring-recall.jsonl)

Read the archived results in one command, with no simulation.

```sh
python3 tools/recall_probe.py --summarize docs/results/checkpoint-4/ring-recall.jsonl
```

For a fresh run, use the [reference build](../README.md#run-the-reference-checks) and a new output directory. The script keeps manifests, complete lineage and material locally. From the repository root run

```sh
python3 tools/recall_probe.py build/algo-evolve build/recall-check
cmp build/recall-check/ring-recall.jsonl docs/results/checkpoint-4/ring-recall.jsonl
build/algo-evolve inspect --run build/recall-check/tournament --select 19,7,6 --format text
```

Logical SHA-256 values are `9765fc26268ff0a2b0d5a208b29cb0fba742e1ba244d9086f5a8c93091df99c4` for tournament and `12e1faff7407badb7d8ddb39c42d89c871b22b5d5ab33ada6b426c34ffa8a73d` for neutral. Each record includes both history digests and final best scores. A missing first hit is null. For hits the paired record includes the executable material, ancestry slots and scores, per-generation retained inputs, one-bit reversions relative to the founder keyed by field.site.bit, blank counts 0–4 in order, and changed answers by site 0–4 split by query A/B. Reversions and ancestry analysis followed the first-hit and delay tests. They were never used in selection.
