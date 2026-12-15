# Platform v1 conformance and implementation handoff

The examples below are expected results that Codex can turn into tests. The first platform milestone is agreement between a scalar reference and CUDA on these outcomes, state transitions, and costs. A stochastic discovery is unnecessary to pass a deterministic platform check. [Engine contract](platform-v1.md) · [Laboratory contract](laboratory-v1.md) · [Machine-readable vectors](fixtures/platform-v1.json) · [Example run manifest](fixtures/recall-run-v1.json)

## Two-bit recall

One episode has four frames. The four public VM ports are A, B, Q, E. Present `(a,0,0,0)`, `(0,b,0,0)`, `(0,0,0,0)`, then `(0,0,q,1)`. Clear external ports and the staged output after each closed frame. Only the final frame is scored. Fork the same pre-query state for each q when tracing. In population evaluation, each of the eight cases has its own complete lifetime and charge.

| First bit a | Second bit b | Query q | Expected answer | VM primitive work | Ring cell updates |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 45 | 20 |
| 0 | 0 | 1 | 0 | 45 | 20 |
| 0 | 1 | 0 | 0 | 45 | 20 |
| 0 | 1 | 1 | 1 | 45 | 20 |
| 1 | 0 | 0 | 1 | 45 | 20 |
| 1 | 0 | 1 | 0 | 45 | 20 |
| 1 | 1 | 0 | 1 | 45 | 20 |
| 1 | 1 | 1 | 1 | 45 | 20 |

**Sequenced witness.** The supplied 17-row `genomes.recall` program branches on E. A non-query frame adds A to memory word 0 and B to word 1, then closes. On this schedule each lane receives its bit once. A query loads memory[Q] and emits it. For the pair (1,0), the first two memory words after each of the first three frames are (1,0). Cumulative work is 13, 26, then 39. The query executes rows 0, 1, 13, 14, 15, 16. It consumes six units and emits 1 or 0. The program's canonical encoded length is 140 bytes and its SHA-256 is `1a137133fe0d501ef3ddeb92e0528452dcfa1723a9f391ad217f5a3ffba90456`.

**Local witness.** In ascending site order the five truth tables are `00 FC B8 EE 00` in hex. All signal bits start at 0. Wire A to site 0, B to site 4, and Q to site 2 as overlays for each tick. E gates scoring in the evaluator. The response always comes from site 2's newly committed bit. Site 1 computes left OR self, site 3 computes self OR right, and site 2 selects its left or right neighbor using its effective self bit. The evaluator never selects the output site based on q.

| Frame for (1,0) | Committed ring state, sites 0…4 | Total work |
| --- | --- | ---: |
| Birth | `00000` | 0 |
| First bit | `01000` | 5 |
| Second bit | `01100` | 10 |
| Blank delay | `01100` | 15 |
| Query 0 from fork | `01100`, output 1 | 20 |
| Query 1 from same fork | `01000`, output 0 | 20 |

The stored bits occupy sites 1 and 3. Clearing input overlays between frames leaves those bits intact. The multiplexing behavior comes from the supplied site material. In `rings.shift` every table is `F0` (copy left) and there are no overlays. Starting at `10000`, four slice units yield with minimum five, unchanged state and zero charge. Five units commit `01000` and cost five. This catches an accidental in-place, order-dependent update.

## Calls and budget boundaries

In `genomes.multiply_add`, three IMM rows set r0=3, r1=4, r2=5. Main row 3 calls definition 0 with r0…r3 as its four bindings. The body multiplies into r3 and adds r2 to it. Root row 4 stages r3 and row 5 ends the frame.

| Boundary | Canonical state | Cumulative work |
| --- | --- | ---: |
| Three root primitives complete | Main next row 3, r3=0, no response | 3 |
| First leaf commits, slice expires | Main continuation 4, definition 0 next row 1, r3=12, no response | 4 |
| Next leaf commits and returns | Main next row 4, empty call stack, r3=17 | 5 |
| OUT commits | Response 17 staged, main next row 5 | 6 |
| END closes frame | Valid response 17 delivered | 7 |

Checkpoint at work 4, restore into a fresh process, and continue with a different legal slice size. The committed result and total work must match uninterrupted execution. In `genomes.nested`, definition 1 calls definition 0 and then adds r2 once more. At work 4 the active definition positions from outer to inner are (1,1) and (0,1). After resumption the result is 22 at work 8. With lifetime fuel 4 the multiply commits and the episode ends `LIFETIME_LIMIT` before the add. With frame fuel 4 and ample lifetime fuel it ends `FRAME_LIMIT`. Neither incomplete frame delivers a response.

