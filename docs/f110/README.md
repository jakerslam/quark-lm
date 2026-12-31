# Foundations 110 · Unified Relational Cognition v2

- **Companion report:** [Cycle 110 · Adaptive Algorithmic Cognition](../c110/README.md) · [Protocol](protocol.md) · [Implementation](../c110/compose.py) · [Confirmatory results](../c110/confirmatory_results.json) · [Independent review](../c110/independent-review.md)

## Headline Result

A 4-stage serializable task agenda (`RelationalMapV2` + `RelationalThreadV2`) coordinating formulation, applicability checking, procedure dispatch, and finalization achieved **`20/20` exact parity** with `imperative_orchestrate` across mechanics and relabeled DC circuits (`linear_kcl_kvl`, `bilinear_var_r`, `unknown_fault_robust`), **`20/20` mid-formulation `pickle` suspend/resume parity** (`20/20` genuinely suspended after stage 1), and **`0.5705 ms` vs `0.6114 ms` (`0.933×`)** under randomized paired ordering with `gc.collect()`.

## Honest Architectural Disclosure

1. **Scope limit (do NOT overclaim):** `RelationalThreadV2` is a **4-stage serializable sequential task agenda** (`formulate_and_bind → check_applicability → execute_procedure → finalize`). It does **not** implement branching inside the thread, mid-search suspension inside solvers, or human-like metacognition.
2. **Coverage limit:** Tested on `20` worlds (`6` `mech_indep_2`, `6` `linear_kcl_kvl`, `4` `bilinear_var_r`, `4` `unknown_fault_robust`). It was **not** tested on Suite 3 hybrid worlds or Suite 6 online adaptation switches.
3. **Comparison with imperative orchestration:** The `0.933×` CPU ratio reflects sub-millisecond Python variance (`~0.04 ms` difference) rather than a speedup of agenda dispatch over a straight-line function. `imperative_orchestrate` is simpler when mid-pipeline persistence/resumption is unnecessary; `RelationalThreadV2` adds value only when pipelines must suspend, serialize, and resume across stages.
4. **Sequential backend note:** When invoked for sequential transition tasks, `backends.py::solve_sequential_search` runs a standalone `heapq` Dijkstra loop (not `docs/f105/planner.py::Search`).

## Results Summary (`confirmatory`, `reps=3`, `gc.collect()` per call, randomized order)

| Metric | Value |
|---|---:|
| Parity vs `imperative_orchestrate` (status, cost, alg) | **20/20** |
| Suspend at step 1 → `pickle` round-trip → resume parity | **20/20** |
| Genuinely suspended after `advance(1)` | **20/20** |
| Median CPU — `imperative_orchestrate` | `0.6114 ms` |
| Median CPU — `RelationalThreadV2` | `0.5705 ms` |
| Ratio (`thread / imperative`) | **`0.933×`** |

## Recommendation

Retain `imperative_orchestrate` (or `run_composed_pipeline`) as the default synchronous entry point. Keep `RelationalThreadV2` only where stage-boundary suspension and serialization are actually required — and if true sub-step metacognitive control is investigated in Foundations 111, split `formulate_and_bind` into granular resumable stages (`retrieve`, `var_id`, `bind`, `lower`, `rewrite`) and unify it with `f109`'s mid-search LIFO thread.
