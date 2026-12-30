# Cycle 87 independent audit and blind transfer

Base `10ba197`. [Frozen protocol](protocol.md) committed as `b98ec32` before implementation. Research adapters only.

**Both systems discovered reusable multi-step deductions from their own proofs.** Removing Concept's learned fragments lost 75 valid answers in the forward transfer control at 20 ms. A conventional learner gained 84 against the same residual search. Conventional reconstruction alone solved every positive. Evidence supports meaningful transfer within this family and fails the test for a distinctive economic advantage.

## What Cycle 87 actually tested

I ran both original tests and reran all three benchmark functions. [Replication](replication.json). The direct, composed and macro sweeps reproduced 1/2/4 at 40 steps, 2/4/4 at 80 and 160, and 3/4/4 at 320. The 128-task lifecycle took 12.597 versus 3.120 CPU ms locally.

* [Lines 42–95](../../concept/benchmarks/autoresearch_cycle87.py#L42) construct all five formulas. The conventional code writes the exact proof, down to reference numbers. It receives the solution at implementation time.
* [Lines 96–128](../../concept/benchmarks/autoresearch_cycle87.py#L96) feed Concept each adjacent pair in order. The prover really derives the steps. Choosing the chain is external. The same step setting per call does not equalize total search against a fixed proof emitter.
* A further control-flow defect matters if a first step fails. The loop advances the previous expression regardless, and when the accumulated proof is absent a later local success can be counted without checking it from A. The reported successful full proofs checked from A. This latent issue did not explain the reproduced wins.
* [Lines 164–199](../../concept/benchmarks/autoresearch_cycle87.py#L164) rename R and replay one proof. No novel structure is tested. [Lines 213–247](../../concept/benchmarks/autoresearch_cycle87.py#L213) never connect the irrelevant proof to either search. Both jumps without C succeeded at 160, as the original report acknowledges. Failure to find a proof alone cannot certify a non-theorem.

## Experimental boundary

Each solver sees just an inclusion premise and the requested final inclusion. A network relationship is contained in a path of paired edge restrictions. Prove containment in a less restrictive path. For example, a local step can replace (A ∩ B) ∘ (C ∩ D) by A ∘ D. This example illustrates a mined fragment. Neither implementation receives that fragment or any intermediate goal list. The checker and underlying algebra are shared.

Each of five independent runs begins with empty memory. The 16 training examples exhaust three-factor tree shapes and branch choices. Test trees have four, six or eight factors, new symbols, randomized bracketing and branch choices. Each run has ten positives and two invalid requests per length. For invalid requests a required edge type is replaced with a fresh empty relation. On a singleton domain all remaining types are universal, making the premise true and conclusion false. Each positive also has a concrete checked proof from the conventional solver. Solvers get no labels, generation metadata, proof traces from each other or test feedback. Structure is unique within each run. Across runs 137 distinct positive shapes occur in 150 trials. These are related synthetic problems, not independent domains.

**Concept arm.** Production `derive_implication_proof` builds training proofs. The experimental harness extracts multi-step internal proof fragments by following references, excluding premise-dependent fragments and final conclusions. It groups identical proof instructions and applies production `anti_unify` to pairs of traces, preserving recurring variables. Only templates bindable from their local conclusion are retained.

**Conventional arm.** A generic recursive solver searches backward through intersections and monotone operators with memoization. It compiles its own checked subproofs into macros by replacing symbols with slots in first-use order. No fixed proof, branch choices, arity of the path or named relation is encoded. Both learners solved 16/16 training tasks per run. Concept retained 5–7 templates per run and the macro compiler 20. Alpha-equivalent variants can count separately. The compiler can abstract a single example while pairwise induction needs repetition.

The harness implements proof mining, scheduling and local reuse. These are experimental capabilities, **not an autonomous production resolve() result**. All final proofs are checked from the original premise. The learned fragments contain several instructions and hidden internal steps. The study does not demonstrate independent discovery of an arbitrary chain of latent relational concepts.

## Isolate the effect of acquired knowledge

The first tournament used a shared backward decomposition of monotone goals. At 20 ms all four trained and deletion arms solved 150/150. At 2 ms Concept scored 150 versus 148 with memory deleted. The macro scored 150 either way. All 150 successful learned runs per arm invoked learned fragments at 20 ms. Invocation alone would misleadingly suggest necessity. [Raw first run](results.jsonl).

I added a stricter forward control after observing that ceiling. It removes backward decomposition entirely from the learned arms. A generic traversal matches learned fragment inputs against the premise, keeps verified rewrites whose outputs occur in the goal, and lifts those deductions through monotonicity. It then submits the residual problem to the same native prover and uses production proof composition. Deleting the bank leaves direct native search. A separate conventional solver retains its full ability to reconstruct the proof cheaply.

| Verified within 20 ms | 4 factors | 6 factors | 8 factors | Total |
|---|---:|---:|---:|---:|
| Native after deletion | 31 | 0 | 0 | 31/150 |
| Concept fragments | 50 | 50 | 6 | 106/150 |
| Conventional fragments | 50 | 50 | 15 | 115/150 |
| Conventional reconstruction | 50 | 50 | 50 | 150/150 |

Both learned arms preserved every native success. At six factors the complete 0 to 50 change for each learner is the clearest transfer effect. At eight factors both struggled. Using multiple fragments in one proof demonstrates composition. It does not establish that a second generation of abstractions was independently induced.

At 2 ms the corresponding totals were 7, 68, 91 and 149. This short deadline is sensitive to timing noise. An earlier post-scored forward run returned 0, 62, 92 and 150 at 2 ms and identical aggregate counts to the table at 20 ms. Zero invalid proofs were accepted. At 20 ms 23 native and two Concept negative cases timed out. Abstention is distinct from refutation.

## Unseen operator context

An exploratory shift wraps each top-level child of the premise path and target path in converse. No training example contains converse. The existing algebra already supplies converse monotonicity. This tests reuse beneath an unfamiliar context rather than learning that axiom. On the singleton control graph the countermodel is unchanged.

| 20 ms | Native | Concept fragments | Conventional fragments | Conventional reconstruction |
|---|---:|---:|---:|---:|
| With converse | 13 | 62 | 84 | 150 |

Transfer survived but weakened. This extra test was added after the main experiment and reuses its underlying trees.

## Costs, limitations and verdict

The same 2 CPU seconds per training run and 2 or 20 CPU ms per test request are available to each arm. No pooling or borrowing. The original and first forward passes score completed calls by CPU cutoff, discarding late proofs. The confirming [bounded run](bounded.jsonl) also sets a per-call Linux profiling timer and checks elapsed CPU including final verification. Timer delivery can lag. No late result earns credit or changes later requests. Results include raw elapsed times and timeouts. All training completed well below the ceiling.

At 20 ms across five runs the bounded forward Concept arm consumed 1,109 ms including 109 ms training. Conventional fragments consumed 579 ms including 11 ms training. Conventional reconstruction consumed about 4 ms with no training needed. Deletion consumed 3,909 ms in evaluation alone, with any original training cost sunk. These unequal-coverage times are descriptive. No speedup ratio is inferred. CPU includes failed work and timer overshoot, excludes common input generation, file output and imports. No persistence or long-running maintenance was tested.

**Checkpoint verdict.** The specific hypothesis that Concept's independently acquired deductions buy greater coverage or lower cost than conventional learning and reconstruction fails here. The useful causal result is narrower. Learning proof fragments makes later proofs accessible to a bounded general search. Most of the full-system benefit on this family can also be obtained directly by choosing a better proof search order. Generic decomposition should be retained as a competitor in future work.

## Reproduce

Linux, Python 3.12, from the repository root with project dependencies installed. Runs overwrite JSON files. Timings vary by host.

```bash
export PYTHONPATH="$PWD:$PYTHONPATH" PYTHONHASHSEED=0
python -m pytest -q concept/tests/test_autoresearch_cycle87.py
cd docs/blind87
python replicate.py > replication.json
python blind.py > results.jsonl
python forward.py > forward.jsonl
python bounded.py > bounded.jsonl
python bounded.py --shift > shift.jsonl
python summarize.py
```
