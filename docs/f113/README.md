# Foundations 113 · Dual-Representation Executable Knowledge

- **Companion report:** [Cycle 113 · Compiled Cognition, Compositional Verification & Autonomous Invariant Discovery](../c113/README.md) · [Protocol](protocol.md) · [Spec](../c113/spec.md) · [Independent review](../c113/independent-review.md)
- **Baseline:** [Foundations 112](../f112/README.md) (`e273179`).

## Architectural Result

Cycle 113 established **one** authoritative inspectable conceptual definition (`ExecLibrary` / `IndexedExecStore`) with **two disposable, hash-locked derived caches**:
1. **`CompiledExecStore.artifacts`** — safe whitelisted Python AST callables (`compiled_fused_dag`: **`22.61×`** faster than `ExecLibrary.call`, `13`-call break-even, `12/12` evicted coherently on `revise("gen1.shift_diff")`, strict `_req_int`/`_req_bool` on every internal node).
2. **`ProofStore.certs`** — JSON-serializable `ProofCert` DAG certificates (`6,730 B` for 12 generations, SHA-256 `cert_digest` covering all fields, transitive constituent hash/domain checks, tampered bundles rejected).

## Key Consolidation Outcome
- Total Cycle 113 code footprint dropped to **`2,313` Python lines** (34% smaller than Cycle 112's `3,501`, 35% smaller than Cycle 111's `3,532`), with **zero** second authoritative store and **zero** heavyweight fixed-stage orchestration wrapper (`ContextualActivationThread` overhead avoided on direct execution paths).
- All `12` concepts, `12` `ProofCert`s, `12` compiled artifacts, and the discovered invariant predicate transferred cleanly to an isolated fresh store (`S7`: `5/5` properties verified).

## Honest Scope Note
- Relative primitiveness is realized at the representation boundary (inspect/revise the AST; execute the compiled callable; validate certificates compositionally). It is **not** general branching metacognition or an unrestricted native JIT.
- `_verify_single_layer_opaque()` performs structural contract checking, not general SMT proving (see [Cycle 113 disclosures](../c113/README.md#6-mandatory-honest-disclosures-round-2-review)).
