# algo-evolve

Could a population of small programs discover a perceptron if its world supplied only arithmetic, memory, and examples? The aim of **algo-evolve** is to discover algorithms and data structures through evolution on a single GPU. A useful discovery is something we can extract, run on fresh inputs, and explain well enough to tell what it does and what it costs.

An experiment can supply an initial instruction library, start with primitives and let a vocabulary evolve, or even let execution order emerge from local updates. Seed instructions can change or disappear in descendants. We want to see which small operations arise independently and whether giving them to a fresh population helps it solve a new task sooner.

The first platform version is specified and ready for implementation. Start with the [research design](DESIGN.md), [platform contract](docs/platform-v1.md), and [worked examples and build checkpoints](docs/conformance-v1.md).

## Research goals

- **Storage and knowledge encoding.** Evolve ways to retain observations, retrieve them later, and represent relationships in limited memory. An embedding is one possible outcome.
- **Computation and algorithm execution.** Evolve procedures that apply stored knowledge to new inputs, or that interpret and execute another procedure supplied as data.
- **Strategic learning.** Discover when to request information, update a belief, or act using what has already been learned.
- **Reproduction, resource use, and competition.** Study digital organisms that construct viable descendants and compete for the resources needed to keep a lineage alive.

## First proposed experiment

Draw a different hidden line for each lifetime. A program sees points on a plane, guesses which side they fall on, and receives the correct answers during teaching. It then classifies fresh points without feedback. Evolution can pass a learning procedure to the next generation. Each newborn must learn its own line.

A hand-written perceptron gives us a reference for accuracy, examples consumed, memory, and execution cost. An evolved program that performs well could have rediscovered a perceptron or found another way to solve the task. Replaying the program and changing its learned state lets us investigate which happened.

## Target workstation

The NVIDIA RTX 4090 will run the simulation with a configurable budget inside its 24 GB of VRAM. The Intel Core i7-13700 will manage experiments, logging, and visualization. The 64 GB of system RAM will support analysis and checkpoint staging, and the 4 TB SSD will store snapshots and discoveries.

## License

[MIT License](LICENSE).
