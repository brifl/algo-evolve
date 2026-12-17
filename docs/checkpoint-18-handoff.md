# Checkpoint 18 · When does choosing the cheaper program help?

**Complete.** The single archive pass verified all 32,000 pairs. [Review and recommendation](checkpoint-18-review.md) · [Commands and paired costs](checkpoint-18-run.md) · [Verified totals](results/checkpoint-18/report.json). The [design review](checkpoint-19-handoff.md) keeps Spread and full pricing.

**Keep Spread and full pricing as the reader baseline.** In [Checkpoint 17](checkpoint-17-review.md#the-one-miss-under-fresh-spread), the lone fresh Spread miss saved 390 credits by choosing a shortcut. Would removing the final cost tie-break rescue it? How many good choices would that lose elsewhere? Use the [frozen comparison](../configs/analyses/service-ties-v1.json) on robot1-x. This is an exploratory analysis of already observed outcomes. Leave evolution, resource charges, inputs and verification unchanged.

## Change only the final choice

A bank contains the 64 slots of one saved generation-15 population. Apply each rule to the same slots, separately on each fresh Checkpoint 17 panel. Preserve clones, both supplied starts and the archived priority permutation. A supplied winner counts as a failure. Never promote a runner-up.

Take the smallest tuple from [opportunity.rank](../tools/opportunity.py). Its service prefix is `(-min(present, absent), -(present + absent), -complete)`. Use its existing expense and size fields, both zeroed for ranking when the minimum hit count is zero. Keep the real charges for reporting. Smaller priority wins.

| Rule | Keys after service | Purpose |
| --- | --- | --- |
| Full | Expense, bytes, priority | Reproduce the archived fresh election |
| Expense | Expense, priority | Remove the size tie-break |
| Priority | Priority | Remove both cost tie-breaks |

Compute all three slot choices from scores and priorities alone, then join the saved 160-case verdicts. The compact election row's last field only describes that panel. It cannot certify a repair. Keep the eligibility and validation rules of [final-banks-v2](checkpoint-17-run.md#validation-amendment-before-opening-outcomes).

## Count rescues and losses separately

**Primary comparison.** For fresh Repeat, compare Priority against Full separately in each training arm. Report both pass, neither passes, rescue (Full fails, Priority passes), loss (Full passes, Priority fails) and net change per 1,000 of the original 32,000 populations per arm. Also report capture among banks with a repair. Repeat has 415 misses to explain. Run the identical comparison for fresh Spread, where the maximum possible gain is one bank and losses could exceed it. Preserve paired IDs. No new significance test or baseline change.

For each training arm and panel, also tabulate Full → Expense and Expense → Priority. Their net changes must sum to the direct change. Gross switches need not add. The order matters.

**Locate each Full miss in an available bank.** Start with all slots. Retain the best service group, then its minimum ranked expense group, then its minimum ranked size group, then the best priority. Assign the miss to the first step that leaves no passing slot. The four counts must sum to 145 and 270 on fresh Repeat, 0 and 1 on fresh Spread, in training order. Losing the last repair at the expense step does not imply Priority would select it.

**Check sensitivity to priority without drawing again.** For each rule take the slots still tied just before priority. Under a uniform permutation their exact chance of electing a repair is the fraction of those slots that pass. Sum those fractions across banks to give expected wins alongside the archived choices. Clones have one vote per physical slot. This is a sensitivity check on fixed populations. It says nothing about redrawing priorities during breeding.

**Measure the trade.** Use only banks with at least one verified repair for cost comparisons. On the same 12 election traces report actual primitive work, bill, ranked expense before deferral and program bytes for each winner. Show paired differences with denominators overall in that subset, for rescues, for losses and where both pass. [Expense](../tools/memory_cost.py) charges the whole wallet for an incomplete trace. Keep it separate from actual bill. Early-stopped validation bills are incomparable. Make no cost claim for the skipped banks.

## Reuse the evidence

1. Open `~/algo-evolve-runs/final-banks-v2` read-only. Resolve the completed attempt with [final_banks.current](../tools/final_banks.py). Check the completion receipt and exact [report](results/checkpoint-17/report.json) hash. Bind the database, pair flags, case index, VM binary, configuration and required cases to that report. Refuse partial, engineering or mismatched evidence. Write only to a separate output directory.
2. Stream the verified `raw/pairs.csv.gz` once in pair order. If a bank has no pass, every rule necessarily fails. Include it in all success denominators with zero expected wins. Leave its costs and winner identities unobserved. For the 1,201 pair IDs with any pass, load the [saved bank](../tools/bank_store.py) and verdicts. Check the case digest and flags as in [lookup](../tools/final_banks.py). Only the 595 Repeat and 919 Spread available banks need scores, including both sides of 313 pairs.
3. The database saved winner IDs and panel digests but omitted the per-slot scores. Fetch program bodies by hash, verify canonical [material](../tools/replacement_plan.py), regenerate both [panels](../tools/bank_preflight.py) with the pinned recipe, seed and pair ID, and match their digests. Use [evaluate](../tools/bank_rules.py) with the original VM. Reuse identical material on identical panels. Keep priorities outside the cache. The full budget is 1,514 × 2 × 64 × 12 = **2,325,504 logical traces** before reuse. Skip Checkpoint 15 replay, validation VM calls and new evolution.
4. Match Full to the archived fresh winner **slot and hash** for every rescored election, and to all four totals in the configuration. Fail closed on any discrepancy. Retain a small, checksummed local table of slot mappings, scores and verdict references bound to the inputs. Make all reports and future tie rules reproducible from it without the VM.

## Checks and stop point

- Hand check three slots tied on positive service. In slot order, let expenses be `[10, 10, 11]`, sizes `[8, 9, 8]`, priorities `[2, 1, 0]` and verdicts `[fail, pass, fail]`. Full, Expense and Priority choose 0, 1 and 2. Expected wins are 0, 1/2 and 1/3. Size eliminated the last repair, yet Priority failed too. With zero minimum hits all three choose 2.
- Include a rescue, a loss, a service defeat, clones, a supplied winner, a skipped bank, corrupt input, a short batch and a cold versus cached comparison. Check that changing verdicts cannot change slot choices. Reproduce [pair 30,765](checkpoint-17-review.md#the-one-miss-under-fresh-spread) before interpreting it. Leave the alternative winner open.
- Reuse the existing Docker and resource checks. Keep raw scores local. Publish a brief of about 2 KiB, machine-readable totals, hashes, commands, elapsed time and logical versus executed work. Provide a bounded case lookup. Keep the implementation small and separate from the evolution launcher.

**Handoff.** Test with engineering fixtures and push the verified implementation. Give the operator one tested detached command plus status and read commands for the archive pass. Stop there unless the operator requested the pass. On return verify the compact result, record the interpretation and stop for review.

The larger question is why 31,081 of 32,000 Spread populations finished without a verified repair. A later study should measure the first appearance of a working repair and whether any working descendant survives. Preserve this distinction before changing mutation or survival pressure.
