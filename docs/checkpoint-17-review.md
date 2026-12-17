# Checkpoint 17 · Spread retained more working programs and elected them more reliably

**Spread finished with a working program in 919 of 32,000 populations, versus 595 for Repeat.** The original winners passed the new validation in 919 and 457 populations respectively. Of that 462-winner gap, 324 came from the difference in availability and 138 from working programs left unchosen in Repeat banks. This is an accounting identity for the saved populations. It does not tell us when the programs appeared or whether Spread increased the rate of invention.

## What was available at generation 15

The populations evolved repairs to a supplied partial reader. Both [training schedules](checkpoint-15-handoff.md#frozen-comparison) used the same examples over 16 generations. Repeat drew examples for all six price and wallet settings from the same phase each generation. Spread drew them from six different phases.

The [exploratory comparison](checkpoint-17-handoff.md) kept every matched pair from Checkpoint 15. Each final bank contained 64 programs. An available repair was any program other than the two exact supplied starts that completed all 96 service and 64 confirmation cases correctly. Multiple passing slots counted once toward availability.

| Training schedule | Any eligible pass | Original winner | Fresh Repeat election | Fresh Spread election |
| --- | ---: | ---: | ---: | ---: |
| Repeat | 595 | 457 | 450 | 595 |
| Spread | 919 | 919 | 649 | 918 |
| Spread minus Repeat | +324 | +462 | +199 | +323 |

All entries use the same new test. The original winners' aggregate counts happen to match [Checkpoint 15](checkpoint-15-review.md), which used different validation cases.

**Primary result.** Availability rose from 1.8594% to 2.8719%, a gain of **10.125 per 1,000**. Both banks contained a pass in 313 pairs, Repeat alone in 282, Spread alone in 606 and neither in 30,799. Spread held 68.24% of the 888 discordant pairs (exact 95% interval 65.07–71.30%). The sole decision, a two-sided exact paired test at 0.05, favored Spread (p = 5.71 × 10⁻²⁸). The remaining comparisons are descriptive.

| Training | Banks with zero passes | Exactly one passing slot | Exactly one distinct pass | Median passing slots when available | Median distinct passes when available |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeat | 31,405 | 66 | 75 | 27 | 22 |
| Spread | 31,081 | 100 | 112 | 29 | 22 |

The [full histograms](results/checkpoint-17/report.json) include every count from zero to 64. Across banks, Repeat had 13,446 passing slots and Spread had 21,796. Clones share a verdict. Neither slots nor distinct program counts are independent replicates.

## How the same candidates fared under different judges

Each bank faced two fresh 12-trace panels, one per schedule. Both banks in a pair saw the same panels. The program bytes and slot priorities stayed fixed. All winners were sealed before validation.

Holding the final election fixed, Spread-trained banks led by 199 under Repeat (440 Spread-only, 241 Repeat-only) and 323 under Spread (605 Spread-only, 282 Repeat-only). The advantage survived both common elections.

Holding the bank fixed, switching the fresh election from Repeat to Spread **gained 145 passing winners and lost zero** on Repeat-trained banks. On Spread-trained banks it **gained 269 and lost zero**. The net effect was 124 larger on Spread-trained banks. These are two comparisons on the same 32,000 pairs.

| Training | Original misses | Fresh Repeat misses | Fresh Spread misses |
| --- | ---: | ---: | ---: |
| Repeat | 138 | 145 | 0 |
| Spread | 0 | 270 | 1 |

Fresh Spread captured 1,513 of 1,514 available banks. Scarcity alone cannot explain Fresh Repeat's misses. Of its 415 misses, 336 occurred in banks with at least 11 passing slots. These results apply to the frozen assignment of panels. Another set of inputs could expose different shortcuts.

### The one miss under fresh Spread

In **pair 30,765**, the Spread-trained bank had 34 passing slots and 28 distinct passing programs. A targeted reference replay using the saved executable, programs and priorities reproduced all three elections. Slot 37 was the best passing choice on each panel. Slot 51 failed validation.

| Panel | Slot 37 present hits | Slot 51 present hits | Slot 37 expense | Slot 51 expense | Winner |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original Spread | 24 | 21 | 2,801 | 2,396 | 37 |
| Fresh Repeat | 24 | 24 | 2,814 | 2,424 | 51 |
| Fresh Spread | 24 | 24 | 2,792 | 2,402 | 51 |

Both programs had 24 absent hits, completed all 12 traces on every panel and occupied 164 bytes. Both fresh panels tied on service, so slot 51 won by 390 credits before priority could matter. It first failed on zero-based validation case 48, a late retention trace. It completed normally but returned four zeroes instead of 65,536, 0, 65,536, 0. This explains one election. It does not establish how often expense decided the other misses.

**Recommendation.** Keep Spread as the reader baseline. For the next design review, propose one offline comparison on the same banks and fresh panels. Among programs tied for best service, compare the current expense and size rules with archived priority alone. Keep every slot, measure switches in both directions and report the cost of the selected winners. Freeze the comparison before scoring. This would isolate how often the cost tie-break helps or hurts once a panel treats two programs as equally correct.

[Checkpoint 18](checkpoint-18-handoff.md) freezes this comparison and specifies how to distinguish a lost tie from a panel that ranked every working program lower.

## Verification and cost

The [amended protocol](checkpoint-17-run.md#validation-amendment-before-opening-outcomes) replaced overlapping validation histories before any verdicts were opened. The [recovery](results/checkpoint-17/recovery.json) preserved 590 completed election pairs. Source [6f2c391](https://github.com/brifl/algo-evolve/commit/6f2c39127f1aa9d36cd6bbfdad0ad5a8b9cfd309) completed the remaining 31,410 elections, sealed all 32,000 pairs and classified the eligible programs. No new evolution was run.

| Stage | Logical traces | Executed traces | Executed primitive work | Executed bill |
| --- | ---: | ---: | ---: | ---: |
| Two elections | 98,304,000 | 80,529,336 | 7,323,177,362 | 15,312,802,049 |
| Validation | 655,360,000 maximum | 11,811,632 | 1,153,859,104 | 1,652,240,670 |
| Five controls | 800 | 800 | 91,796 | 185,396 |

The election cache reused 1,481,222 scores. For validation, the 4,096,000 slot occurrences reduced to 2,055,347 distinct eligible programs. Early rejection skipped 317,043,888 additional cases after deduplication. All five controls met expectations. The machine-readable report separates logical and executed charges.

On robot1-x the successful invocation took **35 min 56 s** through worker exit, including setup, preflight, checks and reduction. That is 14.57 remaining election pairs per worker second including all validation. Across both invocations the committed batches recorded 1,323 s for recovery, registration and input checks, 474 s for fresh election scoring and lookup, and 208 s for validation. These timers include 33 s of elections recovered from the first attempt. GPU compute was 89.4 s and blocking copies 154.5 s inside the successful invocation.

The RTX 4090 used CUDA 13.5.79 and driver 621.47. Peak live GPU payload was 3.57 MiB, reserved and peak reserved memory 32 MiB, and estimated attributable peak 544 MiB against 20 GiB. Bounded eight-world requests remained below the full-load target. Host peak was 2,025 MiB against 8 GiB and the database used 1.56 GiB. The report includes the image ID, binary hash, resource plan, case and evidence hashes.

The container exited zero. All four completion checksums, the raw inventory, database, pair file and case index matched. The offline check reduced all 32,000 ordered flag rows again, verified the accounting identities, and independently reproduced the paired p-value from the binomial tail. Only the exceptional bank needed replay. The original [report](results/checkpoint-17/report.json) has SHA-256 `21ee8f601ea30a3a9c7be22e21836c9c8bdd3f28553b6c98f626ead38d1614a8`. Raw evidence remains on robot1-x.

To inspect the completed result from Ubuntu on robot1-x, run

```sh
cd ~/algo-evolve-runs/final-banks-v2/source
python3 -B tools/final_banks.py read
python3 -B tools/final_banks.py case 30765
```
