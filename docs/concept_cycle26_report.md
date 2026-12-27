# Quark Concept — AutoResearch Cycle 26 Report

**Title:** Qualitative World Intelligence & Cumulative Learning  
**Baseline:** `b693995` (Cycle 25)  
**Test Suites:** `concept/tests` `35/35` OK · `tests` `33/33` OK (pure Python, zero PyTorch, zero Core expansion)

## Summary of Gate Statuses

| Gate | Status | Key Result |
|---|---|---|
| **Gate A — Qualitative Conceptual Reasoning** | **Passed** (`7/7`) | Declarative thermal transfer (`HOT_WATER->METAL_SPOON`, reversed `METAL_SPOON->ICE_CUBE`), unknown temp stays `unknown`, color irrelevant, one-to-many `contains` preserved, unknown condition operator fails closed (`unsupported_condition`), equal-cost contradiction detected (`contradicted`). |
| **Gate B1 — Functional System Reasoning** | **Passed** (`6/6`) | `Battery + Switch + Wire + Motor` declarative dependency graph: all OK → `derived (True)`; open switch / damaged motor → `inapplicable`; unknown battery / missing wire → `unknown`; irrelevant color unchanged. |
| **Gate B2 — Temporal State Transitions** | **Passed** (`5/5`) | `apply_event("switch_opens", ...)` stops downstream `operational` and `operating_cost`, preserves `history`, and non-mutating `counterfactual_event` restoring the switch leaves actual state `inapplicable`. |
| **Gate B3 — Mixed Qualitative + Quantitative** | **Passed** (`2/2`) | Exact `Fraction(6, 125)` (`$0.048`) operating cost gated by qualitative `operational == true`; dropping voltage to `6V` blocks cost via qualitative gate (`inapplicable`). |
| **Gate B4 — Frozen-Engine Knowledge-Only Expansion** | **Passed** (`3/3`) | SHA256 of `concept/world/knowledge_engine.py` unchanged before/after loading a new declarative JSON package for Botany (`wilting`). |
| **Gate C — 3-Seed Cumulative Acquisition Tournament** | **Completed (Negative on frozen-cand efficiency)** | `C_assisted` achieved **+10% higher stream acquisition (`30.00/30` vs `27.00/30`)** and actively reused acquired tokens via live `CALL` in `5/5` solved frozen tasks, but tied frozen accuracy (`0.6250`) while evaluating more candidates (`1264.0` vs `1081.0`). |
| **Relevant-Looking Distractor Scaling** | **Passed** | Constant `5 / 5 / 5` principles examined across `0 / 10 / 100` distractors sharing `output_name="power"`. |

## Engine Fixes & Extensions (`concept/world/knowledge_engine.py`)

1. **Fail-closed applicability checking:** `_check_condition()` no longer returns `True` for unknown operators; it returns `unsupported_condition:<op>` explicitly.
2. **One-to-many relationships:** Added `multi_relations` and `get_relations(subject_id, predicate)` so adding multiple targets for the same `(subject, predicate)` never overwrites existing edges.
3. **Aliased multi-entity inputs (`bind_as`):** Added optional `PrincipleInput.bind_as` so a single principle can read the same property (e.g. `temperature`) from two different related entities (`source`, `target`).
4. **Inapplicable propagation:** Downstream principles now propagate `status="inapplicable"` instead of mislabeling failed prerequisite conditions as `unknown`.
5. **Qualitative guard inputs on quantitative principles:** Quantitative principles can now be gated by qualitative inputs (e.g. `operational == true`) without triggering `non_numeric_input_to_quantitative`.
6. **Temporal state & history:** Added `apply_event()`, non-mutating `counterfactual_event()`, and `history` persistence in `save_package()` / `load_package()` (schema v2).
7. **Experience-assisted `teach_relationship()`:** Added `use_library: bool = True` and wired `token_lib=self.lib` directly into `synthesize_bottom_up()`.

## Gate C — Cumulative Learning Tournament (3 Seeds × 0 / 10 / 30 Episodes)

Matched trajectories across seeds `[2601, 2602, 2603]`, `budget_max_candidates = 250`, frozen suite size `8`:

### Mean Results Across 3 Seeds

