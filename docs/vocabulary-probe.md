# One unused argument changed what a mutation could do

An evolved program from [Checkpoint 7](checkpoint-7-review.md#the-three-exceptions-to-copying) has a useful property for a controlled comparison. Changing one unused argument leaves all current behavior and prices intact. Yet among 64 ways to insert an ADD at one particular site, four produced a specific change in memory before the rebind, and only one afterward.

**What changed was accessibility.** The target was chosen after seeing the child. Doubling the input had no demonstrated benefit. This probe measures how often an edit produces that internal effect under a specified intervention. It cannot tell us whether hierarchy improves adaptation.

## The recorded lineage

In block 11, arm C, a FACTOR edit created definition 2 in generation 28. A child in generation 29 inserted `ADD 2,3,3` at its beginning. Arm D has the same ancestry here, so count this once. The [archived example](results/checkpoint-7/audit.json) gives the exact parent [11,28,9] and child [11,29,37].

| Definition 2 before insertion | Effect at the observed call |
| --- | --- |
| `SLT 0,1,1` | Compare register 3 with itself and write zero into register 7. |
| `ST 1,2` | Store register 2 into the address in register 3, here word 0. |

The call binds formal positions 0, 1, 2 and 3 to registers **7, 3, 2 and 7**. Register 7 holds the incoming value on entry. The original body never mentions position 3. We changed just that final binding from 7 to 6, a register holding zero. Neither parent uses the changed binding. Both are 120 bytes and have identical eligible mutation sites. Their simulator trial records match on all 12 selection and four diagnostic traces, including charges, delivered outputs and recorded memory.

Insert the observed ADD before the comparison. In the original it reads register 7 twice and writes twice the input into register 2. In the edited parent it reads register 6 twice and writes zero. At the second PUT on the first diagnostic history this is the difference between **55,346 and 0**. Both programs answer zero on GET.

## Exhaustive comparison at this site

We held the insertion site and opcode fixed and enumerated every destination and pair of source positions. We also inlined both calls, rebased the exits and removed all retained definitions for a flat comparison. This preserves the nine executed operations per frame of the parent, with fewer carried bytes. Its larger operand set makes it a different control from rebinding.

| Parent | Bytes | Operand triples | Matched the child's memory | Other completions | Stopped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Observed binding | 120 | 64 | 4 | 48 | 12 |
| Unused binding changed | 120 | 64 | 1 | 56 | 7 |
| Fully inlined | 76 | 512 | 1 | 496 | 15 |

A match requires all four diagnostic histories to finish and all 16 words after each of their four writes to match the doubled-value pattern. Stops stay in the denominator. The original has four spellings because both source positions can choose formal 0 or 3. All four implement the same register operation. The rebound version has only `(2,0,0)`. The flat version has only `(2,7,7)`.

This example distinguishes **more ways to reach one effect** from **more distinct effects**. The original also has more stopped variants than the rebound control. No completing variant improved a delivered answer. The ratios are conditional on this particular site and opcode. Whole-genome probabilities also depend on choosing an operator, a site, and a row. These programs contain no nested reuse of the edited body, so this is evidence about argument binding at a single tier.

## Reproduce

Use the [reference build](../README.md#run-the-reference-checks) from the repository root.

```sh
python3 -B tools/vocabulary_probe.py build/algo-evolve
```

The [probe](../tools/vocabulary_probe.py) verifies the recorded hashes, reconstructs the inserted row, checks both slice sizes 7 and 64 and uses only the development panel. Source simulation revision [db892c5](https://github.com/brifl/algo-evolve/commit/db892c5e4bdacb01834dd482870b80ab09cac01c). No population was bred or transfer bank reopened. [Future matched-descendant study](hierarchical-composition.md)
