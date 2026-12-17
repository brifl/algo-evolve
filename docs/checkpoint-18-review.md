# Checkpoint 18 · When choosing the cheaper program helps

**Keep Spread and full pricing.** On fresh Spread panels, removing both cost tie-breaks rescued one working winner and lost another. Full chose programs that used 24.79 fewer credits and 20.31 fewer bytes on average across the 1,514 banks with a repair. On fresh Repeat panels, removing both tie-breaks rescued 318 and lost 21. The same cost rule behaved very differently depending on which examples the judge saw.

[Verified brief](results/checkpoint-18/summary.md) · [Machine-readable totals](results/checkpoint-18/report.json) · [Run, verification and paired costs](checkpoint-18-run.md) · [Frozen comparison](checkpoint-18-handoff.md)

## Which winners changed

We kept the 32,000 matched pairs from [Checkpoint 17](checkpoint-17-review.md), including every population that finished without a repair of the supplied partial reader. Each available bank held at least one eligible program that passed all 160 saved cases. The two fresh panels tested the same slots under the same prices and budgets. After ranking service, **Full** used expense, program bytes and archived priority, **Expense** dropped size, and **Priority** used only the archived slot order. No new priorities were drawn.

The primary comparison is Full → Priority on fresh Repeat. A rescue means only Priority passed. A loss means only Full passed. Each row covers 32,000 populations. Totals across training arms count banks from the same matched pairs. Capture is the fraction of available banks whose winner passed.

| Fresh panel | Training | Both pass | Neither | Rescues | Losses | Net per 1,000 | Capture Full → Priority |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat | Repeat | 444 | 31,437 | 113 | 6 | +3.34375 | 75.63% → 93.61% |
| Repeat | Spread | 634 | 31,146 | 205 | 15 | +5.93750 | 70.62% → 91.29% |
| Spread | Repeat | 595 | 31,405 | 0 | 0 | 0 | 100% → 100% |
| Spread | Spread | 917 | 31,081 | 1 | 1 | 0 | 99.89% → 99.89% |

## What the panels left for cost to decide

In all 3,028 elections on available banks, at least one repair tied for best service. The question was how often a failing program tied there too. The [saved scores](checkpoint-18-run.md#check-which-banks-left-the-choice-open) show **628 of 1,514** such banks under Repeat and **27 of 1,514** under Spread. Spread usually separated the two kinds of program before expense entered the decision.

The first four count columns locate the step where Full eliminated the last passing slot. The last two show actual changes in passing winners when removing one tie-break at a time, as rescues / losses.

| Panel | Training | Service | Expense | Size | Priority | Full → Expense | Expense → Priority |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat | Repeat | 0 | 140 | 3 | 2 | 2 / 0 | 111 / 6 |
| Repeat | Spread | 0 | 246 | 18 | 6 | 6 / 5 | 200 / 11 |
| Spread | Repeat | 0 | 0 | 0 | 0 | 0 / 0 | 0 / 0 |
| Spread | Spread | 0 | 1 | 0 | 0 | 0 / 0 | 1 / 1 |

Expense eliminated the last repair in **386 of 415** Repeat misses. That count alone overstates what changing the rule could recover. Priority can still pick a failing program. Dropping size first gained three winners net, then dropping expense gained 294. The net changes add to 297. Gross switches can count the same bank twice.

The archived priority order explains little of the aggregate pattern. Giving every physical slot still tied before priority an equal chance gives the following expected wins. Each entry shows observed wins followed by the expectation in parentheses. Clones retain their votes.

| Panel | Training | Available | Full | Expense | Priority |
| --- | --- | ---: | ---: | ---: | ---: |
| Repeat | Repeat | 595 | 450 (449.83) | 452 (450.27) | 557 (563.06) |
| Repeat | Spread | 919 | 649 (648.64) | 650 (647.78) | 839 (835.35) |
| Spread | Repeat | 595 | 595 (595.00) | 595 (594.50) | 595 (594.69) |
| Spread | Spread | 919 | 918 (918.00) | 918 (918.00) | 918 (917.87) |

### The two Spread switches

- **Pair 30,765** reproduced the [390-credit miss](checkpoint-17-review.md#the-one-miss-under-fresh-spread). Full chose failing slot 51 for 2,402 credits. Dropping size chose failing slot 23 at the same cost. Priority chose passing slot 20 for 2,792. The best passing Full candidate was slot 37. Of 46 slots tied on service, 34 passed.
- **Pair 30,741** went the other way. Full and Expense chose passing slot 0 for 2,820 credits. Priority chose failing slot 12 for 3,253. It was the only failure among 16 slots tied on service.

All these choices scored 24 present hits, 24 absent hits and 12 completions on that panel. The examples left room for different behavior on the independent test. These are descriptive results for fixed banks and inputs. They cannot tell us how changing cost pressure during breeding would change the programs that appear.

## Recommendation for distinguishing discovery from survival

[Checkpoint 19](checkpoint-19-handoff.md) adopts this proposal and adds a check on why a working program lost the protected copy in each complete loss.

**Trace the first working repair and its descendants in the existing Checkpoint 15 archive.** Of 32,000 Spread populations, 31,081 ended without a repair. A different final choice cannot help those banks. The [earlier first-choice audit](checkpoint-15-review.md#what-survived-an-earlier-success) screened only a selected program and could miss earlier working slots.

Before opening earlier verdicts, freeze the same paired sample, eligibility and 160 cases. Recover every generation from the [parent and edit receipts](../src/access.inc). Reuse verified verdicts for identical material and classify only unseen programs, with early rejection. Include every slot regardless of selection score. Check generation 15 against the saved bank maps and availability.

For each arm, count populations that **ever** held a repair and those that **lost all** repairs by generation 15. Their difference must recover final availability. The Spread lead of 324 then splits exactly into the difference in ever finding a repair minus the difference in losing all repairs. Report both on the full paired denominator.

Track every passing slot in the earliest successful generation through the recorded parent edges. Separate uninterrupted passing descent, failure followed by recovery in the same family, and a later repair from another family. Compare survival at equal time since first appearance, keeping generation-15 discoveries separate. This distinguishes a repair that persisted through edits from a replacement that happened to work at the end. Use that evidence to decide whether to change mutation opportunities or survival pressure.
