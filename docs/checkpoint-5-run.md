# Checkpoint 5 operator run

Use the existing Ubuntu WSL shell on **robot1-x**. The prepared checkout and image are local to that PC. Allow at least 21 GiB free on the 4090 before launching. The first short launch recorded only 490 MiB free. The launcher leaves other GPU jobs alone.

```sh
cd ~/algo-evolve-cp5-9JhYDAEJ/source && python3 tools/checkpoint5.py launch --machine desktop --mode full --seconds 3600 --revision d4f08a0703b433f2647d2c9bb20552ee001a809c --image-id sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b --out "$HOME/algo-evolve-cp5-9JhYDAEJ/full"
```

This uses the [existing Docker image](checkpoint-3-handoff.md#one-docker-toolchain-two-run-sizes) by digest and checks the Git revision before cloning the committed tree to a read-only mount. It creates a fresh output directory. A second invocation with the same path refuses to overwrite it. The desktop uses Docker Desktop with `--gpus all`. The laptop path uses the WSL GPU device and libraries on FLEXO's Ubuntu Docker Engine.

Docker runs detached. Leave Docker and the PC running. The command prints the container name and a `docker wait` command for retrieving its exit status. The process stops on the first failure or after the fixed matrix. A one-hour limit includes build, tests, measurement and reporting. The supervisor reserves two minutes for shutdown and summary, sends SIGTERM to the process group at the cutoff and allows eight seconds for an in-flight save. An outer timeout bounds the entire container command. No work is added to fill time.

## What it measures

The [launcher](../tools/checkpoint5.py) builds Release for SM 89, runs CTest, measures the change in free memory around primary context creation using two readings from the same GPU counter, and calibrates one 256-member, 4,096-site world. It records warmup and the rounded allocator reservation separately. GPU use by other processes can affect the context estimate. The plan uses the conservative context allowance and checks it against the observed delta plus warmup. Admission uses the lower of the ceiling and available device memory after headroom. It also checks host RAM, disk space and a projected job-wide disk bound. The Docker memory cap matches the preset.

The plan freezes the following jobs in `matrix.json` before measuring them.

- The supplied learner runs on replicate 0 at slice 7, then on all 16 development replicates on reference and CUDA. All-zero and true feedback share the same points. There is no search.
- Kernel measurements use seed 1, domain 1 and consecutive replicate IDs from 0. Each population has 256 members and eight lanes per member. Widths 4 and 64 cover both VM programs and rings of 5, 256 and 4,096 sites. The largest ring also runs at width 256 and the whole-world width that fits a projected 19 GiB peak. The summary includes the next width rejected by the planner. A narrower allocation fails the job.
- Recall uses the existing empty-library generator and eight scored generations. Start with four 32-member replicates at width 3. Compare four and 32 independent 256-member populations at widths 4 and 32. Each case has five pairs, alternating arm order, with reporting every generation and periodic saves disabled or every two generations. All runs publish a final checkpoint. A fresh process resumes the baseline at width 1 and slice 7 and checks all four archived history digests.
- All measurements and raw logs stay local. Successful exit requires complete pairs, state and work parity, equal logical histories, matching hashes, and successful recovery. Rejected admissions, partial records and interrupted runs remain visible. A hard interruption before the report can be diagnosed with the same offline command.

## Read the result

Read `~/algo-evolve-cp5-9JhYDAEJ/full/evidence/summary.md` first. Verify the JSON hash, regenerate from local files without Docker or a GPU, then compare with the original checksum.

```sh
cd ~/algo-evolve-cp5-9JhYDAEJ/full/evidence
sha256sum -c summary.sha256 && saved=$(cat summary.sha256) && python3 ../source/tools/checkpoint5.py summarize . && printf '%s\n' "$saved" | sha256sum -c -
```

The [offline verifier](../tools/checkpoint5_summary.py) checks the plan and each completed folder against the recorded index. The hashes detect accidental changes. They do not authenticate the machine. Inspect `status.json`, `worker.log` and the last job's `out/checkpoints/latest` if a run stopped. Use a fresh destination for a retry. A failed preflight only has launch and hardware records.

## Prompt to return with

> Resume Checkpoint 5 in brifl/algo-evolve. Read AGENTS.md and docs/checkpoint-5-run.md. On robot1-x read ~/algo-evolve-cp5-9JhYDAEJ/full/evidence/summary.md first. Verify the saved checksum, pinned revision and image, regenerate the summary locally and compare its digest. Report incomplete jobs before interpreting results. Compare paired control and recovery evidence with FLEXO, distinguish kernel from end-to-end throughput, identify the bottleneck and recommend a sustainable dictionary-study budget. Commit the compact evidence and review, push main and verify the SHA. Keep raw data local and stop before discovery search.
