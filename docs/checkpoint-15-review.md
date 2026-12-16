# Checkpoint 15 · Spreading the same examples doubled confirmed final yield

**Use Spread for the next reader experiment.** With the same examples per price and wallet setting over 16 generations, changing when the examples appeared increased confirmed final yield from 1.428% to 2.872%. The result applies to repairs of the supplied partial reader on this schedule. The [frozen comparison](checkpoint-15-handoff.md#frozen-comparison) held tournament width, mutation opportunity, prices and the fresh test fixed.

## What the operator reported

| Populations out of 32,000 per arm | Repeat | Spread |
| --- | ---: | ---: |
| First selected candidate confirmed | 572 | 919 |
| Final winner confirmed, primary | 457 | 919 |
| Either choice confirmed | 585 | 919 |
| First confirmed and final failed | 128 | 0 |
| First failed or missing and final confirmed | 13 | 0 |
| Final failed and last distinct prior confirmed | 121 | 0 |
| Selection primitives | 37,001,103,036 | 37,411,137,268 |
| Selection bill in credits | 79,754,386,264 | 78,728,479,409 |

Both winners confirmed in 223 pairs, Repeat alone in 234, Spread alone in 696 and neither in 30,847. The paired gain was **462 / 32,000**, or **14.4375 per 1,000**. The exact two-sided probability under the null is twice the lower binomial tail through 234 of 930 equally likely discordant directions, p = 6.85223 × 10⁻⁵⁴. Spread won 74.84% of discordances (exact 95% interval 71.92–77.60%). This calculation uses the supplied counts.

Spread used 1.11% more primitives and incurred 1.29% fewer selection credits. Identical proposal counts allow a yield comparison. The program's logical bill and the GPU's elapsed time measure different resources.

## Why the result is interesting

The 462 extra final successes split arithmetically into **334 more populations with a confirmation at either screen** and **128 fewer first-only successes**. Even eliminating every observed first-only loss in Repeat would reach only 585. This is a useful clue about the search process.

A different selection panel also changes which program becomes the first candidate and which wins the final election. A first choice can appear as late as generation 15. Neither screen surveys every birth. The same population can succeed twice through different branches. The 121 working priors and the 128 first-only cases describe different comparisons whose intersection must be counted.

The most informative follow-up is to separate exposure during evolution from the final election. In a future experiment, keep both training schedules through generation 14 and score each resulting final bank on a common, independently fixed election panel before opening the fresh test. A surviving difference would support an effect on the population available for selection. The existing result alone cannot isolate that effect.

## Correct one diagnostic from disk

The original summary displayed zero perfect final selection scores in both arms. The exporter compared raw present hits, absent hits and completed traces with `[24,48,12]`. The [raw score](../src/opportunity.inc) has maxima **[24,24,12]**. The middle field in the derived rank is the combined hit count. The primary flags instead use founder eligibility and fresh answers on 96 service and 64 confirmation cases. The old zeroes are invalid. The operator's archived receipts stay unchanged.

From the updated repository on robot1-x, run once and share the short output.

```sh
python3 -B tools/campaign.py audit panel-diversity
```

The [reader](../tools/panel_audit.py) checks the receipt, manifest, pair table, choice IDs and selection commitments. It reads one selection batch at a time without starting Docker, running the simulator or rescoring any candidate. It reports corrected perfect scores and their overlap with confirmations, timing of the first selected success, direct ancestry, identical material, prior overlap and phase timings. Direct ancestry means the final winner's parent chain passes through the exact earlier generation and slot. It does not establish uninterrupted correctness. The fields overlap. Use `--json` for machine-readable output.

## Provenance and scope

The operator supplied the compact completion summary from [b8f6548](https://github.com/brifl/algo-evolve/commit/b8f65483e178952e66e00c2e889335d047bb25b0). The 4090 worker took 3,778.0 seconds including setup and calibration for 60,480,000 measured proposals, about 16,008 proposals per worker second. The underlying archive remains on robot1-x. Corrected panel counts, ancestry and phase times await the local audit. Keep the original source, report, raw evidence and checksums intact.

- Pair SHA-256 `98e3f9429be459c0904be49aece5e8e084e28824c3f86c0a6bd28b06868a626c`
- Archive SHA-256 `70a6c64cc8a865b0b43142f46f272bfb737a9f0b639a3256fde08a24b2196ac3`

Next up is [Checkpoint 16 on throughput and progress](checkpoint-16-handoff.md).
