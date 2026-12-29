# Gemini implementation assignment · Quark Concept Cycle 63

## Restore integrity, generalize recursive composition, prove economic value

Gemini, execute Cycle 63 in `jakerslam/quark-lm`. Determine whether acquired knowledge can reliably make further discovery cheaper. Keep the foundation small. Prefer generalizing existing mechanisms. Do not build another cognitive subsystem without comparative evidence. If progress requires substantial redesign, stop and report the evidence and smallest decision needed. Leave Core unchanged. No neural ranking, language interpreter, specialized planning engine or benchmark-specific synthesis shortcuts.

Work on a separate implementation branch from Cycle 62 `33f4e7c36301870f7a1342b30b70d3ce0bd2d9ce`. Astra's independent evidence is pinned at `7f9a08360ae923b925140bf978a86320a8f3c9e2`. This handoff includes the audit files for review. Leave both Astra branches unchanged. Commit coherent, validated stages and publish your implementation branch. Do not merge unfinished or failing work.

## 1 · Reproduce and freeze before editing production

From a clean checkout, fetch the evidence and import only its research paths.

```sh
git fetch origin main astra/cycle62-audit
base=33f4e7c36301870f7a1342b30b70d3ce0bd2d9ce
audit=7f9a08360ae923b925140bf978a86320a8f3c9e2
git merge-base --is-ancestor "$base" "$audit" || exit 1
git diff --stat "$base" "$audit"
git switch -c gemini/cycle63 "$base"
git restore --source="$audit" -- concept/benchmarks/astra62 docs/astra62
```

Read the complete [independent report](astra62/report.md), [protocol](astra62/protocol.md), [architecture principles](architecture_principles.md), every file in [the probe package](../concept/benchmarks/astra62), and all seven JSON artifacts under [docs/astra62](astra62). Check the original benchmark and resolver source against the claims. Research patches and external verification guards are experimental controls. Do not import their behavior into production by default.

Run the historical driver in a disposable worktree because it writes the historical JSON. Preserve all original code and artifacts. Save new results separately.

```sh
out=$(mktemp -d)
git worktree add --detach "$out/replay" "$audit"
(cd "$out/replay" && python3 -m concept.benchmarks.autoresearch_cycle62)
cp "$out/replay/docs/concept_autoresearch_cycle62.json" "$out/baseline.json"
for probe in autonomy generations integrity pressure live stream
do
  python3 -m concept.benchmarks.astra62.$probe > "$out/$probe.json" || exit 1
done
python3 -m pytest -q -rs tests concept/tests concept/benchmarks/astra62
```

Compare outcomes, expressions and dependency edges against the pinned JSON. Report timing and size variation separately. Record environment, seeds, hashes, commands, failures and skips. Reproduce 13 integrity checks, the lifecycle including sabotage and subprocess restoration, three 20/20 families and ancestor removal. Astra recorded 171 passes, one missing-checkpoint skip and six strict expected failures. Confirm the failure **reasons**. Strict xfail can conceal an unrelated exception.

Establish these reference points before proceeding.

| Observation to reproduce | Candidate cause | Smallest intervention to test |
|---|---|---|
| Live 10/25, restarted 25/25 | Persistence changes eligibility | Preserve edge meanings and test admissibility explicitly |
| Derived token loses two links while ledger retains both | CALL extraction replaces relational lineage | Restore declared support separately from inferred executable references |
| Same evidence reordered gives 0/5 versus 5/5 exact fits | Prefix-based behavioral pruning | Treat collisions as unresolved until separated |
| Partial negatives, empty evidence, duplicate identity | Verification and authority | Require complete evidence checks and identity consistency |
| Re-entry 25/25, forward control 25/25 at lower cost | Restricted curriculum and expanding execution | Compare equivalent coverage and charge lifecycle costs |
| Shuffled 16/100 versus wide 47 and forward 90 | Order, construction or representation | Test independent operands under controlled budgets |
| Seven generated terms but 174,428 visits at 1,000 distractors | Selection and repeated evaluation | Measure scans before adding an index |

