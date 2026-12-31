# Foundations 109 — Preregistered Protocol: Unified Relational Cognition

- **Companion to:** [Cycle 109 Protocol](../c109/protocol.md)
- **Research question:** Can forward computation (from known initial facts toward outcomes) and backward restriction (from desired objectives toward requirements) run through **one shared relational mechanism** operating on an **evolving compositional map** via a **single resumable thread**, without hurting correctness or incurring prohibitive interpreter overhead?

## 1. Core Architectural Hypothesis

Rather than maintaining separate `Search` (forward agenda), `Investigation` (backward regression), and `Binder` (materializer) representations:
- **Map** = an ordinary compositional configuration containing: `known_vars`, `goal_reqs`, `unresolved_vars`, `active_constraints`, `alternative_routes` (AND/OR), `excluded_states`, `pending_transitions`, and `provenance`.
- **Thread** = one resumable loop executing local directional steps on the map:
  1. `resolve_known` (evaluate fully-bound relations forward)
  2. `propagate` (narrow domains backward & sideways via inverse/bounds/zero-arm rules)
  3. `intersect_shared` (join forward reachable values with backward required domains on shared variables!)
  4. `detect_contradiction` (empty domain or conflicting literal → prune branch / scoped impossibility)
  5. `suspend_or_branch` (pick narrowest unresolved variable or alternative route, preserving siblings; supports `pickle` suspend/resume!)
  6. `verify_complete` (replay concrete witness against transition/law semantics)
- **Intermediate objectives** arise naturally as **unresolved sub-clauses** inside the map — no separate subgoal manager.

## 2. Six-Arm Tournament & Architectural Subtraction Plan

Evaluated on identical facts, laws, budgets, and verification across Strata A–D (`docs/c109/protocol.md` Suite 1):
1. `indexed_forward` — pinned `docs/f105/planner.py` (`Search`, unchanged)
2. `grounded_regression` — pinned `docs/c108/regression.py` (`Investigation`, unchanged)
3. `demand_forward` — pinned `docs/c107/engine.py` (`Dynamic` + `AggregatingBinder`, unchanged)
4. `lifted_regression` — conventional lifted regression (symbolic constraints, no eager `pass` grounding)
5. `factored_deferred` — factored propagation + dependency-derived decomposition + deferred binding
6. `unified_relational` — single evolving map + single resumable directional thread (tested with suspend/resume check!)

## 3. Specific Subtraction & Negative-Finding Criteria

- **Unification pass (`H4`):** `100%` exact parity across all strata AND median complete CPU `<= 1.25×` of the best separate general-purpose baseline (no specialized `conv_csp_ac3`).
- **Direction-from-information check:** Same `Constraint("eq", ("add", a, b), c)` instance resolves `{a,b}→c`, `{a,c}→b`, `{b,c}→a`, and `{c}→residual_relation(a,b)` with zero per-direction rule duplication.
- **Explicit non-goal:** We do NOT conflate a mathematical relation (`a + b = c`) with a physical state-changing action (`place/item/x`, `prepare`, `bypass`), whose predecessor condition need not be a physical inverse.
- **Subtraction rule:** Report honestly which components can be merged/deleted vs which existing specialized components (`Search`, `conv_csp_ac3`) remain simpler or faster.
