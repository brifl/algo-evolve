# Checkpoint 23 — Algorithm Discovery · Can a lineage keep the distinction as memory scales?

**Completed and verified.** [Scientific review](checkpoint-23-review.md) · [Operator record](checkpoint-23-run.md) · [Fixed results](results/checkpoint-23/review.json). The design below predates the operator's approval and launch.

**Decision.** Keep the directly addressed memory world. Make writing zero useful in one arm. Test *both* arms on the same unseen problems, including a read and a zero write that differ by just the operation bit. Can independent, unseeded lineages acquire this distinction and handle two channels? Does selection for the distinction increase the probability of finding them?

[Design recipe](../configs/discovery/zero-write-v1.json) · [Directed examples](fixtures/zero-write-v1.json) · [Original task](channel-memory-v1.md) · [Earlier interventions](checkpoint-22-review.md) · [Current owner](current-state.md)

## A capability the old task could lose

In [the fixed study](results/checkpoint-22/summary.md), the only reversible first gain still supported writing in general. Two changes entered calls. One coincided with full service. None showed selective reuse. That study did not test zero writes.

A separate design probe tested the archived programs with the scalar VM at [09e1244](https://github.com/brifl/algo-evolve/commit/09e1244cb9e8abcd13c9d3c124f0c942c200d8dd). Start empty, read channel 2, write 41, read it, then either **read** or **write zero**, then read twice. Here are the final two answers.

| Program on the two branches from pair 30 | Read at the fork | Write zero at the fork | What the program does |
| --- | --- | --- | --- |
| Parents at 1,375 | 0, 0 | 0, 0 | Every read erases the stored word. |
| First B gains at 1,376 | 41, 41 | 0, 0 | Both correct. The operation bit chooses where the old value goes. |
| First sampled ABC exports on 60 and 61 | 41, 41 | 41, 41 | Neither consumes the operation port. A zero payload takes the read path. |

At 1,376 the program writes the payload into word 0, then stores the previous value at address **operation**. On a read it restores word 0. On a write it sends the old value to word 1. This distinguishes the two requests without branching. The later programs manage two channels, yet both lost that distinction on these probes. The other two ABC exports also missed zero replacement. This is one shared origin for the early behavior. We do not know when it disappeared, whether it returned in between or whether losing it helped.

The [fixture](fixtures/zero-write-v1.json) binds the four exports, the two early gains, their parents and the evaluator-only direct index. Resolve names against [the frozen plan](results/checkpoint-22/plan.json) by island. Use `anchor` for export and the primary event's `parent` or `gain` for parent or early. Take `direct` from [the original controls](fixtures/channel-memory-v1.json). Compare the six trials per program using [Engine.evaluate](../tools/dictionary_engine.py) without breeding, slices 1, 7 and 64, on both backends. All 54 trials per slice completed on scalar. The touched field is a bit mask. The read twins have five queries and belong in the generic evaluator, outside the four-query training ledger. Keep the fixture out of search and all measured assessment banks. This is a post hoc observation, separate from the prespecified results of 22.

<details>
<summary>Reproduce the directed probe with a scalar build</summary>

Run from the repository root. Substitute the path to your binary if needed. No desktop archive is required.

```sh
PYTHONPATH=tools python3 -B - build/algo-evolve <<'PY'
import hashlib, json, sys
from pathlib import Path
from dictionary_engine import Engine
f = json.loads(Path("docs/fixtures/zero-write-v1.json").read_bytes())
plan = Path(f["plan"]).read_bytes()
assert hashlib.sha256(plan).hexdigest() == f["plan_sha256"]
programs = {"direct": json.loads(Path(f["direct"]).read_bytes())["controls"]["direct_index"]["program"]}
for branch in json.loads(plan)["branches"]:
    tag = str(branch["island"]) + "_"
    first = next(e for e in branch["events"] if e["role"] == "primary")
    programs[tag+"parent"] = first["parent"]
    programs[tag+"early"] = first["gain"]
    programs[tag+"export"] = branch["anchor"]
world = dict(id=0, programs=[programs[k] for k in f["programs"]], panel=f["panel"])
with Engine(sys.argv[1], "configs/empty-laptop.json", "reference") as vm:
    for size in (1, 7, 64):
        rows = vm.evaluate([world], slice=size, breed=False)["worlds"][0]
        for row, expected in zip(rows, f["programs"].values(), strict=True):
            assert row["sha256"] == expected["sha256"]
            for trial, values in zip(row["trials"], expected["expected"], strict=True):
                assert trial["status"] == f["status"]
                assert [trial[k] for k in f["expected_fields"]] == values
        print(size, "passed")
PY
```

</details>

## One pressure, two arms

Use the [original VM and world](channel-memory-v1.md#what-the-world-supplies), full first-touch prices, competition, random eight-row founders, variation and deferred ties from 20. Use one fixed mixture throughout. No schedule contest, supplied program, initial library, migration, adaptive pressure, opaque keys or new primitive. Count rejected and unchanged proposals. Trace state starts empty, private words persist within a trace and registers reset each frame. The inherited program can change only between births.

Within each pair, match founder bytes, genetic streams, priority draws, base traces, prices and wallets. Give each arm independent banks and receipts. Each new pair has its own founders and random coordinates. Score banks 0–4,095 and breed after every one. Observe bank 0 and every 64th bank including the final unscored bank 4,096. Arm 0 is **Nonzero** and arm 1 is **Zero**. Use absolute pair ID and generation everywhere.

Use explicit four-port requests `[op, channel, payload, price]`. Read is `[0,k,0,p]`, write is `[1,k,v,p]`, including when v is zero. Track written status separately from the stored value. Writes are unscored. Reads must return the last raw payload or zero when unwritten. A silent read is always wrong. The interface cannot tell a stored zero from a missing value by its answer alone. The target is observable replacement, with no obligation to store a literal zero.

| Task | Base request sequence | Change for the zero version |
| --- | --- | --- |
| A | R(a), W(a,x), R(a), W(a,y), R(a), W(a,z), R(a) | Replace y with 0, then require z. |
| B1 or B2 | R(a), W(a,x), r reads of a, W(a,y), 3−r reads of a | r is 1 or 2. Replace y with 0. |
| C | W(a,x), R(b), W(b,y), R(k), W(u,z), then each channel once in either order | Replace z with 0. Require the untouched channel too. |

Channels a and b are distinct. Choose k, u and final order independently. Draw distinct nonzero base payloads x, y and z as needed. Every changed write replaces a nonzero value and has a subsequent query. No other input changes between training arms.

Use the six price-major cells from 20. For absolute generation g, cell c and pair i take rotation `(c + g + i) mod 6`. Use the recipe's two rows at that rotation. Nonzero keeps both base rows. Zero modifies only the indicated row, zero-based. Thus every panel has 6 A, 4 B, 2 C. In Zero, exactly 3 A, 1 B1, 1 B2 and 1 C have a zero replacement. In Zero, each cell cycles through replacements in both row positions. Within each arm keep all 12 traces and 48 scored queries.

### Score by answer, report by history

Preserve [the existing rank](../src/dictionary_rules.hpp) with correct **nonzero** and correct **zero** answers as its two counts. A constant-zero responder still has minimum zero and faces the same deferred tie rule. Correctly answering a written zero must never count as demonstrating nonzero recall. In the new report distinguish unwritten, written zero and written nonzero using a separate oracle. Retain complete denominators and charge stopped traces as in 20.

| Panel | Written nonzero | Written zero | Unwritten | Perfect rank counts before completion |
| --- | ---: | ---: | ---: | --- |
| Nonzero | 36 | 0 | 12 | 36 and 12 |
| Zero | 29 | 7 | 12 | 29 and 19 |

This estimates the total effect of exposing lineages to zero replacement under that rank. The answer distribution and the utility of a constant output change with it. Do not attribute an arm difference exclusively to the operation port. In particular, distinguish improvements on true replacements from extra easy zero hits.

Version the [channel parser and verifier](../src/discovery.inc), [assessment](../tools/discovery_eval.py) and reducer. A written zero violates the old write guard. A zero B1 has **three** correct zero answers and **one** nonzero answer. The two-bit hit fields still fit for training. Verify each against its own oracle maximum. Remove the v1 hard-coded absent cap and perfection totals **only in v2**. Check all required answers and normal completion. For semantic counts on exported programs, use actual responses and validity, never infer them from the two packed counts. Record the class denominators in every brief.

## Fresh cases and measurable gates

Use the [Philox utilities](../tools/dictionary_cases.py) and new recipe seeds. For development use only the engineering seed with separated coordinates. Before generating cases, apply descending Fisher–Yates to 1…65,535 with `Stream(partition,0,0,0,6)`. Split in the listed order into first-payload pools. Exclude 41 from the resulting split containing it when drawing x, keeping the directed histories separate. Sample x uniformly in the active split, other base values from the full nonzero range excluding duplicates. This avoids a large global training set in RAM. In a zero B trial x may be the only variable payload. At this scale overlapping histories across pools would otherwise be common. Distinct first payload sets prove disjointness ignoring prices and wallets. Reuse within training is allowed.

Generate base training rows with `Stream(search,i,g,2*c+row,2)`. Draw a uniformly from channels 0–3, then b for C from the remaining sorted list, then payloads, then three independent bits for C (k, u, order, zero denotes a or a first). Apply the fixed substitutions after generation. Check the union by construction and seal schedule digests before scoring. Use shared assessment banks across both arms, all starts and ages. No held-out result changes a birth or promotes a runner-up.

For each assessment pool use its own seed and domain 6. Give each base template a distinct ordinal per task. Use `Stream(pool_seed,0,task_index,ordinal,6)` with A, B, C numbered from zero. Generate each base and its zero version together, same x and other common inputs. Process in the order below. Reject duplicate histories within each pool by redrawing the whole template with its own stream. Keep the generator deterministic and seal the full cases, pins and rejection counts. Distinct prices alone do not make distinct histories.

- **Screen and confirmation** use 8 and 32 base templates per task per economic cell respectively. Within each cell, offset j starts at zero. For A and B use channel j mod 4 and for B alternate r across blocks of four, starting with 1. For C take the cell's lexicographically ranked unordered channel pair, alternate its orientation every eight rows and decode j mod 8 as k, u and order, high bit first. To cover both orientations on screen, reverse the pair for odd j there. Use fresh base payloads per template. Each version has 48 screen and 192 confirmation traces per task.
- **Transfer** uses channels 4–15. For A and B cycle through all twelve four times with r alternating by cycle. For C cross all **132 ordered pairs** with all eight bit patterns. Use lexicographic pair order then bit pattern. For A/B assign cell by (ordinal + floor(ordinal/12)) mod 6. For C use ordinal mod 6. Each version has 48 A, 48 B and 1,056 C. Report every tested combination. Transfer remains direct addressing.
- **Operation twins** are held out of nomination. Use the fixture's B and C zero/read patterns with fresh values. For each task use 12 templates with a = ordinal 0–11, b = (a+1) mod 16 where needed, price 64 and wallet 5,120. Use B1 for B. Take C's intervening read and update on a, then query b and a. In one member write zero to a. In the other read a at that exact frame. Recompute the oracle including that extra read. The sole differing port anywhere is the operation bit. Require every answer, including the final retained x versus replaced zero, and normal completion in both. This rules out a payload-only strategy even if it exploits request order.
- **Private memory** uses the first B and C read twins. On the final query of a, compare two histories differing only in x. Draw the alternative x from the diagnostic partition with the next unused ordinal, avoiding equal payloads and duplicate histories. Follow the [original state test](channel-memory-v1.md#detect-accumulation-without-choosing-a-story-afterward) in both directions, swapping only private words before that query. Preserve the recipient's purchase mask, budget and all other state. Require both intact histories correct, swapped answers equal the donor's x and zeroed answers zero, all completing normally. Demonstrate the effect of the operation separately from dependence on remembered information.

### Seal one opportunity per claim

1. Seal search evidence. At each sampled bank screen every slot on ordinary A/B/C. On each passed task also screen its zero version. Retain ordinary and joint passes per task. Joint means passing **both** versions. Never label a skipped zero bank as tested. Reject a task early on the first failure. Cache by exact program, evaluator and pool identity.
2. For each island independently select the first sampled nonfounder with ordinary ABC, joint AB, and joint ABC, plus the terminal elite in slot 0. Order by earliest bank then lowest slot and permit the same slot in multiple roles. For each first-hit role require the candidate's actual founder to lack the corresponding screen pass. Preserve any lucky founders separately. Seal all choices, exact founder paths and failed starts before opening other banks. Never substitute a later success.
3. On the same frozen endpoints and founders report confirmation by version and task. An origin must also lack the corresponding ability at confirmation. Evaluate transfer, operation twins and private memory on qualifying endpoints for their claimed service. For joint AB require A/B and the B probes. For joint ABC require A/B/C and both sets of probes. For ordinary ABC report ordinary transfer and failure modes on the new service. Verify successes independently on scalar with matching traces, stops, charges and material. Report the terminal result separately.
4. **Primary measure** is the number of independent paired starts with at least one verified first joint ABC export, divided by all starts. Two distinct pair IDs meet the discovery milestone. One is a lead. A successful joint AB alone is a partial result. Also report [paired counts and exact discordance uncertainty](../tools/paired_stats.py), Zero minus Nonzero per 1,000 starts, including neither and both. Recurrence and evidence of a treatment advantage are separate. Do not count samples or arms as independent origins.
5. On each nominated ordinary or joint ABC ancestry, report sampled joint AB gains, losses and recoveries, including the last prior passing age if any. Distinguish failing only zero replacement from losing ordinary service. Record calls, definitions, static references and edits entering a factored body. Retain exact executable and lineage evidence for 25. Defer exhaustive birth reconstruction and any claim of facilitation. Compare work, bytes, first touches and bills at matched service with zero, single-register and operation-aware direct index controls. Show an old payload shortcut as a negative control. Never seed those controls.

## Delivery and resources

**Design size is 256 fresh paired starts and 4,096 births per island.** This is 512 isolated populations, 132,120,576 nonelite proposals and 6,442,450,944 scored requests offered. Use 64-bit totals. The fourfold increase over 20 buys more independent origins for a rare service. Keep depth fixed. Checkpoint 21's short five-worker rate of 72,560 verified proposals/s implies about 30 minutes for this much search at that rate. This arithmetic excludes setup, full-depth effects, assessment and publication. It is not a forecast.

**The time budget is unapproved.** Plan for a three-hour ceiling subject to operator approval and engineering estimates. A null budget cannot launch a campaign. Keep operator limits separate from scientific identity and pin the actual approval in the launch receipt. Only the operator launches a measured job. No earlier allowance carries over.

- Reuse [discovery orchestration](../tools/discovery.py), [archive](../tools/discovery_store.py), [evaluation](../tools/discovery_eval.py) and [lineage paths](../tools/discovery_lineage.py) through a versioned task adapter. Keep v1 manifests, behavior, controls and archived readers working. Give 23 its own destination for all modes. The existing 64-pair limit, 128-entry island guard, hard-coded schedule, channel parser and four-query controls need explicit handling. Validate the full logical ID even in small physical batches. Never wrap pair IDs or reuse random streams. Keep the 20 release and both historical archives read-only.
- Start with [five search workers and six schedule workers](checkpoint-21-review.md) on robot1-x. Use a bounded laptop engineering preset. Respect desktop limits of 20 GiB attributable GPU, 8 GiB host, 256 MiB pinned staging and 32 GiB new evidence. Estimate compressed data, peaks and scratch space with a safety margin. Stream windows and summaries, bound caches and reject admission if the job cannot fit. Report setup, GPU and host search, commits, assessment, verification and reduction separately. A safe pause preserves the next unscored bank and remaining budget. No automatic extension, shrinkage or extra samples.
- Verify the fixture, the independent oracle, semantic counts and perfect rank including a zero B1, missing output, one late failure, a constant-zero responder and a wrong stale value. Cover lost, reacquired, simultaneous and absent capabilities, a lucky founder, a failed nomination with a passing runner-up and a cached duplicate. Mutating hidden answers must not change births. Compare scalar, CUDA, segmented and interrupted paths including pair IDs 63, 64 and the last pair, both arms, final bank, full costs and seals. Use engineering keys only. Test the detached Docker workflow, restart and compact reduction without another search.
- **Stop at engineering readiness.** Publish the measured limits, typical and conservative end-to-end estimates including shutdown reserve, one tested detached operator command, status, resume, read and failure instructions. If approval is pending, provide preflight and a launch template with an explicit budget argument. Push the verified work and update [current state](current-state.md). No agent polling. On operator return verify the sealed output, publish a short review, compact machine-readable results and a bounded example lookup. Keep raw receipts on SSD. Update the [three backlogs](research-roadmap.md) and hand off for design review of **Checkpoint 24 — Engineering and Optimization**. Choose its bottleneck from these measurements. Reserve a causal follow-up for **Checkpoint 25 — Controlled Research**.
