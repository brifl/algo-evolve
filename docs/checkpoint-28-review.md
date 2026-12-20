# Checkpoint 28 — Controlled Research · A temporary definition changed a useful mutation

**One inherited program changed which repairs were reachable in a single draw.** On island 307, an extra argument that had no effect on the parent became useful in its child. A multiplication inserted inside a two-instruction definition completed indexed retrieval. Both the definition and that multiplication are absent from the terminal champion.

[Original question and rules](checkpoint-28-handoff.md) · [Operator transcription](results/checkpoint-28/operator.json) · [Reference checks](../tests/test_spacing_binding.py) · [Earlier unused-argument experiment](vocabulary-probe.md)

## What the archive establishes

The operator ran [reader 0b6ba3b](https://github.com/brifl/algo-evolve/commit/0b6ba3b33585931784e0e5ffe5fc17947b6233cb) on robot1-x against the [Checkpoint 26 archive](checkpoint-26-review.md). The analysis digest was `82acc785a72c8cbeb190529032964c274b381cba9ce2c40adf83a63890973c95`. These are 64 actual parent edges into one nominated slot in pair 153. They contain 35 material changes and 19 distinct programs. Each diagnostic pair writes 41 at a and 17 at b, then reads either b,a,b or b,b,b. Only the middle address differs. All 240 ordered pairs of distinct addresses were tested.

| Birth | What changed | Joint mask | Different middle answers | Both traces correct |
| ---: | --- | ---: | ---: | ---: |
| 2,880 | One word, accessed through a definition | 3 | 0 | 0 |
| 2,881 | Inline the inherited exchange | 3 | 0 | 0 |
| 2,917 | Read the address into register 0 | 1 | 240 | 0 |
| 2,925 | Compare zero with the address | 1 | 240 | 16 |
| 2,927 | Factor comparison and store together | 1 | 240 | 16 |
| 2,928 | Add multiplication inside this new definition | 7 | 240 | 240 |
| 2,944 | Sampled nominee, now flat | 7 | 240 | 240 |

Mask 3 passes immediate recall and rereading, 1 passes only immediate recall, and 7 also includes interleaving. The first sensitivity gain temporarily lost rereading. Neither sensitivity nor subsequent joint ABC was lost again in this interval. The archived confirmation and transfer belong to the nominee. Intermediate screens diagnose the path.

There were **10 factors, 11 inlines, 11 definition drops and three inserts**. The inherited call really expanded at 2,881. Factoring its two rows again at 2,882 ended the original strict row tracking. Each reported inline preserved outputs, completion status, work, bill and touches on all 480 trials. The critical later factor joined a different pair of operations. Definition IDs were recycled. This is evidence of repeated reorganization and a useful edit inside a single live call, with no demonstration of shared or nested reuse.

Undoing the address input at 2,944 returned the solution to 0/240 and restoring it rescued 240/240. Undoing the multiplication at its birth returned 16/240 and restoring it rescued 240/240. The planned late undo was excluded because the containing definition was inlined at 2,931. The post hoc analyses below leave that exclusion intact.

## How the unused argument mattered

The program loads the old value and writes the incoming payload even on reads. A read must also put the old value back. At 2,917 the load and first store used the address, but the final restore still used register 1, initially zero. At 2,925 the comparison set register 1 to either zero or one. This sufficed for just 16 ordered pairs, the 15 with b equal to zero and the pair (0,1).

At 2,927 the new call bound its four formal arguments to **R1, R0, R4, R1**. The supplied [factor operator](../src/lab_rules.hpp) repeats the first binding to fill unused positions. The parent used only the first three. The insertion `MUL 3 1 3` therefore acted as `MUL 1 0 1` in the caller. It wrote the address times its positive indicator into the restoration register, exactly the address on 0–15.

The operator supplied all 35 changes. We reconstructed them with synthetic edit records, checked every edit against the scalar VM, recovered the published nominee and matched the distinct-program count. The following checks used the existing CPU engine and the reconstructed programs. They are exploratory comparisons chosen after observing the successful edit.

### Hold the parent behavior and the draw fixed

All eight choices for the fourth binding gave identical parent trial records on 480 probes. With the same multiplication, only R1 gave 240 correct pairs. R7 gave zero and each of the other six gave 16. With R7, the multiplication can overwrite the saved value.

We also used the actual window mutation code with a homogeneous bank of 64 copies of each parent. At seed 260011, pair 153, arm 1, generation 2,927, only destination 59 reproduced the recorded child from the observed parent. These matched one-step tests hold parentage fixed. They do not reproduce the historical population.

| Parent for destination 59 | Bytes | Result of the same draw | Pairs correct |
| --- | ---: | --- | ---: |
| Recorded call | 88 | Insert the observed multiplication | 240/240 |
| Fourth argument changed to R4 | 88 | Insert the same multiplication | 16/240 |
| Flat code at 2,925 | 76 | Delete the load | 0/240 |

The R4 comparison preserves the eligible site counts. The flat comparison changes both size and eligible edits. The [mutation policy](../src/dictionary_rules.hpp) chooses among available operators before choosing a site.

### Count repairs at a fixed location

Enumerate every operand triple for ADD, MUL and SLT immediately after the store inside the call or at the corresponding position in main. Require both traces correct for every address pair. A failing candidate can stop after its first failing block.

| Parent | Successful ADD | Successful MUL | Successful SLT | Total successful encodings |
| --- | ---: | ---: | ---: | ---: |
| Original binding | 4 | 8 | 0 | 12 / 192 |
| Spare bound to R4 | 4 | 2 | 0 | 6 / 192 |
| Flat | 10 | 2 | 0 | 12 / 1,536 |

The observed binding doubled the fraction relative to R4 at this site. The conditional fraction was eight times the flat fraction, with the same number of successful encodings as flat. A smaller operand alphabet and multiple encodings for a single physical operation matter. These figures omit all other operators and locations, survival and subsequent search. They cannot estimate how fast a population adapts. [Checkpoint 7](vocabulary-probe.md) found an analogous change in access to a memory effect with no demonstrated retrieval gain. Here the difference affects delivered answers.

## Why a costly intermediate could matter

On the 64 regenerated training panels for generations 2,880–2,943, compare fixed programs head to head under policy P before slot priority. These are common tests, not a log of who actually met.

| Later version against earlier version | Panels won by later version |
| --- | ---: |
| Address input against one-word exchange | 64/64 |
| Comparison against address input | 46/64 |
| Factored comparison and store against flat | 0/64 |
| Multiplication against the factored parent | 63/64 |
| Flat nominee against the first passing child | 64/64 |
| Terminal champion against nominee | 64/64 |

The factored parent had the same accuracy and execution expense but carried 12 more bytes. On its own panel both versions scored 43/48 at expense 1,115. One birth later, on the next panel, the parent scored 45/48 and the repaired child 48/48. Adding a direct reward for structure would confound this observation. Stronger immediate size pressure could also eliminate useful opportunities. Keep both pressures fixed while measuring exposure.

### Read the actual tournament

The four-way draw predicted for slot 59 is 36, 33, 25, 26. Only the operator's local archive has the opponents' scores. The [targeted reader](../tools/spacing_contest.py) checks the original analysis digest, one window proof, the selected edge, all 63 nonelite draws and their winners. It counts the precise parent's opportunities, wins and changes and reports slots matching the earlier flat fingerprint. A fingerprint match is a clue about competitors. It is weaker than comparing complete bytes.

```sh
cd ~/src/algo-evolve && git pull --ff-only && python3 -B tools/spacing_contest.py
```

**Supplement verified on robot1-x at `361e2d9`.** The [one-window result](results/checkpoint-28/contest.json) matched the original analysis digest, selected edge, all 63 nonelite draws and their winners. Slot 33 ranked 40th after priority, with 37 strictly better and three tied including itself. It appeared in eight draws and won destinations 4, 40 and 59. All three changed material. No simulation ran.

In the predicted draw for 59, slots 36 and 26 scored zero and four nonzero hits. Slots 33 and 25 each scored 25 nonzero and 18 zero hits with 12 completions. **Slot 33 won on expense, 1,115 versus 1,195**, despite carrying 88 versus 84 bytes. Priority never entered this decision. Slot 0 matched the earlier flat fingerprint and had the same hits, completions and expense as 33 at just 76 bytes. It would have outranked 33, but was absent from this draw. The fingerprint alone cannot prove byte identity. Local competition gave a costly intermediate an opportunity here. This one selected event cannot estimate how often that happens.

## What survived

The terminal 307 lineage shared the nominee's path through birth **2,929**, after the successful multiplication. Slot zero at 4,096 retained read-and-restore with the input address used directly. It had 68 bytes versus 84, used 55,296 versus 70,656 primitives on confirmation, and billed 105,216 versus 120,576. The corresponding transfer work was 114,624 versus 146,688. A single change to the final store address of the 2,917 program produces the terminal bytes. The actual lineage visited the longer solution first. This proves that a shorter route existed and cautions against claiming that factoring was necessary.

Island 699's terminal champion matched its nominee byte for byte, with shared ancestry through 3,583, one birth before nomination. It retained the cheaper branch-before-store strategy. The absence of terminal descendants from either precise nominee slot is compatible with both observations.

## Reproduce the checks

Run `python3 -B tests/test_spacing_binding.py build/algo-evolve` against a reference build. The local run used `build/cp26/algo-evolve` and passed, as did the ancestry, path and review fixtures. The new archive reader was tested against a separate engineering-key SQLite window with a mismatched-stream and a corrupt-path check. Scientific scope is one chosen path. The next discovery proposal keeps the [opaque-key frontier](checkpoint-29-handoff.md) and records future tests of representation under controlled research.
