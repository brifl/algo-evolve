# Checkpoint 14 · What can six hours buy on robot1-x?

**The measured run took 393.27 seconds. CUDA computation and breeding accounted for 29.84 seconds.** There is substantial room for more independent populations. Verification, host reconstruction and moving the evaluation records impose real costs as well. The [next comparison proposed for review](checkpoint-14-review.md#one-recommendation-for-design-review) targets 32,000 fresh pairs, 12.5 times this sample. It needs new admission checks and a longer launcher.

## Measured wall time

Container `ae-cp14-cbe92d091433` ran from 2026-12-16 19:42:53.706 to 19:49:26.971 UTC, including the automatic offline summary. [Source e01cbdf](https://github.com/brifl/algo-evolve/commit/e01cbdfa3a2bd2e51cc03b69ce87bbeffe182070) used the [pinned Docker image](checkpoint-14-run.md), RTX 4090, driver 621.47, CUDA 13.5.1 with nvcc 13.5.79 and g++ 13.3.0. The [audit timers](results/checkpoint-14/audit.json) cover 2,560 pairs, 256 batches of 20 populations at slice 64 and 5,710 smaller evaluation requests. The independent checks after the operator run are outside this interval.

| Phase | Seconds | Share |
| --- | ---: | ---: |
| Setup including build and 41.86 s of tests | 64.54 | 16.4% |
| Selection, reconstruction and selection snapshots | 110.61 | 28.1% |
| Parent comparisons and fresh challenges by batch | 80.94 | 20.6% |
| Worker verification | 63.05 | 16.0% |
| Other worker time including control scoring and publication | 1.67 | 0.4% |
| After worker exit including second verification, analysis and summary | 72.46 | 18.4% |

Worker elapsed was 320.81 s. The final row is the residual from Docker wall time, including a small difference between the launch and container clocks. The automatic summary includes another full archive check. There is no separate stopwatch for measured-run bootstrap time. Setup is largely fixed per invocation. Selection, challenges, both verification passes and resampling grow with sample size.

- **Selection** produced 4,838,400 nonelite proposals at 43,741/s during that phase, or 12,303/s including the whole container. Of 62,914,560 selection traces, 60,239,033 completed normally. Selection spent 5,985,868,307 primitives and 6,956,828,798 first-touch credits. Within this phase, GPU compute and breeding took 25.04 s, blocking copies 0.98 s, parsing 1.80 s, host reconstruction and encoding 43.35 s and sealing and writing batches 14.66 s.
- **Evaluation** used 639,852 same-panel parent traces and 2,064,192 fresh traces including checks and controls. Together they spent 278,733,463 primitives and 571,143,186 total credits. The evaluation requests including controls took 4.80 s of GPU compute and 25.35 s of blocking copies. They moved 34.47 GB, versus 1.77 GB for selection. Challenge snapshots took 1.61 s. These nested timers overlap the phase totals.
- **GPU memory** stayed at 19,675,256 live bytes and a 19,845,376-byte arena across all selection batches, including active and offspring banks, trial state, edit scratch, histories and ledger. Reservation was 32 MiB steady and peak. With the context allowance, estimated peak was 544 MiB against 20 GiB. The measured context delta was 384 MiB. Maximum combined transfer per request was 6,918,560 bytes against 256 MiB staging. The workload stayed far below the 18–20 GiB full-load memory target. Memory use and summed kernel time do not measure GPU occupancy.
- **Host and disk** peaked at 1,461,452,800 cgroup bytes and 467,648,512 worker RSS bytes through worker exit against 8 GiB. Raw data used 336,008,820 bytes, including 320,715,913 in selection snapshots and 10,254,324 in challenge snapshots. The 9 GiB reservation allowed for large evidence and another GiB had to be free.

## Why the admission projection was so high

The [pre-run estimate](checkpoint-14-run.md#why-2560-pairs) allowed 1,520 s. It included the observed engineering times and an additional 1.908 s per batch for work scaled to primitive caps. That extra term with margin alone reserved about 659 s. Selection used 6.2% of its primitive cap. Checks used 27.9% of their trace allowance and 0.80% of their primitive cap. Calibration deliberately filled all those slots. The estimate also used slowest-batch costs, setup margin and a 180 s reserve. The operator's original time limit was honored.

## Planning range for the same workload

For a time-only extrapolation, take 64.54 s once and add (393.27 − 64.54) / 2,560 = **0.1284 s per pair**. This assumes the same hardware, task difficulty, challenge frequency, batch geometry and per-pair overhead. For a conservative comparison, keep 3.500542 s per ten pairs from calibration, apply 35% margin, add 114 s setup, 180 s reserve and 1.35 times the 11.316 s full-size analysis scaled linearly from 5,120 pairs. These are planning estimates. No scale beyond 2,560 was run.

| Pairs | At measured pace | Conservative planning estimate | Raw data at measured density | Current evidence reservation |
| ---: | ---: | ---: | ---: | ---: |
| 5,120 | 12 min | 45.5 min | 0.63 GiB | 17 GiB |
| 20,480 | 45 min | 2 h 47 min | 2.50 GiB | 65 GiB |
| 32,000 | 70 min | 4 h 19 min | 3.91 GiB | 101 GiB |
| 40,640 | 88 min | 5 h 27 min | 4.97 GiB | 128 GiB |

Six hours at the observed pace alone would suggest about **168,000 pairs**. That exceeds multiple current limits. The [launcher](../tools/checkpoint5.py) caps jobs at one hour and the [study](../tools/tournament_run.py) has a fixed scale list topping out at 5,120. The 128 GiB desktop quota would fit at most 4,064 full batches under the existing 1 GiB plus 32 MiB per batch reservation. The returned summary also holds whole-run counts and device plans in host memory. The 24-world contest and eight-world evaluation limits bound each request independently of total sample size.

At 32,000 pairs, the proposed study would have 64,000 populations and 60.48 million nonelite proposals. If 3% of pairs disagree, a difference near zero has a paired standard error of about 0.97 per 1,000, from 1,000 × √(0.03 / 32,000). At 2,560 pairs it is 3.42. This is a sensitivity calculation, not a prediction of the new arms' discordance. Calibration should include the new panels, the full-size summary, a verified interruption boundary and a six-hour hard stop. Preserve the global seal before opening any challenges. The largest opportunities for reducing time are the two host verification passes, host reconstruction and the many small evaluation transfers. Larger selections alone would leave those costs.

## Offline memory check

On robot1-x under WSL with Python 3.12.3, repeating only the archived count and plan records gave peak process RSS of 194,723,840 bytes for the original size and 1,885,650,944 bytes (1.76 GiB) for 32,000 pairs. This check covers comparing the counts, holding the plans and hashing the counts. It excludes the CUDA worker, the actual statistical analysis and cgroup page cache. It supplies no new observations. Repeat from the pinned archive with the following Bash block.

```sh
set -e
cd ~/algo-evolve-cp14-QsJy1dcF/experiment/evidence
for pairs in 2560 32000; do
  PYTHONPATH=../source/tools python3 -B - "$pairs" <<'PY'
import gzip, json, resource, sys
from pathlib import Path
from checkpoint5_summary import canonical, sha
from opportunity_run import archive
resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
n = int(sys.argv[1])
def copies(key):
    data = gzip.decompress(Path("raw/"+key+".gz").read_bytes())
    original = len(json.loads(data))
    k = original*n//2560
    return (json.loads(data) if n == 2560 else
            json.loads(b"[" + b",".join([data[1:-1]]*(n//2560) +
                       [canonical(json.loads(data)[:k%original])[1:-1]]) + b"]"))
rows = []
for i in range(0, n, 2560):
    rows.extend(archive(Path("raw/counts.gz"))[:n-i])
assert rows == copies("counts")
plans = copies("plans")
digest = sha(canonical(rows))
print(len(rows), len(plans), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024)
PY
done
```
