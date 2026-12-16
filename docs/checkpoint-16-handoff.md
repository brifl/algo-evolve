# Checkpoint 16 · Tune execution before measuring evolution

**Engineering only.** Preserve the completed [panel-diversity campaign](checkpoint-15-review.md). Use its compact audit once, reusing the operator's output if available. Never relaunch the 32,000 pairs. Keep all raw evidence local. This handoff proposes calibration changes for the next study. The current launcher still uses fixed batch sizes.

## 1. Locate the bottleneck

Read the measured phase and nested device times. Compute and blocking-copy time can fall within a phase. Avoid adding overlapping intervals or interpreting those timers as occupancy. If necessary, sum only the selection reconstruction, parsing and evidence timers in the saved timing JSON. Choose the largest avoidable wall-time cost first.

Add an atomic progress file and a read-only status command to the campaign runner. Show phase, finished and planned batches, elapsed time, recent pairs per second, remaining time estimate or insufficient data, deadline margin and resource peaks. Include the CPU verification phase. Keep scientific outcomes sealed until completion. An inactive container with no completion receipt needs an explicit incomplete state.

## 2. Try a small number of physical schedules

Use the existing engineering seed and a short, bounded calibration window. Start with the fixed layout. Compare at most two alternatives chosen from the measured bottleneck. Allow the current layout to win.

- The [selection interface](../src/opportunity.inc) admits at most 24 populations per request. Current batches hold 20. The [evaluation interface](../src/dictionary.cpp) admits at most eight worlds. Measure these phases separately. Filling 24 slots requires changing how requests are packed. Raising only the preset cap leaves 20 inputs.
- If selection limits throughput, compare 20 against 24 using the same 60 engineering pairs. Reassemble logical pairs into unchanged ten-pair evidence batches. If transfers or host work dominate, test bounded double buffering or reducing redundant transfer or serialization first. Avoid concurrent mutation of the same evidence.
- Keep the candidate score independent of fitness. Compare complete verified pairs per wall second for matched work, including staging, parent and fresh challenges, evidence and verification. Use a warmup, alternate order and confirm a material win on a second timing sample. As a proposed default require at least 10% improvement on both samples to switch. Cap incremental tuning at five minutes and retain the baseline on inconclusive timing. A correctness failure blocks admission.

## 3. Freeze the winner

Require identical program bytes, parent choices, histories, ledgers, seals, challenge answers, pair flags and charges on the same engineering inputs despite different physical grouping. Include a partial last request and interrupted publication. Pins, logical IDs, global selection seal, RNG domains, sample size and held-out cases remain unchanged. Record the machine, image, chosen profile, candidates, measurements, reason and resource margins before admitting any measured run. Include calibration time in the deadline. Keep existing VRAM, RAM, staging and disk limits and refuse admission when the fixed sample will not fit.

The goal is useful throughput. Spare VRAM permits a trial. Throughput and correctness decide the winner. Defer any mid-run changes until a separate restart and parity test covers them.

**Stop for review** with a compact hardware comparison, the status command, and a recommendation. Leave the next scientific campaign unlaunched.
