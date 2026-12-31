# Foundations 109 · Unified Relational Cognition

- **Companion report:** [Cycle 109 · Factored Computational Reasoning](../c109/README.md) · [Protocol](protocol.md) · [Implementation](../c109/unified.py) · [Confirmatory results](../c109/confirmatory_results.json) · [Independent review](../c109/independent-review.md)

## Headline Result (`H4`: **PASS**)

**A single evolving compositional map (`RelationalMap`) driven by one resumable directional thread (`RelationalThread`) matched exact optima across all 6 mechanics strata (`144/144` instances, `0` invalid, `0` budget hits) within `1.181×` CPU of the fastest separate general-purpose baseline (`lifted_regression`: `1.410` vs `1.193 ms`) and `1.091×` of `factored_deferred` (`1.293 ms`) — while running `84–206×` faster than the grounded C105/C107/C108 planners.**

*(Honest disclosure: `RelationalThread` is structurally an explicit resumable LIFO-stack formulation of `solve_component_deferred` over `bipartite_components`, using standard CSP bounds propagation — it is NOT a novel solver algorithm.)*

---

## 1. Direction Determined by Information (`eq_add`)

Using one single `Constraint("add1", "eq_add", ("a", "b", "c"), ...)` instance inside `propagate` (zero per-direction rule copies):

| Supplied Knowns | Derived Output | Residual Active Constraints |
|---|---|---:|
| `a=2, b=3, c ∈ [-4..8]` | `c=[5]` | 0 |
| `a=2, b ∈ [-4..8], c=5` | `b=[3]` | 0 |
| `a ∈ [-4..8], b=3, c=5` | `a=[2]` | 0 |
| `a,b ∈ [0..5], c=4` | `a=[0..4], b=[0..4]` *(relational residual retained)* | 1 |

State-changing transitions (`place/`, `pivot/`, `prepare/`, `exec_route/`, `pass`) remain strictly distinct from symmetric mathematical relations: a transition's precondition is never treated as an executable physical inverse.

---

## 2. Maps as Evolving Constraint Compositions & Single Resumable Thread

Each `RelationalMap` stores ordinary conceptual state: `domains`, `constraints` (shared compositional AST), `init_map`, `cost_cap`, `alts`, `provenance`, and `resolved_known`. One `RelationalThread` executes four shared steps in a single loop:

1. **Bidirectional propagation (`propagate_bidirectional`):** `652` executions across the `120` 5-strata confirmatory worlds (narrowing forward from knowns and backward from balance/clearance/budget bounds simultaneously).
2. **Contradiction & budget intersection (`contradiction_pruned`: `116`, `budget_pruned`: `207`):** intersects forward initial-state move costs with backward remaining goal budget (eliminating incompatible branches without grounding!).
3. **Intermediate objectives as unresolved sub-clauses (`suspend_branch`: `207`):** selects the narrowest unresolved variable (MRV) and pushes sibling alternatives onto the resumable LIFO stack — no dedicated subgoal scheduler required.
4. **Verification (`verify_complete`: `122`):** checks full constraints only at complete leaves (`0` invalid across `560/560` replayed S1 witnesses).

**Mid-investigation suspend/resume (`B_shared_component`, `n=24`):** suspending at `advance(2)`, round-tripping the entire `RelationalThread` via `pickle.loads(pickle.dumps(thr))`, and resuming achieved **`24/24` exact parity** (`21/24` genuinely suspended mid-search with `"budget"`).

---

## 3. Six-Arm Unified Cognition Tournament (`5` Common Strata, `24` Seeds, `reps=3`, GC-Isolated)

| Arm | Mechanism | 5-Strata Median CPU (ms) | Relative to `lifted_regression` | Exact Parity |
|---|---|---:|---:|---:|
| `indexed_forward` | Pinned C105 `Search` (eager grounding) | 289.705 | 242.8× | 120/120 |
| `grounded_regression` | Pinned C108 `Investigation` (eager grounding) | 266.018 | 223.0× | 120/120 |
| `demand_forward` | Pinned C107 `Dynamic` (lazy grounding) | 118.440 | 99.3× | 120/120 |
| **`unified_relational`** | **F109 `RelationalMap` + resumable `RelationalThread`** | **1.410** | **1.181×** | **120/120** |
| `factored_deferred` | C109 `dep_derived` + MRV deferred binding | 1.293 | 1.083× | 120/120 |
| `lifted_regression` | Factored `no_decomposition` (no eager `pass`) | **1.193** | 1.000× | 120/120 |
| `conv_csp_ac3` *(specialized)* | Domain-specific algebraic + Union-Find CSP | 0.902 | 0.756× | 120/120 |

*(On `A_independent_3_holdout`, `unified_relational` ran in `0.309 ms` vs `factored_deferred` `0.244 ms` and `lifted_regression` `0.168 ms`, `24/24` parity.)*

---

## 4. Architectural Subtraction & Honest Limits

- **Can be consolidated / retired for placement/constraint fragments:** eager `Binder.materialize()` (`grounded_regression` / `indexed_forward`), duplicate `Search` vs `Investigation` ground agendas, and separate subgoal schedulers for variable-assignment sub-clauses.
- **Must be retained:** `f105/planner.py` (`Search`) for general non-factored multi-step action planning where state transitions cannot be reduced to commuting variable assignments; `conv_csp_ac3` as the mandatory domain-specialized speed ceiling; and `oracle.py` for independent raw-physics replay.
- **Known limits:** `RelationalMap` fields `cost_cap`, `alts`, `provenance`, `resolved_known`, and `partial_cost` are partly descriptive metadata rather than active multi-step transition planners; `H2` failed against `lifted_regression` (`−4.263%`), and dense coupled graphs still force exponential backtracking (`Suite 3`: `22.6×` slowdown at `N=8`).
