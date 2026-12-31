# Cycle 110 — Autonomous Formulation Specification & Boundary

## 1. Formulation Boundary (Strict Disclosure)

### Allowed inputs to Concept (`formulator`, `binder`, `lowering`, `equiv`, `selector`)
1. **Raw structured `FactWorld`:** entities with opaque identifiers, typed property slots with explicit `unit`, `kind` (`fixed_fact` | `mutable_state` | `unknown_obs` | `derived` | `exogenous` | `objective_param`), finite integer value or domain bounds, directed semantic relation edges `(src, rel_id, dst)`, plus irrelevant distractor entities/properties/edges.
2. **Supplied portable domain laws (`laws_pack.json`):** declarative JSON records defining generic mathematical/domain law schemas (parameter roles with `unit`, `arity` (`scalar` | `vector`), `allowed_kinds`, `relation_path` connecting scope entity to member entities and properties, algebraic expression AST, exactness scope).
3. **Supplied explicit transition definitions (`TransitionDef`):** declarative precondition/effect/cost/resource/availability specs using generic slot references (never tagged with `"is_factorable"` or `"use_csp"`!).
4. **Supplied elementary mathematical rewrite laws (`rewrite_pack.json`):** distributivity, commutativity, associativity, factoring, zero/identity elimination, linearity of summation, substitution — plus guarded rules (`cancel_nonzero_factor` with explicit `0 not in dom(factor)` guard!).
5. **Supplied Concept Algorithms pack (`algorithms_pack.json`):** portable metadata, applicability expressions, complexity priors, native backend bindings, and optional compositional explanations.
6. **Objective specification:** target entity ID(s), target law class URI (or required goal predicates), optional minimize-cost flag, optional resource/time cap, optional alternative route facts.

### Disallowed as hidden inputs
- Complete problem-specific `Constraint` ASTs or compiled `Preimage` objects.
- Pre-bound role dictionaries (`{"weights": ..., "positions": ..., "origin": ...}`).
- Intended solver/backend labels or domain-name dispatch keys (for Concept arms!).
- Ground-truth decomposition partitions or lowering labels (`"factored_ok"`).
- Pre-authored task-specific equivalence certificates (`moment_equiv_cert.v1` is **NOT** supplied in C110!).
- Known optimal values, witness traces, or uncharged pre-analysis of evaluation instances.

## 2. Core Data Structures

1. **`FactEntity` / `FactProp` / `FactEdge` / `FactWorld`:** Neutral relational graph with zero semantic meaning assigned to identifier strings. Symbol-relabeling bijection `relabel_world(w, rng)` rewrites every entity, property, and relation label (while updating schema relation tokens consistently via a neutral schema ID mapping—or keeping only abstract structural edge arities/types!) to test **zero string-name reliance**.
2. **`VariableClass` classification:** Every discovered quantity participating in an objective gets exactly one epistemic class: `fixed_fact`, `decision_var` (controllable mutable state), `unknown_obs` (exogenous / unobserved — **never** selectable as a decision variable!), `derived` (determined by law from others), `objective_param`.
3. **`RoleBinding` & `BindingResult`:** Maps a `LawSpec`'s abstract role slots to concrete `FactWorld` entities/properties, verified for: (a) unit compatibility, (b) scope membership path & edge direction, (c) cardinality/arity match, (d) `kind` compatibility (e.g., force/resistance may be `fixed_fact` or `unknown_obs`, never silently conflated with `decision_var`), and (e) uniqueness vs ambiguity (`unique` | `ambiguous` | `missing_role` | `unit_mismatch` | `direction_mismatch`).
4. **`FormulatedModel`:** Backend-independent conceptual model containing:
   - `variables`: `{vid: VarSpec(domain, var_class, unit, provenance)}`
   - `constraints`: `(IRConstraint(...),)` (symbolic AST supporting linear, weighted-diff, bilinear, abs_le, neq, eq, le, AND/OR alternatives, provenance)
   - `transitions`: optional `tuple[TransitionDef, ...]` (preserved when sequential semantics remain!)
   - `objective`: `("min_cost" | "satisfy", cost_terms, limit)`
   - `routes`: alternative non-constraint pathways preserved explicitly
   - `lowering_status`: `verified_factored` | `hybrid_split` | `unsound_lowering` | `insufficient_evidence` | `sequential_required`
   - `structural_features`: derived strictly from the `FormulatedModel` graph (`n_vars`, `n_constraints`, `is_linear`, `has_bilinear`, `has_unknowns`, `n_components`, `max_comp_vars`, `est_treewidth`, `is_chain`, `is_tree`, `is_dag`, `has_cycles`, `density`, `max_dom`, `has_transitions`, `has_inter_state_constraints`)
   - `provenance`: ledger mapping every variable/constraint/rewrite/lowering decision to `supplied_law` | `derived_binding` | `derived_equiv` | `derived_lowering` | `selected_proc`.
