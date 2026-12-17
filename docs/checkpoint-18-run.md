# Checkpoint 18 · Verified archive pass on robot1-x

**Complete.** [Review](checkpoint-18-review.md) · [Brief](results/checkpoint-18/summary.md) · [Totals](results/checkpoint-18/report.json) · [Implementation 90923ba](https://github.com/brifl/algo-evolve/commit/90923ba0d24f75ccbb22198da87c100ecf07d0e9) · [Configuration](../configs/analyses/service-ties-v1.json)

## Read or verify without the GPU

In Ubuntu on robot1-x, use the saved source. The verifier checks the compact receipt, local inventory and score table, reconstructs the comparisons and compares every total and the brief. Case lookup returns at most two arms and two panels. A null arm had no repair. Its alternative choices and costs were never scored.

```sh
cd ~/algo-evolve-runs/service-ties-v1/source
python3 -B tools/service_ties.py status
python3 -B tools/service_ties.py read
python3 -B tools/service_ties.py verify
python3 -B tools/service_ties.py case 30765
python3 -B tools/service_ties.py case 30741
```

The run exited zero without an out-of-memory event. All four completion checksums passed. Verification reproduced 32,000 pairs, including 1,201 pairs with at least one available bank and 313 with both. Every one of 3,028 Full elections matched the archived slot and hash. A separate calculation from the local scores checked the three rankings, exact tie fractions, miss stages, switches and paired cost sums. The original Checkpoint 17 receipt, database and executable hashes still matched after the run.

| Artifact | SHA-256 |
| --- | --- |
| Published report | `fb504c54d6708b5f974c1cbbc0ffe3d3176ee43f8ad4a40f1bdb53342b9fd918` |
| Published brief | `07d82ca725bcbbd2cd5b6857ccb1a75c4fb63abbe6c392be77be4e02c5b6c0dd` |
| Local score table | `37b73b3f3e7fa5c3f14efb0d635f05f4913e5262c0217ff58c27b1eea7ac7963` |

## How the run was verified

The reference build passed `ctest --test-dir build -R service_ties_reference --output-on-failure`. [Fixtures](../tests/test_service_ties.py) exercised the three-slot hand calculation, zero-hit deferral, clones, a supplied winner, skipped banks, both switch directions, service defeat, incorrect identities, short batches and verdict changes. The following commands launched the engineering fixture and then the single archive pass from the clean implementation checkout. Both destinations are exclusive. These are historical commands.

```sh
python3 -B tools/service_ties.py launch --engineering
python3 -B tools/service_ties.py launch
```

[Docker](../tools/service_ties.py) mounted the original archive and source read-only. The 18-pair fixture scored 33 synthetic available banks. All CUDA scores matched the cold CPU reference, with 49,128 of 50,688 logical traces executed. The fixture took 2.96 s including setup. Scaling its 0.498 s of scoring and reduction from 17 to 1,201 selected IDs suggested about 38 s with setup. The operator authorized six hours. The analysis stopped at the fixed sample.

[Bank loading](../tools/bank_scores.py) checked the exact Checkpoint 17 report, database seal, flags, case index, preset, VM and required cases. It read the flags in order, reconstructed the two fresh panels for each selected ID and checked both panel hashes, case proof and saved flags. It verified program bytes and reused scores only for the same program hash and panel digest. No population, historical selection or validation VM run was needed.

The 5,096,321-byte local `evidence/raw/scores.jsonl.gz` contains a binding header followed by one row per selected pair. Each bank maps slot to material hash and archived priority. Each material maps to its saved verdict followed by Repeat and Spread scores. Score fields are present hits, absent hits, completions, expense, bytes, work and bill. The panel pass bit is discarded. [Ranking](../tools/tie_report.py) computes all choices before consulting held-out verdicts. A supplied winner fails without replacement.

## Check which banks left the choice open

This descriptive check counts banks with both passing and failing programs tied for best service. In training order Repeat then Spread, the fresh Repeat panel gave 216 and 412 such banks. Fresh Spread gave 9 and 18. Run from the saved source above.

```sh
PYTHONPATH=tools python3 -B - <<'PY'
from collections import Counter
from bank_scores import records
from service_ties import TABLE, destination, read, inspect
from tie_report import ARMS, choose

out = destination(False) / "evidence"
inspect(out)
r = read(out / "report.json")
counts = Counter()
for pair in records(out / "raw" / TABLE, r["freeze"]["binding"], r["verified_pairs"]):
    for arm, bank in pair["banks"].items():
        entries = [pair["programs"][h] for h in bank["slots"]]
        for j, panel in enumerate(ARMS, 1):
            _, groups, _ = choose([e[j] for e in entries], bank["priority"])
            if len({entries[i][0] for i in groups["priority"]}) == 2:
                counts[panel, arm] += 1
print(counts)
PY
```

## Execution costs

The RTX 4090 ran the Checkpoint 17 binary with CUDA 13.5.79, driver 621.47 and the pinned image in the report. Launch through worker exit took **15.918 s**, including 13.840 s for loading and scoring and 0.453 s for reduction. That is 190 rescored elections/s end to end. Device plans recorded 0.978 s compute and 1.800 s blocking transfers in 909 calls.

| Election coverage | Traces | Primitive work | Bill |
| --- | ---: | ---: | ---: |
| Logical slots | 2,325,504 | 223,397,807 | 487,176,464 |
| After reusing 43,184 scores | 1,807,296 | 172,780,851 | 375,252,818 |

Requests stayed within eight worlds. Peak live payload was 3.56 MiB, reserved and peak reserved memory 32 MiB, estimated attributable peak 544 MiB against 20 GiB. This small workload stayed below the full-load target. Host peak was 325.75 MiB against 8 GiB. The raw inventory occupied 5,227,784 bytes against a 1 GiB allowance.

## Winner costs on the same 12 traces

Only available banks contribute. Expense charges the opening wallet for an incomplete trace. Ranking defers expense and size when the minimum hit count is zero. The table retains actual charges before deferral. Mean bill and expense agreed in every cell here. Validation costs play no part.

| Panel | Training | Banks | Rule | Work | Bill | Expense | Bytes |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| Repeat | Repeat | 595 | Full | 1198.2 | 2718.8 | 2718.8 | 171.2 |
| Repeat | Repeat | 595 | Expense | 1198.2 | 2718.8 | 2718.8 | 184.3 |
| Repeat | Repeat | 595 | Priority | 1225.7 | 2775.2 | 2775.2 | 188.8 |
| Repeat | Spread | 919 | Full | 1200.4 | 2714.1 | 2714.1 | 170.0 |
| Repeat | Spread | 919 | Expense | 1200.4 | 2714.1 | 2714.1 | 184.6 |
| Repeat | Spread | 919 | Priority | 1225.2 | 2772.9 | 2772.9 | 189.2 |
| Spread | Repeat | 595 | Full | 1209.0 | 2754.1 | 2754.1 | 169.3 |
| Spread | Repeat | 595 | Expense | 1209.0 | 2754.1 | 2754.1 | 187.2 |
| Spread | Repeat | 595 | Priority | 1228.6 | 2780.8 | 2780.8 | 189.1 |
| Spread | Spread | 919 | Full | 1210.5 | 2751.8 | 2751.8 | 168.5 |
| Spread | Spread | 919 | Expense | 1210.5 | 2751.8 | 2751.8 | 188.1 |
| Spread | Spread | 919 | Priority | 1226.0 | 2775.3 | 2775.3 | 189.1 |

Mean paired differences below are Priority minus Full, computed before rounding. Spread on Repeat training had no rescues or losses. The [report](results/checkpoint-18/report.json) stores exact before, after and difference sums with denominators for all three contrasts under `study.cells[training][panel].changes`. The order is work, bill, expense and bytes.

| Panel | Training | Group | Banks | Δ work | Δ bill | Δ expense | Δ bytes |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Repeat | Repeat | Available | 595 | +27.5 | +56.3 | +56.3 | +17.7 |
| Repeat | Repeat | Rescue | 113 | +52.1 | +155.7 | +155.7 | +20.0 |
| Repeat | Repeat | Loss | 6 | +44.0 | +44.0 | +44.0 | +10.7 |
| Repeat | Repeat | Both pass | 444 | +21.6 | +30.4 | +30.4 | +17.3 |
| Repeat | Spread | Available | 919 | +24.8 | +58.8 | +58.8 | +19.2 |
| Repeat | Spread | Rescue | 205 | +46.7 | +150.4 | +150.4 | +18.8 |
| Repeat | Spread | Loss | 15 | +33.2 | +98.2 | +98.2 | +14.9 |
| Repeat | Spread | Both pass | 634 | +17.3 | +26.9 | +26.9 | +18.9 |
| Spread | Repeat | Available | 595 | +19.6 | +26.7 | +26.7 | +19.8 |
| Spread | Repeat | Both pass | 595 | +19.6 | +26.7 | +26.7 | +19.8 |
| Spread | Spread | Available | 919 | +15.5 | +23.6 | +23.6 | +20.7 |
| Spread | Spread | Rescue | 1 | 0.0 | +390.0 | +390.0 | +20.0 |
| Spread | Spread | Loss | 1 | +45.0 | +433.0 | +433.0 | +28.0 |
| Spread | Spread | Both pass | 917 | +15.5 | +22.7 | +22.7 | +20.6 |
