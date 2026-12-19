# Checkpoint 26 — Algorithm Discovery · Does timing protect a useful distinction?

**Ready for operator preflight on robot1-x.** The operator chose 512 matched starts and about three hours. One command builds, checks and launches. No measured run has started here. [Frozen variation](../configs/discovery/zero-spacing-v1.json) · [Inherited protocol](checkpoint-23-handoff.md) · [Reason for choosing order](checkpoint-25-review.md)

## Run on the desktop

Use the ordinary clean WSL checkout, the existing `algo-evolve-cp2:cuda13.5.1` image, Docker with GPU access and a free RTX 4090. Have at least 50 GiB free on the filesystem holding your Linux home, with 49 GiB still free at campaign admission. The runtime bounds are 48 GiB of evidence, 8 GiB host, 20 GiB attributable GPU memory and 256 MiB staging. Keep the earlier release directories and evidence intact.

```sh
cd ~/src/algo-evolve &&
git pull --ff-only &&
python3 -B tools/discovery_spacing.py start --budget-seconds 10800
```

Keep this terminal open until **Campaign detached**. The host waits for the engineering container to finish, verifies its receipt, checks the estimate and reuses the exact tested executable. It deducts preparation time from this invocation's budget. If the terminal disconnects during preparation, the same command can use an existing valid engineering receipt. The launcher refuses an existing campaign directory. Keep Docker running and the PC awake. No agent needs to supervise. Avoid pulling or editing this checkout until the handoff.

In a second terminal in the same checkout, use either command. Progress automatically switches from engineering to the measured campaign. Percentages and estimates apply to the current phase. Search completion precedes screening, confirmation and verification.

```sh
python3 -B tools/discovery_spacing.py progress
watch -n 15 python3 -B tools/discovery_spacing.py progress
```

After **campaign · success**, share only the text printed by the following command. It checks the publication receipt and reads the existing summary. The raw data stays on the SSD.

```sh
python3 -B tools/discovery_spacing.py read
```

Full status is available with `status` or `status --engineering`. If setup fails, bring back the error, progress and last 25 lines of the indicated worker log. Preserve the two roots under `~/algo-evolve-runs/` named `cp26-d-v1-engineering` and `cp26-d-v1-campaign`. Never remove a root to bypass a failed check. The engineering and campaign attempts each have their own launch record, logs and receipt. Check the container exit and diagnose any failure before resuming. Never restart a completed campaign.

```sh
python3 -B tools/discovery_spacing.py launch --resume
```

A resume checks the pins, prior exit and elapsed ledger. It uses remaining time and the same population, age and random coordinates. At the reserve the runner tries to pause at a durable boundary. If time ran out, an operator can explicitly authorize more with `launch --resume --extend-seconds 1800` for another 30 minutes. This preserves the sample. Partial campaigns yield no scientific result.

## Question and fixed design

On one archived path, changing the branch from operation to payload left ordinary answers and rank identical at birth 2,000. The first net saving arrived 20 births later. Regular challenges might prevent such a loss, or long gaps might allow simplifications that eventually help two-channel service. Neither direction is assumed. An adjacent effect on one path cannot estimate a useful gap length.

Use 512 fresh independent founder banks, copied once per pair into isolated 64-member populations. No migration, supplied instructions, past winners or direct rewards for representation. Retain the 16 private words, supplied operation and directly usable address, v2 traces, policy P, FF tariff, mutation, four-way tournaments and elite. Each island takes 4,096 transitions. The fixed totals are **1,024 islands, 264,241,152 nonelite proposals, 3,221,225,472 selection traces, 12,884,901,888 queries and 4,259,840 sampled slots**. End at that sample regardless of outcomes or spare time.

Each 128-generation block uses 128 distinct source coordinates. Generate ordinary panels at offsets 0–63 and panels with six zero replacements at offsets 64–127. Each arm consumes both ordered lists exactly once. Absolute generation still keys genetics. Sample bank 0 and every 64 births through 4,096.

| Arm | Order | Exposure in each 64-generation interval |
| --- | --- | --- |
| Clustered, even island | One list then the other | 64 ordinary or 64 zero panels |
| Spaced, odd island | Alternate individual panels | 32 of each |

