# Cycle 111 — Executable Conceptual Knowledge Specification (`ExecLibrary`)

## 1. Unified Executable JSON Record Format

Extends `docs/synthetic/library.py` backwards-compatibly (every original `docs/synthetic` record remains valid!) with minimal general additions required for Cycle 111:

- `id`: stable URI string (e.g., `g0.sub`, `law.mech_equilibrium`, `constructed.g1.rel_disp`)
- `version`: positive integer (incremented on revision)
- `status`: `"supplied_checked"` | `"constructed_verified"` | `"hypothesis_unverified"` | `"invalidated"`
- `provenance_class`: explicit 11-way provenance tag (`supplied_foundational`, `supplied_practical`, `supplied_domain_law`, `supplied_algorithm`, `supplied_construction_rule`, `constructed_instance`, `constructed_composite`, `derived_equivalence`, `derived_role_correspondence`, `observational_hypothesis`, `verified_general_knowledge`)
- `inputs`: list of scalar `[lo, hi]` bounds or vector `{"vec": [lo, hi], "len": [lmin, lmax]}` specs
- `input_units`: optional list of unit tokens (`"N"`, `"m"`, `"A"`, `"ohm"`, `"V"`, `"W"`, `"1"`, etc.)
- `output_type`: `"int"` | `"bool"`
- `output_unit`: unit token string (e.g., `"N*m"`, `"V"`, `"W"`, `"bool"`, `"1"`)
- `dependencies`: exact acyclic list of referenced concept IDs (shape-checked!)
- `body`: pure JSON AST expression with nodes:
  - `["arg", idx]`
  - `["literal", int_or_bool]`
  - `["if", test, yes, no]`
  - `["kernel", op, ...]` where `op ∈ {add, sub, mul, le, lt, eq, neq, and, or, not, neg}`
  - `["call", concept_id, ...args]`
  - `["fold_add", elem_fn_id, [vec_arg_exprs...], [scalar_arg_exprs...]]` — evaluates `Σ_k call(elem_fn_id, v_0[k], v_1[k], ..., s_0, ...)` across equal-length bounded integer vectors (single general collection primitive serving mechanics, budgets, KCL, KVL, electrical power, and filtering aggregation!)
- `evidence`: non-empty list of `[args, expected_output]` checks executed on import/verification
- `verification`: `{"method": "exhaustive_finite" | "symbolic_and_finite" | "observations_only", "checked_cases": int, "scope_complete": bool}`
- `revision_history`: optional list of prior version digests

### Promotion Safety Invariant
- `promote_constructed(record)` refuses any record whose `verification["scope_complete"]` is `False` (observational-only hypotheses remain `status="hypothesis_unverified"` and **cannot** be called by authoritative laws or promoted to `constructed_verified`!).
- `revise(key, new_record)` checks the updated record, updates version/hash, and **transitively marks all dependent records `status="invalidated"`**, leaving unaffected records untouched.

## 2. Three Construction Levels (Strict Separation)
- **Level A (Instance):** Binding an existing executable law to a specific world's facts (Cycle 110).
- **Level B (Concept — Primary C111 Target):** Constructing, verifying, registering, transferring, and revising a reusable executable definition in `ExecLibrary` without receiving its target AST, operator sequence, or depth.
- **Level C (General Law Discovery):** Deferred (narrow observational ambiguity test included to verify non-overpromotion!).

## 3. Synthesis Boundary (Allowed vs Disallowed Inputs)
- **Allowed:** `ExecLibrary` (available primitives/prior verified constructs), typed/unitized input/output signature, formal behavioral specification (reference predicate OR finite input/output requirement domain — note: held-out verification cases are strictly separate from synthesis hint tuples when testing generalization!), and node/depth/CPU budget.
- **Disallowed:** Target AST expression, constituent concept sequence, required AST depth, operator whitelist hinting the exact answer, final bindings, or target concept IDs.
- **Equivalence/baseline fairness:** `unrestricted_enum`, `type_unit_directed`, `goal_req_guided` (Concept), and `conv_oeg_synth` (conventional Observational-Equivalence Grammar bottom-up synthesizer) share the EXACT same `ExecLibrary` primitives, budget, and verifier. We explicitly credit observational-equivalence pruning and typed grammar synthesis as classical program synthesis techniques!
