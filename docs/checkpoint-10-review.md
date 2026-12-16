# Checkpoint 10 · Two edits let each reader replace a stale value

**Both automatically selected repairs passed all 4,608 required fresh traces each.** They kept the first association through unrelated writes and replaced its value on a matching PUT. No tested single edit passed development. The minimum tested distance was two for both readers.

The [Checkpoint 9 readers](checkpoint-9-review.md) already had hand-written key comparisons. Both repairs reused them. The enumeration also favored input use by construction. These results establish conditional replacement from those starting points. They leave open whether ordinary reproduction could find either repair.

[Frozen protocol](replacement-v1.md) · [Development counts, edits and executable witnesses](results/checkpoint-10/selection.json) · [Challenges, ranks, memory and first misses](results/checkpoint-10/challenge.json)

## What survived

Each candidate first faced two histories differing only in the second PUT key. Both had to finish and answer all four GETs correctly. The remaining tests brought development to 396 traces per survivor. Singles cover main-row insertion and replacement excluding generated CALL, plus deletion. Pairs cover adjacent insertions of IN and a primitive reading its destination. Faults and frame limits below count stopped traces. No deeper trial stopped.

| Block and edits | Attempts | No-ops | Aliases | Unique changed | Faults | Frame limits | Passed first pair | Passed development |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 single | 70,655 | 18 | 17 | 70,620 | 6,654 | 3,707 | 0 | 0 |
| 14 adjacent | 246,240 | 0 | 1 | 246,239 | 64,106 | 12,280 | 98 | 11 |
| 56 single | 78,949 | 19 | 16 | 78,914 | 3,256 | 5,211 | 12 | 0 |
| 56 adjacent | 273,504 | 0 | 2 | 273,502 | 31,083 | 48,439 | 94 | 24 |

All edits were statically valid. Six of the 12 promising single edits in 56 first failed retention and six failed replacement. Five paired candidates in 56 failed when the word price changed. We sealed one winner per passing family by total bill, bytes and hash. Only those two winners qualified for confirmation. Each added two rows, ruling out a shorter route to the same bytes under the declared edits.

## How the winners worked

Positions are zero-based. In both readers a key mismatch jumps over the new rows. Fresh ID 12 wrote 32,927 under key 26,321, read twice, then wrote 28,761 under either 60,636 or 26,321. The next two live answers were both 32,928 after the unrelated write and both 28,762 after the update.

* **14 inserted `IN 4,0` at 9 and `SLT 0,4,0` at 10.** On a match the new comparison tests operation code < occupied flag. GET keeps protection and PUT clears it for that frame. An unrelated PUT left words 0–3 at [32928, 28762, 26321, 60636]. A matching PUT wrote 28762 into word 0. The second association briefly occupies the spare words, but reads consult only the first pair.
* **56 inserted `IN 6,0` at 10 and `JNZ 6,16` at 11.** A matching PUT jumps past the old guard directly to the encoding ADD. GET falls through to the output. With a different key the original jump still skips both stores. Words 0–1 stayed [32928, 26321] or changed to [28762, 26321].

| Winner | Development credits | Bytes | Fresh primitives | Fresh credits | Required traces | Correct live / absent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 | 96,330 | 264 | 629,376 | 1,228,416 | 4,608/4,608 | 11,904 / 10,368 |
| 56 | 60,234 | 220 | 488,448 | 787,968 | 4,608/4,608 | 11,904 / 10,368 |

Fresh costs cover the six required histories across 128 IDs, two prices and three wallets. Both starting readers passed 2,400/4,608. Disabling the original condition while retaining the new rows left each at **0/4,608**. Unrelated writes and reads could overwrite the record again.

**Both repairs still fail deletion and two-key retrieval.** A matching DELETE took the write route and stored 2, the operation code. On ID 0 both returned [2,0,2,0] after deletion. Neither passed any of 128 live deletions, retrieved B on any of 128 distractor tests or passed any of 512 crossed histories. B was live and its zero response was a miss. Each recovered 512/1,024 live and 1,024/1,024 absent answers on the crossed histories.

