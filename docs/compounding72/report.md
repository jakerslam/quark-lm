# Does Concept compound its discoveries across unfamiliar curricula?

**No measurable advantage from recursion beyond one step was established.** On six disjoint curricula, proof reuse and primitive reconstruction produced identical verified results at the same total CPU budget. In a separate favorable test Concept produced a proof spanning three generations. Disabling the third generation of reuse preserved every result. This isolates a real benefit from a reusable lemma in one selected case and a remaining gap in recursive acquisition.

## Primary test

I froze the [protocol](protocol.md) before measuring the arms at Cycle 72 commit 9eadb05. Cycle 72's original Gate 3 registered formulas directly, including intersections that normalize to earlier formulas. Its comparison timed a later discovery call against a newly populated primitive arm. Here both sides started with an empty learner and paid from the first observation.

I enumerated the existing relational grammar through size seven, collapsed identical truth tables over all 512 three-node graphs and excluded Cycle 72's seven familiar predicates plus transitivity. A fixed shuffle divided 36 different behaviors into six curricula. Within each curriculum the more permissive predicates came first, giving stronger later statements opportunities to imply earlier ones. Two were taught initially and one more in each of four subsequent waves. These are unfamiliar unary relational tasks within a known grammar. The curricula differ in target behavior but reuse the graph input grid. No claim of generalization across domains follows.

Each learner received positive and negative examples, never the target expression. Cycle 66's generic synthesizer searched for a separating program. The harness required agreement on 96 separate four- and five-node graphs before registering it. All 36 also passed a later audit on 192 distinct six- to eight-node graphs per predicate. This is finite evidence of predicate identity. The implications themselves use checked proofs.

After each acquisition wave the harness called production resolve in discovery mode, then serialized and restored the whole learner. The default size-five goal grammar, six ranked goals and 48 attempts were common to both arms. Both retained exact proofs, cached primitive derivations including failures, and reused graph evaluations within a curriculum. Primitive reconstruction disabled only composition into a new proof. The harness supplied the curriculum, registration, timing, caches and discovery trigger. Production selected its own goals, helpers and proof steps. It still solves the next labeled predicate independently of those proofs. The experiment can establish recursive acquisition of new implications, but this path cannot show proof-guided predicate synthesis.

The primary allowance was **two process CPU seconds per curriculum**, including initialization, synthesis, validation, unsuccessful searches, retrieval, composition, proof checking, checkpointing and restoration. Only complete waves within the cumulative allowance earned credit. Runs continued past each cutoff for diagnosis. Fixture generation and post-run analysis were excluded equally. Three repetitions alternated order. Counts below are per repetition, with aggregate times given as the median of the three six-curriculum totals.

| Primary measure | Primitive | Composition enabled |
|---|---:|---:|
| Verified predicates | 36 | 36 |
| Distinct verified premise–goal pairs | 12 | 12 |
| Multi-premise consequences, summed across curricula | 2 | 2 |
| Earlier-wave proof used | 0 | 1 |
| Proof chains spanning at least three waves | 0 | 0 |
| Uncached primitive proof searches | 46 | 54 |
| Total CPU seconds | 3.325 | 3.347 |

The difference in time was small compared with run-to-run variation. No curriculum gained or lost an implication. At 0.5 seconds per curriculum the median was 29 predicates and three implications for each arm. Both reached full primary coverage by one second. Many waves had no viable shared proof, so these results alone would be a weak test of compounding. A separate favorable curriculum based on the longest empirically nested chain, with a second initial predicate, also tied at eight predicates and eight implications over seven waves. Two earlier proofs were reused, neither recursively.

## Was deeper reuse even available?

I screened every strict empirical implication among the 36 synthesized predicates. Of 217 possible directions, 66 had a verified direct proof using the existing bounded prover. I then searched for ways to attach these bridges to verified goals, independent of classroom order. This diagnostic is limited to strict inclusion on the three-node grid and the current proof calculus. It is not an impossibility result.

