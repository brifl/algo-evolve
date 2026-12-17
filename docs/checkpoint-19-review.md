# Checkpoint 19 — Controlled Research · Spread helped more populations find a repair

**First appearance accounts for 322 of the 324 additional final populations with repairs under Spread.** Only two Repeat populations and no Spread populations ever lost all their repairs. Of the 31,081 Spread populations that finished empty, every one had been empty at all 16 observations.

[Verified brief](results/checkpoint-19/summary.md) · [Tables, costs and pins](results/checkpoint-19/report.json) · [Frozen analysis](checkpoint-19-handoff.md) · [Offline verification](checkpoint-19-run.md#results)

## Where the gap arose

We checked every slot in 32,000 matched pairs from Checkpoint 15, including both sides of pairs with no final success. Both schedules supplied the same partial reader and the same examples across the run. A repair had to differ from both exact starting materials and pass all 160 Checkpoint 17 v2 cases. First appearance means the first passing generation within that population. It does not establish independent invention.

| Training | Ever repaired | Ever rate | Lost all by 15 | Available at 15 |
| --- | ---: | ---: | ---: | ---: |
| Repeat | 597 | 1.8656% | 2 | 595 |
| Spread | 919 | 2.8719% | 0 | 919 |

Both arms found repairs in 314 pairs, Repeat alone in 283, Spread alone in 605 and neither in 30,798. Spread's share of the 888 discordances was 68.13% (exact 95% interval 64.95–71.19%). The sole two-sided paired test favored Spread (p = 1.22836 × 10⁻²⁷). This was an exploratory follow-up with known endpoints. The remaining comparisons are descriptive.

The gap of **10.125 per 1,000** equals 10.0625 more ever successful plus 0.0625 fewer lost per 1,000. Both terms use all pairs. Who finds a repair affects who can lose one, so this identity cannot assign independent causal effects.

| Generation | Proposals per population | Cumulative Repeat | Cumulative Spread |
| ---: | ---: | ---: | ---: |
| 1 | 63 | 7 | 7 |
| 4 | 252 | 57 | 93 |
| 8 | 504 | 213 | 335 |
| 12 | 756 | 400 | 631 |
| 15 | 945 | 597 | 919 |

In 309 of the 314 pairs where both succeeded, they first succeeded in the same generation. Repeat was earlier in three and Spread in two. Most of the difference came from pairs in which only one side ever succeeded. The [full timing table](results/checkpoint-19/report.json) counts simultaneous first passes together and retains populations that never succeeded.

## What survived

All passing slots in the earliest successful generation start the family. A continuous path must pass in every generation along its own parent edges. An unchanged path must also preserve the exact program bytes.

| Outcome at generation 15 | Repeat | Spread |
| --- | ---: | ---: |
| Never passed | 31,403 | 31,081 |
| First passed at 15 | 57 | 89 |
| Lost all | 2 | 0 |
| Unchanged path survived | 188 | 291 |
| Only edited paths survived continuously | 350 | 539 |
| Family recovered without continuity | 0 | 0 |
| Only outside the first family | 0 | 0 |

Every earlier success that finished occupied retained at least one continuously working path. Multiple kinds of paths could coexist. In the final banks, 13,436 of 13,446 passing Repeat slots and 21,727 of 21,796 passing Spread slots had continuous descent. Two Repeat slots and 65 Spread slots came from outside the first family. Edits on a passing path can affect unused code, so continuity does not demonstrate improved efficiency or an unchanged mechanism.

| Training | Generations since first pass | Observable | Any pass | Passing family | Continuous | Unchanged |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat | 1 | 540 | 539 | 538 | 538 | 534 |
| Spread | 1 | 830 | 830 | 830 | 830 | 830 |
| Repeat | 4 | 357 | 356 | 356 | 356 | 88 |
| Spread | 4 | 556 | 556 | 556 | 556 | 153 |
| Repeat | 8 | 169 | 168 | 168 | 168 | 1 |
| Spread | 8 | 255 | 255 | 255 | 255 | 1 |

Each row includes only first appearances with enough follow-up. Within common first-generation groups, every Spread group retained continuous paths at each observed horizon. The Repeat exceptions came from first appearances at generations 5 and 12. After eight generations, continuity was nearly universal while exact copying survived in just one population per arm.

## The only two complete losses

There were two events in two Repeat populations across 3,047 occupied nonterminal transitions and none across 4,737 Spread transitions. Neither returned after becoming empty. In both contests the passing slot and the failing elite tied at 24 present hits, 24 absent hits and 12 completions.

- **Pair 9,993, generation 12 to 13.** Slot 53 first passed at generation 12. Both candidates cost 2,802 credits. Size eliminated the repair at 268 bytes against 188 for protected slot 7's program. None of the 63 nonelite children selected the repair as parent.
- **Pair 14,223, generation 7 to 8.** There was one passing slot in each of generations 5, 6 and 7. The first two left no children. Separate families kept the population occupied. At generation 7, passing slot 14 cost 2,880 credits and failing slot 20 cost 2,808. Expense decided the elite. Both children of slot 14 failed.

The [earlier winner audit](checkpoint-15-review.md#what-survived-an-earlier-success) counted 128 Repeat populations with an earlier confirming choice and a failing final winner on its own test. A failing winner can leave other working candidates in the bank. The current result concerns every slot on a different, fixed test.

## Recommendation for design review

**Keep Spread and full pricing. Measure access to the first useful edit before changing selection pressure.** Use the archived pre-success generations, including populations that never succeeded. For each still-searching population, separate how often a parent was selected from the probability that the existing mutation rules could produce a verified repair from that parent's actual material. Count rejected edits and compare both arms at the same generation and proposal budget. Freeze the accessible edit classes and validation budget first. A difference in parent exposure would motivate a different intervention from a difference in reachable repairs.

**Design disposition.** Preserve this question in [Controlled Research item C2](research-roadmap.md#c--controlled-research-backlog). The next step is [Checkpoint 20 — Algorithm Discovery](checkpoint-20-handoff.md). Returning to parent exposure is most useful if the deeper unseeded search shows an access bottleneck.

## Verification and cost

[7f85a02](https://github.com/brifl/algo-evolve/commit/7f85a0252f6abb657589c66b43473d2bd74a118e) examined 65,536,000 slot observations and 60,480,000 nonelite proposals. Of 57,344,000 intermediate slots, 909,040 were supplied material, 38,332,087 reused verdicts and 18,102,873 needed new classifications. Early rejection left 83,375,552 executed traces, 7,922,503,534 primitive operations and 9,616,970,387 billed credits.

The single invocation on robot1-x exited zero. Both archives were read-only. All four completion checksums passed. Offline verification reproduced the study from the saved masks, edges and ranks. An independent backward trace reproduced the tables and paired probability. Every pair's two final passing slot counts matched Checkpoint 17. The original report SHA-256 is `90307543cfe2c850f4e51403da8133fb4873307ac58c687413597b919a51545b`.

The RTX 4090 used CUDA 13.5.79 and driver 621.47. Launch through worker exit took **46 min 16 s**, or 11.53 pairs/s. Of 2,719.3 s in analysis, recovery took 726.9 s and verdict lookup and evaluation took 1,617.0 s. The remaining 375.5 s included evidence checks and commits. GPU compute (131.5 s) and blocking transfers (224.6 s) are included in evaluation.

The store used 5.67 GiB. Docker's cgroup peak reached the 8 GiB limit, which includes filesystem cache. The sampled process tree peaked at 1.13 GiB and Docker reported no out-of-memory kill. Peak live GPU payload was 3.55 MiB, reserved and peak reserved memory 32 MiB, estimated attributable peak 544 MiB against 20 GiB. The eight-world requests stayed far below the full-load target.
