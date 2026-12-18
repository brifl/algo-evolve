# Checkpoint 22 — Controlled Research · Verification record

**Complete on robot1-x.** One offline archive pass and one opening of the fixed intervention cases. No new births. Use the [brief](results/checkpoint-22/summary.md), [review](checkpoint-22-review.md) and [results](results/checkpoint-22/results.json) first.

## Engineering checks

```sh
ruff format --line-length 100 --check tools/reread*.py tests/test_reread.py
ruff check tools/reread*.py tests/test_reread.py
cmake --build build --parallel 3
ctest --test-dir build -j 3 --output-on-failure
```

The CPU build passed 21/21 tests. [The fixture](../tests/test_reread.py) also passed with the archived scalar engine in Docker on robot1-x before the archive pass. It checks shifted and overwritten sites, jump targets, damaged inverses and controls, slot mismatches, cache reuse, separate recoveries and simultaneous acquisition. An engineered destructive read produced 192 selective losses and zero reverse losses. A broad failure received its own classification.

## Frozen order of operations

1. [Reader b37b515](https://github.com/brifl/algo-evolve/commit/b37b5156c68ad058abff470b9ccfd27ca25e0a80) ran `python3 -B tools/reread.py freeze /source /out/study` under the [pinned analysis](../configs/analyses/reread-reuse-v1.json). It checked the completed campaign, original review, report, study, database, engine, schedule and pool identities. It reconstructed the four ABC packages and verified 11,712 recorded edges, 11,716 occurrences including founders, all 187 sampled materials and screen masks, and four endpoints. No population search ran.
2. Of 5,967 distinct materials, 349 reused bound screen verdicts. Early rejection on the remaining 5,618 used 398,016 traces, 397,998 normal completions, 12,599,981 work and 19,350,699 credits. The [plan](results/checkpoint-22/plan.json) records the source and package hashes, paths, full transition histories, canonical event programs, proposed local inverse and exclusions. The freeze took about 3.4 seconds.
3. The plan was committed, pushed and verified at [6131592](https://github.com/brifl/algo-evolve/commit/61315922f2cf748220b9f0be134367e06be8a0d8) **before** opening the outcomes. With the same tools tree and byte-identical plan, `python3 -B tools/reread.py measure /source /out/study` opened the cases once, taking under one second including Docker startup. An exclusive opening marker prevents a second measurement in the study directory.
4. Across seven event comparisons, 23,424 scalar trials consumed 959,616 work and 2,247,312 credits, including controls and the paired diagnostics. A separate check summed the saved work, bill and first touches, compared the full control records and checked endpoint outputs against a last-write table. All matched. Rebuilding the JSON from the sealed evidence produced identical bytes.

Both operations used the CPU-only Docker limits and image below, with a separate clean revision mounted read-only at `/work`, `~/algo-evolve-runs/cp20-desktop-campaign` mounted read-only at `/source` and a separate output directory. The pinned engine ran from a hash-checked temporary copy. The [original release](checkpoint-20-run.md#operator-commands) remains at `3030c9f`. The database, report and engine hashes still matched after measurement.

## Rebuild the compact results

The four packages, per-birth materials, edits, verdicts, raw trials and seals occupy about 7.1 MiB in `~/algo-evolve-cp22-uUv3Funa/local/study` on robot1-x. Keep them there. This tested command reads that directory and the frozen checkout. It needs neither the original archive nor a VM execution. Each invocation writes into a fresh directory.

```sh
set -eu
cd ~/algo-evolve-cp22-uUv3Funa/frozen
copy=$(mktemp -d "$PWD/../reduction.XXXXXXXX")
docker run --rm --init --network none --read-only \
  --memory 2g --memory-swap 2g --tmpfs /tmp:exec,size=128m -e HOME=/tmp -e GIT_OPTIONAL_LOCKS=0 \
  --user "$(id -u):$(id -g)" -v "$PWD:/work:ro" \
  -v "$PWD/../local/study:/sealed:ro" -v "$copy:/out" -w /work \
  sha256:a20954ab77315a31dfc06e94ca4006cca24f8dc9d453fcb1d016b9183d75eb2b \
  timeout 180 python3 -B tools/reread.py reduce /sealed /out/summary
cmp "$copy/summary/results.json" ../local/summary/results.json
sha256sum "$copy/summary/results.json"
```

Expected SHA-256 values for the files consumed and produced by the [reducer](../tools/reread.py) are below.

| File | SHA-256 |
| --- | --- |
| `plan.json` | `09ba82de5476f9b6368c5309ff9faefc09b8b14d8a7f007056ee99353b87468d` |
| `receipt.json` | `1ad949dffc488c0acb0935c649391499c1bcf7c39d6d518cf740edabf8408541` |
| `observations.gz` | `c884d3c18a8cf0fa5eb9893bb9e07d83a38c3dfe8f7f264cecf56f808e26958b` |
| `results.json` | `047fb1b1f9cbc3446ba0313367ec0ed2bc225c976c0057b61c6928a366d3b5f0` |