| Checkpoint | Learner | Mean Val. Acquisitions | Mean Frozen Acc | Mean Frozen Cands | Mean Live `CALL` Uses | Mean JSON Bytes | Mean Elapsed (s) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | `A_fresh` | 0.00 | 0.6250 | 1081.0 | 0.00 | 0.0 | 0.0000 |
| 0 | `B_isolated` | 0.00 | 0.6250 | 1081.0 | 0.00 | 115.0 | 0.0000 |
| 0 | `C_assisted` | 0.00 | 0.6250 | 1081.0 | 0.00 | 115.0 | 0.0000 |
| 10 | `A_fresh` | 9.33 | 0.6250 | 1081.0 | 0.00 | 0.0 | 0.0080 |
| 10 | `B_isolated` | 9.33 | 0.6250 | 1081.0 | 0.00 | 9801.0 | 0.0072 |
| 10 | `C_assisted` | 10.00 | 0.6250 | 1264.0 | 5.00 | 10241.7 | 0.0110 |
| 30 | `A_fresh` | 27.00 | 0.6250 | 1081.0 | 0.00 | 0.0 | 0.0359 |
| 30 | `B_isolated` | 27.00 | 0.6250 | 1081.0 | 0.00 | 29072.3 | 0.0329 |
| 30 | `C_assisted` | 30.00 | 0.6250 | 1264.0 | 5.00 | 30606.3 | 0.0473 |

### Individual Seed Results at Checkpoint 30

| Seed | Learner | Val. Acq | Frozen Solved | Frozen Cands | Live `CALL` Uses | Elapsed (s) | JSON Bytes |
|---:|---|---:|---:|---:|---:|---:|---:|
| 2601 | `A_fresh` | 27 | 5/8 | 1081 | 0 | 0.0338 | 0 |
| 2601 | `B_isolated` | 27 | 5/8 | 1081 | 0 | 0.0318 | 28988 |
| 2601 | `C_assisted` | 30 | 5/8 | 1264 | 5 | 0.0431 | 30557 |
| 2602 | `A_fresh` | 26 | 5/8 | 1081 | 0 | 0.0465 | 0 |
| 2602 | `B_isolated` | 26 | 5/8 | 1081 | 0 | 0.0393 | 28131 |
| 2602 | `C_assisted` | 30 | 5/8 | 1264 | 5 | 0.0540 | 30683 |
| 2603 | `A_fresh` | 28 | 5/8 | 1081 | 0 | 0.0274 | 0 |
| 2603 | `B_isolated` | 28 | 5/8 | 1081 | 0 | 0.0277 | 30098 |
| 2603 | `C_assisted` | 30 | 5/8 | 1264 | 5 | 0.0448 | 30579 |

### Autopsy

`C_assisted` did **not** beat `A_fresh` on the strict frozen-suite criterion (`mean_frozen_accuracy` tied at `0.6250` with `1264.0` vs `1081.0` candidates). However, `C_assisted` improved stream acquisition from `27.00/30` to `30.00/30` (`+10%`) and executed live `CALL` traces on all `5/5` solved frozen tasks. The extra `183` candidates per frozen sweep come from **unindexed unary `CALL` expansion** at depth 1 inside `synthesize_bottom_up()`: adding selective/relevance-ranked token activation to quantitative synthesis is the clear next bottleneck.

## Artifacts

- [concept/world/knowledge_engine.py](../concept/world/knowledge_engine.py)
- [concept/benchmarks/autoresearch_cycle26.py](../concept/benchmarks/autoresearch_cycle26.py)
- [docs/concept_qualitative_reasoning.json](concept_qualitative_reasoning.json)
- [docs/concept_functional_system_reasoning.json](concept_functional_system_reasoning.json)
- [docs/concept_temporal_state_reasoning.json](concept_temporal_state_reasoning.json)
- [docs/concept_mixed_cognitive_reasoning.json](concept_mixed_cognitive_reasoning.json)
- [docs/concept_knowledge_only_expansion.json](concept_knowledge_only_expansion.json)
- [docs/concept_cumulative_learning_tournament.json](concept_cumulative_learning_tournament.json)
- [docs/concept_marginal_learning_productivity_v6.json](concept_marginal_learning_productivity_v6.json)
- [docs/concept_relevant_interference_scaling.json](concept_relevant_interference_scaling.json)
- [docs/concept_autoresearch_cycle26.json](concept_autoresearch_cycle26.json)
