# Cycle 109 — Factored Preimage & Constraint Representation Specification

## 1. Epistemic / Exactness Tags

Every factored constraint, preimage, or domain narrowing carries an explicit `exactness` label:
- **`exact`**: Sound AND complete for the stated scope (`S_rep == S_true`).
- **`overapprox`**: Sound superset (`S_true ⊆ S_rep`); may keep infeasible candidates, **never** discards a valid solution.
- **`necessary`**: Derived necessary condition (`x ∈ S_true ⇒ φ(x)`); safe for pruning impossibilities.
- **`sufficient`**: Verified sufficient witness condition (`ψ(x) ⇒ x ∈ S_true`); safe for authorizing construction.
- **`hypothesis`**: Unverified statistical/heuristic preference; **never** used as a hard exclusion.

## 2. Core Data Structures (Pure Python, Zero Hidden Solvers)

1. **Variable (`Var`):** Stable identity `name: str`, finite ordered integer domain `dom: frozenset[int]` (or interval summary `[lo, hi]`), `known: bool` (`True` iff `|dom| == 1`), `unknown_input: bool` (marks externally unobserved quantities such as unknown force `F ∈ {1..4}` rather than controllable positions).
2. **Constraint AST (`Constraint`):** Ordinary conceptual composition referencing `Var` names and existing portable `Library` operations / generic kernels:
   - `("eq", lhs, rhs)` — arithmetic equality (`a + b = c`, `Σ F_i(x_i - p) = 0`, `Σ F_i x_i = p Σ F_i`)
   - `("le", lhs, rhs)` — inequality (`|x| <= c - 1`, `Σ cost_i <= deadline`)
   - `("sum", (term_1, ..., term_k))` — collection fold (reusable across mechanics, scheduling, budgets!)
   - `("mul", lhs, rhs)`, `("sub", lhs, rhs)`, `("add", lhs, rhs)`, `("abs", x)`, `("sq", x)` — noninvertible & invertible scalar kernels
   - `("and", (c_1, ...))`, `("or", (c_1, ...))` — compact AND/OR alternative pathways without Cartesian expansion
   - `("alldiff", (v_1, ...))` or `("eq_var", v_1, v_2)` — shared-resource / coupling relations
   - `("transition", name, requires, writes, cost)` — directed state-changing action (explicitly distinct from symmetric mathematical relations!)
3. **Factored Preimage (`Preimage`):**
   - `vars`: `{name: frozenset[int]}` (current narrowed domains)
   - `constraints`: tuple of remaining unresolved `Constraint` nodes (with shared `id`s for structural sharing / DAG compression!)
   - `exactness`: one of the 5 epistemic tags above
   - `alts`: compact AND/OR tree preserving alternative pathways (e.g., mechanical route `∨` bypass route)
   - `origin`: provenance / law IDs + dependency version hash (for dependency-based invalidation!)

## 3. Multi-Directional Propagation (Direction Determined by Information)

A single generic propagator inspects any `Constraint` node and current variable domains:
- **Interval / bounds narrowing** (sound overapproximation) for `add`, `sub`, `mul`, `sum`, `abs`, `sq`, `le`, `eq`.
- **Exact finite-domain support** (generalized arc consistency / AC-3 over small-arity terms, or exact bounds for sums) — explicitly documented as established CSP propagation, NOT claimed as a novel solver!
- **Zero-arm annihilation rule (algebraic exactness for unknown inputs):** For `mul(F, delta)` where `F` is an unobserved finite variable (`0 ∉ F` or finite bounded `F`) and `delta == {0}`, the product domain is exact `{0}` **even when `F` is unknown**! Conversely, if `mul(F, delta) == {0}` and `0 ∉ F`, then `delta` is narrowed to exact `{0}`.
- **Noninvertible handling:** `sq(x) = y` with `y ∈ {4}` narrows `x` to `{-2, 2}` (multiple alternatives, never a single fabricated inverse); `abs(x - c) <= r` narrows `x` to `[c - r, c + r]`; `sum(...) = 0` retains the symbolic residual equation when `≥ 2` variables remain unresolved.

## 4. Dependency-Derived Structural Decomposition

From the active `(vars, constraints, objective)` graph (and optional coupling budget `Σ cost_i <= L`):
1. Build bipartite incidence graph between **free variables** and **active constraints** (excluding trivially satisfied constraints).
2. Extract **connected components** = strictly independent subproblems (`dep_derived`).
3. If a single global **additive resource/deadline constraint** (`Σ cost_i <= L`) is the sole link between otherwise disjoint physical components, summarize each component's Pareto cost/feasibility summary `(min_cost_i, witness_i)` and combine via additive budget check `Σ min_cost_i <= L` — valid because cost is separable and additive!
4. If components share a **physical variable** (`x_shared`, payload spanning two beams, shared resource slot), keep coupled variables together in one joint component (never falsely split them!).
5. Compare explicitly against `none`, `oracle_supplied`, `random_group`, `false_independent`, and `conv_csp_graph`.

## 5. Portable Representation & Revision Safety

- Portable requirements & equivalence certificates export to versioned JSON (`docs/c109/requirements_pack.json`, `docs/c109/mechanics_pack.json`) validated independently inside `docs/synthetic/library.py` (for scalar laws) and a compact JSON schema+finite-evidence verifier (for factored templates & equivalence certs).
- Dependency hashes record `(law_id, version, scope, domain_hash, component_ids)` so edits trigger exact `dep_invalidation` without ever serving stale witnesses.
