# Checkpoint 9 · A one-edit lead and two cheaper shortcuts

**Each child saved exactly one edit.** Each parent could install its missing store on a rank tie and then follow every child path. Disabling the inherited condition eliminated every perfect birth-panel result on these routes. Both complete hand-written readers answered every fresh one-key query. The shorter programs preferred by the birth panels both failed on fresh cases.

[Frozen comparison](repair-v1.md) · [Parent and child material](results/checkpoint-8/audit.json) · [Development lock](results/checkpoint-9/development.sha256) · [Counts, hashes, costs and misses](results/checkpoint-9/study.json)

## What the lineages contributed

Both parents already contained the condition. In block 14 a store replaced a multiply, letting the condition redirect later writes. In 56 a store inserted before row 5 shifted the jump to END from 6 to 7. The jump now skipped the write once word 0 was nonzero. We supplied the key storage, comparison, encoding and readout on isolated copies.

On each child's 12 traces the unmodified pair scored 0/24 present and 24/24 absent. With a zero weaker class, actual cost and size did not break the tie. Each path below ends at 24/24 in **both** classes with 12 completions. Letters follow the [edit lists](repair-v1.md#two-fixed-lists). S is the observed store.

| Start | Edits | Shortest path with no declines | Shortest orders, no declines / total | All first successes, no declines / total |
| --- | ---: | --- | ---: | ---: |
| 14 parent | 10 | `SABEFHIGJK` | 1,626,240 / 3,628,800 | 253,737,456 / 475,372,800 |
| 14 child | 9 | `ABEFHIGJK` | 124,416 / 362,880 | 16,581,936 / 39,553,920 |
| 56 parent | 7 | `SACDEHJ` | 4,704 / 10,080 | 240,447,312 / 456,195,600 |
| 56 child | 6 | `ACDEHJ` | 432 / 1,440 | 15,112,938 / 37,496,160 |

We counted each order up to its first perfect panel. Allowing declines never shortened the minimum. Parents can also postpone S. Restricting them to S first recovers exactly the child counts with one extra step. These are orders within two supplied lists. They carry no mutation probabilities.

With protection, 4/2,048 subsets containing S in 14 and 18/2,048 in 56 passed. With the condition disabled, 0/2,048 passed in each block. All 8,192 subsets without S across the four comparisons missed. With either part absent, staying at the start tied the best attainable rank in that comparison.

A path with no declines stalls when it falls short and every remaining edit worsens rank or no edits remain. From either start we counted 1 such state in 14 and 0 in 56 with protection, then 1 and 2 with it disabled.

## Why the cheaper answers won

| Block and mask | Birth work | Words per trace | Credits | Bytes | Fresh present / 6,912 | Fresh absent / 13,824 | Perfect traces / 6,912 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 shortest · 4071 | 1,116 | 4 | 2,676 | 232 | 6,912 | 6,480 | 2,160 |
| 14 full · 4095 | 1,224 | 4 | 2,784 | 248 | 6,912 | 13,824 | 6,912 |
| 56 shortest · 1339 | 720 | 1 | 1,110 | 164 | 3,762 | 6,720 | 666 |
| 56 full · 4095 | 864 | 2 | 1,644 | 204 | 6,912 | 13,824 | 6,912 |

Work, touches and credits cover the birth panel. For comparison, the parent → child bills were 894 → 1,284 in 14 and 894 → 786 in 56. The fresh counts reuse 96 case IDs across forks and budgets. All finished. On the fresh one-key panel the full readers spent 1,401,960 and 838,632 credits respectively.

* **14 accepted any query ≥ the stored key.** Both birth misses, 54,003 and 19,391, fell below 55,752. The missing test rejects larger queries. After writing 0→0, asking 0, 45,135, 65,535 returned **1,1,1** instead of 1,0,0.
* **56 never stored the key.** The first comparison against blank memory added one for a positive key. Subsequent GETs returned the word when the query was ≤ that word. On the birth panel 5,497 fell below 12,215 and both misses exceeded it. The same zero test returned **0,0,0**. The first missing dependency was an independent key record. The increment also depended on the comparison instead of the operation.