Check the same inputs at slice sizes 1, 2, 3, 4, 7 and 64 for the VM. Also check unsigned wrap, signed comparison, dynamic invalid memory, invalid static founder material, and size pricing. With 16 words, loading index 16 faults at row 1 after two total primitives. A literal 0xffffffff plus one wraps to zero, and signed −1 is less than zero. The JSON includes expected work and outputs. A statically invalid CALL ID is a zero-work admission error. The invalid-founder cases also exercise a cyclic definition and an out-of-range static branch. An aliasing case binds p0, p2 and p3 to one root register. It outputs 25 after six primitives.

With the nested witness, set the preferred expanded size to one and the scale to one at tiers 1 and 2. The inner two-leaf definition adds a price of one and the outer three-leaf definition adds three. A complete invocation costs eight primitives and four price units, even if paused mid-call. In carry mode the four price units attach once to the carrier and the same execution consumes eight primitives.

## One laboratory generation

Use parents in logical slot order. In the vector catalog a VM genome contains assembly arrays in `main` and definition arrays keyed by decimal ID in `definitions`. A CALL array lists opcode, definition ID, then its four actual register indices. Other arrays follow assembly operand order in the platform contract. These four explicit founders exercise the mechanism of selection. They include known solutions deliberately.

| Parent | Correct / 8 | Completed / 8 | Charged work | Carried bytes |
| --- | ---: | ---: | ---: | ---: |
| 0, always outputs 0 | 4 | 8 | 96 | 28 |
| 1, recall witness | 8 | 8 | 360 | 140 |
| 2, always outputs 1 | 4 | 8 | 96 | 28 |
| 3, invalid dynamic load | 0 | 0 | 16 | 28 |

First use the scripted *decoded* draws in `generation.draws` to isolate the genetics. The four selected parents are 1, 0, 1, 2. Child 0 is an elite copy. Child 1 changes the constant from 0 to 1. Child 2 factors recall rows 4–5 (LD followed by ADD) into a new callable definition, and its root branch target shifts from 13 to 12. Child 3 attempts to inline a literal and inherits a copy with reason `NOT_CALL`. After reevaluation, child scores are 8, 4, 8, 4. Work is 360, 96, 360, 96. Carried sizes are 140, 28, 152, 28. Fresh IDs and origin records distinguish identical genome bytes. Separately, flipping bit 2 of the ring witness's gate at site 2 changes its table from 184 to 188 and drops recall to 7 of 8.

Then run the ordinary sample manifest. With master seed 1, replicate 0, parent generation 0 and domain 3 for tournaments, the three non-elite pairs are (1,2), (3,1), and (1,3). All four children descend from parent 1. Their operations are elite copy, insertion, copy, and replacement. Their correct counts are 8, 8, 8, 6, and work totals are 360, 392, 360, 360. The JSON records the exact edited rows and four canonical offspring hashes. This normal run uses the runtime random generator. At zero key and counter the generator must also match the four upstream words in `rng`.

**Perceptron control.** The separate `evaluator_only` section contains a 39-row hand-written VM control. From zero weights it predicts 1 for (2,−1). Feedback 0 changes the signed coefficients and bias to (−2,1,−1). It then predicts 1 for (−2,1) and 0 for (2,−1). Cumulative charges are 24, 61, 85 and 109. Registering this control in the evaluator gives the search access only to the declared task ports.

## Capacity and performance

The synthetic sizing fixture uses a ceiling of 20,480 MiB, a 512 MiB context allowance, 512 MiB fixed allocation, 64 MiB per complete replicate, and a peak scratch requirement of `256 + 8B` MiB. The planned worst-case total is `1,280 + 72B` MiB. A single replicate needs 1,352 MiB. With enough queued work, 266 fit at 20,432 MiB. The 267th would require 20,504 MiB. With only four requested replicates, schedule four and report workload-limited occupancy. With a ceiling below 1,352 MiB, report the one-world minimum. These numbers validate admission arithmetic. The 4090 benchmark must substitute measured context and real allocator reservations and report where attribution is incomplete.

