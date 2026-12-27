# Quark Concept — Research Program (`docs/concept_research_program.md`)

## Objective

Investigate whether a model can acquire, compose, and generalize knowledge more efficiently by operating over typed conceptual primitives, explicit role-filler binding, adaptive semantic resolution, and reusable operators rather than relying solely on statistical next-token prediction.

## Core Hypotheses & Falsifiable Success Criteria

### H1 — Compositional Generalization
- **Claim:** A model that explicitly represents constituent primitives and role-filler bindings generalizes to unseen combinations (`ZORB_127`) better than a conventional token transformer trained on equivalent information.
- **Test:** Train on subset of attribute/rule combinations; evaluate on held-out unseen combinations and unseen entities (`OODAcc`).
- **Criterion:** Bound/Hierarchical Concept exceeds parameter-matched Transformer Control across multiple seeds on OOD split.

### H2 — Parameter Efficiency
- **Claim:** Reusable primitive representations and operators reduce neural parameter count required for equivalent compositional reasoning accuracy.
- **Test:** Compare 10K–250K neural parameter Concept models against larger conventional transformers (e.g., 250K–1M+).

### H3 — Training Efficiency
- **Claim:** Learning reusable characteristics and rules requires fewer training examples than memorizing individual entity associations.
- **Test:** Learning curves of OOD accuracy vs training sample count (`N = 100, 300, 1000`).

### H4 — Adaptive Semantic Resolution
- **Claim:** Compressing concepts to identities and selectively expanding only task-relevant characteristics reduces active bytes/FLOPs without sacrificing accuracy.
- **Test:** Compare `Static Expansion` vs `Adaptive Expansion` on active primitives retrieved and accuracy.

### H5 — Knowledge Scalability
- **Claim:** Marginal cost of adding new concepts declines as the foundational primitive registry covers the domain.
- **Test:** Measure percentage of new concepts representable via existing primitives across registry sizes `32 → 64 → 128`.

### H6 — Structural Reasoning
- **Claim:** Explicit binding (`red ball + blue box` vs `blue ball + red box`), typed relationships, and reusable transformations improve multi-hop and depth generalization.
- **Test:** Evaluate multi-hop deduction and spatial containment at depths unseen during training.

### H7 — Modular Intelligence
- **Claim:** Independently trained conceptual operators/experts (geometric, topological, logical) can communicate over compatible conceptual states.

### H8 — Scaling Behavior
- **Claim:** Resource growth as the conceptual universe expands scales more favorably than enumerative memorization.
- **Constraint:** Report empirical growth curves directly; never extrapolate asymptotic complexity classes without derivation and measurement.

### H9 — Factorized Structural Generalization (Genesis II)
- **Claim:** Independent typed role similarities and factorized per-primitive causal contributions improve OOD generalization across unseen entity counts, query arities, and property combinations.

### H10 — Semantic Connectivity Initialization (Genesis II)
- **Claim:** Initializing sparse conceptual graphs with valid semantic relationships reduces steps/FLOPs to reach target accuracy relative to degree-matched random graphs.

### H11 — Adaptive Pathway Activation (Genesis II)
- **Claim:** Query-conditioned sparse edge execution reduces actual executed edges without proportionally degrading reasoning accuracy.

### H12 — Local Learning & Synaptic Plasticity (Genesis II)
- **Claim:** Localized connection-weight updates allow acquiring new facts/rules with reduced compute and limited catastrophic forgetting.

### H13 — Pathway Consolidation (Genesis II)
- **Claim:** Recurring valid reasoning sequences can be compiled into reusable, precondition-preserving shortcut operations.

### H14 — Independent Knowledge Scaling (Genesis II)
- **Claim:** Total graph/registry knowledge can grow while active executed subgraph size stays comparatively stable.

### H15 — Structural Learning Efficiency (Genesis II)
- **Claim:** Appropriate structural inductive biases reduce required training examples for systematic generalization (measured explicitly against untrained random-init controls!).

## Research Boundaries
- Preserve `Quark Core` (`model.py`, `train.py`, existing checkpoints) completely intact.
- Clearly separate **Pure Symbolic Controls** (hand-coded deterministic engine) from **Learned Neural Concept Models**.
- Retain and report all negative, null, and inconclusive results.
