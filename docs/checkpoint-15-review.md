# Checkpoint 15 · Spreading the same examples doubled confirmed final yield

**Use Spread as the next reader baseline.** Across 32,000 matched pairs, Spread produced 919 confirmed final winners (2.872%) and Repeat produced 457 (1.428%). The [frozen comparison](checkpoint-15-handoff.md#frozen-comparison) changed when each price and wallet setting saw its examples. It held the example multiset, tournament width, mutation opportunities, prices and independent test fixed. The experiment studied repairs of a supplied partial reader.

## What a perfect score predicted

| Final winners | Repeat | Spread |
| --- | ---: | ---: |
| Perfect on their own selection panel | 876 | 921 |
| Also passed all 160 fresh cases | 457 | 919 |
| Perfect but failed confirmation | 419 | 2 |
| Confirmation among perfect winners | 52.17% | 99.78% |

The difference in perfect scores alone was just 45. The difference in perfect winners that failed confirmation was 417. **Those two counts account for the entire gain of 462.** Every confirmed final winner also scored perfectly on its own panel. This arithmetic describes the selected populations. It cannot identify how many individual failures a different schedule prevented.

Each Repeat panel presented one assignment under six economic settings. Spread changed which assignments appeared together, including at least one nonzero-to-zero update each generation. A shortcut that fails on this update has fewer chances to look perfect. Other assignments also changed, so the effect of this particular update remains open.

Both arms confirmed in 223 pairs, Repeat alone in 234, Spread alone in 696 and neither in 30,847. The paired gain was **14.4375 per 1,000**. The two-sided exact paired p-value is 6.85223 × 10⁻⁵⁴. Spread won 74.84% of the 930 discordant pairs (exact 95% interval 71.92–77.60%). Selection used 1.11% more primitives and incurred 1.29% fewer logical credits under Spread.

## What survived an earlier success

“First” is the first eligible program to score perfectly on its selection panel, checked afterward on fresh cases. The screen can miss other working programs. A first choice at generation 15 shares the final bank, so the persistence analysis below excludes those cases.

| Populations | Repeat | Spread |
| --- | ---: | ---: |
| First choice confirmed at any generation | 572 | 919 |
| First choice confirmed before generation 15 | 523 | 830 |
| First choice confirmed at generation 15 | 49 | 89 |
| Earlier choice and final winner both confirmed | 395 | 830 |
| Of those, final winner descended from the exact earlier slot | 395 | 825 |
| Of those with both confirmations, identical program bytes | 112 | 193 |
| First choice confirmed and final winner failed | 128 | 0 |
| Final winner confirmed without a confirming first choice | 13 | 0 |
| Either choice confirmed | 585 | 919 |
| Failing final winner with confirming last distinct prior | 121 | 0 |
| First-only case also had a confirming prior | 119 | 0 |

- **Before the final election**, 307 more Spread populations already had a confirmed first choice. A change confined to the last election cannot explain this earlier difference. The schedule also changes which early program qualifies for inspection.
- **At the end**, 395 of 523 (75.53%) earlier Repeat successes still had a confirming winner, versus 830 of 830 under Spread. Undoing the last distinct change restored confirmed behavior in 119 of the 128 Repeat losses. That prior need not be the original first choice.
- **Ancestry and identity differ.** In Spread, 825 final winners descended from the earlier confirmed slot and only 193 of the 830 had identical bytes to the earlier program. At least 632 were direct descendants with changed bytes. The two counts overlap, so the exact number is between 632 and 637. We have evidence of changed descendants retaining the tested behavior at the endpoint. Intermediate correctness, improvements in efficiency and faster future adaptation require separate tests.

## Next scientific question

How much of Spread's lead survives a common final election? After the [engineering checkpoint](checkpoint-16-handoff.md), first assess whether the sealed histories can reconstruct both generation-15 banks exactly. If so, use an offline exploratory comparison. Verify reconstructed material against the logged fingerprints and original winners. Freeze a new common election panel, rank both banks under identical costs and ties, then confirm the selected programs on separate unseen cases. Keep the matched pair as the unit and count every population. This could reuse the existing evolutionary work. It would test the quality of the available final populations, without by itself measuring every discovery along the way.

## Correct one diagnostic from disk

The original exporter compared raw present hits, absent hits and completed traces with `[24,48,12]`. The [raw maxima](../src/opportunity.inc) are **[24,24,12]**. The combined hit count belongs to the derived rank. The primary outcome uses eligibility and fresh answers on 96 service and 64 confirmation cases independently of that reporting field.

The operator completed the [read-only audit](../tools/panel_audit.py) on robot1-x. Its pair SHA-256 matches the launch summary. The corrected counts above supersede the two original zeroes. Keep the original archive and receipt unchanged. The command `python3 -B tools/campaign.py audit panel-diversity` is recorded for reproducibility. No repeat is needed.

## Performance and provenance

| Worker interval | Seconds | Share |
| --- | ---: | ---: |
| Selection | 1,370.2 | 36.3% |
| Challenges | 1,249.1 | 33.1% |
| CPU verification | 1,007.4 | 26.7% |
| Remaining time including setup and calibration | 151.3 | 4.0% |
| Total through worker exit | 3,778.0 | 100% |

The RTX 4090 completed 60,480,000 measured proposals, about 16,008 per worker second. GPU compute and breeding totaled 291.18 s in selection and 82.30 s in challenges. Blocking copies totaled 416.41 s. These timers sit inside the phase intervals. They do not measure occupancy. Peak GPU reservation was 32 MiB and host peak was 5,034.9 MiB.

[Operator figures](results/checkpoint-15/operator-summary.json) transcribe the completion summary and audit for [source b8f6548](https://github.com/brifl/algo-evolve/commit/b8f65483e178952e66e00c2e889335d047bb25b0). The original receipts, toolchain details and raw evidence remain on robot1-x. This review reconciles the reported aggregates and does not independently inspect the full archive.