Freeze task generators, partitions, budgets, order randomization, timing protocol and success criteria in a commit **before testing proposed composition changes**. Keep development seeds separate from five previously unseen formal seeds. Exclude audit seeds 121–125 and 501–505. Prohibit held-out feedback during selection, scheduling and tuning. Preserve failed trials and label later explorations.

## 2 · Make learning invariant under restart

Trace DependencyLedger, CognitiveTokenLibrary, RecursiveLibrary, canonical packing, trusted execution, caches and authorization. Identify the authority for each fact. Keep execution references, logical premises, discovery provenance, supporting observations and applicability conditions distinguishable. Prefer one versioned authority with derived views. Do not add five mutable stores or another synchronization layer. Preserve legacy snapshots where safe and fail explicitly on inconsistent or incomplete packages.

* Recompute executable references from actual CALLs. Preserve and validate non-executable support and provenance. An inlined statement may depend intellectually on an ancestor without invoking it at runtime.
* Replace dependency emptiness as a selection criterion. Require adequate verification, compatible scope, grounded evidence, available authorized execution dependencies and no applicable contradiction. Keep legitimate derived properties eligible. Never erase dependency metadata to admit them.
* Enforce one promotion boundary across raw reuse, synthesis and construction. Check every relevant positive and negative, conflicting and isomorphic observations, role scope and protocol-required independent validation. Separate empirical fit from generalization. Preserve uncertainty or abstain on insufficient evidence. Verify every promoted candidate, including secondary hits. Never consult final audit labels.
* Check re-registration, same-ID implementation replacement, duplicate identities, direct mutation, partial restoration, evidence withdrawal, alternatives, cycles, nested execution, trust-mode changes and warm caches after revision. A cached answer must respect current authority. Specify concurrent revision semantics and test an in-flight call. Keep hypothetical execution explicitly separate.
* Distinguish invalidation from falsity. Preserve independently justified discoveries and alternatives. Test restricted counterexamples, missing premises, empty evidence, revalidation and automatic recovery.

Run paired live and repeated save/load trajectories across seeds and fresh processes. Compare retrieval, eligibility, requirement results, execution permission, composition, edges, contradiction, revision, alternative and independent support, recovery and subsequent acquisition. Compare original live/restored, corrected live/restored, temporary dependency-free selection and relevant ancestor masking. Separate hiding a search option from revoking its logical support.

**Gate.** Require parity and zero unexpected promotions. Promote all six strict regressions to ordinary passing tests without changing their assertions. Preserve the pinned audit for baseline replay. If an existing expectation encodes a confirmed defect, document the old and corrected contract and supply a replacement regression. Do not silently weaken tests.

## 3 · Tournament independent composition

Freeze three- and five-step paths, mixed directions, shared origins and destinations, independently named inputs, two distinct acquired ancestors, distractors, contradictory evidence, older useful knowledge, new sizes and shifted graph distributions. Include symmetry and other non-transitivity targets. Use independent label oracles and disjoint examples. Audit isomorphic overlap, trivial parameter substitutions, shortcuts and equivalent outputs.

Give the learner opaque names, observations and requirements. Withhold target formulas, intermediate labels, intended ancestors and dependency paths. Require evidence that each parent was independently acquired and chosen. Separate composition of two named inputs from reuse of two learned operands.

| Arm | Test |
|---|---|
| A | Increase existing grammar depth or term cap within the same overall resource envelope |
| B | Compose independently selected acquired expressions with existing COMP, CONV and supported operators |
| C | Condition operand and operation selection on unresolved requirements before pair expansion |
| D | Use strong primitive-only enumeration with comparable capacity and expenditure |

Compare current substitution against all four. Remove either selected ancestor, both, or all relevant knowledge while keeping irrelevant knowledge. Substitute equivalent primitive computation. Shuffle candidates, randomize names and restore before acquisition. Record bindings, generated and rejected candidates, actual parent contributions, verification, memory and cost. Distinguish missing representation from absent candidate, poor prioritization, evidence ambiguity and verification failure. Credit a causal transition only when removal changes feasibility or cost. Depth alone earns no generational credit.

