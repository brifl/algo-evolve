# Checkpoint 29.1 — Algorithm Discovery · What survived an overwrite?

**Ten of the 14 selected Opaque rereaders still held the previous value after replacement. An eleventh held its sum with the current value.** Changing the earlier value left the next answer unchanged. These observations show a difference between information available inside an organism and information it uses to answer a request.

This is a post hoc probe of the [saved programs](results/checkpoint-29-1/review.json) using the scalar VM at [71263ba](https://github.com/brifl/algo-evolve/commit/71263bac6ca30f8812042688fa1e3fb25e9029fa). The two policies produced the same 14 designated examples at first sampled AB. Count each start once. These examples were selected for recall and all ignored the key. The [original outcome](checkpoint-29-1-review.md) remains zero verified Opaque associations.

## A recurring way of preserving a value

Consider island 33. Its program saves the old contents of word 0, puts the incoming payload in word 0, then stores the saved value at the address supplied by the operation bit. A read supplies address 0 and restores the old value. A write supplies address 1 and leaves the new value in word 0. The old value is still there in word 1. Island 377 reaches the same state through two calls to one definition.

For example, after writing 41 and replacing it with 83, the ten readers held **[83, 41]**. Island 315 held **[83, 124]**. Its ADD combines the saved word and incoming payload before the last store. On a read the payload is zero. On a write the sum and the current word together let an outside observer recover the previous value by subtraction.

| Words 0 and 1 after replacing x with y, and after each of three further reads | Selected islands |
| --- | --- |
| y, x | 33, 77, 101, 145, 377, 651, 777, 841, 893, 981 |
| y, x + y | 315 |
| (y, x) if y is zero, otherwise (y, 0) | 335 |
| y, 0 | 897 |
| 0, y | 313 |

The probe used key 17, a read of the empty key, write x, read, write y and three reads. It crossed x in {41, 53, 65535} with y in {83, 0, 65534}. Each prefix ran from a clean state. All 16 private words were checked at replacement and after each read. Words 2–15 stayed zero. Each program returned the current value throughout the rereads.

## Does the earlier value affect retrieval?

Immediately before the first reread the [VM intervention](../src/discovery.inc) kept the private memory, cleared it, or exchanged the entire memory with the matched history. All other recipient state stayed fixed. Both swap directions were tested.

- Change x from 41 to 53 with y held fixed. For the ten direct copies and island 315 the two memories differ only in word 1. All next answers stayed y under exchange. A swap between identical memories is just a control.
- Change y from 83 to 65534 with x fixed at 41. The answer followed the donor's current value in every case. Clearing all words gave zero.

The second word could be a side effect of using the operation bit as an address. There is no evidence that selection favored storing the previous value, that the organisms can request it, or that the sum makes future adaptation easier.

## What the final champions cost

In 12 of the 14 islands the terminal slot 0 program passed joint AB confirmation under both alternatives. Islands 335 and 651 are excluded from this matched comparison. In both sets of 12, eleven terminal programs held only the latest value in word 0 and island 313 held it in word 1. None retained the earlier payload on this probe. These are selected endpoints in the same populations. Their exact descent from the earlier slots is unspecified.

On the same 96 engineering panels (pair 0, Opaque), every compared program completed every trace and emitted identical answers, including the same mistakes on decoys. Each terminal program cost less than its matched early example. The 12 early examples cost 1,419,840 credits combined. Each set of 12 terminal champions cost 1,007,424, **29.05% less**. This is a logical bill on fixed inputs. Other code also changed, so the saving cannot be attributed solely to losing the previous value.

A later test could offer a task that sometimes needs the preceding payload. Compare descendants of these early and final forms with equal opportunities, account for their initial cost differences and include matched edits that isolate the extra information. Keep this separate from the next question about keys.

## Reproduce

Run the [probe](../tools/selection_memory.py) with the [reference build](../README.md#run-the-reference-checks). It uses the compact record only. No breeding, operator archive or GPU is needed.

```sh
python3 -B tools/selection_memory.py build/algo-evolve
```
