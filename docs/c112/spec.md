# Cycle 112 — Executable Applicability Representation Specification

Reuses Cycle 111's `docs/c111/exec_lib.py` (`ExecLibrary`) verbatim — **zero second authoritative knowledge engine!** Every executable applicability condition is stored as an ordinary JSON AST record in `ExecLibrary` with `output_type: "bool"`, `output_unit: "bool"`, acyclic `dependencies`, executable `evidence`, `verification`, and explicit provenance/relevance tags.

## 1. Three-Way Relevance Separation (Never Conflated!)
Every applicability record carries `"relevance_kind"` strictly in:
- `"semantic_applicability"` — valid to apply within the declared input/domain conditions (may authorize exclusion **only** if `condition_role == "necessary"` AND `scope_complete is True`!).
- `"objective_relevance"` — applying the concept can contribute toward satisfying the current objective class.
- `"computational_utility"` — empirical or structural prediction that applying the concept is economically preferable to alternatives (**ranking/deferral ONLY; NEVER authorizes exclusion or invalidity!**).

## 2. Condition Polarity (`condition_role`)
- `"necessary"` — verified violation safely excludes candidate within declared scope.
- `"sufficient"` — verified satisfaction authorizes validity within declared scope.
- `"necessary_for_objective"` — verified violation skips candidate for this objective (kept dormant, never marked globally invalid!).
- `"sufficient_guarantee"` — verified satisfaction guarantees a computational property (e.g., linearity → MILP soundness, separability → exact decomposition).
- `"empirical_utility"` — learned economic preference; alters evaluation order only, preserving all valid low-ranked alternatives!

## 3. Seven-Way Applicability Provenance (`applicability_provenance`)
1. `supplied_semantic_restriction`
2. `supplied_algorithm_applicability`
3. `instance_verified_applicability`
4. `derived_applicability`
5. `observational_applicability_hypothesis`
6. `verified_generalized_applicability`
7. `empirical_economic_preference`

## 4. Candidate State During Selective Activation
A candidate concept during activation MUST be assigned one of:
- `"activated_now"`
- `"deferred"`
- `"excluded_verified"` (requires `status in AUTH_STATUSES`, `condition_role in ("necessary", "necessary_for_objective")`, `verification["scope_complete"] is True`, and live predicate returning `False`!)
- `"unresolved"` (missing observation or unverified hypothesis — kept eligible for investigation!)

## 5. Exact-Scope Indexes & Dormancy Lifecycle
`IndexedExecStore` wraps `ExecLibrary` with conventional secondary indexes maintained incrementally on register/revise/delete:
- `by_id` (URI → record)
- `by_signature` (`(arity, input_units, output_type, output_unit)` → concept IDs)
- `by_rel_tag` (structural relation / family tag → concept IDs)
- `by_objective` (objective kind → concept IDs)
- `by_dependency` (dep ID → dependent concept/applicability IDs)
- `by_verified_app` (concept ID → list of authoritative applicability record IDs)
- `status_pool`: `"active"` vs `"dormant"` (rare/temporarily irrelevant/superseded) vs `"invalidated"` (transitive dependency revision) — preferring dormancy over irreversible deletion!

## 6. No-Leakage Context Boundary
Online applicability acquisition receives **only** observable context features `(x_vec)` computed from the problem/input values themselves plus binary/categorical execution outcomes (`valid`, `relevant`, `cost_ms`, `failure_kind ∈ {invalid_application, valid_irrelevant, valid_expensive, insufficient_knowledge, budget_exhausted, failed_verification, incomplete_obs}`). It **never** receives: target concept IDs, ground-truth predicate ASTs, hidden relevance keys, oracle utility labels, future drift timestamps, or future queries.