5. **Solver-Independent Backend Adapters (`backends.py`):**
   - `solve_highs_milp(model)` — `scipy.optimize.milp` (HiGHS C++ solver; strictly rejects nonlinear/bilinear unless linearized!).
   - `solve_factored_csp(model)` — C109-equivalent generic bounds propagation + MRV branch-and-bound + optional `networkx` CC decomposition.
   - `solve_dp_chain(model)` — Exact dynamic programming over chain/path-width-1 integer models (forward message passing / Viterbi min-cost).
   - `solve_var_elim(model)` — Exact min-fill bucket/variable elimination for bounded-treewidth discrete graphs (using `networkx` min-fill ordering!).
   - `solve_sequential_search(model)` — Pinned `docs/f105/planner.py` (`Search` with Dijkstra/unit-cost agenda) for non-commuting transitions.
   - `solve_min_cost_flow(model)` — `networkx.network_simplex` / flow check where applicable (strictly applicability-gated!).
   - `solve_sympy_equiv(expr_a, expr_b, guards)` — Independent `sympy` symbolic verification comparator.
   - `solve_oracle(raw_spec)` — Independent ground-truth evaluator (never imported by Concept arms!).

## 3. Knowledge Provenance Categories (10-way Ledger)

Every artifact in `docs/c110/` carries an explicit `provenance_class`:
1. `supplied_domain_law` (`laws_pack.json`)
2. `supplied_algorithm` (`algorithms_pack.json`)
3. `supplied_rewrite_rule` (`rewrite_pack.json`)
4. `supplied_applicability_rule` (`algorithms_pack.json`)
5. `derived_role_binding` (computed by `binder.py`)
6. `derived_formulation` (computed by `formulator.py`)
7. `derived_equivalence` (computed by `equiv.py`)
8. `selected_procedure` (computed by `selector.py`)
9. `composed_pipeline` (computed by `compose.py`)
10. `newly_acquired_general_law` (**0 claimed in Cycle 110** — deferred to future learning cycles!)

## 4. Concept Algorithms Pack (`docs/c110/algorithms_pack.json`)

12 compact algorithmic concepts covering the requested inventory:
1. `alg.indexed_binding` — relational fact-graph indexed lookup & unification
2. `alg.constraint_propagation` — finite-domain bounds/interval propagation
3. `alg.dependency_decomp` — `networkx` bipartite connected-component split
4. `alg.deferred_mrv` — deferred-binding MRV branch-and-bound
5. `alg.highs_milp` — native HiGHS C++ mixed-integer linear solver (`scipy.optimize.milp`)
6. `alg.variable_elimination` — min-fill bucket elimination on bounded-treewidth graphs
7. `alg.dp_chain` — dynamic programming over chain/path factor graphs
8. `alg.symbolic_rewrite` — guarded term-rewriting + equivalence derivation (`sympy`-verified)
9. `alg.state_space_search` — pinned C105 sequential planner (`docs/f105/planner.py`)
10. `alg.goal_regression` — backward subgoal / constraint regression
11. `alg.scoped_memo` — dependency-keyed immutable subproblem memoization
12. `alg.dep_invalidation` — selective provenance-keyed cache invalidation

Each record specifies: `id`, `version`, `backend`, `implementation_kind` (`native_library` | `python_reference` | `reused_repo_module`), `license`, `inputs`, `outputs`, `applicability` (declarative predicates over `structural_features`), `guarantees`, `limitations`, `complexity_prior`, `dependencies`, and optional `compositional_steps` (allowing inspection/step-replacement without slowing native execution).
