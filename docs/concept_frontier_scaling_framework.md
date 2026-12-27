# Quark Concept — Frontier Scaling Research Framework

This framework distinguishes traditional neural scaling from Quark's multi-axis conceptual scaling hypotheses, established in AutoResearch Cycle 15.

## 1. Traditional vs Quark Scaling Axes

| Traditional LLM Scaling | Quark Multi-Axis Scaling |
|---|---|
| Model parameters | Acquired executable `CognitiveToken` library |
| Training data tokens | Diverse sequential experience episodes |
| Training compute | Cumulative acquisition + validation + promotion cost |
| Inference compute (CoT/beam) | Active synthesis budget + semantic resolution depth |
| Dense weight sharing | Recursive `CALL` hierarchy & shared ontology URIs |

## 2. Scale-Up Criteria (Gate Before Investing Large Compute)
Before committing significant compute to scaling Quark Concept, small-scale experiments must verify:
1. **Positive experience scaling:** More episodes improve held-out accuracy or amortized efficiency.
2. **Positive inference scaling:** More synthesis budget solves genuinely harder problems.
3. **Compositional transfer:** Acquired tokens transfer to unseen combinations, not just unseen arguments.
4. **Controlled library interference:** Contextual retrieval prevents unindexed clutter from degrading search.
5. **Positive break-even:** Amortized reuse savings exceed acquisition + validation + maintenance cost.
6. **External validation:** Disjoint, never-inspected benchmarks confirm gains are not dev-set artifacts.

## 3. Empirical Reality Check (as of Cycle 15)
- **What IS proven:**
  - Recursive token representation reduces AST nodes (`15–26%` smaller) and serialized JSON bytes vs equivalent flattened templates.
  - Auto-derived operation effect signatures yield **`1.70×` fewer candidates** than blind BFS with **`0` excluded solutions**.
  - Pure-Python inference remains tiny (`~20 MiB` peak RSS, zero PyTorch).
- **What is NOT yet proven (and exposed cleanly by Cycle 15):**
  - Unindexed library growth creates **negative transfer** under tight search budgets (`acc@b25` dropped from `1.000 → 0.722` when unindexed tokens prepended candidates before raw primitives).
  - Real ARC-AGI-1 still depends heavily on **object-level relational program synthesis**, not just grid-level primitives.
