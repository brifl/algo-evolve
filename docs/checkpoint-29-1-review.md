# Checkpoint 29.1 — Algorithm Discovery · Selection preserved rereading

**Both alternatives helped readers survive. Neither produced a verified Opaque association.** In the same 512 starts, each new rule found 14 Opaque populations that could reread and replace a value. The archived rule found one and lost it. The new rules preserved the same key-blind program in that population. The primary milestone required two independent Opaque successes. Both scored 0/512.

[Comparison and programs](results/checkpoint-29-1/review.json) · [Archived baseline](results/checkpoint-29-1/baseline.json) · [Handoff](checkpoint-29-1-handoff.md) · [Protocol](association-v1.md) · [Run and verification](checkpoint-29-1-run.md#verified-completion)

## Where selection changed the outcome

The original [Opaque 377 contest](checkpoint-29-review.md) gives a matched example. At generation 1,984, slot 21 answered 36 nonzero and 10 zero queries correctly. It used the same two-instruction definition twice to retain the last value. Each winner under raw minimum answered 29 nonzero and 11 zero queries correctly. The extra zero outweighed seven lost nonzero answers.

The new archives contain the same reader bytes, slot, score, four draws and former winners' bytes at their original slots. With 36 nonzero and 12 zero queries, the reader's weaker rate was 10/12 against 29/36. It also won on total hits, 46 against 40.

| Rule | Elite parent | Tournaments won by slot 21 | Children including elite | Final slots descended from 21 | Final joint AB slots |
| --- | ---: | ---: | ---: | ---: | ---: |
| Raw minimum | 7 | 0/4 | 0 | 0 | 0 |
| Minimum rate | 21 | 4/4 | 5 | 64 | 32 |
| Total accuracy | 21 | 4/4 | 5 | 64 | 35 |

The four destinations were 33, 46, 52 and 62. All 64 descendants share the ancestor. Only about half retained the tested behavior. This case isolates survival at a documented contest. For other populations, a first sighting every 64 generations can reflect either earlier invention or longer survival between samples.

## Matched outcomes

A tests immediate recall, B repeated reads and replacement, and F a query for an unwritten key. Joint screening requires the same slot to pass ordinary and zero replacements across the entire prefix. Counts below are **ever / terminal** among 512 starts per row. The last two columns use the sealed first nominee and independent validation. C adds two live keys and has no eligible denominator for Opaque.

| Encoding | Rule | A | AB | ABF | Nominated | Verified ABF | Verified also passing C |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Addressed | Raw | 175/175 | 0/0 | 0/0 | 0 | 0 | 0/0 |
| Addressed | Rate | 175/175 | 13/13 | 5/5 | 5 | 5 | 5/5 |
| Addressed | Accuracy | 175/175 | 16/16 | 5/5 | 5 | 5 | 5/5 |
| Opaque | Raw | 173/173 | 1/0 | 0/0 | 0 | 0 | 0/0 |
| Opaque | Rate | 173/173 | 14/14 | 0/0 | 0 | 0 | 0/0 |
| Opaque | Accuracy | 173/173 | 14/13 | 0/0 | 0 | 0 | 0/0 |

| First sampled generation, median among ever observed | A | AB | ABF | Never A / AB / ABF |
| --- | ---: | ---: | ---: | ---: |
| Addressed raw | 1,536 | — | — | 337 / 512 / 512 |
| Addressed rate | 1,536 | 1,600 | 2,624 | 337 / 499 / 507 |
| Addressed accuracy | 1,536 | 1,760 | 3,584 | 337 / 496 / 507 |
| Opaque raw | 1,728 | 1,984 | — | 339 / 511 / 512 |
| Opaque rate | 1,728 | 2,112 | — | 339 / 498 / 512 |
| Opaque accuracy | 1,728 | 2,112 | — | 339 / 498 / 512 |

The same starts reached A under all three rules. Only Addressed 348 changed its first A observation, from 512 to 960 under accuracy. The [compact histograms](results/checkpoint-29-1/review.json) retain every first observation including founders. A median can fall between samples.

| Paired contrast | AB gained / lost | Verified gained / lost | Verified both / neither |
| --- | ---: | ---: | ---: |
| Addressed raw → rate | 13 / 0 | 5 / 0 | 0 / 507 |
| Addressed raw → accuracy | 16 / 0 | 5 / 0 | 0 / 507 |
| Addressed rate → accuracy | 4 / 1 | 3 / 3 | 2 / 504 |
| Opaque raw → rate | 13 / 0 | 0 / 0 | 0 / 512 |
| Opaque raw → accuracy | 13 / 0 | 0 / 0 | 0 / 512 |
| Opaque rate → accuracy | 0 / 0 | 0 / 0 | 0 / 512 |

For each new policy the paired Opaque minus Addressed difference was −9.766 verified starts per 1,000. With five discordances, all Addressed, the exact two-sided p-value was 0.0625. The 95% interval for Opaque's share was [0, 0.522]. The policies share founders and histories. They cannot be pooled as independent replications. These starts informed the design, so all policy comparisons are exploratory.

## What the programs did

**Opaque.** All 14 designated near misses matched across the alternatives in island, sampled generation, slot and program bytes. Each passed joint AB on confirmation, passed 12/12 operation and 12/12 payload changes, and failed all 12 changed-write-key and all 12 changed-query-key pairs. None even read the key port, including inside definitions. Each gave a wrong nonzero answer on 192/192 ordinary F decoys and 96/192 zero-replacement F decoys. When the live value was zero the same response could be correct by accident.

Terminal slot 0 passed joint AB in 12 of these 14 islands under each new policy. Under rate, 335 and 651 lost zero handling on that path at the final sample while other slots still passed. Under accuracy, 335 had the same failure and 651 lost ordinary rereading by 3,328 on the terminal path. Its final program emitted the previous word and then wrote the input payload on every request. A read therefore erased the value. No terminal slot on that island passed AB under accuracy.

**Addressed.** The programs used the key as a private address. All ten nominations passed the required confirmation, transfer, key, payload, operation and private-state checks. Each faulted only on the Opaque side in all 12 matched fault comparisons. The two policies together succeeded on eight unique starts. The table uses island IDs, with pair ID equal to half the Addressed island ID. Each cell gives the nomination generation and the number of final ABF carriers descending from that exact nominated slot.

| Island | Rate generation / descendants | Accuracy generation / descendants | Decoded behavior |
| ---: | ---: | ---: | --- |
| 118 | 1,664 / 0 | 1,664 / 0 | Same bytes. Branch on operation, load and emit on reads, store on writes. |
| 298 | — | 3,584 / 35 | Load and emit, multiply the key by the operation bit, then store the payload at that address. |
| 592 | 3,328 / 0 | — | Save the old word, store the payload, then emit and restore the old word on reads. |
| 666 | — | 3,840 / 0 | Load first, then branch between emitting the old word and storing a replacement. |
| 776 | — | 3,776 / 0 | Store every payload and restore the old word after emitting on reads. |
| 852 | 2,624 / 34 | 3,200 / 0 | Both versions restore the saved word before emitting it on reads. |
| 872 | 704 / 0 | — | Save and overwrite, then emit and restore on reads. |
| 896 | 3,328 / 0 | — | Save and overwrite, then emit and restore on reads. |

All ten populations retained passing slots. Only one per policy retained a passing descendant of the precise first nominee. Other carriers can share earlier ancestry.

### A label boundary in island 298

The Addressed assessment uses labels 4–15. A read in the accuracy winner from island 298 multiplies the key by zero and writes the read payload, also zero, to word 0. This leaves evaluated addresses intact. It destroys a live value at key 0, which occurs in training.

A separate scalar diagnostic held the B history fixed and changed only the live key. The test read an empty key, wrote 41, read once, wrote 83 and read twice. Island 298 emitted **0, 41, 83, 0** at key 0 and **0, 41, 83, 83** at keys 1 and 4. The other nine nominations answered all three variants correctly. This post hoc counterexample limits generalization. The original 5/5 results under each policy stand. Future protocols should report a separate label-boundary diagnostic alongside held-out transfer.

## Error and cost ledger

Terminal slot 0 faced 1,376,256 nonzero queries per row across 512 starts. All 589,824 confirmation traces per row completed. Decoy errors are wrong nonzero replies on unwritten F queries. Stale replies are wrong nonzero replies after an explicit zero write.

| Encoding and rule | Starts with no nonzero hit | Nonzero hits | Missed rereads | Decoy errors | Stale replies | Search work | Search credits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Addressed raw | 337 | 360,384 | 100,800 | 9,216 | 0 | 59,806,486,549 | 95,502,170,777 |
| Addressed rate | 337 | 368,592 | 93,888 | 10,128 | 1,536 | 60,092,112,660 | 95,834,428,025 |
| Addressed accuracy | 337 | 371,040 | 91,584 | 11,136 | 1,536 | 60,068,297,832 | 95,783,600,326 |
| Opaque raw | 339 | 340,464 | 99,648 | 24,912 | 0 | 57,768,211,437 | 91,492,162,068 |
| Opaque rate | 339 | 350,544 | 91,584 | 27,120 | 1,536 | 58,049,330,426 | 91,884,031,088 |
| Opaque accuracy | 339 | 349,824 | 92,160 | 26,880 | 768 | 58,041,090,078 | 91,871,120,340 |

The 14 Opaque AB starts account for the entire **net** increase in decoy errors. Their terminal champions made 2,016 under raw, 4,224 under rate and 3,984 under accuracy. The other 498 starts totaled 22,896 in every arm. Better rereading can make an unfiltered reader more confidently wrong.

Each row cost 132,120,576 nonelite proposals. The two raw rows came from the sealed baseline. The four new rows totaled 528,482,304 proposals, 236,250,830,996 work and 375,373,179,779 credits. The study left the production rule unchanged.

## Recommendation for review

**Keep raw minimum as the default. Prioritize a controlled test of how key sensitivity first appears.** After the queued engineering checkpoint, use the 14 matched Opaque AB lineages to distinguish a shortage of key-sensitive variants from their loss in selection. Count candidates whose answers actually change when only the queried key changes, then check whether they still reread correctly, face a tournament and win. Preserve candidates that never compete in the denominator. Reusing both policy arms requires matching shared histories. Confirm any policy advantage on fresh starts before adoption.
