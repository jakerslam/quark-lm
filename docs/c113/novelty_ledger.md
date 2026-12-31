# Cycle 113 — Novelty & Established-Equivalent Ledger

| Mechanism in Cycle 113 | Established Predecessor | Substantive Concept Difference | Status |
|---|---|---|---|
| Safe Python AST / linear VM / fused DAG compilation (`compiler.py`) | Partial evaluation, JIT, Python `compile()`, CSE/constant folding | Derived artifact linked to canonical `ExecLibrary` URI, hash, dep versions & transitive invalidation | Conventional infrastructure |
| Compositional `ProofCert` DAG (`comp_verify.py`) | Proof-carrying code (Necula), assume-guarantee, proof caching | Certificates live alongside ordinary `ExecLibrary` records with shared provenance & dependency invalidation | Conventional technique integrated into unified store |
| Behavioral transformation invariant discovery (`inv_discovery.py`) | Daikon dynamic invariant detection, SyGuS, CEGIS | Connects discovered verified invariants directly to `ExecLibrary` applicability exclusions without supplied truth tables | Established technique applied to Concept's interference problem |
| Hybrid activation (`exact_index` + LSC + compiled app predicate + $C_{\text{sel}} < C_{\text{avoid}}$) | Memoized caching, decision trees, exact inverted indexes | Explicit separation of `semantic_applicability` (exclusion) vs `computational_utility` (ranking/economic gate) | Conventional policy + strict `C1–C9` soundness contract |
| Balanced `10,000`-concept catalog + property/range sub-indexing | Hash / inverted / range indexes | Behaviorally unique executable ASTs (zero aliases) competing in overlapping scopes | Benchmark engineering |
| Less-prescriptive bottom-up synthesis | Typed OEG program synthesis, DreamCoder-style library reuse | Uses `ExecLibrary` + discovered invariants + certificates inside one store | Established synthesis |
