# Checkpoint 23 — Algorithm Discovery · What the two environments favor

**A loss can pay immediately.** On island 240's actual path, sampled programs at banks 1,984 and 2,048 got the same answers on every Nonzero panel checked here. The later one had lost zero replacement. It saved exactly 32 credits per panel. Under Zero the earlier single-channel program even outranked the later *two-channel* shortcut at 2,112.

This is a comparison of four frozen programs after reviewing [the results](checkpoint-23-review.md). It changes no nominations or claims. It tells us what the [selection rule](../src/dictionary_rules.hpp) would favor head to head. We do not know which programs actually competed, the exact loss edit or whether the loss made later success more accessible.

## Four programs, same requests

Use the [published samples](results/checkpoint-23/review.json) on the first ABC paths of pair 120. The last two programs came from separate islands with the same starting bank. No genetic exchange took place.

| Program | Behavior | Nonzero correct / 48 | Zero correct / 48 | Nonzero rank | Zero rank |
| --- | --- | ---: | ---: | ---: | ---: |
| 240 at 1,984 | One word, branches on operation | 42–44 | 42–44 | 4 | 2 |
| 240 at 2,048 | One word, branches on payload | 42–44 | 35–38 | 3 | 4 |
| 240 at 2,112 | Two channels, branches on payload | 48 | 41 | 1 | 3 |
| 241 at 3,776 | Two channels, branches on operation | 48 | 48 | 2 | 1 |

Rank 1 wins. The ordering held for all 384 paired examples. These are six rotations of the economic cells times eight request patterns on each of the two interleaved traces. They are **not 384 independent starts**. Use engineering coordinates for the other ten traces. For the two interleaved traces use channels 2 and 0 and base payloads 41, 83 and 7. Apply the original substitutions in the Zero arm. There is no breeding.

The [rank](../src/dictionary_rules.hpp) compares the smaller of correct nonzero and zero answer counts first, then total correct, completion, expense, size and priority. All four programs complete. The respective minimum counts are 10, 10, 12 and 12 on Nonzero, and 17, 10, 12 and 19 on Zero. In the latter arm the two-channel shortcut misses all seven written zeros. Even ranking total answers first would still put it below the operation-aware one-word program in this comparison.

On Nonzero, expense breaks both accuracy ties. Each panel has 32 writes and 48 reads. Within each capacity, the payload shortcut saves one primitive per write and buys the same words. At one word, charges fall from 758 to 726. At two channels, the same saving makes 240 cheaper than 241 for **ordinary** service. When the programs deliver different service, their bills alone cannot establish which is more efficient.

Two observations follow. The zero treatment can protect a capability and simultaneously make an otherwise useful intermediate less competitive. The fully working solution still wins under Zero. The [next controlled question](research-roadmap.md#c--controlled-research-backlog) is whether an actual loss edit on 240 shows this tradeoff when compared with its own parent. The snapshots here are 64 births apart.

## Reproduce without the desktop archive

Run from the repository root with a scalar build. The outputs list the ordering by zero-based table position, then ranges of minimum hits, total hits, completions, charge and bytes for each program. The test checks program identities, exact ordering and both 32-credit differences.

```sh
PYTHONPATH=tools python3 -B - build/algo-evolve <<'PY'
from collections import Counter
from itertools import product
from pathlib import Path
import sys
from dictionary_engine import Engine, order
from zero_review import case
import zero_write as z

review = Path("docs/results/checkpoint-23/review.json")
a = case(review, 240)["leads"]["first_ordinary_ABC"]
b = case(review, 241)["leads"]["first_joint_ABC"]
samples = {s["bank"]: s for s in a["on_path"]}
picks = [samples[1984], samples[2048], a, b]
programs = [s["program"] for s in picks]
orders = [Counter(), Counter()]
observed = [[set() for _ in picks] for _ in orders]
with Engine(sys.argv[1], "configs/empty-laptop.json", "reference") as vm:
    for g in range(6):
        left, right = z.panels(z.SEEDS["engineering"], 0, g)
        indices = [j for j, t in enumerate(left) if t["ports"][0][0] == 1]
        assert len(indices) == 2
        for patterns in product(range(8), repeat=2):
            panels = [left.copy(), right.copy()]
            for j, bits in zip(indices, patterns, strict=True):
                c = z.cm.example("C", j // 2, 2, 0, [41, 83, 7], bits)
                panels[0][j] = c
                panels[1][j] = c if left[j] == right[j] else z.replacement(c, "C")
            for arm, panel in enumerate(panels):
                world = dict(id=0, programs=programs, panel=panel)
                rows = vm.evaluate([world], policy="P", breed=False)["worlds"][0]
                assert [r["sha256"] for r in rows] == [s["sha256"] for s in picks]
                keys = [order(r, deferred=True) for r in rows]
                assert len(set(keys)) == 4
                orders[arm][tuple(sorted(range(4), key=keys.__getitem__))] += 1
                for j, row in enumerate(rows):
                    assert row["rank"][2] == 12
                    observed[arm][j].add(tuple(row["rank"]))
                if arm == 0:
                    for i, j in ((0, 1), (3, 2)):
                        x, y = rows[i]["rank"], rows[j]["rank"]
                        assert x[:3] == y[:3] and x[3] - y[3] == 32
assert orders == [{(2, 3, 1, 0): 384}, {(3, 0, 2, 1): 384}]
for arm, ranks in enumerate(observed):
    print(z.ARMS[arm], orders[arm])
    for group in ranks:
        print([(min(col), max(col)) for col in zip(*group)])
PY
```