Choose the smallest intervention that reproduces an advantage across families. Keep unsuccessful alternatives experimental. If none qualifies, retain the simpler architecture.

## 4 · Test economics and selective activation

Compare fresh, accumulated, relevant-ablated, irrelevant-only, prior substitution, corrected composition, wide primitive, strong forward primitive, matched-budget primitive and oracle-selected acquired intelligence. Label supplied schema priors. Oracle selection is diagnostic only. Preserve identical evidence, verification and comparable resources. Log actual work and budget exhaustion. Compare speed at equal coverage and report coverage and total cost for every arm.

Count ancestor acquisition, failed searches, selection and retrieval, candidate construction and evaluation, execution, verification, promotion, dependency and index maintenance, revision, serialization, restoration and memory allocation. Report cold and recurring costs, wall time separate from counters, peak memory, serialized bytes, verified discoveries per second and total cost per verified discovery. Randomize arm order, warm up and repeat trials. Publish per-seed paired results and variability. Include failed and discarded work. Measure profiler overhead separately.

Scale through 0, 10, 100, 1,000 and, if practical, 10,000 distractors. Include misleading partial matches and previously useful knowledge. Measure scans, retrieval precision and recall, lost useful ancestors, final correctness and latency. Separate acquisition, index construction and incremental maintenance. Test existing structural indexes, role and applicability filters, shared dependency neighborhoods and deduplication before adding infrastructure. No separate knowledge graph or vector database.

Distinguish proven algebraic identities, canonical structural equivalence, empirical similarity and unresolved equivalence. A finite signature may prioritize comparison. It cannot alone authorize destructive merging. Compare with deduplication disabled and measure coverage per operation.

**Economic gate.** Across five unseen seeds demonstrate at least three causally supported recursive transitions, equivalent coverage and equal or better correctness. Require cumulative time at most 85% of the strongest equal-coverage primitive control on at least four of five seeds, reproducible loss under relevant ancestor ablation, live/restored parity and zero unexpected epistemic promotions. Report paired ratios and denominators. If no comparable control exists or timings are too noisy, mark the economic claim unresolved. Do not tune toward the cutoff.

## 5 · Generality and sustained learning

Run one opaque structured everyday problem involving ordering, prerequisites, resource availability or changed observations. Test what follows, what remains unknown and what changes after revision. Distinguish externally supplied semantics from acquired inference. Use existing machinery only. Document the smallest missing operation if the problem is inaccessible.

Run mixed unfamiliar streams with shuffled, fixed, privileged and simple heuristic orders. Include Concept-selected order only if independently supported. Compare primitive controls. No new curriculum engine. Log autonomous retention, actual reuse, revision, failed activation and marginal discovery cost. Keep researcher-selected order separate from autonomous performance.

## 6 · Subtract, validate and ship

Audit duplicate verification paths, permission authorities, dependency metadata, selection rules, enumeration and synthesis special cases. For each change record responsibility, overlap, cross-family benefit, cost, added mutable state and removal outcome. Retire obsolete behavior only after controlled subtraction and regression coverage. Report net foundational complexity.

Re-run Concept and Core suites, Cycle 62 on corrected code in a disposable checkout, independent probes, restart and revision tests, order and conflict cases, mixed composition, economic and interference trials, subprocess restoration and ordinary reasoning sabotage. Preserve original evidence. Explain any incompatible probe assumptions and retain both runs.

Publish **docs/concept_cycle63_report.md**, reproducible benchmark code and raw JSON through the implementation branch. Organize the report under baseline, integrity, composition, economics, architecture and scientific assessment. Separate demonstrated capabilities, researcher assistance, negative results, unresolved questions and Cycle 64 recommendations. Include commits, commands, gates, per-seed results and limitations. Push validated work and verify the remote commit. Do not begin Cycle 64.

The decisive result is whether previously acquired abstractions combine to discover unfamiliar intelligence more cheaply than strong primitive search. If they do not, identify the exact failing step and preserve the evidence.
