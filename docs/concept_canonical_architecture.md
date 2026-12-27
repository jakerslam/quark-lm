# Concept Canonical Intelligence Architecture (Cycle 31 Spec)

This document defines enforceable invariants for Concept's persistent representation.

## Core Rule

**The hierarchy IS the knowledge representation — never an extra index layered over duplicated expanded bodies.**

## Enforced Invariants (`concept/tokens/canonical_dag.py`)

- **Invariant A — Structural Uniqueness:** Every AST node (primitive, call, literal, `ParamVar`) is hash-consed by SHA256 digest into ONE table-indexed integer DAG (`n`). Identical canonical structures share a single node ID.
- **Invariant B — Actual Replacement:** Once validated/factored, sources store their factored root node ID. Full pre-factorization `original` AST copies are NOT duplicated per source.
- **Invariant C — Recursive Sharing:** Primitives, acquired capabilities, abstractions, and source roots share the same node table `n` at every recursion depth.
- **Invariant D — Semantic Preservation:** Distinct source IDs, domains, provenance strings, and role labels are preserved via an interned string table (`s`) even when sharing identical computational nodes.
- **Invariant E — Recoverability:** Incremental journal deltas (`[src_idx, before_node_id]`) losslessly reconstruct prior source states without full AST snapshots.
- **Invariant F — Complete Accounting:** Nodes (`n`), interned strings (`s`), tokens (`t`), sources (`r`), shared evidence records (`e`), incremental history (`j`), and compact events (`h`) ALL live inside the single serialized JSON envelope. External archives are prohibited for storage claims.

## Verification

Every canonical package must pass `verify_dag_roundtrip(graph, pkg)` verifying:
1. Exact expanded AST equivalence for every source.
2. Exact validation evidence and provenance equality for every source.
3. Exact historical journal reconstruction.
