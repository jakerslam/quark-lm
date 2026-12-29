# Cycle 56 · Relational unification and economical intellectual compounding

**Decision — retain the simpler baseline.** On related four-task sequences, remembering complete solutions almost doubled accuracy over fresh search. Extracting intermediate structures added one correct Boolean answer. Compiling acquired constraints saved candidate evaluations but added arithmetic and elapsed cost. The primary economic gate failed. No production or Core changes.

Baseline `082d5d3`. See the [protocol](concept_cycle56_protocol.md). The protocol was written locally before the pilot, after the historical replay. It was not independently timestamped. All measurements use the local Python environment recorded in the [primary artifact](concept_autoresearch_cycle56.json). Times are descriptive, in-process, with nanoseconds in the artifacts.

## 1 · Baseline gate passed with corrections

[Replay and profiles](concept_cycle56_baseline.json). Both Cycle 55 streams reproduced every saved non-time field. Results for 300 tasks in historical arm order were 62, 64, 68, 68, 68. On 600 tasks the matched comparisons were as follows.

| Scheduling intervention | Correct |
|---|---:|
| Stateless original |113|
| Stateless stream with dedup and unused retrieval overhead |113|
| Raw front-loaded hierarchy, same Cycle 55 streams |57|
| Deduplicated front-loaded hierarchy |100|
| Fixed hierarchy, interleaved |117|
| Reserved prefix |113|
| Contextual and alpha transfer, interleaved |120|

The raw arm removes dedup within the current scheduler experiment. It is not an exact reconstruction of the older Cycle 54 scheduler. The contextual comparison bundles ranking and shape statistics. In each stream of 300, the generator produced 125 and 116 distinct feature/context pairs, falling to 118 and 112 fingerprints on a 9×9 grid. Grid agreement alone cannot prove equivalence. Difficulty changes by quintile. Repeated observations and the same evaluation grid used for promotion and scoring weaken transfer claims. Cycle 55's twelve offset distractors favor the magnitude heuristic. Its supplied recursive compositions and manual guard relaxation test arithmetic and API behavior.

Both historical index modes returned token IDs only through generation five. A default shallow evaluation generated expected values from the implementation under test. Later calls could reference a failed promotion. Equality of two errors passed parity. The correction requires a token at every generation and independent x² plus the accumulated increments, depth 64, three fresh arguments before and after **each** restore. Three paired runs succeeded. Median end-to-end eager and lazy times were 27.8 and 27.3 ms. Deferred first index materialization cost about 0.13 ms. These are profile checks on constructed bodies, with no search claim.

## 2 · Shared semantics, limited unification

[Finite comparison](concept_cycle56_relations.json). Using operator, ordered role, observations and a finite domain, forward application classified 410 cases (254 unique, 7 multiple, 148 inconsistent within the domain, one insufficient). Intersecting those answers with available native inverses preserved every result. This is a consistency check, not an independent test of inverse completeness. Zero products and undefined quotients show why an unavailable inverse cannot justify discarding a branch. The shared ADD relation also yielded y=3 from x=2 and z=5 via the existing symbolic parameter engine. Filtering plus inverse took 2.2 ms versus 1.7 ms for forward filtering in one run. Finite support handles Boolean ambiguity but scales with domain size. Keep exact symbolic inference for unbounded parameters. No universal graph is justified.

## 3–4 · Search integration and decisive test

The experimental solve adapter uses the existing store, operators, evaluator, procedure extractor and reserved interleaving. It visits at most 32 records, shortlists eight and tries up to four complete sources. Their guards and inferred subgoals screen potential operands. It skips a direct combination only on a one-step, defined, necessary ADD/SUB/MUL requirement mismatch. Other misses leave fallback intact. Complete proposals are forward checked. The initial shortlist is bounded and order-sensitive. Goal conditioning happens **after** shortlisting. No new global index or default scheduler hook.