| Goal grammar | Nonconstant goals | Two-premise routes | Three-premise routes |
|---|---:|---:|---:|
| Default, size five | 46 | 9 | 0 |
| Expanded, size seven | 121 | 38 | 4 |

With the larger grammar the six disjoint curricula, rerun once, produced **25 identical implications on each side** within the same two-second allowance. Composition reused three earlier relationships. No proof spanned three waves. Aggregate CPU was 8.921 s for primitive reconstruction and 9.136 s with composition. Enlarging the available goals helped both arms.

## Positive control and causal intervention

I deliberately selected the three overlapping sequences that could realize the four deeper routes. I allowed singleton proofs, the entire size-seven goal list and up to 48 attempts per wave. These choices used diagnostic knowledge and the cost of identifying these sequences is outside the runs. They are tests of capability, not additional independent evidence. The default helper ordering took shorter routes. A benchmark intervention tried recent certificates first, without specifying which one to use. A second intervention kept that order but prevented previously composed proofs from supplying another step. It still permitted reuse of every primitive proof.

| Selected sequence | Primitive | One-step only | Deeper reuse | Three-wave routes with deeper reuse |
|---|---:|---:|---:|---:|
| 2.2 → 0.5 → 4.5 | 39 | 39 | 39 | 2 |
| 5.2 → 4.3 → 1.5 | 7 | 20 | 20 | 1 |
| 5.4 → 0.5 → 4.5 | 38 | 38 | 38 | 1 |

Entries are median credited implications at two CPU seconds over three rotated runs. Sequence labels identify curriculum and zero-based position. Each also used one common filler predicate. At completion all three arms finished the first and third sequences with identical outputs. In the middle sequence primitive reconstruction finished with 14, versus 20 for **both** reuse arms. The two-second primitive score of seven reflects the uncommitted final wave. At completion these six extra certificates were distinct formula pairs, not six independent ideas. Both reuse arms returned the exact same sets in all three challenges. Timing differences between the two reuse arms varied by sequence.

For a concrete example, let R² denote two consecutive steps. The learner first inferred that R³ contains only self-loops. It proved that R⁴ is contained in R. It then learned that R³ is empty, and later that R² is empty. The newest-first policy reused the second proof to prove R² empty implies R⁴ contained in R. With deeper reuse blocked it reached the original self-loop lemma directly. The three-wave proof was mathematically genuine and economically dispensable in this example.

The bottleneck is visible in the discovery loop. To prove P implies G, it looks up a stored Q implies G and calls the primitive prover to establish P implies Q. The goal stays fixed down that lineage. The default search takes the first working helper. It can bypass intermediate generations, and trying unsuccessful helpers can cost more than proving the target directly. No result here establishes that a widening library improves later synthesis.

## Next decisive experiment

Teach a fresh domain where an acquired relationship can change the construction of the next predicate. Keep the one-step ablation and a matched primitive cache. Require several independent curricula where removing an intermediate discovery loses a later verified result or materially increases total CPU cost. Count both the failed attempts and the cost of learning to select helpers. Proof ancestry alone is insufficient.

## Reproduction and evidence

Run from the repository root with Python 3.12. Raw logs include wave costs, discoveries, held checks, per-proof ancestry and checkpoint sizes. The diagnostics use the complete output sets and reject differences between repetitions.

```sh
python -m concept.benchmarks.compounding72 > docs/compounding72/trials.jsonl
python -m concept.benchmarks.compounding72_summary
python -m concept.benchmarks.compounding72_bridges
python -m concept.benchmarks.compounding72_bridges 7
python -m concept.benchmarks.compounding72_wide > docs/compounding72/wide.jsonl
python -m concept.benchmarks.compounding72_intervention > docs/compounding72/intervention.jsonl
python -m concept.benchmarks.compounding72_diagnostics
python -m pytest -q concept/tests
```

[Budget summary](summary.json) · [Output comparisons](diagnostics.json) · [Primary trials](trials.jsonl) · [Default routes](bridges.json) · [Expanded routes](bridges7.json) · [Expanded trials](wide.jsonl) · [Depth intervention](intervention.jsonl)
