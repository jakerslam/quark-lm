# Concept Canonical Intelligence Architecture (Cycle 31.1 Spec)

This document defines enforceable invariants for Concept's canonical **runtime and persistent** representation (schema v32).

## Core Rule

**The hierarchy IS the knowledge representation — never an extra index or export layer over duplicated expanded bodies.**

## Architectural Layers

1. **Canonical Persistent Intelligence (`concept/tokens/canonical_dag.py`, schema v32):**
   - Single JSON envelope containing:
     - `s`: interned string table (IDs, ops, domains, provenance, dict keys, string values).
     - `n`: exact content-checked hash-consed DAG node table (integer indices, full SHA256 + equality check).
     - `t`: tokens (`template`, `param_names`, `domain`, `dependencies`, `validation_count`, `provenance`, `epistemic_status`, `version`, `uses`).
     - `r`: sources (`body` root, exact `original` root pointer, `domain`, `provenance`, `evidence` count, `ev_ref`).
     - `e`: shared evidence pool preserving distinct source→evidence bindings.
     - `j`: incremental journal deltas (`[src_idx, before_node_id]`).
     - `h`: **lossless** full `graph.events` encoded via `s` and `n`.
     - `l`: **lossless** `learner` metadata (`events`, `seconds`, `costs`, `index_seconds`).
2. **Canonical Runtime Intelligence (`concept/tokens/recursive_library.py`):**
   - `RecursiveLibrary.intern()` maintains an exact content-keyed runtime pool (`_node_pool`) so identical immutable `ExprNode` subtrees share Python object identity (`duplicate_runtime_objects == 0`).
3. **Production Persistence (`concept/tokens/constructive_reasoner.py`):**
   - `ConsolidatingLearner.serialize()` emits schema v32 by default.
   - `ConsolidatingLearner.restore()` restores schema v32 AND explicitly migrates legacy Cycle 30 `{"active", "archive"}` packages, re-interning all runtime nodes on load.
4. **Derived Indexes:** `BehaviorIndex` and `FamilyIndex` are derived from canonical tokens and rebuilt on restore — never authoritative copies.
5. **Temporary Expanded Views:** `graph.expand()` produces expanded views on demand for execution/inspection only.

## Cycle 32 Primary Composition Bottleneck (Accurate Description)

`Constructor.solve()` already inserts directly executed learned `CALL` expressions into its forward bank, where they can serve as anchors during recursive refinement. The true remaining limitation is:
- Learned calls are initially bound primarily to primitive leaves.
- Learned capabilities are not generally applied to recursively constructed arguments.
- Recursive `descend()` primarily refines goals through foundational operators.
- Arbitrary learned capabilities do not yet participate symmetrically in recursive goal construction and inversion.
