# Checkpoint 20 — Algorithm Discovery · Channel memory protocol v1

[Handoff, resource plan and tests](checkpoint-20-handoff.md) · [Design recipe](../configs/discovery/channel-memory-v1.json) · [Strategy](research-roadmap.md)

**Question.** Can an isolated lineage starting with random primitives acquire a useful memory behavior and add another while retaining the earlier one? A second question is whether the order of the same experience changes how often this happens. This exploratory campaign aims to produce executable examples and a measured search frontier. Freeze the resolved manifest, generator, controls, sampling and budget before the operator launches it. Never select settings from interim scientific outcomes.

## What the world supplies

Use the existing [integer VM](platform-v1.md#sequenced-profile-vm32-v1), charged dictionary execution, indexed private words, laboratory copying, input channel labels, read/write requests, external scoring and mutation. Inherit only ordinary code and definitions. Start each trace with empty private memory, fresh wallet, touch mask and lifetime. Reset registers and response each frame. Supply no example program, weights, target fingerprint, marked parent, starting library, learned archive or copy routine. Use the [unfiltered eight-row founder generator](laboratory-v1.md#founder-and-mutation-grammar) for each slot. Keep lucky, inert and faulting founders and record initial competence.

Channels are small integers a program may directly use as addresses. That makes useful memory reachable without first inventing a lookup protocol. Success here can demonstrate stream memory or indexed storage. Opaque-key association, a general dictionary, self-copying and learning to learn require different evidence.

## One interface and three demands

The four ports are `[operation, channel, payload, word price]`. Write is `[1,k,v,p]`. Read is `[0,k,0,p]`. The evaluator privately tracks the most recent payload per channel. Require its **raw value** on a read, or zero for unwritten channels. Writes are unscored. No answer, score, remaining balance, stage number or correct previous response is an input. Use only nonzero payloads to separate absence. Version this task separately. The older [dictionary generator](../tools/dictionary_cases.py) adds one to present values and must remain unchanged.

Use W and R for write and read. In each trace choose distinct channels a and b where used. Draw distinct payloads x, y and z where used. Each trace has one absent and three present queries. Keep full denominators including silence and incomplete traces.

| Demand | Frame order | Required behavior |
| --- | --- | --- |
| A · Immediate | R(a), W(a,x), R(a), W(a,y), R(a), W(a,z), R(a) | Return 0, x, y, z. A single previous-frame memory can suffice. |
| B · Reread | R(a), W(a,x), r reads of a, W(a,y), 3−r reads of a | For r = 1 or 2, read a value again without losing it and honor the replacement. |
| C · Interleave | W(a,x), R(b), W(b,y), R(k), W(u,z), then one read each of a and b in either order | k and u independently choose a or b. Preserve the untouched channel and replace the other. |

For C with a=2, b=0, x=41, y=83, z=7, k=a, u=b and last reads b then a, expect **0, 41, 7, 41**. Swapping only x and y gives **0, 83, 7, 83** on identical reads. Reversing only the last reads in the original gives **0, 41, 41, 7**. These are engineering cases. Exclude controls from inheritance.

The read on an unwritten channel is a real request. A constant-zero program can get 12 absent answers but zero present answers per training panel. Report both classes. No rewards for touching a word, using a channel as an address, factorization, complexity, novelty or the validation labels.

## Search and comparison

Use pair IDs 0–63. Each owns two isolated 64-slot populations, Progressive and Mixed. Within a pair use identical founder bytes, logical IDs for random draws, nominal tournament and edit streams, and archived priority permutations. Arms have distinct storage identities. Material-dependent draws can diverge. Different pair IDs share neither genetic material nor random stream tuples. No migration, resets on plateaus, adaptive promotion, rescue seeds or archive feedback. Retain unsuccessful islands.

Use [policy P](slot-priority-v1.md) with local and eligible mutations, width four, one unchanged elite, 63 nonelite proposals per round, and full first-touch pricing. Keep original validation, invalid-edit fallback, CALL accounting and deferred tie rule. Rank by larger minimum of raw present and absent hits, then larger sum, then more normally completed traces, then lower adjusted expense, fewer bytes and shuffled priority. Defer expense and size while the minimum is zero. Use the [existing score semantics](../src/dictionary_rules.hpp), including correct completed reads before an abnormal stop and charging the opening wallet for incomplete traces in expense. A validation pass always requires normal completion. A perfect training row is **36 present, 12 absent, 12 complete**. There is no extra acceptance filter on births.

Score banks 0–4,095 and breed after every one. Bank 4,096 exists only for observation. Exactly 4,096 transitions per island. A surviving path can span 4,096 births, including copies. Count actual material-changing edits separately. Every population sees 12 fresh scheduled traces each round. Each of the six cells in price-major order (prices 1, 64 × wallets 475, 1,230, 5,120) has two traces. Port price is constant per trace. The initial workload does not retune these prices.

| Parent generations | Progressive A / B / C | Mixed A / B / C |
| --- | --- | --- |
| 0–1,023 | 12 / 0 / 0 | 6 / 4 / 2 |
| 1,024–2,047 | 4 / 8 / 0 | 6 / 4 / 2 |
| 2,048–3,071 | 2 / 4 / 6 | 6 / 4 / 2 |
| 3,072–4,095 | 6 / 4 / 2 | 6 / 4 / 2, identical panels |

The first three epochs reorder identical whole traces within economic cells. The common last epoch asks whether differences persist after equal recent experience. Report both entry to that epoch and the end. This compares these two complete schedules. It cannot isolate difficulty, blocking or recency individually.

### Construct matched panels without a giant tape

Use the [Philox stream](../tools/dictionary_cases.py) and recipe seeds. Let e be the zero-based epoch, j the round within it, c the economic cell 0–5 and h = (c + j + pair ID) mod 3. For each pair, j and c generate identities A0, A1, A2, B0, B1, C0. Assign the same identities in the first three epochs as follows, keeping the order shown within each cell.

| e | Progressive | Mixed |
| --- | --- | --- |
| 0 | A0 A1 | A0 plus C0 if h=0, otherwise next B |
| 1 | A2 B0 if h≠0, otherwise B0 B1 | A1 plus C0 if h=1, otherwise next B |
| 2 | B1 C0 if h≠0, otherwise A2 C0 | A2 plus C0 if h=2, otherwise next B |

The recipe stores these assignments in `cell_pairs_by_h_then_epoch`, indexed by arm, h and e. In Mixed use B0 then B1 in the two non-C epochs. In epoch 3 give both arms fresh A3 and either C1 if h=0 or B2 otherwise. Use `Stream(search_seed, pair, j, 9*c+i, 2)` with i the index in `[A0,A1,A2,B0,B1,C0,A3,B2,C1]`. Draw a uniformly from 0–3, then for C draw b uniformly from the remaining sorted channels. Draw payloads in order with 1 + U(65535), rejecting duplicates within a trace. For B use 1 + U(2) for r. For C use three U(2) draws for k, u and final order, zero meaning a or a-first. Keep the same prices, wallets and requests attached to each trace. Use absolute parent generation for genetic draws, even after resumption.

### Assessment inputs

Use separate domain-6 seeds for screen, confirmation and transfer. Use the same fixed banks across ages, pair IDs and arms. For each task and cell, generate 8 screen, 32 confirmation and 8 transfer traces. For A and B cycle through the channel list and alternate r across cycles. For C cover the eight binary combinations of k, u and final order once every eight traces. Rotate ordered distinct channel pairs across groups and cells. In confirmation include matched swaps of the first two payloads for every task. For C cross each combination with both channel orders and both payload assignments on the same base pair within each cell. Transfer uses channels 4–15, outside training but still legal addresses. Report it separately.

Use engineering-only keys for all small development tests. For assessment use a common replicate coordinate independent of search islands, task and cell encoded into the generation coordinate, bundle ordinal as entity and domain 6. Order the bundles by task, cell and ordinal. Require distinct assessment histories within each pool. Reserve separate engineering and diagnostic coordinates. On the transfer bank, report the tested channel pairs and the uncovered ones.

Before any search, pin the exact assessment enumerator, draw coordinates, order, matched swap structure, digests and test vectors. Check full histories for overlap between assessment pools and against all training inputs, ignoring prices, wallets and labels. Distinct price alone never creates a fresh case. Use outcome-blind rejection of conflicting assessment bundles in fixed pool order, advancing only their streams, then check the entire resolved set. Preserve intentional shared exposures within a pair. Keep answer keys and assessment outcomes off the selection path.

## Detect accumulation without choosing a story afterward

1. **Observe.** Freeze complete banks at generation 0 and every 64 births along a path through 4,096. Preserve exact parent edges between observations. Seal the full search first. Screen every slot at these 65 ages on all three fixed tasks. A task passes only with all responses correct and all traces complete. Cache by canonical bytes, VM and test identity. A failed case permits early rejection of that task only. Keep the three independent bits and the longest passed prefix (0, A, AB, ABC). A first observed success is interval-censored. Brief abilities between samples may be missed.
2. **Nominate one accumulation path per island.** Follow parent indices back from each candidate. Its actual founder must pass none of the three tasks. Find a sampled nonfounder with prefix length d = 1 or 2, followed at a later sampled age by a descendant reaching a new path record of at least d+1. The next task must have failed at all earlier sampled ages along that path. Require prefix at least d at each sampled point from the earlier witness through the later one. Require different material at the two witnesses. Among matches take earliest finish, highest finishing prefix, lowest finishing slot, then earliest qualifying start. A direct leap from zero is a discovery candidate but alone provides no evidence of buildup.
3. **Export other leads.** Per island also choose the earliest nonfounder attaining each of A, AB and ABC from a founder lacking that prefix, lowest slot on ties. For the fourth export take the best ranked parent in round 4,095, available unchanged in terminal slot 0. Keep failed controls and direct leaps labeled. Seal all choices and paths in pair order **before** opening confirmation. No runner-up after failure.
4. **Confirm independently.** Apply the same criteria to the exact nominated ages and all their sampled ancestors on the 192 fresh traces per task. Recheck the other four candidates and their founders. Keep the chosen chain fixed, including d. Require both witnesses to pass their claimed prefixes, the earlier one to fail the next task, and the sampled ancestry through the later one to support the same gain. Count a chain only when both screens support the same gain, retention and origin. Never replace a failed witness. Test up to five exported endpoints on the transfer bank. Deduplicate computation while retaining all slot identities. Report transfer failures and confirmations separately.
5. **Check the mechanism.** For each counted path reproduce both witnesses on a scalar VM, including status and charges. On a matched history pair differing in the payload to recall, identical read inputs must elicit different correct words. Fork immediately before the discriminating read and replace just the 16 private words with the other history's words, retaining the recipient's wallet and purchase mask. Also replay unchanged and zeroed state controls. Report changed responses, cost and faults separately. A budget fault alone cannot establish the information path. For B probe the second read. For C vary the untouched payload and query that channel after the update. Preserve the first failing counterexample. Use separate fixed diagnostic pairs with a single changed payload, held out of training and nomination. Pin their identities before launch. Require both untouched executions to pass, the zero control to lose the nonzero answer, and the state swap to return the donor answer with normal completion in both directions. A numerical pass without a clean intervention is a behavioral lead only.

Only sampled retention is claimed. A stronger uninterrupted claim requires validating every intermediate on the selected path. A population winner at two ages, a surviving hash and a continuous ancestral line are different observations.

## Decision and publication

**Primary discovery measure** is the number of independent pair IDs out of 64 with at least one confirmed cumulative path. Also show the paired four cells for the two schedules, per-arm yield and difference per 1,000 using all pairs. Shared starts count once toward recurrence. Keep the schedule contrast exploratory. This search is not powered to declare a universally better curriculum.

- One independently confirmed path with verified state dependence is a lead. The campaign milestone requires such paths from **at least two separate pair IDs**, distinct origin receipts, replayable executables and a reproducible intervention. Two arms of one pair cannot meet it. Recurrence of the *same mechanism* requires a separate mechanism comparison. A full ABC program and successful transfer are higher targets.
- If only A appears, export the simplest verified examples and failures on B. If nothing passes, preserve the four selected leads where available, the final champion, and failure breakdowns. Complete coverage and valid evidence constitute a completed experiment regardless of discovery count.
- Compare constant zero, a previous-frame buffer, a durable single register and a hand-written direct-index VM control on the same traces. Keep them evaluator-only. Report workload, answers, normal completion, work, actual bill, first touches and carried bytes. Compare efficiency only at matched service. No general novelty claim follows from beating these controls.

Measure the paired availability of each prefix at 3,072 and 4,096, plus gains and losses across the common final epoch. Report schedule comparisons on all 64 pairs. Use the [paired tables](../tools/paired_stats.py) for the interval on the share of discordances. Do not treat repeated observations or individual slots as independent trials. A separate, matched restart study is needed to estimate the effect of depth itself.

Report every 64-round observation's island coverage, prefix counts, distinct materials, births, rejected/copy/changed proposals, losses and reacquisitions. For selected paths report proposals elapsed (63 per island round), actual lineage edits, calls, unique definitions, static references and costs. Record sample-based diversity on a fixed small probe set, using full response and stop signatures. For local review rank unusual signatures by fewest independent pair IDs, then earliest age and slot, keeping a bounded list. These are descriptive leads only. Save executable main and definitions, source and seed provenance, slot path, receipts, hashes, costs, validation evidence and one reproducible replay command per exported material. A claim that an earlier discovery made later adaptation easier needs fresh matched descendant forks in Track C.
