# Quark Concept — AutoResearch Cycle 13 Report: Object-Centric Intelligence & Autonomous Acquisition

**Baseline:** `b0fe19d` (Cycle 12)  
**Environment:** Apple Silicon `arm64`, 11 CPU cores, pure Python (`torch_imported: False`)  
**Manifests:**
- [arc_dev_manifest_v1.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/arc_dev_manifest_v1.json) (50 dev-visible tasks, `seed=2026`, SHA256 verified)
- [arc_heldout_manifest_v1.json](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/docs/arc_heldout_manifest_v1.json) (50 disjoint frozen held-out tasks, `seed=2027`, 0 overlap with dev, never inspected during development)
- Script: [prepare_arc_manifests.py](file:///Users/jay/Document%20(Lcl)/Coding/tiny-llm/scripts/prepare_arc_manifests.py)

## Summary of Executed Results

| Experiment | Metric | Result |
|---|---|---:|
| Production `WatchedRuleEngine.closure()` audit | 1,000 randomized worlds vs `reference_fixpoint_horn` | **`1000/1000 (1.000)`** (`66.5ms`) |
| Closure budget exhaustion status | Strictly distinguished from `unknown` | **`True`** |
| Multi-resolution object perception | Enclosed hole, strict `encloses`, rot/ref/color equiv | **`holes=1`, `encloses=1`, `rot_equiv=True`** |
| Rectangular masked `rot90` | Explicit `InvalidOperation` (no silent no-op) | **`True`** |
| Autonomous acquisition loop (no oracle) | Discovered `3` → promoted `tok:auto_apply_0` (distractor rejected) | **`1` promoted** |
| Cross-process JSON restore | Fresh subprocess, zero PyTorch, unseen `color=4` | **`ok=True`, `1` bind** |
| Transitive cascade invalidation | `prim:rot90` → `tok:A` → `tok:B` → `tok:C` | **`['tok:A', 'tok:B', 'tok:C']`** |
| Binding tournament (unseen `3,4,5,6` + distractors) | Fresh / Fixed / Token-Exh / Token-PropDiff | `4/4 (36 cands)` / `0/4` / `4/4 (12 binds)` / **`4/4 (8 binds)`** |
| ARC-AGI-1 Dev 50 (`seed=2026`) | Cycle 12 → Cycle 13 (`b=100` & `b=1000`) | `3/50 (6.0%)` → **`7/50 (14.0%)`** (`2/20` dim-change) |
| ARC-AGI-1 **Held-Out 50** (`seed=2027`, frozen) | Single evaluation, never inspected | **`1/50 (2.0%)`** (`0/12` dim-change) |
| MacBook Profile V5 (subprocess, 3 runs) | Median startup / peak RSS / PyTorch | **`20.86ms` / `20.09 MB` / `False`** |

## Key Findings & Honest Assessment

### 1. Autonomous acquisition loop is now genuinely closed
Unlike Cycle 12 (which supplied concrete programs and held-out color arguments manually), Cycle 13:
1. Synthesizes concrete programs directly from demonstrations (`synthesize_concrete_program`).
2. Clusters them by AST skeleton (ignoring the `flip_h` distractor).
3. Generalizes via **typed** anti-unification (`?v0: color`).
4. Persists to pure JSON and restores in a fresh subprocess with **zero PyTorch**.
5. Contextually retrieves the token and **autonomously binds unseen arguments** via `property_diff` in **8 bindings across 4 unseen tasks (`4.5×` fewer than the fresh primitive solver's 36 candidates)**.

### 2. Why the disjoint held-out ARC-AGI-1 split mattered so much
- On the **50 development-visible tasks**, adding general dimension-changing ops, `fill_holes`, `color_swap`, and `split_and_overlay` lifted solve rate from **`3/50 (6%)` → `7/50 (14%)`**.
  - Solved dev IDs: `00d62c1b` (`fill_holes:4`), `0520fde7` (`split_and_overlay:sep=5,out=2`), `25ff71a9` (`shift_down_1`), `67a3c6ac` (`flip_h`), `6d0aefbc` (`concat_h_flip`), `74dd1130` (`transpose`), `b1948b0a` (`color_swap:2<->6`).
- On the **50 disjoint, never-inspected held-out tasks**, the exact same frozen solver achieved **`1/50 (2%)`** (`0/12` dimension-changing).
- **Scientific takeaway:** That `14%` dev vs `2%` held-out gap proves single-step global/color primitives over-reflect the problems we noticed on dev and do **not** yet yield broad ARC-AGI-1 generalization. The bottleneck is genuinely **multi-step compositional object-level synthesis** (detecting objects, inferring relational mappings/rules between input and output objects, and composing transformations over them).

## Artifacts Generated
- `docs/concept_production_closure_audit.json`
- `docs/concept_object_representation.json`
- `docs/concept_spatial_primitive_validation.json`
- `docs/concept_autonomous_acquisition_v2.json`
- `docs/concept_parameter_binding_tournament.json`
- `docs/concept_arc_development_v2.json`
- `docs/concept_arc_heldout_v1.json`
- `docs/concept_arc_failure_autopsy_v2.json`
- `docs/concept_macbook_intelligence_profile_v5.json`
- `docs/concept_autoresearch_cycle13.json`
