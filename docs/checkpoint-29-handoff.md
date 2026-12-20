# Checkpoint 29 — Algorithm Discovery · Can memory reject the wrong key?

**Complete.** The [verified study](checkpoint-29-review.md) found no joint ABF nominee in either arm. The [run record](checkpoint-29-run.md#verified-completion) covers both attempts. The proposal below records the starting design. See the [implemented protocol](association-v1.md), [frozen recipe](../configs/discovery/association-v1.json) and [Checkpoint 28 tournament result](checkpoint-28-review.md#read-the-actual-tournament).

## Why take this step

[Checkpoint 26](checkpoint-26-review.md) supplied labels that worked directly as private memory addresses. [Checkpoint 28](checkpoint-28-review.md) showed how one lineage made that strategy work by changing the address used to restore a read. Now remove the address shortcut. Can two independent unseeded populations discover programs that remember an association, reject an unfamiliar key and still retrieve the value?

Start with **one live key and one decoy**. This separates recognizing the stored key from managing multiple live records. Keep two live keys as a separately reported transfer challenge. A one-entry solution establishes a useful capability even if it fails the harder challenge. Keep mutation and resource pricing fixed. The alternative of matched descendants from island 307 belongs in controlled research and would change the claim to adaptation from a supplied parent.

## Proposed comparison

- Pair each fresh founder bank with itself. In Addressed use distinct labels 0–15 usable as addresses, with the same training and transfer split as before. In Opaque use a fresh pair of distinct 16-bit labels from 16–65535 each trace, outside the private address space. Partition keys by pool before generating traces. Keep test keys and payloads disjoint from training. The arms differ only in label encoding. Raw-key faults are part of that treatment, so report them separately.
- Keep the four ports, 16 private words, read and write semantics including zero writes, empty start per trace, register reset per frame, raw value or zero on reads, and the existing tariff. Use matched histories, payloads, operation order, wallet, price, genetic coordinates and priorities. Use one common alternating ordinary/zero schedule for both arms, chosen for regular exposure. The prior order comparison was inconclusive.
- Keep A (immediate) and B (reread and replace). Add F (filter) in place of C during search. Write x to a. Issue two reads, replace a with y, issue two more reads. Exactly one of the four reads targets unwritten b. Balance all four positions independently of key order. Ordinary y is nonzero and different from x. On a zero challenge y is zero. Ensure that a decoy is regularly tested while a is nonzero. Keep twelve traces per panel with one A, B and F mix balanced across price and wallet over a complete cycle. Freeze exact counts and independently verify each panel before launch.
- Evaluate C (interleaving two live keys and replacing just one) separately after nominations are sealed. Never expose hidden answers, an equality flag, a mapped slot, a reference program or an extra selection reward for code organization. Keep the solved examples outside founder generation.

## What would count

Use one primary endpoint per island. Seal the first sampled joint ABF passer whose own founder did not pass, resolving simultaneous hits in fixed slot order. Validate the sealed candidate on independent ordinary and zero confirmations, then fresh transfer keys, diagnostic pairs and private-state interventions. No substitution after a failed confirmation. Use **two verified Opaque origins from distinct founder banks** as the recurrence threshold. Retain all failures, including islands without a nomination. Report matched only/both/neither counts, paired difference per 1,000, exact discordant-pair test and interval. Report the stretch C result separately with its own denominator.

Block the most plausible shortcuts. Vary which key is numerically larger, include keys sharing low bits and adjacent keys, permute key roles and read positions, and use fresh payloads. With the query and value held fixed, change only the earlier written key and require a hit to become a miss. With the history held fixed, switch only the query key and require the corresponding reversal, followed by a clean reread. Vary payload alone, compare read versus write-zero, and restore or swap private state before an identical query. Identify and perturb any proposed mechanism before attributing association. A passing score alone cannot distinguish key storage from a shortcut. This is a finite test of one-entry service.

## Implementation and review boundary

1. Add a separately versioned task and private oracle. The current [channel decoder](../src/discovery.inc) assumes labels below 16 in both its array and its written-bit mask. Track the two distinct external labels privately with explicit written flags. Never index or shift by an opaque key. The VM must receive the original label. Preserve the older decoders, sealed campaigns and golden checks. Keep the GPU interpreter unchanged.
2. Reuse the discovery runner, archive, verification, calibration, cold resume, status and compact publication. Parameterize task roles and schedules at the protocol boundary. Keep terminal availability, ancestry and nomination separate. Preserve grouping only after serial, grouped and recovery digests agree for this task. Include faults, wrong-key false hits, lost rereads, zero substitution and best near misses. Report distinct founder banks, proposals, complete trials, primitive work, bills, elapsed phases, resources and archive size.
3. Freeze all seeds, disjoint pools, generators, challenge counts, receipt checks, stopping rule and controls before launching. Compare scalar and CUDA outcomes on engineering keys, including keys 16 and 65535, near collisions, corrupt answers, price boundaries and interrupted recovery. Keep a guard against accidental inheritance of evaluator controls.

The proposed scale is 512 fresh matched starts, 64 members per island, 4,096 transitions and 264,241,152 nonelite proposals. Target roughly three hours on robot1-x including preparation, subject to a new projection and explicit operator approval. This is a planning target. Stop at the fixed sample, never extend for a near miss, and preserve the exact continuation if interrupted. The earlier run's approval does not carry over. Bring back an engineering receipt, a resource estimate and one launch command for review before measured search.

## Engineering evidence already available

The [evaluator-only probe](../tests/test_opaque_gate.py) uses the general scalar VM with no breeding. It enumerates both key orders, four miss positions, ordinary and zero replacement and both word prices at wallet 475. A comparison-based reference uses one word for the key and one for its value. All addresses and values in the probe are public fixtures.

| Program | Addressed | Opaque |
| --- | ---: | ---: |
| Hand-written keyed reference | 64/64 | 128/128 |
| One-word program from island 307 at 2,880 | 16/64 | 32/128 |
| Direct index | 64/64 | 0/128, all faulted |

The one-word program can accidentally pass when the decoy arrives after a zero replacement. This is why the challenge needs matched nonzero cases. Run `python3 -B tests/test_opaque_gate.py build/algo-evolve` to reproduce. The probe establishes expressibility. It says nothing about how frequently evolution can discover it.