## Can either repair improve one step at a time?

Each panel below completed 12/12 with all 24 absent answers correct. Cells give **live hits out of 24 / credits**. The original one-key panel comes from each child's birth. The fork panel repeats the initial example across the six price and wallet combinations.

| Block and panel | Start | IN alone | Second row alone | Both |
| --- | ---: | ---: | ---: | ---: |
| 14 fork | 12 / 2,754 | 12 / 2,784 | 12 / 2,346 | 24 / 2,814 |
| 14 one key | 24 / 2,784 | 24 / 2,808 | 12 / 2,784 | 24 / 2,832 |
| 56 fork | 12 / 1,686 | 12 / 1,716 | 12 / 1,716 | 24 / 1,758 |
| 56 one key | 24 / 1,644 | 24 / 1,668 | 24 / 1,668 | 24 / 1,692 |

**Only 14 improved twice on the fork, and only with SLT first.** Without IN, SLT reads the stored key. For key 11 it permits a matching GET to erase the value. The two output sequences became [8,0,0,0] and [43,0,0,0]. It traded a repeat hit for the first updated hit, tied on service and bought fewer words on the update fork. Adding IN then rescued the repeats. SLT alone passed only 144/4,608 required fresh traces. IN alone in 14 and both intermediates in 56 passed 2,400 each. In 56 the jump alone targets 15, rebased to 16 when IN arrives. Every first step lost rank on the original one-key panels.

## Recommendation for design review

**Measure the probability of acquiring each confirmed repair through ordinary reproduction.** For each legal order compute the actual proposal probability of both insertions, including kind, site, operands and jump target. Then compare how often the intermediate earns a second mutation opportunity under the current tournaments versus matched neutral parent choice. Report completions per starting lineage under a fixed opportunity budget, separating proposal rarity from intermediate survival. Block 14's favorable first step depends on the query mix. Counting passing programs alone misses that dependency.

## Independent design review

The [proposal calculation](repair-access.md) found two legal insertion orders per confirmed repair. Reproducing either exact target in two guaranteed consecutive mutation draws is rare. A separate timing check moved one read across the second write. In reader 14 this changed the SLT intermediate's advantage from 13 of 16 development panels to 2 of 16. [Checkpoint 11](checkpoint-11-handoff.md) will use matched GPU populations to test whether that difference persists through reproduction.

## Verification

The [protocol](https://github.com/brifl/algo-evolve/commit/cfe19410e90d4fd8aa7e34c2bf6ac3da0f28db82) preceded enumeration. The [selection lock](https://github.com/brifl/algo-evolve/commit/f21c4bb392b5e52b7bcb438397cb3409be1a5207) preceded fresh generation. Both original readers, disabled guards, zero and all three shortcuts failed the first pair. The scan passed at 338 and 274 credits and matched all 64 ample-credit development checks. Mask 3583 returned 7 instead of 8 on key zero.

The CPU run used 669,348/670,000 proposals and 1,425,875/2,000,000 traces, including checks and interventions. Actual totals were 141,066,304 primitives and 151,630,572 credits. The [independent checks](../tests/test_replacement.py) reconstructed all 35 passing programs and predicted outputs, recorded post-PUT memory, work and charges for all 64,512 fresh traces across 12 programs. No population or transfer run took place.

Use the [reference build dependencies](../README.md#run-the-reference-checks) with CUDA off. We committed the selection before running `replacement_review.py`. Both study tools accept the same commands with the executable omitted to verify saved batches without any VM dispatch.

```sh
cmake -S . -B build/cp10 -DALGO_EVOLVE_CUDA=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build build/cp10 --parallel 6
python3 -B tools/checkpoint10.py build/cp10/algo-evolve --out build/replacement-v1 --stage develop
python3 -B tools/replacement_review.py build/cp10/algo-evolve --out build/replacement-v1
python3 -B tests/test_replacement.py build/replacement-v1
```
