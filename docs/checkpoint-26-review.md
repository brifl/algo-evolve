# Checkpoint 26 — Algorithm Discovery · Four independent origins

**The recurrence milestone passed.** Four fresh founder banks out of 512 yielded verified programs for immediate recall (A), rereading and replacement (B), and interleaved channels (C), including writes of zero. The threshold was two independent starts. Each schedule produced two successes. All four passed all 128 additional boundary traces. The world supplied the operation bit, a directly usable address, private words and a sequencer. The programs evolved how to use them. This establishes recurring behavior on the tested task. Two of the four match direct indexing on measured work and bills. One uses a read-and-restore strategy.

[Protocol and decision rules](checkpoint-26-handoff.md) · [Campaign source](https://github.com/brifl/algo-evolve/commit/31739266caa92d1bea81aa84eee37910bbd49761) · [Read-only follow-up](../tools/spacing_review.py)

## What the operator's completion report establishes

The figures below come from the operator's receipt-checked `discovery_spacing.py read` output on robot1-x. The archive stays on that machine. The operator then ran the [archive reader](../tools/spacing_review.py) successfully. Its study digest was `6c261b1e4bdfa90487816b3af4b8b2540a09aa27b2776368f0a63933e0d52669`. The following interpretation uses that compact result and new post hoc reference probes.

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

Every gain from absence adds one island and every loss subtracts one. Clustered had 5 first appearances plus 2 returns minus 7 losses, a net change of zero. Spaced had 5 plus 1 minus 4, a net gain of two. The arms began with identical banks and common screens. **Spaced therefore ended with two more islands showing joint AB.** This does not identify the survivors or their C performance. The archive confirms 0 → 0 Clustered and 0 → 2 Spaced. The two final islands passed joint ABC too.

The raw loss fractions are 7/25 and 4/75. These intervals repeatedly sample a few islands. The schedule itself influences which islands become eligible for a later loss. Treat these as descriptive observations. Evolution could reach a capability equally often yet differ in how long it remains available to descendants.

## Two routes into two-channel memory

The operator supplied the [first nominees and their preceding sampled ancestors](fixtures/spacing-paths-v1.json). All four re-encoded nominee hashes match their published prefixes. Costs refer to the first verified nominees. The control and all four pass the same service checks.

| Program | Read / write primitives | Confirmation work / bill | Transfer work / bill |
| --- | ---: | ---: | ---: |
| Direct index | 6 / 5 | 43,008 / 92,928 | 89,376 / 232,896 |
| 124 | 6 / 6 | 46,080 / 96,000 | 96,192 / 239,712 |
| 307 | 10 / 8 | 70,656 / 120,576 | 146,688 / 290,208 |
| 699 | 6 / 5 | 43,008 / 92,928 | 89,376 / 232,896 |
| 846 | 6 / 5 | 43,008 / 92,928 | 89,376 / 232,896 |

**Protect reads by skipping the write.** Islands 699 and 846 branch on the operation before loading or storing. They differ in register use but implement the direct control's algorithm. Island 124 always loads first, spending one extra instruction on a write. All three ancestors 64 births earlier had a subtle failure. During a read they returned the loaded word and then stored the zero payload at address 0, even after reading another address. This is the same observable failure seen previously in [pair 38](checkpoint-23-review.md#two-limits-exposed-by-the-programs).

**Protect reads by undoing the write.** On 307, the ancestor at 2,880 called an evolved definition to load the old word and store the payload at a fixed address. Its caller restored the old word on reads. At 2,944 the corresponding operations occur in main and work at the supplied address. In the [VM](../src/engine.cpp), register 1 begins at zero. The comparison and multiplication compute `address × (0 < address)`, equal to the address on 0–15. Every request saves the old word and stores the payload. Writes finish there. Reads stage the old value for output and restore it to the selected address before the frame closes. The samples establish a change of representation. The actual edits and any causal benefit of the definition remain open.

The [post hoc scalar checks](../tests/test_spacing_paths.py) used the supplied listings. Write 41 at address 0 and 17 at address b, then read b, 0, b. Across all 15 nonzero choices of b the three earlier programs returned 17, 0, 17 and the earlier 307 returned 17, 17, 17. All four nominees returned 17, 41, 17. In a second probe on each of 16 addresses, write 41, read twice, write 0, read again. Replacing only 307's final store source with the incoming payload changed 41, 41, 0 to 41, 0, 0 on every address. Status, work, touches and bills were unchanged. This isolates the role of the final store under these probes.

## What survived

| Island | Sampled banks with ABC | Last bank | Final ABC slots | Descended from nominated slot | Identical to nominee | Terminal checks |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 124 | 4 | 1,664 | 0 | 0 | 0 | Fail |
| 307 | 19 | 4,096 | 36 | 0 | 0 | Pass |
| 699 | 9 | 4,096 | 38 | 0 | 9 | Pass |
| 846 | 3 | 3,264 | 0 | 0 | 0 | Fail |

These are population screens. Only slot 0 in each final bank received the terminal checks. None of the 74 screened final carriers descended from the exact first selected slot. Other carriers may have shared its recent ancestors. Nine byte matches on 699 are compatible with identical siblings. They cannot establish nine independent inventions. On 307, every final passing copy differed from the nominee. The terminal champion's strategy needs inspection before claiming the read-and-restore mechanism persisted.

The spacing comparison is fragile. Island 307 contributed 47 of 75 mixed at-risk intervals and lost AB zero times. Omitting it descriptively changes the mixed loss fraction from 4/75 to 4/28. The ordinary ABC paired counts were 10 Clustered only, 3 Spaced only and zero shared. Joint AB was four unique to each schedule and one shared. Keep the original joint ABC endpoint primary.

## Run the archive reader

The operator has already completed this read. Use `python3 -B tools/spacing_review.py --terminals ~/cp26-review/review.json` for the final programs without scanning the database again. For reproduction in the normal WSL checkout, use a new output folder. The script checks the publication receipt and campaign identity, streams the 14.03 GiB database once for its digest, then opens SQLite read-only. It uses stored verdicts, programs and parent edges. No Docker, VM, GPU job, new search or whole-study replay is needed.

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

Search sustained 140,623 proposals/s, with 68.5% mean GPU activity across 913 samples and 4.61 CPU cores. The whole run sustained 82,687 proposals/s. Aggregate VRAM bounds were 45 MiB live, 192 MiB reserved and peak reserved, and 3,264 MiB with context allowances. The host peak rounded to 8,192 MiB, the configured container limit. The combined peak cannot distinguish process memory, file cache or memory pressure. The follow-up measured 1,441.2 MiB process-tree peak versus 8,192.0 MiB cgroup peak. File cache is plausible. The counters cannot assign the entire difference to it.

**[Checkpoint 27 — Engineering and Optimization](checkpoint-27-handoff.md)** investigates the 1,008.5 seconds in screening and confirmation (31.6% of elapsed time). Start with archived CPU and device counters. Use engineering keys to separate VM execution, serialization, cache work and verification. Measure anonymous and file-backed memory and pressure events. Choose one optimization and require unchanged nominations, results, charges and recovery with a faster complete pipeline. Do not change the discovery conditions for a speed comparison.

**Checkpoint 28 — Controlled Research** should trace the exact 64 births on island 307 to test how the one-word exchange became an addressed one. The next discovery frontier is retrieval with opaque keys under a matched addressed control, subject to design review. No new campaign is authorized by this report.

Archive SHA-256 `00ba653f6a28836c62f9d9a87208290d32ae854371fd377e80afda35e0ba1cab`.