Pair ID bits 0 and 1 choose the first list for Clustered and Spaced respectively. Each combination occurs 128 times. In each complete block the arms see identical requests, wallets, prices and answer frequencies, including 4,160 written nonzero, 448 written zero and 1,536 unwritten queries. The midway samples have different exposures by design. Phase is balanced across starts but fixed within a start. Interpret the comparison as an effect of these two orders. Other gaps and panel mixtures remain open.

## Freeze the evidence before looking

- A tests immediate recall, B adds rereads and replacement, C interleaves two addresses. Joint means both ordinary and written-zero versions. Freeze the first eligible sampled ordinary ABC, joint AB and joint ABC nominees plus terminal slot 0 before opening independent checks. Keep first-nominee failures. A later success cannot replace a failed first choice.
- **Primary** is verified first joint ABC. Require an eligible unseeded origin, path replay, confirmation on 1,152 traces, transfer on 2,304 traces including all ordered distinct address pairs from 4–15 for C, operation twins and private-state interventions for B and C. Retain the original [qualification rules](checkpoint-23-handoff.md). Two distinct fresh pair IDs with either arm verified establish recurrence in this study. Two siblings count once. Prior campaigns contribute no hits.
- Report all four paired counts, Spaced minus Clustered per 1,000 and a two-sided exact paired test at 0.05 for this primary endpoint. The interval concerns the Spaced share among discordances. Recurrence and directional evidence are separate. Even five discordances all favoring one arm give p = 0.0625. Sparse results are compatible with large effects. Other measures are descriptive.
- Every nominated joint ABC also faces 64 fresh operation twins, addresses 0–15 crossed with values 1, 2, 41 and 65,535. Keep 17 live at the next address modulo 16. Compare writing zero against reading with the same zero payload. Preserve failing trace indices, even for verified nominees. This additional boundary test limits generality claims and never changes the inherited milestone.
- Separate first sampled joint AB availability, disappearance, return and progression to joint ABC. At each interval starting with a passing slot, count **lost** if none pass at the next screen, **descendant** if any passing slot traces through all 64 parent edges to a prior passer, and **replacement** otherwise. Count returns after absence separately. Earlier AB on the verified ABC path uses the nominee's actual sampled ancestry. Availability is a screen observation. Intervening losses can be invisible. Never treat repeated intervals as independent starts.

## Review and engineering handoff

Use the short report first. For a specific island use `case ISLAND`. The local `report.json` holds the catalog, age curves, work and controls. Use `export ISLAND first_joint_ABC NEW_FILE` for a nominated case. Run `verify` only if independently rechecking the archive. It rebuilds the report from stored evidence without breeding. Preserve the source, launch, receipt, phase times, image, driver, toolkit and archive digest. Commit only compact verified results and the review. Update current state and the track backlogs on return.

[Checkpoint 27 — Engineering and Optimization](research-roadmap.md) should choose a bottleneck from complete elapsed time, search throughput, CPU, GPU activity, memory and evidence cost. Keep five workers, eight islands per batch and 16-round windows here. A larger batch or more workers must first win a matched engineering test on identical scientific results. Unused memory alone does not establish a throughput gain.

For Checkpoint 28 — Controlled Research, if AB appears and then vanishes, trace the first disappearance on a prespecified sample of paths across exposure changes. If AB persists but C stays rare, inspect the actual changes that let two values coexist. If several independent ABCs pass, compare their mechanisms and costs to direct indexing. Choose one question after reviewing the full denominator. Preserve opaque keys, hierarchical reuse and evolvability experiments for their stated triggers.

## Verification before handoff

The scalar build passed `tests/test_zero_spacing.py`, `test_zero_write.py`, `test_search_window.py` and `test_discovery.py` with the executable and `reference`, plus `test_zero_loss.py` with the executable. The new one-pair fixture produced search root `da3aa11cf51d07bd927edbf066bf56f2317a13fa94ddd0faa63eaf0ca1536106`. It exercises a split restart, changed hidden answers, stored evidence, export and replay. Tests include all four phase choices, upper pair IDs, ordered block equality, synthetic positive and slot-switching examples. An additional local CPU check published and reverified a fixture with simulated device telemetry. Docker calls were stubbed for the launch and duplicate-run checks.

Actual Docker, compilation in the image, CUDA parity and timing remain to be checked on robot1-x. The start command runs the new tests on reference and CUDA before calibration on separate keys. No measured start is permitted on a failed engineering receipt.