On the target, benchmark the branch-light VM, a bounded divergent VM workload, and synchronous rings at multiple sizes. Include a run with reporting and a checkpoint active. Record the fully resolved workload, completed trials/s, primitive work/s or cell updates/s, CUDA timing and wall time, host transfer time, live/reserved/peak VRAM, and host high-water mark. Warm up context and buffers, synchronize measurement boundaries, use at least five equal-work timed repetitions, and report the median and range. Measure full-load occupancy with enough independent work to approach the configured target. Set a throughput regression threshold from the first repeatable hardware baseline.

## Operator interface and implementation order

The commands below name the intended interface for the build. Checkpoint 3 implements `conform`, `plan` and `run` for reference and CUDA, `smoke` for GPU founder evaluation and `replay` for a fresh scalar evaluation of exported material. Checkpoint 4 adds `inspect` and `resume` for durable run directories. The manifest's founder catalog path is relative to the manifest. Catalog names select entries only from `genomes` for the VM or `rings` for the local profile. The evaluator control has a separate namespace. An explicitly selected backend or output directory on the command line overrides the physical or observation setting in the saved manifest. These overrides affect only physical execution and observation. An existing run directory requires an explicit resume or a fresh output path. [Reviewed device results](checkpoint-2-review.md) · [Checkpoint 4 review](checkpoint-4-review.md)

```sh
cmake -S . -B build -DALGO_EVOLVE_CUDA=ON
cmake --build build
build/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend reference
build/algo-evolve conform --vectors docs/fixtures/platform-v1.json --backend cuda
build/algo-evolve plan --config docs/fixtures/recall-run-v1.json --backend cuda
build/algo-evolve run --config docs/fixtures/recall-run-v1.json --backend cuda --out runs/recall
build/algo-evolve inspect --run runs/recall
build/algo-evolve resume --checkpoint runs/recall/checkpoints/latest --backend cuda
```

`plan` resolves inputs, bounds, and capacity before population execution. `conform` prints the case ID and first state/charge difference on failure, and exits nonzero. `run` exits successfully after the requested evaluation frontier is durable. The resolved manifest example demonstrates the physical limits and observation keys. `batch_cap` bounds concurrent independent replicates. `checkpoint_every_generations` and `progress_every_generations` are positive intervals over evaluated generations (zero disables periodic output). `keep_last` bounds regular snapshots, with a minimum of one when checkpointing. A user pause finishes the current committed boundary and writes a resumable checkpoint. `latest` resolves only a verified, complete checkpoint. Resuming a finished run returns its existing result. `inspect` reads a durable summary or snapshot and can render sampled data on the CPU. The build must provide a reference-only configuration (`cmake -S . -B build -DALGO_EVOLVE_CUDA=OFF`) for conformance on a host without a CUDA device.

| Checkpoint | Observable deliverable | Acceptance evidence |
| --- | --- | --- |
| 1. Reference execution | Manifest resolver, genome encoder/validator, scalar VM and ring, four-frame task, headless conformance | All eight cases on both profiles, distinct state/stop/fuel edges, canonical genome hash, RNG vector. |
| 2. Bounded CUDA execution | Device-resident hot state, admission planner, both profile kernels, sampled counters | CPU/CUDA exact logical traces. Physical batches and legal slice sizes can change without changing a candidate's evaluation. Tiny and over-cap requests produce the specified outcomes. |
| 3. Population and composition | Whole-generation scoring, deterministic selection and variation, both offspring profiles, bounded genealogy export | Scripted factor/rejection fixture, real seed-1 offspring hashes and scores, one local gate mutation. Capture parents and an extracted child for independent replay. |
| 4. Save, restore, inspect | Durable frontier publication, restart, quota/backpressure, version checks, CPU progress/sample display | Resume a nested call, a live ring, and a generation boundary. Compare with uninterrupted runs. Interrupt a write, exhaust disk quota, and alter a checksum. Keep the previous usable frontier and report the precise failure. |
| 5. Target characterization and pilot | Memory/throughput report on the 4090 and evaluator-only hidden-boundary control | Include resource peaks with snapshots, five-repetition timing distributions, integer reference agreement, and the exact toolkit/driver. Freeze the first discovery protocol after development calibration. |

Both GPU profiles passed the population and replay checks on FLEXO and robot1-x. [Checkpoint 5](checkpoint-5-review.md) completed platform characterization. The dictionary pilot has separate scientific criteria. [Generation results and behavioral audit](checkpoint-3-review.md#what-the-empty-library-programs-did) · [Next Codex prompt](checkpoint-8-handoff.md#copy-ready-prompt)
