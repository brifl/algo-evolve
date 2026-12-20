# Checkpoint 29 — Algorithm Discovery · When clearing memory wins

**A fixed reader that preserved memory got more answers right on all 96 panels. The current rule ranked it lower on 84.** This is a post hoc comparison of particular programs on one complete engineering cycle. It adds no starts or nominations to the [verified discovery result](checkpoint-29-review.md).

## An unusually close comparison

On Opaque island 377, generation 1,984, slot 21 lost its four [actual draws](checkpoint-29-review.md#why-46-correct-answers-lost-to-40). One opponent, slot 13, gives us a useful comparison. Delete exactly two lines from slot 21, the operation input and the second call, and the entire program matches slot 13, including its definition. The [saved programs](results/checkpoint-29/review.json) establish this relationship. They do not tell us which arose first.

Both use a definition that loads a word and then stores a value. Its first invocation saves the old word 0 in register 6 and writes the payload into word 0. Reads supply a zero payload. Slot 13 returns the old word and leaves memory cleared. Slot 21 calls the **same definition with different arguments**. It stores the old value at the address given by the operation bit. Reads restore word 0. Writes send the old value to word 1 and leave the new value intact. This is a concrete instance of reuse. Neither program checks the key. A flat implementation could perform the same job.

## Why it repeats

Each [panel](association-v1.md#matched-histories) includes two F traces. Each has a write, two reads, a replacement and two reads. One read asks for a different key. Its correct answer is zero.

The F traces occupy rotations 4 and 5 in [the generator](../tools/association.py). Their cells are consecutive around a six-cell ring, so their indices have opposite parity. The other terms in the decoy position formula either match or differ by an even number. Consequently **one decoy comes immediately after a write and the other follows a live read**. On ordinary panels, clearing the value guarantees one accidental decoy success. It also loses seven correct nonzero answers. The current [ranking rule](../src/dictionary_rules.hpp) compares the smaller raw hit count first, so 11 beats 10 before total accuracy, expense or length can matter.

We held slot 21 and all four winning slots fixed, including the repeated program. We used the scalar VM, engineering pair 0, Opaque, generations 0–95. All four opponents agreed in outputs on every trial. Every trace completed. The columns give **nonzero / zero** counts. On mixed panels, the position identifies the decoy in the F trace whose replacement is zero. The other F trace has an ordinary replacement.

| Panel | Panels | Offered | Retain hits | Erase hits | Current winner | Rate winner |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Ordinary | 48 | 36 / 12 | 36 / 10 | 29 / 11 | Erase | Retain |
| Mixed, decoy at read 1 or 2 | 24 | 28 / 20 | 28 / 18 | 23 / 19 | Erase | Retain |
| Mixed, decoy at read 3 | 12 | 29 / 19 | 29 / 18 | 24 / 19 | Erase | Retain |
| Mixed, decoy at read 4 | 12 | 29 / 19 | 29 / 18 | 23 / 18 | Retain | Retain |

Across 4,608 queries, slot 21 got 4,440 right and each opponent got 3,936. The fourth row ties on the smaller raw count, so total hits decide. The 96 structured panels are repeated comparisons of fixed programs. There is no population significance test.

## One candidate for controlled research

Keep the weaker class first, but compare the fraction correct within each class. For hits `p, z` and **offered** counts `P, Z` on the common panel, compare `min(p * Z, z * P)` in descending order. This is exact integer arithmetic for the minimum rate with the common denominator removed. Offered counts include unanswered queries. On the ordinary panel the weaker fractions are 10/12 versus 29/36. This changes only the first comparison. Equal exposures recover the original ordering and zero hits in either class still give a minimum of zero.

This post hoc candidate reverses all 84 losses in the example. It could also entrench a reader that ignores keys. Test that risk against the full field before changing evolution. We have not determined who would win a reranked four-way draw or what their descendants would do. See the [proposed archive test](checkpoint-30-handoff.md#decision-after-engineering).

## Reproduce the comparison

Use the [reference build](../README.md#run-the-reference-checks) from the repository root. The first command checks the actual panel. The [second](../tools/association_cycle.py) verifies the saved material, the two-line deletion, every output against the two behavioral models, completion and the original VM rank before comparing the two orderings. It needs only the compact receipt. No campaign archive, breeding or GPU is involved.

```sh
python3 -B tests/test_association_review.py build/algo-evolve
python3 -B tools/association_cycle.py build/algo-evolve
```

Checked against the scalar engine at [2ea5a8a](https://github.com/brifl/algo-evolve/commit/2ea5a8acffe4afc639bd2e4bfd848453cb879a7d). The actual-panel check passed. Retention won 12/96 comparisons under raw counts and 96/96 under rates.
