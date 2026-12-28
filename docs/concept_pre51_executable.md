# Experiment B — Does the executable graph change?

On d89b203 run `python3 -m concept.benchmarks.pre51_executable` without Python optimization. [Probe](../concept/benchmarks/pre51_executable.py) · [Raw records](concept_pre51_executable.json)

The exact cohort repeats Cycle 50's four sequentially synthesized polynomial tasks and extracts square and double. A separate controlled cohort supplies six verified programs for (x+k)²+x, k=2…7. Existing RecursiveLibrary.factor discovers the free literal and unifies both copies of k. Compare arms within each cohort. Every arm starts from the same serialized learner per cohort. All include the stable source-to-token map in learner events, evidence, original definitions, journal if present and metadata. No off-package archive. Timing metadata changes byte lengths slightly across runs.

| Cohort / arm | v32 B | DAG nodes | Restore µs | Execution µs | Primitives | CALLs (helper hits) | Next search ops | Solve + promote µs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Exact original |2524|10|294|223|60|25 (0)|1382|4967|
| Exact source only |3012|17|375|225|60|25 (0)|2439|6243|
| Exact executable |3082|19|410|321|60|60 (35)|2416|8478|
| Parameterized original |3613|25|535|413|120|30 (0)|6324|14373|
| Parameterized source only |4137|43|858|412|120|30 (0)|9156|22674|
| Parameterized executable |4151|43|1311|639|120|60 (30)|9288|24793|

Execution replays every original public token at five fresh inputs, using production CALL tracing without memoization. Timings are local medians after one warmup, five repetitions for restore and instrumented execution and three for acquisition. Restore includes checking and rebuilding original-key aliases. The next task x³+x was independently solved and promoted in every arm at 400 candidates and 100,000 charged operations. Every added helper remained eligible for search. This measures interference under that policy, without isolating descriptor changes. Small sequential probes cannot establish general latency or scaling.

## Findings and design

Both existing rewriters alter source bodies. Neither changes execution through previously promoted token IDs in these fixtures. Helpers can nevertheless enter search independently. The executable arms update both views in a private snapshot, regenerate dependency edges from actual CALLs, check graph integrity, compare fully expanded arithmetic syntax, restore, retest original outputs and verify journal reversal of bodies and token membership. Undo here is an isolated pre-acquisition check, not a deployed live transaction. Only pure, single-input, total arithmetic was tested. Expansion alone is unsafe for eager unused arguments, partial expressions, depth limits and error order.

**Identity hazard.** Incremental implementation keys encode current syntax. Native restore after executable rewriting lost lookup by original signature for three of four exact roots and all six parameterized roots. IDs still existed. The probe derives checked aliases from the persisted root map and source originals. A duplicate lookup could otherwise miss even while the original ID is occupied. Real migrations must support several semantic sources per implementation, differing parameter order, and existing aliases. Never infer ownership by matching provenance strings.

Use one immutable interned DAG and versioned root references. A semantic record retains roles, evidence and the original derivation root. An implementation record owns the current executable root, signature, dependencies and stable original key. Source bodies and callable templates resolve that same root where their signatures agree. Share originals through node IDs and account for every retained revision. Compiled specializations are disposable views keyed by the implementation and transitive dependency versions.

Make exact extraction and parameterized anti-unification proposal generators for one factor transaction. Validate scope, arguments, types, errors, cycles and support. Commit root redirects, updated reverse dependencies, aliases and affected descriptor invalidations together with journal deltas. Undo must restore these before deleting helpers and reject outstanding external uses. Bound expansion checks on deep graphs with paired-node traversal. For recursion, reconsider changed ancestors only and stop when no proposal repays its cost.

Leave exact duplication to ordinary DAG sharing by default. Promote an executable boundary when separate binding, retrieval or future reuse demonstrates value. Treat search eligibility separately. A parameterized relationship can predict new instances while adding persistent bytes, as the storage result here illustrates. Require an actual held-out test before crediting that potential. Neither cohort justified rewriting for compression or execution savings.
