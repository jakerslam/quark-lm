# Cycle 110 / Foundations 110 — Phase-1 Autopsy: Researcher Scaffolding & Backend Inventory

Audited baseline: branch `cycle109/factored-relational-cognition`, commit `80abe4a` (plus untouched `docs/synthetic/`, `docs/f105/`, `docs/f107/`, `docs/c107/`, `docs/c108/`).

## 1. Exact Inventory of Researcher-Supplied Intellectual Scaffolding in Cycle 109 / Foundations 109

| Scaffolding Category | Exact Cycle 109 / F109 Location | What the Researcher Supplied | Level |
|---|---|---|---|
| Problem-specific compiler | `docs/c109/factored.py::world_to_preimage` (L98–150) | Hardcoded translation of `ExtWorld` fields (`components`, `force`, `positions`, `pivots`, `clearance`, `pivot_rel`) into `x:*`, `p:*`, `f:*` variables and `abs_le` / `eq_sum_moment` / `neq_var` / `eq_var` constraints. | Human formulation |
| Role mappings | `docs/c109/requirements_pack.json` + `instantiate_template` (L64–95) | Hand-written `roles` lists (`weights`, `positions`, `origin`, `var`, `center`, `radius`, `costs`, `budget`) and task-specific binding dicts in `run_all.py` Suite 7. | Human binding |
| Representation choice / lowering | `docs/c109/factored.py` & `docs/c109/unified.py` | Implicit assumption that every `ExtWorld` movement problem commutes into unit-cost variable reassignment + terminal `pass` (never verified from transition semantics!). | Human lowering |
| Algebraic equivalence certificate | `docs/c109/requirements_pack.json::requirements.moment_equiv_cert.v1` | Hand-authored identity `sum F_i*(x_i - p) == sum F_i*x_i - p*sum F_i` with one sample tuple; never derived from distributivity or proved symbolically. | Human equivalence |
| Constraint AST ops | `docs/c109/factored.py::propagate` (12 hardcoded ops) | Hand-coded propagators (`abs_le`, `eq_var`, `neq_var`, `eq_sum_moment`, `eq_sum_weighted`, `eq_add`, `sq_eq`, `eq_linear_sum`, `le_linear_sum`, `bool_and`, `box_intersect`, `lossy_reset`). | Human primitive |
| Decomposition rule | `docs/c109/decompose.py::bipartite_components` | Generic BFS/Union-Find over `(vars, constraints)` — **genuinely problem-independent**, though never compared on matched `N >= 8` `decomp` vs `no_decomp` controls! | Reusable algorithm |
| Epistemic variable split | `ExtComponent.force is None` in `worlds.py` | Directly flagged unknown observations via `None` vs selectable `positions`; `world_to_preimage` hardcoded `f:*` into `unknown_vars`. | Human variable typing |
| Solver dispatch | `docs/c109/run_all.py` | Hardcoded per-arm solver calls; no autonomous applicability checking or online procedure switching. | Human orchestration |
| Transition fallback | `docs/c109/unified.py::compile_ext_to_c108` → `docs/f105/planner.py::Search` | Still the authoritative planner for non-commuting multi-step state transitions; untouched in C109. | Reusable algorithm |

**Key autopsy conclusion:** Cycle 109 solved the *eager grounding* bottleneck (`92–224×` speedup, `1.433×` vs specialized CSP) by introducing textbook CSP machinery, **not** by removing researcher formulation scaffolding. Nearly every modeling choice (`world_to_preimage`, role dicts, lowering assumption, equivalence cert, solver dispatch) remained human-authored.

## 2. Reused Repository Assets (Preserved Untouched)

- `docs/synthetic/library.py` — Scoped portable `Library` (safe JSON expression interpreter, checked finite evidence, acyclic deps).
- `docs/f105/planner.py` — Pinned `Search`, `Action`, `Problem` (authoritative sequential transition planner).
- `docs/c109/factored.py`, `decompose.py`, `unified.py`, `mechanics_pack.json`, `requirements_pack.json` — Frozen Cycle 109 reference substrate & portable artifacts (imported read-only where useful, zero edits!).
- `docs/f107/mechanics.json`, `docs/c107/dynamic.json`, `docs/c108/mechanics.json` — Preserved untouched.

## 3. Available Mature Classical Backends (Acquisition-First Inventory)

Measured in Python 3.13.1 on this host (zero new package installs required):

| Backend / Package | Version | License | Role in Cycle 110 | Availability |
|---|---|---|---|---|
| `scipy.optimize.milp` (HiGHS) | `1.17.1` | BSD-3 (SciPy) / MIT (HiGHS) | Native C++ integer linear programming backend (shared-backend isolation & dense linear scaling) | Installed & verified (`HiGHS MILP ok`) |
| `sympy` | `1.14.0` | BSD-3 | Mature symbolic algebra comparator & equivalence proof verifier (`expand`, `simplify`, `Poly`) | Installed & verified |
| `networkx` | `3.6.1` | BSD-3 | Graph algorithms (connected components, shortest path, min-fill treewidth heuristic, cycle basis, max-flow) | Installed & verified |
| `numpy` | `2.4.2` | BSD-3 | Sparse/dense linear array construction for HiGHS MILP | Installed & verified |
| `cvxpy` | `1.8.1` | Apache-2.0 | Noted available; not required alongside direct `scipy.optimize.milp` | Installed |
| `z3`, `ortools`, `pysat`, `pulp` | — | — | Unavailable offline in this environment; transparently logged as absent | Missing |

**Acquisition-first decision:** Do **not** build a custom Python MILP solver, custom graph library, or custom symbolic simplifier to compete with HiGHS, `networkx`, or `sympy`. Use them as native classical execution primitives wrapped behind Concept's portable applicability interfaces, and compare Concept's *formulation, binding, lowering, equivalence derivation, applicability selection, and composition* cleanly against matched conventional baselines using the **same** backends.

## 4. Target Cognitive Level Shift (C109 → C110)

- **C109:** Level 1 (executing a human-formulated computational model).
- **C110 / F110:** Levels 2 & 3 (selecting among computational models/procedures and autonomously constructing/verifying models from raw typed/unitized relational facts, supplied laws, transition definitions, and objectives).
- **Deferred:** Levels 4 & 5 (autonomous discovery of previously unknown physical laws or novel computational algorithms).