The two-trajectory seed 70 pilot checked the interfaces and budget limits. Primary runs used 30 trajectories per seed 71–75, including six Boolean ones each. A hidden generator extends a sampled expression by one operation and a sampled input in a sampled orientation. Complete output repeats and leaves are excluded on 32 coordinates per trajectory. The learner sees 10 demonstrations, then 8 independent promotion checks. A disjoint 14-point audit never changes promotion. Boolean tasks cover all five-bit inputs across the three partitions. Numeric targets use addition, subtraction and multiplication. The generator and solver share primitive semantics. Each trajectory resets memory. Tasks are deliberately related and may repeat across trajectories. There is no claim of structural novelty across the entire suite.

| Arm | G1 | G2 | G3 | G4 | Correct / 600 | Search work | Verification work | Median lifecycle ms | µs / correct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Fresh |146|122|4|24|296|67174|9793|262.8|888|
| Fresh double |146|124|7|24|301|121460|10073|435.5|1447|
| Complete only |146|135|130|129|540|40854|28399|235.4|436|
| Hierarchical |146|135|130|130|541|41869|28369|243.4|450|
| Hierarchical constraints |146|135|130|130|541|48223|28457|263.4|487|
| Shape-matched generic |146|85|6|17|254|72579|8017|304.1|1197|

[Controls and repeats](concept_cycle56_controls.json). Three replays reproduced primary solutions, evaluation counts, proposals, search work and correctness. Arm order was shuffled per trajectory. Median times include initialization, retrieval, execution, validation, promotion, JSON serialization and restore including rebuilding store indexes, and final audit. This is an in-memory lifecycle. External task generation, counterfactual experiments, instrumentation summaries and file I/O are outside solver time. Search work counts interpreter operations, not all CPU instructions. A further fresh control received at least 96 evaluations and the entire measured constraint episode time for search alone, with a deadline checked between proposals. It scored 296 each replay. Double search allows 192/9000 versus 96/4500. Generic substitutes random labels and operations preserving each available seed's arity, tree shape and depth. It shares caps, not exact realized work or the same solved history.

The constrained arm scored 109, 104, 113, 108 and 107. It beat fresh time per solution on five seeds but lost to complete-only on all five. Arithmetic accounted for 480/480 in all three retention arms. Boolean scores were 60/120 complete and 61/120 with hierarchy. Eleven accepted constrained answers failed the independent audit. Finite validation is fallible. The constrained arm spent 27, 55, 80 and 104 ms across successive generations in the primary run. More difficult targets confound this trend. The near-ceiling arithmetic workload provides little information about more distant transfer.

### Where the computation went

Compared with hierarchy alone, constraints reduced generated stream proposals from 18,207 to 16,520 and evaluations from 16,995 to 15,631. There were 650 procedure activations, 57 winning requirement proposals, 1,098 local mismatch filters and 263 directly skipped combination constructions. The other proposal difference includes earlier stopping and ordering. Work rose by 6,354 operations. Evidence favors avoiding repeated transformation and operand evaluation before adding more expressive constraints. Acquisition alone does not explain the deficit. Complete retention is already competitive.

For each validated previous answer the experiment forks the current store, removes it and records containing it, retains the other evidence and reruns the task. Require that the actual executed solution contains the previous expression, passes audit, and loses correctness on removal. The three links had 13, 124 and 106 such outcomes. Two full chains survived this standard, both Boolean (seed 73, trajectories 5 and 15). One builds y OR w, then adds v and x by OR, then conjoins u. These are expanded expression dependencies. The experiment establishes bounded reuse, not autonomous invention of abstraction levels. Removing a record also changes scheduling. Neither full chain required numeric inverse procedures.

### Acceptance

| Gate | Decision |
|---|---|
| Three successive causal links | Passed as existence, 2/150, no arithmetic chain |
| At least 15% cheaper per correct answer than strongest control | Failed, about 12% more expensive |
| Positive against strongest control on four seeds | Failed, 0/5 |
| Loss on relevant removal | Passed within the bounded schedule |
| Preserve accuracy and foundational exploration | Accuracy passed. Reserved first 16 slots preserved unless solved earlier. Equal total foundational exposure not demonstrated |
| Net lifecycle advantage | Failed against complete-only |

