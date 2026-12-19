# Checkpoint 28 — Controlled Research · How did island 307 acquire indexed memory?

**Ready for the operator on robot1-x.** The archived path is still unseen here. The two sampled programs and prior test results are known. This is an exploratory mechanism study of a single chosen lineage. The [engineering review](checkpoint-27-review.md) is complete. No new discovery campaign is authorized or needed for this analysis.

## Run once from WSL

Keep Docker running with the original image and the completed Checkpoint 26 desktop campaign in place. Use the ordinary checkout.

```sh
cd ~/src/algo-evolve && git pull --ff-only && python3 -B tools/spacing_ancestry.py
```

Paste the short report, including both terminal champions. The [reader](../tools/spacing_ancestry.py) runs in the foreground. It uses the archived executable's CPU reference backend in the original Docker image, with the NVIDIA runtime available for compatibility. No training, selection, new births or GPU benchmark. The container gets two CPUs, 3 GiB of memory, no network, read-only source and campaign mounts, and a 180-second worker timeout. If it fails, keep the archive intact and share the error.

Results go to `~/cp28-review`. Keep `analysis.json` and its receipt locally. Repeating the command reads the saved report. To read it explicitly without Docker, use `python3 -B tools/spacing_ancestry.py --read`.

## Why this path

At generation 2,880 the [prior program](fixtures/spacing-paths-v1.json) called definition 0, which reads a word then writes the payload to the same location. The address register started at zero. Substituting the actual arguments yields `LD 7 0` and `ST 0 4`. At 2,944 the same operations appear in main, separated by a comparison. The later program reads a supplied address and [restores the old word on reads](checkpoint-26-review.md#two-routes-into-two-channel-memory). The listings alone leave open an actual inline, edits to the call or its body, and independent reconstruction.

## Rules fixed before reading the intervening births

1. Use the first verified joint ABC nomination on island 307, pair 153, Spaced. Follow its actual parent slots through births 2,881–2,944 inclusive. Authenticate the Checkpoint 26 receipt, study, source, executable, screen and selected evidence. The previous [archive review](checkpoint-26-review.md) checked the complete 14 GiB digest. This targeted reader checks the stored digest identity, file size, selected hashes, slot path and record commitments. It does not hash the entire database again.
2. Replay each of the 64 incoming records once from the preceding sampled ancestor. Verify outcome, child fingerprint, copy flag, and both endpoint materials and screen results. Count changes separately from unique programs. Report all successful inline, factor and drop events, even if behavior stayed constant. Keep the complete edit list locally.
3. Credit a direct expansion only if the original main call and the two-row definition survived unchanged until a recorded inline on that exact call, and its bindings expanded to the predicted pair. Follow the physical rows through insertions and deletions. Editing a tracked row ends strict identity. Report the first interruption. A break leaves indirect continuity unresolved. Equivalent code appearing later cannot establish descent.
4. Apply the original v2 screen to all 65 programs, reusing only exact byte matches. Mask bits 1, 2 and 4 denote immediate recall, repeated retrieval and replacement, and interleaved channels, respectively. Joint success requires both ordinary and zero-write cases. These intermediate screen scores confer no additional verified discoveries.
5. For every ordered pair of distinct addresses a and b in 0–15, write 41 at a and 17 at b. Read b, a, b in one trace and b, b, b in its twin. Only the middle read address changes. Expect 17, 41, 17 and 17, 17, 17 respectively. Use price 1 and wallet 5,120. For each program count pairs with different nonmissing middle answers on completed trials, then pairs with all six answers correct. A change in response can precede successful retrieval. Count changed outputs, status, work, bill and touched mask across the 480 traces at each edit.
6. Select the first gain inside the gap for each of three outcomes. These are any middle-answer sensitivity, all 240 pairs correct, and joint ABC on the original screen. Report losses and returns. Test coincident gains once. Immediately undo the observed edit, require exact parent recovery, and restore it. Test the same undo at 2,944 only if [row and jump tracking](../tools/reread_edits.py) gives one valid inverse. Preserve exclusions. Require a byte-identical reserialization control and restored responses. Report the effect in each background independently.

The summary also retrieves the terminal slot-zero champions on 307 and 699 directly from archived evidence. These are separate paths. Their outputs do not select a birth or intervention.

## Review boundary

Distinguish an expansion that preserved tested behavior, the first response to an address, and a change required for reliable two-channel service. A successful late undo and rescue establishes dependence on that edit under these tests. Even exact continuity cannot show that reusable definitions increased the probability of invention. That would require comparable descendant populations with equivalent starting behavior and equal opportunities.

The [reference test](../tests/test_spacing_ancestry.py) constructs a path between the known listings with switching parent slots. It checks positive and broken identity, corrupt records, transient losses, mapped undos, restoration and receipt validation. Expanding the call alone in this constructed control preserved outputs, statuses, work, bills and touches on 480 trials. The actual order of edits and their effects await the operator. A local integration check exercised the CPU worker with a synthetic SQLite archive. Docker launch was checked with a test double.

Return here with the brief before committing to **Checkpoint 29 — Algorithm Discovery**. The current candidate asks whether retrieval can evolve when the key no longer directly specifies a memory slot. Keep that a fresh comparison with its own agreed budget.
