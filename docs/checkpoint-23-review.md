# Checkpoint 23 — Algorithm Discovery

**One unseeded lineage evolved two-channel storage that distinguished writing zero from reading.** Island 241 used the operation port to choose between a load and a store. It matched the direct-index control's measured work and bill on every bank compared below. The result is **one verified lead in 256 independent starts**. The milestone required two origins.

[Verified brief](results/checkpoint-23/summary.md) · [Compact results and programs](results/checkpoint-23/review.json) · [Fixed design](checkpoint-23-handoff.md) · [Verification and case lookup](checkpoint-23-run.md#verified-completion)

## What changed with zero training

A tests immediate recall, B adds rereading and replacement, and C interleaves two channels. Ordinary service uses nonzero writes. Joint service must pass both ordinary and zero-replacement versions. Each pair shared founders and random coordinates. The arms had separate populations and receipts. All 512 islands finished. No founder qualified for any nominated role.

| Verified first export | Nonzero only | Zero only | Both | Neither | Zero − Nonzero per 1,000 | Exact paired p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Joint ABC, primary | 0 | 1 | 0 | 255 | +3.906 | 1 |
| Joint AB | 0 | 0 | 3 | 253 | 0 | 1 |
| Ordinary ABC | 12 | 0 | 1 | 243 | −46.875 | 0.000488 |

All 1, 6 and 14 nominations respectively verified for their own claims. Roles overlap. The sole joint ABC discordance leaves a 95% exact interval of 2.5–100% for Zero's share of discordances. **The primary result cannot establish an advantage for Zero.** Ordinary ABC was substantially rarer under Zero in this secondary comparison. All twelve discordances favored Nonzero. The corresponding interval for Zero's share is 0–26.46%.

All 13 Nonzero ordinary ABC exports ignored the operation port. Each got all 2,784 nonzero and 1,152 unwritten confirmation answers right across both versions, yet missed **all 672 written zeros**. Each also missed all 1,176 written zeros on transfer and passed 0/12 operation pairs for both B and C. Their private-state tests passed. The ability to retain data survived even where the programs misread the request.

The training change also moved the rank's correct-answer opportunities from 36 nonzero and 12 zero to 29 and 19. Both panels had 12 unwritten queries. Zero training added seven written-zero answers, changing the payoff to easy zero predictions. The contrast estimates this whole treatment.

## Pair 120 took two routes

The earliest joint AB exports on 240 and 241 were byte-identical at bank 1,856, slot 0. Both used the operation as an address. A read inspected word 0. A write inspected a blank word 1 and went on to store the payload in word 0. Neither first export lies on its island's exact first ABC path. Those paths came through **slots 38 and 58** at that bank. The last shared births with the two nominated AB paths were 1,844 and 1,843 respectively.

| Actual first ABC ancestry | Last joint AB sample before ABC | Next observation |
| --- | ---: | --- |
| 240 · Nonzero | 1,984 | At 2,048 a payload test preserved ordinary AB but lost zero replacement. Ordinary ABC arrived at 2,112. |
| 241 · Zero | 3,712 | Every sample from 1,856 through 3,712 retained joint AB. Both forms of ABC arrived at 3,776. |

The two paths began at the same founder slot, 23. The other 12 ordinary ABC paths never showed joint AB at an earlier sample. On island 102 a joint AB nominee appeared elsewhere in the island. Its branch had already split from the future ABC path. Sampling every 64 births leaves the exact changes and any intervening losses open.

Island 241's first ABC export had 12 rows. Its read path ends at row 5 and its write jumps to row 10. Four rows are unreachable. The terminal champion below has the same active logic in eight rows. Its path split at birth 3,772, before the first ABC export. The two executables count as one origin.

```text
0  IN  7 1    get channel
1  IN  3 0    get operation
2  JNZ 3 6    write goes to row 6, even for payload zero
3  LD  3 7    read the addressed word
4  OUT 3      return it
5  END
6  IN  2 2    get payload
7  ST  7 2    replace the addressed word
```

Both executables passed 1,152 confirmation traces, 2,304 transfer traces and all 12 operation pairs per task. Transfer C covered all 132 ordered pairs of channels 4–15 with eight request patterns in each version. In the first export's C memory test, the original final read returned 13,890, clearing private words returned 0, and swapping only those words returned 3,133. The reverse swap returned 13,890. Both directions completed at six operations and six credits per final read.

## What service cost

The world supplied integer addresses, explicit operations, prices and private words. Only random eight-row programs were supplied to search. The direct index and other controls stayed with the evaluator. The table combines both confirmation versions. Compare cost only for equal service.

| Program | Passed / 1,152 | Bytes | Work | First touches | Bill |
| --- | ---: | ---: | ---: | ---: | ---: |
| Constant zero | 0 | 12 | 7,680 | 0 | 7,680 |
| Single channel | 768 | 60 | 35,328 | 1,152 | 72,768 |
| Old payload shortcut | 576 | 52 | 41,088 | 1,536 | 91,008 |
| Direct index | 1,152 | 68 | 43,008 | 1,536 | 92,928 |
| 241 first joint ABC | 1,152 | 100 | 43,008 | 1,536 | 92,928 |
| 241 terminal | 1,152 | 68 | 43,008 | 1,536 | 92,928 |

All three full-service rows also matched on transfer at 89,376 work, 4,416 touches and 232,896 credits. This is an independent implementation of a familiar addressed algorithm. Its cost offers no evidence of competitive novelty.

Joint AB occurred in both arms of exactly the same three pairs, 38, 51 and 120. On the 768 A/B confirmation traces, their six exports used 26,304–44,928 work versus 23,040 for the single-channel control. The two from pair 38 contained two definitions and two static call sites each, executing 9,984 calls apiece. All 14 first ordinary ABC exports were flat. Island 241's ancestry still recorded 356 factoring events, 292 inlines and 1,344 edits to definitions among 2,588 material changes. These counts leave the contribution of factoring open.

## Two limits exposed by the programs

These are post hoc readings of the saved code. The frozen counts stand.

- Island 16 skips the store when the payload is less than 2. A legal write of 1 would be lost. None of the screen, confirmation or transfer histories wrote 1.
- Islands 76 and 77 ended with identical programs. Each reads the requested channel, then writes the payload to address `channel × operation`. A read consequently clears word 0. Both passed all transfer cases on channels 4–15 but failed B and C confirmation and one operation pair per task. Only 241's terminal champion passed joint ABC confirmation.

## Recommendation for Checkpoint 24 — Engineering and Optimization

**Target the CUDA search window.** Search consumed 2,157.87 of 2,759.88 seconds (78.2%), sustaining 61,227 proposals/s with 88.6% GPU activity and 4.42 CPU cores. The current [timer](../src/cuda/batch.cpp) combines VM execution, ranking, breeding and receipt work. Separate those stages inside [the existing loop](../src/cuda/kernels.cu) on matched engineering inputs, then optimize the largest contributor. Require higher verified proposals/s at the same effort, state, charges, evidence and restart behavior. The [run record](checkpoint-23-run.md#verified-completion) includes resource limits and overlapping timings.

Reserve **Checkpoint 25 — Controlled Research** for the loss on 240. Locate the change between 1,984 and 2,048 on its actual path. Test a local reversion and restoration against matched zero-write and read histories, preserving ordinary service. Use 241's path as a comparison and keep ambiguous mappings explicit. This can test dependence. Whether losing the distinction accelerated later discovery would require a separate comparison.
