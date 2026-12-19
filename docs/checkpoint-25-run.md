# Checkpoint 25 — Controlled Research · Offline verification

**Complete on robot1-x.** [Review](checkpoint-25-review.md) · [Protocol](checkpoint-25-handoff.md) · [Pins](../configs/analyses/zero-loss-v1.json) · [Event](results/checkpoint-25/plan.json) · [Results](results/checkpoint-25/results.json)

## Rebuild the compact results

Use the retained study with the clean analysis checkout at [`d285aa3`](https://github.com/brifl/algo-evolve/commit/d285aa35f47036dcefada3abf66caeefe60bad25). This is the verified command on robot1-x under WSL. It requires neither the archive nor a VM. The reducer checks the committed plan, tool tree, exact inputs, reconstructed event, intervention equivalence, measurement receipt and both compressed digests. It refuses to overwrite a result.

```sh
set -e
cd ~/algo-evolve-cp25-spTev8Zv
out=$(mktemp -d)
python3 -B frozen/tools/zero_loss_results.py reduce study "$out/results.json"
cmp results.json "$out/results.json"
echo "b09e9ddf9cef86aac59b6c0e8a245efca876b02784e8d3cb3ee61291b8abbd03  $out/results.json" | sha256sum -c -
```

Repeated reductions were byte-identical and printed `no_immediate_saving`. The measurement receipt and raw records stay under `study/` on the operator SSD. The [plan](results/checkpoint-25/plan.json) binds `paths.gz` and the [compact JSON](results/checkpoint-25/results.json) binds `observations.gz`. The two compressed files occupy under 1 MiB together. Corrupting temporary copies of the plan, paths and observations independently caused refusal before publication in all three tests.

In the JSON, `rank` counts child wins, ties and losses. Each snapshot's `rank_range` lists the minimum and maximum for each rank field. Costs are sums across panels unless labeled mean or range.

### Check changes hidden by total hits

From the same directory after verifying the digests, compare full trials on Nonzero and count changed query values on Zero. The two flags are parent and child correctness. This yielded 448 written-zero hits lost, 37 different wrong nonzero answers and 27 corrected nonzero answers. No unwritten answers changed.

```sh
python3 -B - <<'PY'
from collections import Counter
import gzip
import json

def load(name):
    with gzip.open("study/" + name + ".gz") as f:
        return json.load(f)

data, obs = load("paths"), load("observations")
path = data["paths"][0]["materials"]
a, b = [obs["materials"].index(h) for h in path[15:17]]
for arm, panels in obs["panels"].items():
    totals = Counter()
    for cases, rows in zip(data["inputs"]["panels"][arm], panels, strict=True):
        before, after = (rows[i]["trials"] for i in (a, b))
        if arm == "Nonzero":
            assert before == after
        changes = Counter()
        for case, p, q in zip(cases, before, after, strict=True):
            written = set()
            answers = iter(zip(p["outputs"], q["outputs"], strict=True))
            for frame, (op, k, _, _) in enumerate(case["ports"]):
                if op:
                    written.add(k)
                    continue
                x, y = next(answers)
                want = case["answers"][frame]
                if x != y:
                    kind = "nonzero" if want else "written zero" if k in written else "unwritten"
                    changes[kind, x == want, y == want] += 1
        assert changes.total() == (8 if arm == "Zero" else 0)
        totals.update(changes)
    print(arm, totals)
PY
```

## Engineering checks

From the source root in Linux or WSL, all 24 reference tests passed, including the earlier v1 reader. The directed test also passed against a temporary executable copy of the archived engine on robot1-x.

```sh
cmake -S . -B build
cmake --build build --parallel 3
ctest --test-dir build --output-on-failure -j3
python3 -B tests/test_zero_loss.py build/algo-evolve
```

The [constructed controls](fixtures/zero-loss-v1.json) covered engineering seed 230001, pair 0, rotations 0–5, both arms, scalar slices 1, 7 and 64 and the published B read/write twins. The delayed route saved 0, 0 and 32 ordinary credits. The immediate route saved 80. Tests also exercised a transient recovery followed by a broad exit, no exit, corrupt ancestry and digests, failed restoration, a changed wrong C answer, mixed cost signs and a VM-free ledger.

## Recorded execution

The original [Checkpoint 23 — Algorithm Discovery](checkpoint-23-run.md#verified-completion) release and archive were mounted read-only in a private Linux namespace. Docker was unavailable in the robot1-x WSL session. Python 3.12.3 used the pinned scalar engine from the archive with a temporary executable copy. All study writes went to a separate directory. No population was bred, no GPU run launched and no campaign was rescreened.

Two pre-freeze attempts stopped before writing a plan or measuring outcomes. The decoder cached tuples while replay returned JSON lists. The edit boundary now makes mutable rows with byte identity preserved. A second check compared a scalar call count with CUDA's null field. The original v2 [row comparator](../tools/zero_lineage.py) checks all shared fields, including trial digests. The masks agreed. Both corrections passed engineering checks before the successful freeze.

These commands document the completed stages. They are **not needed for reduction**. In `~/algo-evolve-cp25-spTev8Zv`, `blind/` pins [`3a59079`](https://github.com/brifl/algo-evolve/commit/3a5907959d0ed013497942a86f8ef4f6a575d1b8). The archive reader requires read-only mounts, a clean release at `6a57381`, no SQLite journal, completed campaign receipts, and the frozen source hashes. The first stage requires a nonexistent study directory.

```sh
cd ~/algo-evolve-cp25-spTev8Zv
unshare -Ur -m bash -ec '
mount -o bind,ro "$HOME/algo-evolve-runs/cp23-d-v1-campaign" archive
mount -o bind,ro "$HOME/algo-evolve-cp23-JqFylfzg/release" release
export PYTHONDONTWRITEBYTECODE=1
time timeout 180 python3 -B blind/tools/zero_loss.py freeze archive release study
'
```

The successful freeze took 6.11 s. It authenticated 2,112 + 3,776 edges, 34 + 60 samples including founders, both proofs and exact nomination bytes. The edit reader used the parent from the destination record at row birth minus one. It ignored the prior occupant's score. Only the two 64-birth intervals were expanded for analysis. The screen used 50 distinct materials across 130 occurrences. All eight 16-round panel seals matched.

**Commit boundary.** The selected programs, exact inverse, masks, exclusions, slots, material commitments and test identities were committed, pushed and verified on main at `d285aa3` before outcomes. The second clean checkout `frozen/` included that plan with the same tool tree. It rechecked the event and input commitments. Measurement ran once in 1.20 s. A second measurement in this directory is refused.

```sh
cd ~/algo-evolve-cp25-spTev8Zv
unshare -Ur -m bash -ec '
mount -o bind,ro "$HOME/algo-evolve-runs/cp23-d-v1-campaign" archive
mount -o bind,ro "$HOME/algo-evolve-cp23-JqFylfzg/release" release
export PYTHONDONTWRITEBYTECODE=1
time timeout 180 python3 -B frozen/tools/zero_loss_results.py measure archive study
'
```

Each of five variants ran separately on the four confirmation banks, 12 B twins and 64 boundary pairs. Each of the 50 exact materials ran on 64 matched pairs of panels under policy P without breeding. Byte-identical occurrences shared those panel records. Reduction took 0.79 s. A separate read of the saved trials checked complete statuses, parent and child output vectors, all bills from remaining wallets, touch counts and the per-panel differences against every ledger row.
