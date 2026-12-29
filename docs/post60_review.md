# Cycle 60 review — who drives the lifecycle?

Audit baseline [648d94e](https://github.com/jakerslam/quark-lm/commit/648d94e). Scope is Concept alone. The [probe](../concept/benchmarks/post60_audit.py) reproduced [these results](post60_audit.json) on both the untouched baseline and the review branch. This branch preserves the original Cycle 60 benchmark and relations module. It fixes earlier audit defects separately.

## 1. The lifecycle is coordinated by the benchmark

**The benchmark still reports success when its property selector ignores all evidence.** It can also pass without ordinary search or the proposed derived relationship. These are separate interventions. The result establishes functioning component APIs, bounded property synthesis and persistence. It does not establish autonomous recursive learning.

| Intervention | Result |
|---|---|
| Run the original A–H acceptance test | Pass |
| Make ConsolidatingLearner.solve, Constructor.solve and UnifiedScheduler.solve raise on every call in the parent process | Pass, zero calls to all three. Report identical apart from variable serialized size. |
| Replace the derived expression by raw B in both selections | Pass |
| Replace selection by returning every stored property without examining any graph | Pass, B and E both report zero examinations |
| Run ordinary square and Boolean negation learning with both stores enabled, promote solutions and restore | Both tokens promoted. Zero relational properties and zero ledger entries. |

The negative controls invalidate the *acceptance criterion* as a test of autonomy. The bypass does not describe how the unmodified selector executes. The fresh subprocess uses direct arithmetic evaluation, outside the parent instrumentation.

### Who makes each decision?

See [autoresearch_cycle60.py, lines 90–193](../concept/benchmarks/autoresearch_cycle60.py#L90).

- **A.** The caller attaches both stores and supplies labeled graph families. The synthesizer tests two generated predicates at depth one. The caller picks transitivity by exact expression text, then registers its ID as valid. This is genuine bounded search with an externally chosen winner.
- **B.** The caller writes the expression for shared destinations. The selector evaluates the only stored hypothesis. Its ranking sorts the pool but iterates through every active property. Selection leaves the property store unchanged. No new reusable property of B is stored. The caller creates named conclusions, premise sets, an alternative and an independent evidence ID directly. None comes from an execution trace.
- **C–D.** The caller supplies the square program and verification examples. Promotion, serialization and fresh-process execution of the square are real. The subprocess counts relational records. It does not derive a relational answer.
- **E.** The caller repeats selection with the same expression and checks for the original ID. Reinitializing Random(777) and Random(778) inside each comprehension produces one distinct positive and one distinct negative edge set, repeated twelve times each.
- **F–G.** The caller names a property and episode without submitting a counterexample graph. It separately calls the ledger. The revision code executes real logic on manually constructed dependencies.
- **H.** The caller switches to symmetry examples, invokes synthesis again and checks a second exact expression. There is no learner decision about what to learn next.

### Why raw B passes

The positive generator already emits equivalence relations. The negatives violate raw transitivity. Therefore raw B separates the classes without discovering a transformation. On 200 newly sampled seven-node raw negatives, **102 actually satisfied transitivity after the shared-destination transformation**. Selection requires just one rejecting negative, so that mismatch need not fail the benchmark.

As a separating control, enumerate every loop-free directed graph on four labeled nodes and keep all 3,877 with nontransitive B. Label graphs using a direct shared-neighbor calculation independent of the evaluator. There are 1,835 positive and 2,042 negative graphs. The selector matches the source property on the supplied transformation and rejects raw B. This demonstrates a useful ability to check a proposed transformation. The control supplies it and is not a discovery score.

## 2. Architectural subtraction

Production references in [ConsolidatingLearner](../concept/tokens/constructive_reasoner.py#L451) initialize two optional attributes and save and restore them as metadata. Neither solve nor promote calls them. Cycle 60 moved useful relation algebra into a reusable module and reused ExprNode and the existing serializer. The Cycle 59 evaluator still exists. No existing authority for execution, dependency tracking or validation was retired.

The property store maintains hypothesis status, the ledger maintains validity, and the token library maintains executable dependencies. Refuting the property alone left its ledger entry valid. In the opposite direction, marking an actual square token contradicted in the ledger, saving and restoring still allowed the ordinary evaluator to return 64 for input 8. This tests access to an executable token, not whether a scheduler would rank it first.

Keep one authoritative record for each versioned claim and its evidence. Index expressions and dependencies as derived views. Execution should check that authority and record actual premise use. Search hints belong to discovery provenance. Only premises required for a proof should revoke its support. Avoid adding another independently mutable status table.

## 3. Foundational generality

[relations.py](../concept/tokens/relations.py#L28) supports binary relations, identity, converse, composition, intersection and subset. The synthesizer explores a narrower subset-inclusion grammar. Its terms do not generate INTER. A shared expression container alone does not give a shared execution model.

| Probe | Native relational result |
|---|---|
| Ordinary acquired square | unknown_rel_op:MUL |
| Ordinary Boolean negation | unknown_rel_op:NOT |
| Extracted inverse of multiplication | unknown_rel_op:DIV |
| Application of a restored abstraction | unknown_rel_op:CALL |

Graph predicates can return Booleans, and finite tables can encode some other operations. These probes measure direct native execution. They do not prove a mathematical impossibility. Generalize the lifecycle first by giving existing evaluators a common typed interface for inputs, outcomes, applicability, cost, evidence and replay. Require an actual cross-domain demonstration before claiming one operational representation.

## 4. Knowledge integrity

| Test | Observed result at 648d94e |
|---|---|
| Restored chain of 100 logical links | All 100 unsupported descendants invalidated |
| Alternative requiring both other and ok | Preserved when root failed, invalidated when other also failed |
| Independent evidence | Preserved the supported conclusion |
| Cycle b depends on c and c on b, with their only external support removed | Both stayed valid by circular support |
| Delayed loss of an alternative | a appeared in both preserved and invalidated |
| Discovery link plus indirect proof dependency | g appeared in both discovery-preserved and invalidated |
| Empty premise list | Counted as a valid alternative |
| Add independent evidence after invalidation | Status remained invalidated |
| No positive examples | Two properties synthesized and one property selected |
| Replay eight examples with same then different episode ID | Support stayed at eight, then doubled to sixteen |
| Counterexample using the original supporting episode ID | Ignored without reporting a conflict |

Evidence IDs are caller assertions. The ledger cannot tell whether an allegedly independent observation actually depends on the contradicted source. A valid axiom should have an explicit origin. A conflicting observation should be distinguishable from a duplicate. Compute support from live grounded evidence, close over all-premise proofs with alternative proofs allowed, then report final mutually exclusive outcomes. Recompute on evidence addition as well as withdrawal. Retain conflicting observations for inspection.

## 5. Original audit and reviewable fixes

The [original commit](https://github.com/jakerslam/quark-lm/commit/8da01b0) reproduces the original patch byte for byte against 47edc5d. The [literal patch](https://github.com/jakerslam/quark-lm/blob/05d5bf8/docs/Astra-original/concept-architecture.patch) is archived for inspection. Do not apply that entire historical patch to Cycle 60. Its token invalidation and other changes overlap later work.

Cycle 60 fixed two of the ten previously reported correctness categories, mutable result lists and stale principle indexes. Its third change addressed invalidation speed. That leaves **eight** correctness categories. The original [13 regression cases](../concept/tests/test_architecture_audit.py) produced 10 failures and 3 passes on Cycle 60. Two tests cover contradiction handling and a separate context-key defect adds one more failure.

| Remaining issue | Review commit |
|---|---|
| Promotion overwrites a live token after deletion | [da5f365](https://github.com/jakerslam/quark-lm/commit/da5f365) |
| Graph inference depends on neighboring batch examples | [7cecd22](https://github.com/jakerslam/quark-lm/commit/7cecd22) |
| Empty held evidence credits a solution | [af68275](https://github.com/jakerslam/quark-lm/commit/af68275) |
| Composite cache conflates identities and ordering | [44ec8f2](https://github.com/jakerslam/quark-lm/commit/44ec8f2) |
| Quantitative conflicts and omitted strict-query subgoals | [d990934](https://github.com/jakerslam/quark-lm/commit/d990934) |
| Scalar binding takes the first of multiple targets | [21e579c](https://github.com/jakerslam/quark-lm/commit/21e579c) |
| Replaced macro retains old dependencies | [5cb8332](https://github.com/jakerslam/quark-lm/commit/5cb8332) |
| Indexed rules with no positive premise never fire | [829ad3e](https://github.com/jakerslam/quark-lm/commit/829ad3e) in the series, or [92cf09c](https://github.com/jakerslam/quark-lm/commit/92cf09c) alone against 648d94e |
| Additional registry context-key collision | [449265f](https://github.com/jakerslam/quark-lm/commit/449265f) |

The changes avoid live token collisions but do not reserve historical IDs forever. Ambiguous scalar inputs now abstain, and missing held evidence raises before mutation. Strict world checks compare root cost tiers while dependencies use ordinary queries. The per-example halting patch changes Concept graph inference only. No language model code changed. The new Cycle 60 findings in sections 1–4 are intentionally left reproducible.

## Acceptance test for the next cycle

Freeze a single ordinary observation and query API. Give it opaque graphs, labels and a work budget. Keep the scoring oracle outside the learner. Prohibit the harness from constructing a target expression, picking a stored property ID, adding justifications or calling revision. Require the following in one run.

1. Discover and retain a source law among competing laws. Mix distractors and randomize IDs and order.
2. Find a new transformation from training observations. Score the resulting predictions on unseen separating examples. Include the raw-relation shortcut, a selector that returns everything, a shuffled library and equally funded primitive search. Broken controls must fail.
3. Persist a distinct derived claim and its actual proof. In a fresh process, answer a query using it. Count source acquisition, search, verification, persistence and replay.
4. Deliver a contradictory observation through the same API. Requery before and after another restore. Unsupported descendants must lose authority, independently grounded ones must survive, and unrelated answers must remain stable.
5. Repeat across unrelated families. This would demonstrate autonomy within a supplied grammar and budget. Self-directed choice of learning goals is a further claim.

## Replay

Run at the review branch root with CPU PyTorch and pytest available.

```
python -m concept.benchmarks.post60_audit > /tmp/post60.json
diff -u docs/post60_audit.json /tmp/post60.json
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest -q concept/tests
```

The combined review branch passed 133 tests and three subtests with one third-party pytest deprecation warning. The baseline audit omits only the variable serialized byte count when comparing reports. The probe output was also compared byte for byte against a clean 648d94e worktree.
