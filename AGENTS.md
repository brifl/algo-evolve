# Working on algo-evolve

The project studies whether evolution can invent efficient algorithms and data structures. Preserve enough information to answer three questions about a result. What did the world supply? What did the lineage invent? What did it cost?

## Keep the research rotation visible

Start with [current state](docs/current-state.md) and the linked active handoff. Read the relevant [track backlog](docs/research-roadmap.md) and protocol as needed. Use the brief and targeted case lookup first. Leave full archives on the operator machine.

- Use the title form `Checkpoint N — Algorithm Discovery`, `Checkpoint N — Engineering and Optimization` or `Checkpoint N — Controlled Research` in plans, handoffs, run records and completion reports. Include the track in new machine-readable manifests and reports. Leave historical evidence untouched.
- Rotate A → B → C from 20 onward. Target about 60/15/25 percent of effort across cycles. Give A substantial search time, B a measured reusable bottleneck, and C one question from the last discovery run. If a real dependency changes the order, record the reason, owner and return checkpoint. Carry all other leads into the relevant backlog with prior evidence, dependency, possible test and trigger.
- On handoff and completion update current state, links and backlog. Record the active owner, exact next action, last completed work, open scientific question, limitations and run status. Distinguish design, engineering readiness, operator launch, partial evidence and verified completion. Never mark a milestone achieved solely because its campaign finished.
- Keep computational exploration cheap to supervise. Calibrate only on engineering keys. For discovery, require an explicit operator-approved budget per campaign. Time approved for an earlier experiment does not transfer. Give one tested detached Docker command plus status, resume and read commands. No agent polling. Never rerun completed science just to produce a new summary.

## Start with the request and the design

- The current user request sets the goal and scope. Read the project overview and the relevant design sections. Check adopted decisions against the implementation and tests that exist. Keep proposals such as the first primitive profiles, lifetime code mutability, and tier surcharges open until a decision is recorded or the user selects one for an experiment. [README.md](README.md) · [DESIGN.md](DESIGN.md)
- During design, record an agreed decision, its rationale, and how to check it in the design document. When implementation is requested, deliver the authorized slice. Pause at a requested review boundary. For a continuous-run request, keep advancing within the agreed scope.
- The maintainer sets research priorities and resolves material tradeoffs. ChatGPT can help design experiments and challenge interpretations. Codex owns routine engineering decisions, implementation, runs, and verification within scope. Use judgment for reversible choices. Ask one focused question when an unresolved decision would materially change the research aim, operator-visible behavior, or resource budget beyond the request. Continue independent work while an answer is pending.
- On a new or resumed session, check the current branch, status, scoped diff, and recent commits. Reconcile any running experiment and its last checkpoint before restarting it. When the checkout includes a project-local Vibe workflow, follow its checked-in instructions and use its existing state and plan records for continuity. In a plain checkout, the request, design, and Git history provide the starting point.

## Work in verifiable checkpoints

Choose one observable outcome, the smallest change that delivers it, and a check that could expose a wrong result. Use the repository's actual build, run, and test commands as they become available. Exercise the normal entry point affected by the change. Reuse existing code and interfaces, and keep the diff focused on the owning component.

For example, a checkpoint implementing two-bit recall can try all four input pairs and both queries. Clear the external ports, fork the same pre-query state, and trace where each answer came from and how much work it consumed. The eight outcomes check recall. The trace shows whether the information persisted inside the organism.

For a failure, test one concrete explanation and use the result to choose the next action. If progress depends on missing information or hardware, record the last verified result, the specific blocker, and the exact action that would resolve it. Complete the checks that can run independently.

## Preserve the meaning of a simulation

- Keep primitive rules, sequencing, and founder material explicit. Seeding and supplying a sequencer are independent choices. In a local-rule world, a seed must execute through the declared cell rules. Record founder instructions separately from random-number seeds.
- Preserve state visibility, inheritance, and logical charges when batching or fusing operations. In the proposed composite model, meter the primitives inside each call and apply the configured surcharges. Use a hand trace or small reference implementation to compare outputs, state changes, and remaining budget. Include a boundary relevant to the change, such as fuel running out inside a nested call.
- When a change affects checkpointing or replay, compare a restored run with an uninterrupted run on the same configuration and backend. Check world and organism state, random-generator positions, and any counters, events, or selection state that affect the next step.

