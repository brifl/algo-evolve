# How unused code changed two repairs

**An edit can help a particular descendant even if it makes useful mutations slightly less likely.** The distinction matters when studying [the evolution of evolvability](hierarchical-composition.md). This is a post-hoc study of two successful branches, both starting with reader 14 and the supplied SLT comparison.

## Replay the same draw

We held the parent main program, block, transition and destination fixed. Copies of each parent filled the bank so the tournament could only select that material. We read one child per condition, with no subsequent breeding. Within each checkpoint the parents had identical outputs, status, work and bills on all 192 Checkpoint 12 cases. Their sizes differed, which could influence actual contests.

| Checkpoint and library in the parent | Eligible insertion sites | Result of the recorded draw | Required tests passed |
| --- | ---: | --- | ---: |
| 11 · supplied | 35 | Read operation at row 18 | 24/160 |
| 11 · removed definition 0 | 32 | Read operation at row 8 | 160/160 |
| 12 · supplied | 35 | Add inside definition 4 | 24/160 |
| 12 · removed definition 3 | 32 | Add inside definition 4 | 24/160 |
| 12 · also removed definition 1 | 29 | Read operation at row 14 | 24/160 |
| 12 · also added the recorded ADD to definition 4 | 30 | Read operation at row 9 | 160/160 |
| 12 · substituted MUL for that unused ADD | 30 | Read operation at row 9 | 160/160 |

The recorded parents reproduced the exact first passing children in [block 132](results/checkpoint-11/reader-132.json) and [block 229](results/checkpoint-12/reader-229.json). The [selector](../src/dictionary_rules.hpp) draws an edit kind and then a position across main and library. Changing the number of positions changed where the same random draw landed. Matching the library size with a different operation preserved the result here. This intervention fixes parentage and says nothing about whether the altered parent would have survived.

## Measure the odds on a new draw

We tested all 640 ways to insert an IN row and 608 ways to replace a main row with IN on the supplied intermediate. Only inserting `IN 4,0` at row 8 or 9 passed both gates. Other opcodes and multi-edit routes remain open. Inserting `IN 4,2` at either site gave 84/96 and 48/64. It reads payload, which cannot distinguish GET from PUT of zero.

Under uniform draws the probability of either successful insertion per nonelite proposal is

`q = (6/7) × (1/K) × (2/N) × (1/O) × (1/32)`

K counts eligible edit kinds, N counts eligible insertion sites and O counts [generated main opcodes](../src/lab_rules.hpp). The two payload insertions have identical weight. For the recorded Checkpoint 12 parent, K = 5, N = 30 and O = 11, giving **1 in 30,800**. The unused ADD changed N from 29 to 30. It reduced the chance by 3.33% compared with the previous parent. The two earlier deletions more than offset that reduction. Relative to the supplied parent with 35 sites, the net increase was 16.67%.

The [generation totals](results/checkpoint-12/generations.csv) already bound how much the route was available. For this unchanged 19-row main, all 20 main insertions remain legal. Eight definitions can add at most eight sites each because a full eight-row definition cannot grow. Thus 20 ≤ N ≤ 84 and 10 ≤ O ≤ 11. Replace, insert and delete remain possible. A nonempty acyclic library allows dropping an unreferenced definition. An empty one allows factoring a pair in main. Thus 4 ≤ K ≤ 6.

| Late SLT, generations 1–14 | Exact parents' proposals | Main unchanged, including exact | Bounds on sum of q |
| --- | ---: | ---: | ---: |
| FF | 2,223 | 14,821 | 0.1836–0.9055 |
| WW | 478 | 1,582 | 0.0240–0.0872 |

Use the known q for exact parents and the limits above for the rest. Even the lower FF sum exceeds the upper WW sum by a factor of 2.10. These sums describe the recorded opportunities under hypothetical fresh draws. They are neither chances of at least one success nor estimates of how often selection keeps a repair.

## Can a shortcut become a stepping stone?

Three distinct [first-perfect programs](results/checkpoint-12/audit.json) from blocks 94, 268 and 346 each missed the same 28 required cases. On copies, changing just the input port from payload to operation repaired all three without changing completion, work or bill. The programs actually evolved scored 132/160. The patched copies scored 160/160. Block 346 reached that shortcut at generation 15 with no breeding left.

Under policy P, REPLACE chooses either a local operand edit or a newly generated row. For the specific port correction, with R eligible replacement sites and a nonempty library, its weight is `(6/7) × (1/K) × (1/R) × (1/2 × 1/2 × 1/3 + 1/2 × 1/11 × 1/32)`. The three weights are about one in 2,065, 1,789 and 2,230 proposals respectively. The [archive follow-up](checkpoint-13-handoff.md) will check how many chances those lineages actually received.

Run the [probe](../tools/library_access.py) after the [reference build](../README.md#run-the-reference-checks). It uses the committed evidence and deterministic CPU replay.

```sh
python3 -B tools/library_access.py build/algo-evolve
```
