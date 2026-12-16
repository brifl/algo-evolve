# Checkpoint 13 archive verification

The [review](checkpoint-13-review.md) uses the original [Checkpoint 12 experiment](checkpoint-12-run.md) on robot1-x. The CPU tools are pinned at [e661d62](https://github.com/brifl/algo-evolve/commit/e661d6214ea96a2ad42e8db94f791c242517637a). Keep both the archive and its source checkout read-only. There is no in-place summary step.

## Reproduce

First run only the [read-only archive audit](checkpoint-12-run.md#offline-verification) beginning with the Bash block that pipes `tools/checkpoint12_review.py` to SSH. All five output digests matched the committed Checkpoint 12 review. Stop on any mismatch.

Use a separate Linux checkout containing the tool commit. Build the CPU executable with `cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DALGO_EVOLVE_CUDA=OFF` and `cmake --build build --parallel 4`. The analysis reads the pinned inputs and writes to a fresh directory outside the experiment. On robot1-x with that build available the entry point is

```sh
python3 -B tools/checkpoint13.py build/algo-evolve ~/algo-evolve-cp12-R4aCSyj4/experiment/evidence "$(mktemp -d ~/cp13-XXXXXXXX)/results"
```

The tested workflow built in Ubuntu WSL with g++ 13.3.0 and sent the Linux binary and source to a fresh workspace on robot1-x. From the updated repository, set `cpu` to the path of the Release build directory, then run this in Bash. Compare the five output hashes to the local files.

```sh
cpu=build
set -eo pipefail
ctest --test-dir "$cpu" --output-on-failure -R '^(reference|archive_access)$'
{
  echo 'set -e'
  echo 'ev="$HOME/algo-evolve-cp12-R4aCSyj4/experiment/evidence"'
  echo 'work=$(mktemp -d ~/cp13-XXXXXXXX)'
  echo 'cd "$work" && pwd'
  echo "base64 -d <<'SRC' | tar xzf -"
  git archive --format=tar.gz e661d6214ea96a2ad42e8db94f791c242517637a | base64
  echo SRC
  echo "base64 -d <<'BIN' | tar xzf -"
  tar -C "$cpu" -czf - algo-evolve | base64
  echo BIN
  echo 'python3 -B tools/checkpoint13.py ./algo-evolve "$ev" results'
  echo 'cd "$ev" && sha256sum -c summary.sha256'
} | ssh -T -o BatchMode=yes robot1-x
(cd docs/results/checkpoint-13 && sha256sum analysis.json audit.json blocks.csv profiles.csv shortcuts.json)
```

The reference and archive tests passed. The [synthetic history](../tests/test_checkpoint13.py) checks unchanged transmission after rejection, library deletion, main restoration without regaining continuity, terminal exclusion and corruption rejection. The [reader](../src/access.inc) applies the recorded edits directly using the existing VM rules. It never calls parent selection. The only execution comparisons use original panels and separate copies, with breeding disabled.

The clean reproduction on robot1-x used CPU binary SHA-256 `c0099e6cb1f7795627fec29f0959099de2745d75cba225460e8f828a3af01e46`. All five files in `~/cp13-oqP1nhBx/results` matched the verified analysis in `~/cp13-LZiY8lrp/checked` byte for byte. Afterward the raw inventory still matched the original, and the Checkpoint 12 summary files and checksum list matched the preserved originals. Both pinned checkouts remained clean at `aaaf070`.

## Checks and outputs

- [Audit](results/checkpoint-13/audit.json) binds the pinned revision, 118 inputs, manifest, seal, raw inventory and source tables. The [reader and checks](../tools/access_archive.py) verified 12,288 populations, 155,647 saved material comparisons, all three continuity masks and 38,611 rejected edits. They compared every 97th distinct eligible parent with the reference sites request, 22 of 2,090 cached by canonical bytes, plus empty, full-definition and nested-call fixtures.
- [Block values](results/checkpoint-13/blocks.csv) retain all 4,096 block × timing × schedule rows. Opening columns cover generation 0. Main estimates include all nonelite destinations selected from the continuous main lineage at generations 1–14. Exact means uninterrupted whole-program identity. Changed includes any intervening library change. The after columns exclude the first hit itself and follow generation then destination order, including an opening hit as a stopping event.
- [Profile counts](results/checkpoint-13/profiles.csv) weight each observed library by the proposals it received. K counts eligible kinds, N insertion positions and O generated main opcodes. Both input ports have the [same two-site weight](library-access.md#measure-the-odds-on-a-new-draw). All four insertions were checked for eligibility and branch rebasing. Library bytes include definition headers.
- [Analysis](results/checkpoint-13/analysis.json) records the [paired calculations](../tools/checkpoint13.py). Exact fractions reconcile S, S₀, both paths and the original probe bounds before conversion to floating point. Resample 512 whole blocks with replacement, sharing indices across estimates. Use sorted mean indices 102 and 3,993. For pooled odds recompute the ratio of sums within each resample.
- [Shortcuts](results/checkpoint-13/shortcuts.json) retain six separate histories. Each includes losses, nonelite destinations and correction weights for the two routes. We count a shared draw once by block, generation and destination after checking that the two schedules supplied identical material. The edited copies remain controls. No raw history or challenge log is committed.