## Measure on the target machine

The target is an RTX 4090 with 24 GB of VRAM and the latest stable CUDA Toolkit it supports. Keep active simulation work and state on the GPU. The i7-13700 handles orchestration, logging, and visualization, with bounded staging in 64 GB of RAM and snapshot retention on the 4 TB SSD.

Use the existing Docker CUDA image for GPU development on the RTX 4060 laptop (32 GB system RAM) and for larger runs on the 4090. Start with the laptop preset and compare the same logical run before scaling. Capture the image ID, source revision and device-specific plan alongside results. [Docker workflow and machine settings](docs/checkpoint-3-handoff.md#one-docker-toolchain-two-run-sizes)

For a resource or throughput claim, identify the commit, workload, run configuration, GPU, exact build toolkit and driver, and measurement interval. Report useful work per unit time. Measure steady-state VRAM against the configured full-load target and report live bytes, reserved bytes, and peak usage against the ceiling. Include temporary, offspring, and checkpoint buffers in that peak. When the 4090 is unavailable, report the reference checks actually run and leave the exact target-machine command and expected signal for the remaining measurement.

## Run longer experiments unattended

Use short checks in an agent session. For a scaled run, provide one tested local command that can finish unattended and summarize its own results, with a one-hour ceiling unless the operator specifies otherwise. End the session while the operator runs it. On return, start with compact statistics, provenance, misses and failures. Read detailed traces only to answer a specific question. Keep raw data locally and make summaries reproducible without another simulation. [Checkpoint 5 workflow](docs/checkpoint-5-handoff.md#5b-make-longer-runs-inexpensive-to-supervise)

For [paired studies](docs/checkpoint-15-handoff.md), reuse the recipe, campaign runner and reducer. Reserve agent time for design, failures and interpretation. Run only small engineering fixtures in-session. Leave the fixed, fresh measurement to the operator’s detached job. The panel-diversity campaign has an explicit six-hour ceiling. Stop when its sample is complete. Never keep an agent polling the job.

On return, read the verified short summary first. Use the compact JSON or a bounded case filter for a specific question. Keep required in-run checks. Rebuild tables from saved evidence only when needed. Replay a candidate only to investigate a concrete discrepancy or mechanism. Avoid duplicate measured runs, blanket CPU replay and raw logs in the review context. Keep large artifacts on the operator’s SSD.

## Evaluate scientific claims

- Before a discovery run, specify the hypothesis, comparison, search budget, success threshold, and held-out evaluation cases. Keep reference learners and hidden answers on the evaluator side of a de novo experiment. Preserve the configuration, seeds, lineage, and executable candidate needed for replay. Version a scoring or budget change and rerun the comparison it affects.
- Match the evidence to the claim. Independent rediscovery needs isolated origins. For seed utility, compare fresh populations given the recurrent instruction, an empty library, or an unrelated seed matched in size, tier, and operand count. A claim about a learned mechanism needs inspection and a replay that perturbs the suspected mechanism. Report successes out of total runs, the relevant control, and the strongest alternative explanation.

## Git and handoff

- Work on the current branch and preserve unrelated edits. Stage only the files or hunks that belong to the checkpoint. Commit each verified unit with an imperative subject and its checkpoint ID when one is assigned. Push verified checkpoints on `main` to `origin/main` and verify the remote SHA. Other pushes, branch changes, pull requests, remote changes and history rewrites require explicit authorization.
- At an interruption, leave the owned files or commit, last verified result, running job or snapshot identifier if applicable, and next action in the existing handoff. At completion, link the relevant commit or result, give the command and observed outcome for checks you ran, and identify any uncertainty the next collaborator needs to resolve.
