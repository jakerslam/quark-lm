# Quark Concept — Genesis III Autopsy

**Audited commit:** `20aeaf4` (`quark-concept-genesis-iii`)
**Campaign:** Genesis III.1 — Scientific Fortification & Genuine Architectural Integration

This document records discrepancies discovered between reported Genesis III claims and actual execution paths. Historical Genesis III files (`docs/concept_genesis_iii_report.md` and `docs/concept_*.json`) are **preserved unmodified** as reproducible records; Genesis III.1 produces superseding versioned artifacts.

---

## Audit Table

| Previous Claim | Supporting Implementation | Supporting Experiment | Discovered Limitation | Corrected Interpretation | Required Remediation | Status |
|---|---|---|---|---|---|---|
| Contextual routing executed only `4/10` edges | `concept/connectivity/contextual_graph.py` (`propagate_contextual`) | `docs/concept_contextual_connectivity.json` | `propagate_contextual()` called `propagate_vectorized(..., max_active_edges=None, edge_gates=gates)`, transforming **all 10 surviving edges** and multiplying inactive outputs by zero afterward, then manually overwrote `last_edges_executed = top_k`. | Genesis III demonstrated **masked-dense contextual gating**, not genuine sparse execution. | Separate routing from execution; gather/transform **only selected `(batch, edge)` pairs**; add CSR/adjacency candidate retrieval; instrument relation ops to verify vector counts independently. | Remediating in Phase 2 |
| Unified model jointly integrated binding, rules, and graph | `concept/architecture/unified.py`, `concept/evaluation/genesis_iii.py` | `docs/concept_unified_tournament.json` | `UnifiedQuarkConceptModel` exposed 3 separate `forward_*` methods; the training loop summed independent binding and rule losses and never trained `self.graph` through the combined task. | Genesis III demonstrated **module coexistence in one container**, not integrated reasoning. | Add shared `ReasoningState`, single end-to-end forward path requiring binding + routing + rules + propagation on the same task, per-module gradient audit, and component ablations. | Remediating in Phase 6 |
| Learnable rules recovered exact symbolic rules across worlds | `concept/architecture/rule_slots.py`, `concept/environments/causal_world.py` | `docs/concept_rule_tournament.json`, `docs/concept_rule_recovery.json` | Worlds used closely related templates, repeated samples, did not guarantee per-rule balance in every split, and defined identifiability only as `pos > 0 and neg > 0`. `exact_rule_rate` was syntactic (`0.000` for signed/DNF). | High OOD accuracy (`1.000`) was promising, but **functional equivalence** and **true identifiability** were not established. | Enumerate finite domains, add XOR/DNF/signed/exception rule families, check candidate-rule compatibility & functional equivalence over the full domain, and test targeted/information-gain acquisition. | Remediating in Phases 4–5 |
| Structured transformer failed binding (`0.510` IID) | `concept/evaluation/genesis_iii.py` (`_StructuredTransformerBinding`) | `docs/concept_binding_v3.json` | `_StructuredTransformerBinding` flattened `ents.view(B, E*P)` with no entity-ID embeddings, no property-role embeddings, and no entity separators — making `(red ball, blue box)` indistinguishable from `(blue ball, red box)`. | Chance performance reflected a **broken baseline input representation**, not a general limitation of transformers. | Add entity-position embeddings, role embeddings, separators, query-conditioned entity pooling, and run an **IID overfit diagnostic** before OOD evaluation. | Remediating in Phase 3 |
| Multi-hop environment integrated into Concept | `concept/environments/multihop.py`, `concept/architecture/unified.py` | `docs/concept_unified_tournament.json` | Multi-hop dataset was only generated and length-counted; no training or OOD depth evaluation was run, and `forward_multihop_readout` used a 2-class head for a 3-class (`TRUE`/`FALSE`/`UNPROVABLE`) task. | Multi-hop generalization remained **unevaluated**. | Add 3-class readout (`TRUE`/`FALSE`/`UNPROVABLE`), train depth 1–3, evaluate IID 1–3 / OOD 4–8 / stress 9–16+, compare symbolic/neural controls and halting policies. | Remediating in Phase 7 |
| Vectorized backend achieved `18.32×` speedup | `concept/connectivity/contextual_graph.py` | `docs/concept_sparse_benchmarks.json` | Single-run CPU timings vs Python loop; no warmup, no median/p90 dispersion, no end-to-end routing+retrieval+aggregation timing, no MPS profile. | Valid preliminary micro-evidence of loop elimination, not a robust end-to-end efficiency measurement. | Run warmed-up repeated benchmarks (median, p90, IQR) across CPU and MPS, scaling graphs `100..10k` nodes with fixed active budgets and full-system accounting. | Remediating in Phase 8 |

---

## Genesis III Mechanism Classification

| Mechanism | Classification at `20aeaf4` |
|---|---|
| Constructive balanced binding generator (`fortified.py`) | Implemented, correctness-tested, empirically supported |
| `GeneralizedFactorizedConceptModel` masking & soft-AND | Implemented, correctness-tested, partially supported (needs fair transformer control) |
| `DifferentiableRuleSlots` (`monotonic`/`signed`/`dnf`/`context_conditioned`) | Implemented, correctness-tested, partially supported (needs functional equivalence & identifiability) |
| `ContextualSparseGraph` masked-dense routing | Implemented, **incorrectly measured** as sparse execution |
| `ContextualSparseGraph` vectorized gather/scatter | Implemented, correctness-tested, **partially measured** (single-run CPU timing only) |
| `UnifiedQuarkConceptModel` | Implemented, **partially supported** (separate execution paths; graph untrained in combined loss) |
| Multi-hop `TRUE`/`FALSE`/`UNPROVABLE` reasoning | Generator implemented; training, readout, and depth OOD **outstanding** |
