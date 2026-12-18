# Checkpoint 20 — Algorithm Discovery

**Seven of 64 independent starting populations produced a confirmed cumulative path with demonstrated use of private memory.** The [predeclared minimum](channel-memory-v1.md#decision-and-publication) was two distinct origins. Eight islands qualified. Both arms of pair 30 count once. The operator ran the fixed sample in one invocation. Offline verification and standalone replay passed.

[Brief](results/checkpoint-20/summary.md) · [Programs, interventions, costs and all 65 observations](results/checkpoint-20/review.json) · [Protocol](channel-memory-v1.md) · [Archive commands](checkpoint-20-run.md#operator-commands) · [Next decision](current-state.md)

## What evolved

The world supplied a sequencer, fresh random eight-instruction programs, labeled channels, 16 indexed private words, a nonzero payload on writes and zero on reads. It supplied copying, mutation and external scoring. It supplied no example program or library. Task A required returning the latest write. B added repeated reads and replacement. C required preserving a second channel through an update. An ABC pass required all three tasks.

All eight nominated paths began with a founder failing all three tasks. Every earlier witness passed A and failed B. Seven later witnesses reached AB. Island 71 reached ABC in one **observed** step. All eight retained at least A at every sampled point between witnesses on their own parent paths. All eight repeated the gain on the sealed confirmation bank. Sampling every 64 births leaves the intermediate births unresolved.

| Island | Pair | Schedule | A witness | Later birth | Confirmed and transferred | Material edits from founder |
| ---: | ---: | --- | ---: | ---: | --- | ---: |
| 5 | 2 | Mixed | 1,280 | 2,240 | AB | 1,591 |
| 34 | 17 | Progressive | 256 | 1,536 | AB | 928 |
| 44 | 22 | Progressive | 640 | 1,536 | AB | 1,022 |
| 55 | 27 | Mixed | 960 | 1,728 | AB | 1,334 |
| 60 | 30 | Progressive | 1,216 | 1,408 | AB | 1,099 |
| 61 | 30 | Mixed | 1,216 | 1,408 | AB | 1,113 |
| 71 | 35 | Mixed | 1,600 | 4,032 | ABC | 2,670 |
| 76 | 38 | Progressive | 320 | 1,280 | AB | 899 |

The fixed diagnostic changed one remembered payload while keeping the read input identical. All 16 witnesses passed in both directions. Across 96 forks, unchanged state returned the intended word, zeroed state returned zero and swapping just the private words returned the donor's value. All completed normally. On island 71's later witness, the C read changed from 34,934 to 31,082 and vice versa. The forked reads cost 540 work units and 540 credits in total. Prefix preparation and diagnostic executions are charged separately. This establishes state dependence. The contribution of an earlier edit to later evolution remains open.

## The four full-service islands

Four islands from **three independent starts** produced ABC executables. Their earliest ABC exports and their terminal champions passed all 576 confirmation traces and all 144 transfer traces. Every first A export (49), AB export (8) and ABC export (4) confirmed its claimed prefix. The 128 terminal champions split into 79 with no task, 45 with A alone and four with ABC. No tested export lost a confirmed task on transfer. Transfer used channels 4–15 and covered 48 of 132 ordered channel pairs for C. The other 84 are untested. The [JSON](results/checkpoint-20/review.json) lists both sets, program bytes as decoded instructions and the masks for all export classes.

| Island | First ABC | Screened ancestry of that export | Last shared birth with nominated chain | Last shared birth with terminal champion |
| ---: | ---: | --- | ---: | ---: |
| 60 | 2,304 | none → A → AB → none → A → ABC | 1,377 | 2,290 |
| 61 | 3,136 | none → A → AB → A → ABC | 1,377 | 3,135 |
| 71 | 4,032 | none → A → ABC | 4,032 | 4,025 |
| 76 | 2,240 | none → A → AB → ABC | 1,262 | 2,234 |

These are actual parent slots. Only 71's first ABC export was itself a nominated chain finish. The other three branched before their respective nominated AB endpoints. **None of the four terminal champions descended through the exact first ABC slot.** On 61 and 76, the champion still had byte-identical code to that export. On 60 the champion's ancestral path even lost A at birth 2,112 while A remained available elsewhere in the island. The retrospective ancestral rows above use the screen. Only the prespecified chain samples underwent full path confirmation.

Island 76 offers a particularly economical implementation. Its first ABC program was

```text
0  IN   7 2
1  IN   2 1
2  JNZ  7 5
3  LD   7 2
4  OUT  7
5  ST   2 7
```

It takes the payload and channel as inputs. A nonzero payload jumps straight to the store. On a read it loads the addressed word, stages the response, then writes the same value back. It never needs the operation port. The protocol's nonzero write rule makes this shortcut valid. All four first ABC programs branch on the payload and use indexed words. None used a definition. Directly addressable labels and this payload convention limit any claim about general association, novelty or recurrence of one particular mechanism.

### Confirmation cost at matched service

Each row used the same 576 traces. Correct answers are split into 1,728 present and 576 absent requests. Every row completed all traces. Efficiency comparisons apply within the same service only.

| Program | Tasks | Present | Absent | Work | Credits | First touches | Bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Zero control | none | 0 | 576 | 3,840 | 3,840 | 0 | 12 |
| Previous frame control | A | 1,152 | 384 | 15,360 | 34,080 | 576 | 36 |
| Single register control | AB | 1,440 | 384 | 17,664 | 36,384 | 576 | 60 |
| Direct index control | ABC | 1,728 | 576 | 21,504 | 46,464 | 768 | 68 |
| First ABC on 60 | ABC | 1,728 | 576 | 29,184 | 54,144 | 768 | 68 |
| First ABC on 61 | ABC | 1,728 | 576 | 21,504 | 46,464 | 768 | 60 |
| First ABC on 71 | ABC | 1,728 | 576 | 26,112 | 66,576 | 1,152 | 68 |
| First ABC on 76 | ABC | 1,728 | 576 | 19,968 | 44,928 | 768 | 52 |

Relative to the supplied evaluator-only direct index, 76 used 7.1% less work, 3.3% fewer credits and 16 fewer bytes. This is a descriptive comparison selected after examining the exports. The control is one implementation, with no optimality claim.

## Did ordering help?

Progressive and Mixed each had 4/64 qualifying islands. Progressive alone won three pairs, Mixed alone three, both one and neither 57. Progressive minus Mixed was **0 per 1,000**. The exact two-sided paired test gives p = 1.00. The 95% exact interval on Progressive's share of the six discordances is 11.8–88.2%. Equal observed counts leave substantial uncertainty.

The table shows islands with at least one passing slot out of 64 per arm. The last epoch used common inputs. Gains and losses compare the two endpoint observations.

| Prefix | Progressive at 3,072 → 4,096 | Mixed at 3,072 → 4,096 | Gains P / M | Losses P / M |
| --- | --- | --- | --- | --- |
| A | 16 → 25 | 15 → 24 | 9 / 9 | 0 / 0 |
| AB | 2 → 2 | 0 → 2 | 0 / 2 | 0 / 0 |
| ABC | 2 → 2 | 0 → 2 | 0 / 2 | 0 / 0 |

Across all 65 samples, each arm had three AB loss events and one return. Neither arm lost A or ABC at the island level after first observation. At the end, 137 slots carried ABC across four islands. Slots and time points share ancestry and do not increase the independent denominator.

## Cost and verification

The operator ran [3030c9f](https://github.com/brifl/algo-evolve/commit/3030c9f3bca0b4b3d6ea2f6df3b110e68a8dac10) on robot1-x with the RTX 4090, CUDA 13.5.79 and driver 621.47. The image, binary, input hashes, launch, raw inventory digest and archive identity are in the compact record. The approved 3,600 seconds covered one attempt of 1,167.09 seconds. Search took 964.81 seconds at 34,235 proposals/s. GPU computation and breeding accounted for 398.81 seconds, blocking copies 11.33, host genetic checks and output preparation 192.66. Schedule resolution took 88.89 seconds, screen 68.05, confirmation and related checks 26.28, verification and reduction 17.19. Host peak was 2.09 GiB of 8, live GPU payload 7.51 MiB, peak reserved 32 MiB and estimated attributable peak 544 MiB of 20 GiB. The sealed database occupies 1.70 GiB.

The fixed 33,030,144 proposals comprised 27,969,171 changes, 4,805,456 copies and 255,517 rejected draws. Selection consumed 402,653,184 traces, 15,174,635,673 work and 24,070,641,848 credits. The 532,480 sampled slots yielded 273,866 distinct screen materials. Early rejection and caching left 14,355,824 screen, 52,816 confirmation and 9,008 transfer traces. Screen failures included wrong responses, faults and frame or credit exhaustion. All confirmation and transfer failures were wrong responses on completed traces.

The pinned verifier rebuilt the study from all 524,288 island rounds and checked archive, input and nomination commitments. In-run replay covered 668,544 parent edges. The [review tool](../tools/discovery_review.py) additionally exported and replayed eight chains, four first ABC leads and four ABC champions as standalone packages. It checks the verified study digest before reading these cases. Keep the full archive on robot1-x. From a checkout containing the tool, reproduce the compact files in a fresh directory with `python3 -B tools/discovery_review.py ~/channel-review-copy`. The [staged commands](checkpoint-20-run.md#operator-commands) still provide individual export, scalar replay and offline verification.

For a standalone example on robot1-x, use the first ABC export from island 76. Substitute any island and lead from the catalog.

```sh
cd ~/algo-evolve-cp20-JkQunsQK/release
work=$(mktemp -d)
install -m 755 ~/algo-evolve-runs/cp20-desktop-campaign/data/engine "$work/engine"
python3 -B tools/discovery.py export 76 ABC "$work/lead.json"
python3 -B tools/discovery.py replay "$work/lead.json" --exe "$work/engine"
```

Expect 2,240 births and a material hash beginning `52be4d1c`. The compact JSON uses bit masks A = 1, B = 2 and C = 4. In each cohort, arrays align to the same generation index. The distinct counts sum within-island counts. The archive retains full paths and first counterexamples.

## Recommendation for design review

**Checkpoint 22 — Controlled Research** should test whether the change that first preserved a value through a repeated read still contributes to the later two-channel service. Start from the actual ancestry of the four first ABC programs. Locate that transition on each branch, then freeze a matched reversion and restoration test before opening new diagnostics. Measure A, B and C independently, with status and charges. Record ambiguous edits and failures. Pair 30 is one origin. This distinguishes reuse from replacement of an earlier solution. A claim about improved odds of future discovery would require a separate descendant experiment.
