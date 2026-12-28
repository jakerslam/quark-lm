# Concept Cycle 53 — Architecture Inventory & Minimum Ship Criteria

Baseline: `15800c9` (Cycle 52) · Astra preservation commit: `a274576`.

## Cycle 53 Minimum Ship Criteria vs. Investigations

**Required Ship Criteria (correctness & integrity invariants):**
1. Semantic merge corruption eliminated (colliding incompatible IDs block dependents transitively; `partial_safe` and `strict_atomic` report honest status).
2. Equivalent incoming IDs remapped through an explicit `id_map` across templates, `dependencies`, sources, and evidence before commit.
3. Extraction & merge deep-copy isolation verified bidirectionally (zero shared mutable validation dicts).
4. Explicit evidence-retention policy (`evidence_complete` vs. `executable_only`) with honest `evidence_deficit` flagging on token-only exports.
5. Zero premature `support_count` mutation inside `OrgStrategyStore.try_replay()`; episode-ID deduplication prevents duplicate-observation inflation.
6. Explicit `BehavioralPostingIndex.applicability()` guard so coordinate mismatch is distinguished from a negative match.
7. Bank-versioned inverse deduplication (`record_inverse_query(..., bank_version=...)`) so bank growth never hides newly feasible matches.
8. Both full regression suites green (`concept/tests` and `tests`).

**Empirical Investigations (reported honestly regardless of sign):**
- Subtraction tournament comparing broad, Cycle 52 gated, and Cycle 53 ungated additive retrieval.
- Multi-candidate competing prefix intersection (`9 → 3 → 1`) and waiting-requirement wake.
- Coordinate paired intervention (`700 → 17,660 → 700`).
- Corrected organizational causal controls (`broad`, `no_org`, `frozen`, `online`, `online_reversed`, `ungated_org`).
- First mandatory 24-task × 2-seed capacity-to-breach experiment with predeclared limits.
- Future state-transition architecture specification (5% design only).

## Three Fundamental Categories of Information

| Category | Role | Current Representation |
|---|---|---|
| **Relationships** | Reusable facts, executable capabilities, abstractions, strategies | `CognitiveToken`, `Source.original`, `OrgStrategy`, canonical v32 DAG nodes |
| **Applications** | Particular attempts to bind/apply relationships under a budget | `Requirement`, `Work`, active agenda `Term`s, waiting branch descriptors |
| **Evidence** | Justification for believing a relationship or application is valid/useful | `Source.validation`, `epistemic_status`, `seen_episode_ids`, provenance, counterfactual utility logs |

A valid relationship is not necessarily computationally useful; a successful application does not prove a universal relationship; repeated use is not independent evidence.

## Five Candidate Fundamental Operations (+ Execution)

| Operation | Responsibility | Primary Modules |
|---|---|---|
| **Represent** | Stable identities, versioned canonical DAG structures, deep-copied provenance | `recursive_library.py`, `canonical_dag.py`, `cognitive_token_lib.py` |
| **Match** | Descriptor & behavioral retrieval, structural anti-unification | `property_index.py`, `behavior_index.py`, `requirements.py`, `anti_unify.py` |
| **Constrain** | Persistent requirement propagation, candidate intersection, callable binding | `req_solver.py`, `requirements.py`, `higher_order.py` |
| **Compose** | Forward/backward synthesis, factoring, extraction, reconstruction | `unified_scheduler.py`, `extraction.py`, `distill.py` |
| **Verify & Update** | Independent held-out evaluation, transactional merge/rollback, evidence dedup | `engine.py`, `extraction.py`, `constructive_reasoner.py`, `requirements.py` |

## Mechanism Classification Inventory

| Mechanism | Classification | Rationale |
|---|---|---|
| `eval_math_expr` / scoped `CALL` / `run_expression` | **Retain** | Authoritative exact execution semantics & error handling |
| `canonical_dag` (v32) | **Retain** | Lossless content-addressed persistence with integrated `org_store` |
| `UnifiedScheduler` | **Retain** | Primary bidirectional agenda + additive retrieval + HO dispatch |
| `Constructor` (legacy) | **Retire** (pending caller cleanup) | Overlaps `UnifiedScheduler`; kept only for historical benchmark imports |
| `BehaviorIndex` / `HierarchicalPropertyIndex` / `BehavioralPostingIndex` | **Consolidate** (shared contract) | Keep distinct physical structures behind common applicability & invalidation contracts |
| `distill.py` source-only rewrite | **Derive / Retire as authority** | Source rewriting alone cannot be compression authority; DAG sharing + executable factoring preferred |
| `OrgStrategyStore` | **Retain & harden** | Causal transfer validated (`1,070 → 820 → 700`); strict verification + episode dedup added |
| `compile_ho.py` | **Derive** | Disposable execution specialization keyed by implementation + dep revision |
| `extraction.py` | **Retain (Cycle 53 hardened)** | Explicit `id_map`, transitive conflict blocking, deep-copy isolation, rollback |
| Unconditional initial degree gating | **Retire as default** | Keep as explicit experimental option; additive ungated retrieval saves ~4,500 ops on stream |
