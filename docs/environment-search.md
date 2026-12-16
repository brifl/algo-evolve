# Evolving environments for algorithm discovery

**Long-term research proposal.** Given a capability and a compute budget, can we discover training conditions that reliably produce useful algorithms in fresh populations? The environment can itself be a reusable result. Preserve its schedule, the range of tasks and scales where it worked, and the cost of finding it.

[Checkpoint 12](checkpoint-12-handoff.md) remains a fixed experiment. The [dictionary and reproduction roadmap](evolution-experiments.md) stands. This proposal introduces no live tuning, new primitive, reward or implementation requirement.

## What competes

An inner population evolves programs. A slower outer search compares environments by starting multiple independent populations in each. A winning environment passes on its settings. Restart from the same founder distribution for each comparison. Transferring a winning organism as well would test a different hypothesis.

For a dictionary, the experimenter might require repeated correct lookups after updates, including zero, and unrelated writes under a fixed memory and work limit. A training environment could vary how often updates occur, when reads happen and how strongly memory savings influence parent selection. The evaluator applies the same unseen workloads and accounting rules to every candidate. It never asks for a particular data structure. If a specific mechanism matters, verify it separately by intervention.

| Candidate | Question |
| --- | --- |
| Constant settings | Which combination of pressures works consistently? |
| Bounded random drift during a run | Does variation itself help? Freeze the ranges, step size, cadence and random streams. |
| A schedule inherited and mutated between runs | Does the order of pressures matter? Test the same phases in reverse and a fixed mixture with matched exposure. |

For example, try delaying reads early in evolution, then interleave them with writes. The first phase might preserve a partial solution. The second might expose its tendency to erase a value on retrieval. Reverse the order as a control. A later study could let a schedule respond to population statistics available during training.

## Score discovery independently

Use the fraction of fresh runs producing at least one confirmed solution by a fixed work budget as the first objective. Give each run the same candidate submission limit and inspection times. Count a successful family once per run and include failures in the denominator. Report the cumulative fraction solved at each budget, the execution and storage costs of solutions, wall time on the target GPU and the total cost of the outer search. This separates finding solutions sooner from finding cheaper solutions.

Keep discovery, training score and opportunities distinct. In [Checkpoint 11](checkpoint-11-review.md) the only [passing family](results/checkpoint-11/audit.json) came from block 132. That population had five proposals from continuously unchanged descendants of the supplied intermediate in the late reader 14 SLT treatment. [101 of 256 populations](results/checkpoint-11/blocks.csv) in that same treatment had more. This single origin cannot tell us how well that count predicts success across environments. Validate any cheap screening measure on separate runs before using it to eliminate settings.

## Spend more on fewer candidates

1. **Explore.** Sample a bounded range of settings. Match founder draws, task streams and random seeds across environments within each block. Start with few independent blocks per setting while keeping the full number of generations. If almost every score is zero, use an easier development task with a measurable success rate or collect more blocks.
2. **Promote and vary.** Compare environments across blocks. Give promising settings more fresh blocks, perturb some winners and reserve a fixed share for random newcomers and randomly chosen early losers. Freeze the promotion rule and budget in advance. Log every draw, score, cost and promotion so a tournament can be replayed.
3. **Check scale.** More independent runs improve precision. Larger populations and longer histories can change which environment wins. Test a representative sample of winners and discarded candidates at target scale. Measure rank reversals and the cost of missed winners. If small runs predict poorly, screen at a more representative scale.
4. **Confirm.** Freeze the chosen schedule. Start fresh lineages on untouched task families and seeds at target scale. Compare against the existing fixed environment and an equal-budget random search over settings. Use matched development blocks and the same final test across search methods. Keep all test outcomes out of the search. Repeat the entire selection process to measure how reliably the method finds a good environment.

A schedule that wins once may be expensive to discover. Report both the total compute needed for the first success including tuning and the cost of applying the frozen schedule to additional tasks. Test whether reuse repays that investment.

## First research decision

Start with a task where independent successes recur and failures remain common. First ask whether a small tournament can predict which fixed settings work at scale. Then test whether inherited schedules improve on that baseline. Keep [evolvability](hierarchical-composition.md) distinct by moving descendants into a common environment for an unseen task. That comparison asks whether the advantage travels with the lineage.

Related approaches include [evolving synthetic training environments](https://arxiv.org/abs/2202.02790) and [Hyperband's adaptive allocation of compute](https://www.jmlr.org/papers/v18/16-558.html). Their results motivate comparisons here. Whether cheap trials can identify environments that produce rare inventions remains open.