**Order mattered.** From either shortest witness every remaining single addition worsened rank. The full path `SABCDEFGHIJK` instead tied through J, then improved when K installed the key store. Omit S for the child. This confirms an 11-edit child route and 12-edit parent route. Only the preselected witnesses faced fresh cases, so shorter general repairs remain possible.

## What protection bought and blocked

Both full readers agreed on all these outcomes. Removing S lost all 6,912 fresh present answers. Disabling the guard alone preserved just 1,728, when there was no intervening DELETE and the live query came first. Even a GET then overwrote the record.

| Separate challenge | Protected full reader | Same code, guard disabled |
| --- | ---: | ---: |
| Retain original after unrelated PUT | 96/96 | 0/96 |
| Answer the newer value after same-key PUT | 0/96 | 96/96 |
| Reject the deleted live key | 0/96 | 0/96 |
| Perfect crossed histories | 0/384 | 0/384 |

After 0→0 then 0→65,535, both protected readers still returned 1 instead of 65,536. After deleting 0 they returned 1 again. With protection off, DELETE wrote 2, its operation code. On crossed histories the protected versions retrieved only the first association, scoring 384/768 present and 768/768 absent. Nothing here establishes multi-key binding or evolved recognition.

## Recommendation for design review

**Isolate conditional replacement next.** Use paired histories that differ only in whether the second PUT targets the stored key. Require the new value on a match and the old value otherwise, with missing queries on both sides of the key and value thresholds. The same protection that preserved 96/96 old answers blocked 96/96 updates. The birth panels also rewarded two cheaper ways to avoid equality. Resolve those two issues in a diagnostic before considering another population run. No follow-up treatment has started.

## Independent design review

The [key-role probe](key-role-probe.md) uncovered another shortcut. One variant saved one credit per trace and outscored the complete block 56 reader on every existing one-key development panel. None wrote key zero, where it fails. Changing the key roles exposed the shortcuts at the same query budget. Some corrective edits still lost rank before the improvement appeared.

[Checkpoint 10](checkpoint-10-handoff.md) adopts the paired replacement diagnostic. A bounded program will enumerate edits to each complete reader, leaving the choice of repair open. The original population and ranking rules stay fixed.

## Audit and reproduction

The [freeze](https://github.com/brifl/algo-evolve/commit/c115e1ed73cf059b54d88f19c7e294db0a35a288) preceded enumeration. The [runner and selection digest](https://github.com/brifl/algo-evolve/commit/439ea1492670c70af0086ebf9900c545466e5c5a) were pushed before challenge. All four original hashes and own-panel ranks matched, including parent expenses 1,314 and 894. Diagnostic bills matched at 232/228 and 176/260 with guards on/off. Zero and the supplied reader split the classes in opposite directions. Restoring the scan recovered 20 present answers on each panel at the same 6,216 rank expense and 6,146 actual credits.

We covered all 16,384 planned subset states under the 32,768 cap. All were valid and all 98,304 edges passed the single-edit check. Identical instruction sequences shared evaluation, including equivalent jump placements. The 14,336 distinct genomes used 172,032 development traces. Add 136 checks and 182,016 challenge traces for **354,184/1,000,000**, 22,484,420 primitives and 40,295,747 credits. The only stops were eight expected scan credit limits. Per-guard totals in the JSON count masks, including aliases. The ledger counts actual calls.

Use the [CPU reference build](../README.md#run-the-reference-checks) and a fresh local output directory for reproduction. The last command alone verifies saved batches, reconstructs the summary and checks the program explanations against every challenge output with zero new VM traces.

```sh
python3 -B tools/checkpoint9.py build/algo-evolve --out build/repair-v1
python3 -B tests/test_repair.py build/repair-v1
```
