# Checkpoint 15 · Does varying examples within a generation produce more reliable winners?

**Completed on robot1-x. Do not relaunch.** See the [result and offline correction](checkpoint-15-review.md). The [Checkpoint 14 brief](results/checkpoint-14/brief.md) shows why. Of 74 T4 final winners with perfect selection scores, 36 passed the independent screen. In 10 of 11 T4 populations where a confirming first choice gave way to a failing winner, undoing the last change restored the behavior. A cheaper program could get every training answer right and still lose a capability.

The [runner](../tools/campaign.py) builds, tests, calibrates, admits or declines the full sample, executes once and writes a short report unattended. The reference and synthetic checks have passed. The first Docker/CUDA campaign completed on the desktop. No previous measured study needs to be executed again.

## Operator on the 4090

The following launch instructions are historical. The [read-only audit](checkpoint-15-review.md#correct-one-diagnostic-from-disk) is complete. Its results are already recorded.

Use a clean, current `main` checkout in WSL on robot1-x with Docker running and the [Checkpoint 14 image](checkpoint-14-run.md) still installed. Keep the old evidence checkout pinned. Allow at least **102 GiB free** on the filesystem backing `$HOME` after setup, plus room for the source copy and calibration. Keep the machine awake. At the repo root run once.

```sh
python3 -B tools/campaign.py launch panel-diversity
```

Save the container name printed at launch. The terminal and both model sessions can close. Docker handles the work. The limit is **21,600 seconds including setup and calibration**. The job ends on completion. [Past timings](checkpoint-14-scale.md) suggest roughly 70 minutes at the measured pace or 4 h 19 min under conservative assumptions for the old workload. The new scheduling and reporting costs need measurement. Leave the remaining time unused.

After Docker exits successfully, run the following command from the same repo and user account. It checks four small files and prints the result.

```sh
python3 -B tools/campaign.py read panel-diversity
```

The original selection-panel counter was defective. Use the audit above for that field. If the container is still active, leave it alone. A failed command, admission refusal, timeout or absent completion receipt means **no result**. Keep `$HOME/algo-evolve-runs/panel-diversity` intact. The launcher refuses to reuse it. Check the container exit code, `evidence/summary.md`, `evidence/status.json`, then the last 15 lines of `evidence/worker.log` if necessary. Report the failing check and last completed phase. There is no automatic resume or relaunch. Preserve sealed batches for diagnosis.

## Frozen comparison

The [recipe](../configs/studies/panel-diversity.json) sets **32,000 independent matched pairs**, 64,000 populations, 60,480,000 nonelite proposals and 786,432,000 selection traces. This is 12.5 times the previous number of pairs. With 3% discordance a near-zero paired difference would have an estimated standard error of about 0.97 per 1,000. This assumption motivates scale and makes no prediction about the effect.

Keep the [late, full-price reader task](tournament-v1.md#assignment), the supplied partial reader, 63 residents, width four, 16 generations, one elite, selection rank, evaluation, mutation and logical costs fixed. Pair IDs 0–31,999 share the same draws and priority streams. Use selection seed 150011, fresh seeds 150012 and 150013. Engineering seed 150001 and its challenges stay out of the sample.

| Arm | Source generation offsets across six price and wallet settings |
| --- | --- |
| Repeat | 0, 0, 0, 0, 0, 0 |
| Spread | 0, 8, 1, 9, 2, 10 |

For each setting take both the retention and update trials from generation `(g + offset) % 16` of the same base schedule. Every setting sees **exactly the same multiset of histories** in both arms over 16 generations. The first two traces remain identical at each generation. Spread exposes three ordinary phases, three endpoint phases and at least one nonzero-to-zero update every generation. This refines the [original suggestion](checkpoint-14-review.md#one-recommendation-for-design-review) by controlling even the individual examples. The final election also sees a different panel. An advantage can reflect differences in discovery, persistence or final selection.

**One primary outcome.** Score the original final winner of every population. Supplied material and any failure count as zero. Require normal completion and every answer correct on 96 fresh service and 64 confirmation cases. Seal both arms for all pairs before opening fresh evaluation. Preserve the [controls, parent comparisons, targeted replay and intervention](tournament-v1.md#screen-and-decision). A corrected copy never earns credit.

Report the four paired counts, rates, Spread minus Repeat per 1,000 and a two-sided exact paired test at 0.05. The interval in the JSON describes Spread's share of discordant pairs. Favor the higher arm only if the fixed test passes. Otherwise retain Repeat and report uncertainty. No interim decisions, resizing, changing the primary outcome or replacing failed cases.

First perfect non-founder, either choice, first-only and final-only outcomes, prior reversions, service shortcuts, primitive work and bill are diagnostic. First and final may come from different branches. A confirming prior is evidence about one edit. These probes cannot prove continuous retention, autonomous invention of a dictionary or faster adaptation to new tasks. Deletion and second-key probes stay separate.

## Reusable workflow

| Component | Responsibility |
| --- | --- |
| [Study definition](../tools/paired_protocol.py) | Change either width or six phase offsets in a small JSON recipe. Bind the endpoint, target and disjoint seed families. A new scientific factor needs its own generator and invariance tests. |
| [Hardware settings](../configs/campaigns/panel-diversity.json) | Bind the recipe hash, Docker image and operator's limit. Older launchers retain their original limits. |
| [Execution](../tools/tournament_run.py) | Keep both arms together in batches of ten pairs, commit all selections, score, validate the ledger and emit checked pairs in order. Score each changed step's parent on that child's actual panel. |
| [Export](../tools/experiment.py) | Stream checked outcomes and selected candidate IDs to disk. Publish an atomic directory only after the complete pass. Retain batches, compressed device records and the raw inventory locally. |
| [Analysis](../tools/paired_results.py) | Read ordered CSV or gzip rows with the Python standard library. Validate count, IDs, flags and digest. Run the same [exact test](../tools/paired_stats.py) on the compact table without starting the VM. |

For another paired reader study, choose a new name and unused seed families. Add the two JSON files, validate the comparison with `tools/experiment.py plan`, and use the engineering smoke command before authorizing a new campaign. Keep the checkpoint number out of the scientific logic. This runner covers the present dictionary family. More general environments can reuse the execution plumbing and the paired outcome format independently.

The desktop preflight checks the pinned image, immutable checkout, build, CTest including reference and CUDA engineering checks, context size, 8 GiB host limit, 20 GiB device ceiling, 256 MiB staging and 101 GiB evidence reservation. Six padded engineering batches exercise every parent and challenge slot. Charge the slowest batch of each phase, extra compute scaled to work caps, 35% margin and 420 seconds of reserve. Check remaining time before and after building the full manifest. Save source, executable, image, inputs, calibration estimate and manifest digest before measurement. A failed gate leaves the fixed study closed.

The CPU validates each measured batch once. The supervisor checks the compact table and receipts. No automatic second archive audit or full CPU simulation. The worker streams device records and retains per-batch timers and seals. Compare compute, transfer and verification times separately. [Checkpoint 14](checkpoint-14-scale.md#measured-wall-time) measured only 29.84 seconds of compute and breeding in 393.27 seconds wall time. Larger batches alone may do little for throughput.

## Small reports and selective inspection

These commands inspect published data or plan work without executing a simulation.

```sh
python3 -B tools/experiment.py plan configs/studies/panel-diversity.json
python3 -B tools/paired_results.py docs/results/checkpoint-14 --cases lost --limit 3
```

After a successful campaign, use a specific filter only when a question calls for it.

```sh
dir="$HOME/algo-evolve-runs/panel-diversity/evidence/raw/study/results"
python3 -B tools/paired_results.py "$dir" --json
python3 -B tools/paired_results.py "$dir" --cases lost --limit 3
```

`lost` returns cases with first-only success in either arm. `left`, `right`, `both` and `neither` refer to the primary endpoint. `choices.csv.gz` provides block, arm, choice, root, location, program hash, scores, prior pass and costs. Read the specific batch at index `block // 10` only when the table cannot answer a question. For a missing export with a complete raw study, `python3 -B tools/experiment.py compact RAW_STUDY NEW_DIRECTORY` reconstructs the tables offline. It cannot certify the original launch.

For engineering only, `python3 -B tools/experiment.py smoke configs/studies/panel-diversity.json NEW_DIRECTORY --exe build/algo-evolve` uses two reference pairs. CTest already exercises the pipeline. Avoid repeating it during a routine results review.

## Codex on return

Read the verified summary first. Inspect `evidence/report.json` only for provenance, timing and the primary contrast. Keep the evidence directory local. Commit the brief, compact machine-readable report and one recommendation. Explain whether the result suggests different discovery rates, more robust winners, or an unresolved tradeoff. Identify one specific mechanism worth a targeted test, or state why the data do not discriminate. Stop for design review before another campaign.
