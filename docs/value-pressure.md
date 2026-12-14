# Why a working value reader can lose to zero

**Remembering the value has a cost before a program can recognize the key.** On the first one-key panels a program that returns the stored value for every lookup gets all 24 present answers right and all 24 absent answers wrong. An always-zero program does the reverse for far fewer credits. The [Checkpoint 6 rank](dictionary-pilot-v1.md#twelve-selection-traces-per-evaluation) therefore prefers zero.

This is a small post-pilot test with hand-written programs. The [actual evolved winners](checkpoint-6-review.md) all returned zero. No evolving population received these examples. The test used the existing development cases and no transfer data.

## An explicit example

A seven-row program can remember a value across a distracting operation without a branch. The VM clears registers each frame. Operation codes for GET, PUT and DELETE are 0, 1 and 2. The program uses that code as the address of a private word.

| Instruction | Effect |
| --- | --- |
| `IN 1,0` | Read the operation into register 1. |
| `IN 2,2` | Read the value. |
| `ADD 2,2,1` | A PUT produces value + 1, the required response encoding. |
| `ST 1,2` | PUT writes word 1. GET and DELETE write words 0 and 2 respectively. |
| `IMM 3,1` | Choose word 1. |
| `LD 4,3` | Retrieve the last encoded value. |
| `OUT 4` | Return it regardless of the requested key. |

The following results were identical across the eight generation-zero panels from seed 6, with 12 traces each. Each program started blank on each trace. The table shows expenditure **used in ranking**, which charges the full opening wallet for a stopped trace.

| Supplied program | Present correct | Absent correct | Completed | Rank expense | Genome bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| OUT from a zero register | 0/24 | 24/24 | 12/12 | 72 | 12 |
| Last value | 24/24 | 0/24 | 12/12 | 1,674 | 60 |
| Impaired linear scan | 0/24 | 20/24 | 10/12 | 6,216 | 404 |
| Repaired linear scan | 20/24 | 20/24 | 10/12 | 6,216 | 404 |

Ranking considers the weaker class, then total correct, then completion, then expense and genome size. It favors the repaired scan over zero despite two credit stops. We impaired row 16 of the existing scan by changing `OUT 5` to `OUT 2`, which reports the GET operation code. Restoring that one field rescued 20 present answers. This confirms the benefit is visible once the other machinery exists. It does not measure how likely mutation is to find that repair.

## How costly is the path to the reader?

Start from `OUT 4`. Hold its position at the end and insert the other six specific rows one at a time, preserving their final relative order. The reference VM evaluated all 64 subsets. They define 720 insertion orders. A worse step means the child's intrinsic rank was lower than its immediate parent's on identical inputs, before the random tournament and deterministic slot tie-break.

| Ranking on the balanced panels | No worse steps | One | Five | Six |
| --- | ---: | ---: | ---: | ---: |
| Checkpoint 6 | 0 | 0 | 240 | 480 |
| Ignore cost and size ties when the weaker class has zero correct | 480 | 240 | 0 | 0 |

None of the 62 intermediate programs beat zero. In the second comparison 480 paths were tied at every step. All work, wallet limits, tariffs, failure rules and responses were held fixed. Only the ordering of measured results changed. Ties still face drift and slot bias. A lower-ranked child can still reproduce under a tournament. The counts describe one supplied construction, with no claim that all six insertions are necessary for any kind of recall or that the orders are equiprobable.

We also replaced the never-written missing key with the live key on each trace. The other absence, for the deleted key, stayed. With three present queries out of four, the completed reader beat zero by 36 to 12. Under the original ranking every insertion order still had five worse steps. This motivates testing the cost tie-break first and keeping the query mix fixed.

## Reproduce

Use the [reference build](../README.md#run-the-reference-checks). The [probe](../tools/value_pressure.py) generates the eight original panels and their three-present variants, verifies outputs and computes both orderings without breeding.

```sh
python3 -B tools/value_pressure.py build/algo-evolve
```

Measured on CPU against the [Checkpoint 6 review revision](https://github.com/brifl/algo-evolve/commit/ab64babdc96efe3a813c5814639d0e2e0535e5c5). [Next experiment](checkpoint-7-handoff.md)
