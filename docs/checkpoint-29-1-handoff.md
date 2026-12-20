# Checkpoint 29.1 — Algorithm Discovery · Exploratory selection experiment

**Ready for operator review before [Checkpoint 30 — Engineering and Optimization](checkpoint-30-handoff.md).** See the [tested commands, calibration and limits](checkpoint-29-1-run.md) and [selection contract](../configs/discovery/association-selection-v1.json). Brian owns the combined budget and launch decision. No measured job or new budget is approved. Return to 30 after review of 29.1.

## Question

Can a change to selection alone help lineages progress from immediate recall to rereading and then to rejecting the wrong key? The [fixed-reader comparison](checkpoint-29-cycle.md) favored erasing memory on 84/96 panels under the current rule. Also, 676 of 1,024 terminal champions got no nonzero confirmation queries right. A rule that protects a mature reader may still do little to help the first useful mutation.

Keep the [association task](association-v1.md) intact. Zero remains a valid written value and the answer for an unwritten key. Making zero rare can give a single lucky zero more leverage under the existing minimum-count rule. Do not change default answers, sample frequencies or rewards for structure.

## Compare three policies, run two

Use the [sealed 29 study](results/checkpoint-29/review.json) as a **read-only baseline**. Verify the pinned study, report and archive identities before joining by starting pair and key regime. Use saved screens for baseline metrics missing from the brief. Never rerun its search. If the archive is unavailable, report the missing comparisons.

Let `p,z` count correct nonzero and zero answers. Let `P,Z` count all offered answers of those types on the common panel, including queries missed after stops. Higher scores win.

| Policy | First comparison | Source |
| --- | --- | --- |
| Raw minimum | `min(p,z)` | Archived Checkpoint 29 |
| Minimum rate | `min(p*Z,z*P)` | New run. Exact minimum fraction with common denominator removed |
| Total accuracy | `p+z` | New run. Each panel offers 48 queries |

Break ties by total hits, then completed traces. Retain deferred costs. For a tie on both fields, prefer coverage of both answer types over coverage of only one. This resolves a newly possible tie under total accuracy. When both lack coverage go straight to the existing slot priority. When both have coverage prefer lower expense, then fewer bytes, then priority. Use a single deterministic order for the elite and every tournament. Leave legacy defaults unchanged.

- Reuse pair IDs 0–511, both Addressed and Opaque, the same founders, schedules, random stream coordinates, prices, mutation operators, four-way draws, 64 slots and 4,096 transitions per island. Verify matching founder and schedule commitments. Parent choices and descendants can diverge. Each new policy offers 264,241,152 nonelite proposals. Stop at the fixed sample.
- Version and pin the policy in manifests, replay and resume checks. Isolate all outputs and caches by policy and key regime. Keep [qualification, transfer and interventions](association-v1.md#seal-before-confirmation) unchanged. No training on held-out results.
- Test reference, CUDA and independent receipt verification on engineering keys. Include the 46/48 versus 40/48 case, mixed panels, equal totals across coverage states, all-zero guesses, faults and restart parity. Confirm legacy ordering and reject cross-policy resume.

## Operator handoff and results

Use the existing Docker workflow. Address the [known interruption](checkpoint-29-run.md#verified-completion) with verified progress during verdict accounting before attempting unattended scale. Keep the watchdog and corruption checks. Leave the broader scan benchmark for 30. Calibrate only on engineering keys. Give Brian one tested detached command plus status, resume and read commands, expected combined time, peak memory and disk needs. Three hours is a planning target. Request a fresh combined budget before measurement. No polling.

After the operator run, report verified joint ABF and matched gains and losses per policy and key regime. Count starts once. Separately show first sampled joint A, AB and ABF, terminal retention, nonzero failures, decoy false hits, costs and proposals. Use the same 64-generation observations for all policies. Include never-successful starts and distinguish screen passes from confirmed discoveries. Keep the two-key transfer task separate.

These starts have already been examined. Treat the comparison as exploratory. Return the compact report, limitations and recommendation for review. Preserve the production default. Confirmation of any advantage requires fresh starts.
