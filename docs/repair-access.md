# How often would the two repair edits meet?

The [Checkpoint 10 search](checkpoint-10-review.md) deliberately placed a second instruction that used the input read by the first. Ordinary reproduction chooses each edit separately. We can calculate the chance of proposing the same bytes, then measure how many chances a lineage gets.

## Two guaranteed mutation opportunities

Start from a supplied reader. Generate one non-elite proposal, then give its child one non-elite proposal. Assume independent uniform bounded draws under [policy P](slot-priority-v1.md). Skip parent selection for this calculation. Count just two consecutive main insertions that produce the exact target bytes in either order.

| Reader | Confirmed winner | Any development passer |
| --- | ---: | ---: |
| 14 | 1 in 40.14 billion | 1 in 3.65 billion |
| 56 | 1 in 12.90 billion | 1 in 603 million |

There were 11 development passers for 14 and 24 for 56. Only one per reader went through the fresh challenge. Other useful programs, longer routes, waiting through copies and multiple descendants can all change the population result. **These odds are conditional on the two draws. They cannot predict the waiting time of a population.**

The [probe](../tools/repair_access.py) removes rows from each target in both possible orders and verifies every reconstruction with forward edits. This includes branch rebasing and checks for additional sites that could produce identical material. Each target had two insertion routes.

The [eligible selector](../src/dictionary_rules.hpp) passes the copy gate with probability 6/7. It chooses uniformly among K eligible kinds, then among N sites of that kind. N includes main and definition sites. For INSERT the [row generator](../src/lab_rules.hpp) chooses among 11 main opcodes because both libraries contain definitions. For the exact row divide again by 32 for IN, 512 for SLT or 8 × (new main length + 1) for JNZ. The local operand rule applies only to REPLACE.

| Route to a confirmed winner | K | N before / after first edit | First proposal | Completing proposal |
| --- | ---: | ---: | ---: | ---: |
| 14 SLT then IN | 5 | 34 / 35 | 3/3351040 | 3/215600 |
| 14 IN then SLT | 5 | 34 / 35 | 3/209440 | 3/3449600 |
| 56 JNZ then IN | 6 | 27 / 28 | 1/365904 | 1/68992 |
| 56 IN then JNZ | 6 | 27 / 28 | 1/66528 | 1/396704 |

Multiply along a route and add the two orders. In 56 a jump installed first targets 15. Inserting IN before it moves the target to 16. The probe queries the VM for eligible sites separately at each step.

## Does the first edit earn more chances?

In a post-hoc check, use the 16 Checkpoint 10 development IDs. For each ID test both second-write keys at both prices and all three wallets. Keep GET order A, X, A, Y. In the late schedule all reads follow the second PUT. In the early schedule move just the first GET A before that PUT. Score the same programs under the existing rank. No tournament is run.

| Intermediate or repair | Better than its starting reader, late | Better than its starting reader, early |
| --- | ---: | ---: |
| 14 SLT alone | 13/16 | 2/16 |
| 14 IN alone | 0/16 | 0/16 |
| 56 JNZ alone | 0/16 | 0/16 |
| 56 IN alone | 0/16 | 0/16 |
| Either complete repair, each | 14/16 | 14/16 |

All trials completed. There were no rank ties with the starting readers. Both full repairs answered every query correctly. On two IDs the update repeated the original payload and the cheaper starting reader was already correct.

With a positive stored key, SLT alone in 14 can let a GET erase the stored value. In the late schedule this can trade one repeated hit for one updated hit and save credits. Moving the read changes when that damage occurs. The 16 cases were chosen for development and contain boundary values. Their frequencies describe this check only.

```sh
python3 -B tools/repair_access.py build/algo-evolve
```

Use the [CPU reference build](../README.md#run-the-reference-checks). The [next experiment](checkpoint-11-handoff.md) tests how many opportunities survive actual competition.
