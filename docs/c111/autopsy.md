# Cycle 111 / Foundations 111 — Phase-1 Autopsy: Executable Knowledge & Construction Gaps

Audited baseline: branch `cycle110/autonomous-formulation` (`3f5717b`) and `docs/synthetic/library.py` (132 lines, untouched).

## 1. Where Knowledge Remained Locked in Python in Cycle 110

| Layer | Cycle 110 Location | Limitation | Cycle 111 Target |
|---|---|---|---|
| Law execution semantics | `docs/c110/formulator.py::_compile_binding_to_constraint` (L54–112) | `laws_pack.json` held role/unit metadata only; all 8 law formulas (`eq_sum_moment`, `abs_le`, `neq_var`, `eq_var`, `le_linear_sum`, `kcl_balance`, `bilinear_eq`, `eq_linear_sum`) were hardcoded in Python. | Migrate 6 representative laws into portable executable JSON definitions evaluated by `ExecLibrary` (extending `docs/synthetic/library.py` conventions). |
| Collection aggregation | `docs/synthetic/library.py` | Only scalar `int`/`bool` args (`arg`, `literal`, `if`, `kernel ∈ {add, sub, mul, le, eq}`, `call`). Cannot express `Σ F_i(x_i - p)` or `Σ w_i a_i` without unrolling per fixed arity. | Add one minimal generic aggregation primitive (`fold_add`) + basic logic/unary kernels (`and`, `or`, `not`, `neg`, `lt`, `neq`). |
| Library lifecycle | `docs/synthetic/library.py::import_records` | Only accepts `status="supplied_checked"` and rejects updates/revisions; no `constructed_verified`, `hypothesis_unverified`, `invalidated`, or transitive revision invalidation. | Support full provenance/status lifecycle + transitive dependency invalidation + isolated export/import round-trip. |
| Autonomous construction | Absent in C110 (`newly_acquired_general_law: 0`) | Concept could bind and formulate within supplied law schemas, never synthesize a missing reusable executable concept. | Bounded requirement/type/unit-guided synthesis vs unrestricted enumeration vs conventional OEG bottom-up synthesis (`conv_oeg_synth`). |
| Role discovery | `docs/c110/ir.py::relabel_world` + `binder.py` | Preserved edge `rel_tag` ontology tokens (`has_origin`, `member_of`, `flows_into`, etc.) and pseudo-units (`m_bound`, `V_src`). | Probe progressively weaker scaffolding (opaque `rel_tag`, unitless behavioral invariant inference, ambiguity preservation). |
| Selection overhead | `docs/c110/ir.py::compute_structural_features` | Called `nx.approximation.treewidth_min_fill_in` on every instance; billing it flipped `H8` to `−18.005%` vs `alg.deferred_mrv`. | Test `O(|V| + |E|)` lightweight features and progressive feature extraction against `fixed_best_general` and `conv_lightweight_selector`. |
| Equivalence engine | `docs/c110/equiv.py` | Relied on `sympy` for algebraic normalization; `rewrite_pack.json` supplied metadata guards only. | Disclosed honestly; keep `sympy` as independent verification oracle while C111 constructs executable AST composites directly. |

## 2. Preserved Repository Assets (Untouched)

- `docs/synthetic/library.py` — Original finite portable `Library` (preserved verbatim; `docs/c111/exec_lib.py` extends its JSON format without modifying it).
- `docs/c110/*`, `docs/c109/*`, `docs/f105/*`, `docs/f107/*`, `docs/c107/*`, `docs/c108/*` — All preserved untouched.
- Native acquired backends (`scipy.optimize.milp`/HiGHS `1.17.1`, `sympy 1.14.0`, `networkx 3.6.1`, `numpy 2.4.2`) — Retained as practical computational primitives (not rebuilt!).