## 5 · Utility and interference

A one-slot secondary replay estimated exact-expression utility from 164 ablations on seeds 71–72. It used signed changes in correctness divided by exposure plus one. On seeds 73–75 it scored 231/360, frequency 186, recency 187, simplicity 186 and random 235. Unused selections numbered 140 for utility and 132 for random. Utility had 171 exact record merges. Support ties and reinforced intermediates confound simple recency. This narrow statistic offers no evidence for a permanent utility subsystem. The ablation data are costly supervision. Calibration timing covers aggregation only, with counterfactual costs recorded separately in primary rows. All nonselected records remain restorable. Exact duplicate evidence is merged within a trajectory. No cross-domain semantic consolidation was attempted.

The initial easy stress task was solved at every size and placement, including after restore. Foundational search could solve it directly. A separately labeled harder probe used a cubic seed among structurally similar distractors. It succeeded alone and failed at 10, 100 and 1,000 distractors before and after restore. At 10 the tie order already excludes the useful seed from eight slots. At 1,000 the serialized store reached 403,279 bytes. Shortlist exclusion is an activation failure. These synthetic proposals are not verified acquisitions.

## 6 · Autonomous procedures

[Procedure trials](concept_cycle56_procedures.json). Re-solve the first two numeric generations, derive a procedure from the verified second solution, use it to construct the third, extract a structurally different transform and try it on the fourth. Source acquisition, attempt time, verification and failures are recorded. No supplied solution programs enter the derived arm. The one/two-step inverse compiler, guard logic and choice of where to cut the tree are engineered.

| G3 strategy | Correct /120 | Distinct derived transform | Successful G4 procedure reuse | G3 search work |
|---|---:|---:|---:|---:|
| Derived |12|12|2|1918|
| Native inverse |95|95|6|14427|
| Generic forward composition |120|120|6|6755|
| Fixed additive inverse |40|40|3|4798|
| Generic capped at each derived search's actual work |9|9|1|1689|

The two derived successes repeat division by a and subtraction of s respectively. They extend a known operation. Native misses include nonunique zero-anchor cases. Generic succeeded with less search work per G3 solution than derived (56 versus 160). The matched control uses the realized derived work as a diagnostic cap. No evidence that acquiring the procedure makes the next procedure systematically cheaper.

## 7 · Simplification decision and Cycle 57

Keep exact execution, independent checks, provenance, structural sharing and foundational fallback. Retain complete-solution reuse as the minimum competitive control. The finite filter is a test oracle for small domains. Keep the bounded adapter, reconstructed paths, miss counters and utility policy experimental. Consolidate path metadata into the existing extractor only if later justified. The current procedure stores too little ordered context for reconstruction on its own. Avoid a second representation or ranking engine. Production integration is deferred.

**Cycle 57 priority** — freeze a larger library and compare complete retention, cheap indexed lookup of necessary observable signatures, and the existing shortlist on identical goals. Include shuffled insertion, equal structural distractors, variable permutations, unrelated branches, ambiguous Boolean labels and hidden compositions requiring two independent parents. Require fewer total operations and lifecycle time per correct solution with no recall loss. Separate an oracle shortlist from actual retrieval to locate the bottleneck. Stop if the index maintenance cost consumes the gain.

## Reproduction

Run from repository root with assertions enabled. Redirect each JSON output into a scratch directory to preserve historical snapshots. Controls read the committed primary artifact.

```sh
python3 -m concept.benchmarks.cycle56_baseline
python3 -m concept.benchmarks.cycle56_relations
python3 -m concept.benchmarks.autoresearch_cycle56
python3 -m concept.benchmarks.cycle56_controls
python3 -m concept.benchmarks.cycle56_procedures
python3 -m pytest -q tests concept/tests
ruff check concept/benchmarks/*cycle56*.py concept/tests/test_cycle56.py
```

Regression evidence includes the existing 129 tests and seven new cases covering independent restoration, singular and ambiguous bindings, guard refusal, reservation, audit isolation and matched caps. Historical reports and benchmarks remain unchanged.
