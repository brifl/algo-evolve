# What a cheaper reader can get away with

A [Checkpoint 9](checkpoint-9-review.md) variant returned the correct answers on **all 896 existing one-key development panels**, saving one credit per trace. It fails when the live key is zero. This program came from the supplied edit list. No evolving population received it.

This post-hoc CPU check used the original development generator and two explicit changes to key roles. It left the frozen study, its chosen witnesses and its challenge results intact.

## Why one instruction mattered

Block 56's complete reader stores the value plus the operation code. A PUT adds one, so even the payload zero has a nonzero representation. Removing [edit I](repair-v1.md#two-fixed-lists) leaves the previous comparison in register 6. On the first PUT this is the result of testing whether the incoming key exceeds the blank key word, zero.

For any positive key the comparison already supplies the required one. For key zero it supplies zero. Write 7 under key zero and this variant returns 7 where the task requires 8. The rule applies to the first write from blank memory. The program still has the separate update limitation of its parent reader.

We replayed each fixed program on 64 blocks × 14 one-key generations of Checkpoint 8. The 896 panels used 891 distinct live keys. None was zero. Each complete reader answered every query correctly.

| Supplied variant | Panels ranked above its complete reader |
| --- | ---: |
| 14 shortest, mask 4071 | 288 / 896 |
| 56 shortest, mask 1339 | 64 / 896 |
| 56 without I, mask 3583 | 896 / 896 |

These are same-panel comparisons of fixed programs. Real lineages faced other loads, drift and selection. The two shortest shortcuts lost their advantage on many panels even though each won at birth.

## Can the same budget expose the shortcuts?

Keep the 12 traces, operation sequence, answer sequence, payload, wallets and prices of each birth panel. In the second six traces swap the live key with the never-written key everywhere. Then in a separate version also set the live key in the first six to zero. This last case was chosen after inspecting the failure.

The numbers count perfect subsets out of 2,048 with the evolved store and condition per block. Masks are [edit subsets](repair-v1.md#paths-and-selection-before-challenge), so identical programs can have multiple masks.

| Panel | Block 14 perfect masks | Block 56 perfect masks | Lowest-cost perfect mask in 56 |
| --- | ---: | ---: | ---: |
| Original | 4 | 18 | 1339 |
| Swap | 1 | 2 | 3583 |
| Zero and swap | 1 | 1 | 4095 |

Only the full reader in each list survived both changes. This does not rule out shortcuts outside those lists. A predictable special role for zero could itself become a shortcut.

## Can a lineage reach the better answer?

Count orders that add the remaining supplied edits to the original shortest repair without a worse step. These are fixed-panel rank comparisons, with no breeding.

| Panel and rank | Block 14, two orders | Block 56, 120 orders |
| --- | ---: | ---: |
| Original, current rank | 0 | 0 |
| Zero and swap, current rank | 0 | 28 |
| Zero and swap, compare expense and size only after perfect service | 2 | 56 |

Block 14 needs a comparison and a jump. Either alone costs more before improving accuracy. In the last row we changed only how recorded ranks were compared offline. Every primitive and first touch still consumed credit. No selection rule changed in the simulator.

The diagnostic separates two questions. Can the workload distinguish a shortcut from a useful computation? Can the intermediate edits survive the cost of building that computation?

Run the [probe](../tools/key_role_probe.py) with a [reference build](../README.md#run-the-reference-checks).

```sh
python3 -B tools/key_role_probe.py build/algo-evolve
```
