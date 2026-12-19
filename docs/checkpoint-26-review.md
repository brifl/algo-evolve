# Checkpoint 26 — Algorithm Discovery · Four independent origins

**The recurrence milestone passed.** Four fresh founder banks out of 512 yielded verified programs for immediate recall (A), rereading and replacement (B), and interleaved channels (C), including writes of zero. The threshold was two independent starts. Each schedule produced two successes. All four passed all 128 additional boundary traces. The world supplied the operation bit, a directly usable address, private words and a sequencer. The programs evolved how to use them. This establishes recurring behavior on the tested task. The mechanisms, comparative efficiency and persistence need separate inspection.

[Protocol and decision rules](checkpoint-26-handoff.md) · [Campaign source](https://github.com/brifl/algo-evolve/commit/31739266caa92d1bea81aa84eee37910bbd49761) · [Read-only follow-up](../tools/spacing_review.py)

## What the operator's completion report establishes

The figures below come from the operator's receipt-checked `discovery_spacing.py read` output on robot1-x. The archive stays on that machine. The follow-up reader has been checked against fixtures here. Results from its use on the actual campaign are pending.

| Schedule | Pair | Island | First sampled joint ABC | Program bytes | Boundary misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Clustered | 62 | 124 | 1,472 | 68 | 0 |
| Clustered | 423 | 846 | 3,136 | 68 | 0 |
| Spaced | 153 | 307 | 2,944 | 84 | 0 |
| Spaced | 349 | 699 | 3,584 | 68 | 0 |

Clustered only 2, Spaced only 2, both 0, neither 508. The primary difference was zero per 1,000. With four discordant pairs, the two-sided exact p-value was 1. The 95% interval for Spaced's share of discordances spans 6.76%–93.24%. Even a 4–0 split would have given p = 0.125. This study cannot settle the better order. The earlier [Checkpoint 23](checkpoint-23-review.md) origin is separate.

Ordinary ABC verified in 10 of 512 Clustered and 3 of 512 Spaced islands. Joint AB verified in 5 of 512 per arm. Every first nominee verified in all three categories. Only one of the four verified joint ABC paths showed joint AB at a strictly earlier sampled age. A 64-birth sampling gap can hide a short-lived intermediate.

## Retention deserves its own question

| Preceding 64 generations | First AB | AB at start | Lost | Passing descendant | Passing replacement only | Returned |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clustered, ordinary | 3 | 14 | 6 | 8 | 0 | 0 |
| Clustered, zero replacements | 2 | 11 | 1 | 10 | 0 | 2 |
| Spaced, mixed | 5 | 75 | 4 | 71 | 0 | 1 |

Every gain from absence adds one island and every loss subtracts one. Clustered had 5 first appearances plus 2 returns minus 7 losses, a net change of zero. Spaced had 5 plus 1 minus 4, a net gain of two. The arms began with identical banks and common screens. **Spaced therefore ended with two more islands showing joint AB.** This does not identify the survivors or their C performance. Check the founder and final counts in the archive.

The raw loss fractions are 7/25 and 4/75. These intervals repeatedly sample a few islands. The schedule itself influences which islands become eligible for a later loss. Treat these as descriptive observations. Evolution could reach a capability equally often yet differ in how long it remains available to descendants.

## Run the archive reader

In the normal WSL checkout, use a new output folder. The script checks the publication receipt and campaign identity, streams the 14.03 GiB database once for its digest, then opens SQLite read-only. It uses stored verdicts, programs and parent edges. No Docker, VM, GPU job, new search or whole-study replay is needed.

```sh
cd ~/src/algo-evolve &&
git pull --ff-only &&
python3 -B tools/spacing_review.py --out ~/cp26-review
```

Return the printed text or `~/cp26-review/review.md`. The folder also contains the original `summary.md` and a compact `review.json` for future analysis. The reader refuses an existing output directory. For a second look, use `cat ~/cp26-review/review.md`.

- Compare the four nominated programs with the direct-index control on the same confirmation and transfer cases. Work counts VM primitives. Bills include logical charges. Equal byte length alone cannot identify the algorithm.
- Read the actual ancestor one sample earlier. Mask bits A, B and C have values 1, 2 and 4. Lists give ordinary then joint. Check when a successful program first appears and how often some slot in that population passes a later screen.
- Final ABC slots are screened carriers. Direct descent traces all intervening parent edges to the exact nominated slot. Identical bytes may also appear in siblings. A terminal pass requires slot 0 to pass confirmation, transfer and both operation and state probes. The extra boundary bank applied only to first joint ABC nominees. These descriptions leave the primary endpoint fixed.

The reference fixture and slot-switching, independent-copy, loss, output and damaged-evidence checks passed with `python3 -B tests/test_spacing_review.py build/cp26/algo-evolve`. The existing `test_zero_spacing.py` reference check reproduced search root `da3aa11cf51d07bd927edbf066bf56f2317a13fa94ddd0faa63eaf0ca1536106`.

## What to measure next

The RTX 4090 completed 264,241,152 proposals on its first attempt in 3,195.7 seconds through worker exit. The report accounts for 223,797,323 material changes, 2,028,613 rejects and 38,415,216 copies. A material change says nothing about whether behavior improved.

| Phase | Seconds |
| --- | ---: |
| Resolve schedules | 65.7 |
| Search | 1,879.1 |
| Screen | 691.2 |
| Confirmation | 317.3 |
| Verification | 25.9 |
| Reduction | 206.0 |

Search sustained 140,623 proposals/s, with 68.5% mean GPU activity across 913 samples and 4.61 CPU cores. The whole run sustained 82,687 proposals/s. Aggregate VRAM bounds were 45 MiB live, 192 MiB reserved and peak reserved, and 3,264 MiB with context allowances. The host peak rounded to 8,192 MiB, the configured container limit. The combined peak cannot distinguish process memory, file cache or memory pressure. Check the saved process-tree and cgroup peaks separately before a concurrency change.

**Checkpoint 27 — Engineering and Optimization** should investigate the 1,008.5 seconds in screening and confirmation (31.6% of elapsed time). Start with archived CPU and device counters. Use engineering keys to separate VM execution, serialization, cache work and verification. Measure anonymous and file-backed memory and pressure events. Choose one optimization and require unchanged nominations, results, charges and recovery with a faster complete pipeline. Do not change the discovery conditions for a speed comparison.

**Checkpoint 28 — Controlled Research** should use the four archived paths to distinguish repeated implementations of direct indexing from different mechanisms. If they agree, test how the ability arose between samples. The next discovery frontier is retrieval with opaque keys under a matched addressed control, subject to design review. No new campaign is authorized by this report.

Archive SHA-256 `00ba653f6a28836c62f9d9a87208290d32ae854371fd377e80afda35e0ba1cab`.
