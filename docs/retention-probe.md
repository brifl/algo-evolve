# From a protected word to an answer

**One hand-chosen edit exposed the first value in each [Checkpoint 8 origin](checkpoint-8-review.md). Both programs immediately scored worse.** These are post-hoc CPU controls on copies. The edits came from the reviewer. The original populations never saw them.

## What the programs did

Both programs used memory to control later writes. Block 14 redirected a store to word 1 when word 0 was positive. Block 56 skipped the store when word 0 was nonzero. In both cases the quantity preserved in word 0 was the **first nonzero value**. Neither condition asked whether the incoming key matched the stored one.

On each origin's birth panel and four diagnostic histories, change one row using zero-based indexing.

| Origin | Edit | Why it exposes word 0 |
| --- | --- | --- |
| 14 | Replace row 0, `IN 1,1`, with `LD 7,3` | Register 3 starts at zero. The existing output reads register 7. |
| 56 | Change row 2 from `OUT 1` to `OUT 4` | The program already loaded word 0 into register 4 for its jump. |

Every GET returned the first raw value. Work, bill, touched words and recorded post-write memory matched the unedited child. Applying the same edit to its immediate parent left every answer zero. The child had acquired something the parent lacked even though each answered only zero before intervention.

## Why reading can lose

Both origins happened to arise on one-key panels. Each contained 24 present and 24 absent queries. Absence requires zero. Presence requires the value plus one, so zero is a valid payload. Returning a nonzero raw value indiscriminately failed both classes.

Add two more specific edits immediately before the store. Read the operation code with `IN 6,0` and add it to the payload with `ADD 3,3,6` in block 14 or `ADD 7,7,6` in block 56. A PUT adds one. Preserve jump targets. Replay all eight subsets on each block's 32 existing development panels, holding each program fixed.

| Program | Single key, correct present / absent per panel | Two or four keys, correct present / absent per panel |
| --- | --- | --- |
| Evolved origin | 0 / 24 | 0 / 24 |
| Raw read | 0 / 0 | 0 / 0 |
| Encoded read | 24 / 0 | 0 / 0 |

Both blocks gave these counts on all 14 single-key, 10 two-key and eight four-key panels apiece. All selection traces completed. On the birth panels the encoded edits raised the bill from 1,284 to 1,428 and from 786 to 810. Under [deferred ranking](pressure-v1.md#edits-and-ranking), two of the six edit orders tied at every step on each single-key panel. Both installed the encoding before exposing the output. No order stayed tied on the larger panels. These counts describe three particular edits compared on fixed cases. They give no mutation probabilities.

## What the score hides

Every larger selection history updates the first key before any GET. The original diagnostic only intervenes with unrelated writes. An organism that always protects the first value preserves a stale answer on those larger panels.

In a direct test, write 7 to key 11, then 29 and 31 to other keys. Write 42 either to a new key or to 11. Query 11 or a missing key from each prefix. The four expected answers are **8, 0, 43, 0**. Both encoded programs returned **8, 8, 8, 8**. Their memory was identical across all four versions. No function of that memory and the requested key can tell whether 11 was updated.

The [probe](../tools/retention_probe.py) also checks first values 0 and 65,535. With zero first, the original programs kept 29. Encoding preserved 1 and 65,536 at the two extremes. Neither repair supplied key recognition.

Run with the [reference build](../README.md#run-the-reference-checks). It uses the committed examples and development panels only.

```sh
python3 -B tools/retention_probe.py build/algo-evolve
```

[Next question](checkpoint-9-handoff.md) · [Earlier supplied reader](value-pressure.md)
