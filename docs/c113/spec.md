# Cycle 113 / Foundations 113 — Dual-Representation & Proof Certificate Spec

## 1. Dual-Representation Executable Knowledge (One Authoritative Identity!)
Every authoritative concept `c` remains defined **solely** by its inspectable JSON AST inside `ExecLibrary` / `IndexedExecStore` (Cycles 111–112). Compiled artifacts are **derived, disposable, validated execution caches** keyed by:
- `concept_id`: canonical URI
- `canonical_hash`: SHA-256 digest of authoritative definition (excluding history)
- `dep_versions`: `{dep_id: (version, canonical_hash)}` for full transitive closure
- `compiler_version`: e.g. `"c113-pyast-v1"`
- `input_specs` / `output_type` / `output_unit` / `scope_complete`
- `artifact_kind`: `"cached_ast"` | `"linear_vm"` | `"compiled_py_ast"` | `"compiled_fused_dag"`

### Safety Rules
1. Whitelisted AST nodes ONLY (`arg`, `literal`, `if`, `kernel ∈ KERNEL_BIN|KERNEL_UN`, `call`, `fold_add`). Zero unrestricted `exec`/`eval` of user strings!
2. Compiled callables enforce strict `type(x) is int` / `type(x) is bool` + declared input bounds at public entry (internal fused sub-expressions preserve exact integer/bool semantics without approximate floats).
3. On any `revise(key, ...)` or `delete(key)`: **immediately evict** `key` and ALL transitive dependents from the compiled cache (`0` stale compiled executions!).

## 2. Compositional Proof Certificate DAG (`ProofCert`)
Stored as plain JSON-serializable records linked to `concept_id` & `canonical_hash`:
- `cert_id`: stable URI (`cert.<concept_id>.v<version>`)
- `concept_id`, `canonical_hash`, `version`
- `constituent_certs`: list of `(dep_id, dep_cert_id, dep_hash)`
- `properties`: set/list of verified properties (`type_unit_pres`, `nonneg`, `monotone`, `linear`, `translation_inv`, `symmetric`, `output_bound`, `exact_spec`)
- `assumptions`: declared input bounds / preconditions
- `obligation_kind`: `"constituent_correctness"` | `"composition_correctness"` | `"objective_correctness"` | `"applicability_correctness"` | `"generalization_correctness"`
- `checker`: `"sympy_exact"` | `"exhaustive_finite"` | `"compositional_rule"`
- `scope_complete`: `bool`
- `status`: `"valid"` | `"invalidated"`

### Scope-Safety Rule
Reusing a constituent certificate `dep_cert` is allowed **ONLY** when:
1. `dep_cert["status"] == "valid"`
2. `dep_cert["dep_hash"] == current_hash(dep_id)`
3. Caller's inferred input domain is a **subset** of `dep_cert["assumptions"]`
4. Composed property follows from a sound mathematical composition rule (otherwise falls back to full verification or refuses promotion!).
