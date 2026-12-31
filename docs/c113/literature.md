# Cycle 113 — Focused Academic Literature Review

Grounded starting points informing Cycle 113's design (acknowledging mature predecessors explicitly — zero claims of rediscovery!).

1. **Compiled / Staged Execution & Partial Evaluation:**
   - Futamura (1971), *Partial Evaluation of Computation Process* — specializing an interpreter over a known program AST yields a compiled residual callable.
   - Python `ast` / bytecode compilation (`compile()` over validated AST nodes) — eliminates recursive interpreter dispatch while keeping source ASTs inspectable.
2. **Compositional Verification, Proof-Carrying Code & Proof Certificates:**
   - Necula (1997), *Proof-Carrying Code* — untrusted artifacts ship with independently checkable certificates whose validation is far cheaper than proof discovery.
   - Flanagan & Qadeer / Assume-Guarantee compositional reasoning — verifying `C(A, B)` using established contracts/certificates for `A` and `B` instead of re-inlining `A` and `B` internals.
   - Coq / Lean proof terms & Z3/SMT incremental checking — canonical proof DAGs + dependency-tracked certificate invalidation.
3. **Invariant Synthesis & Abstract Interpretation:**
   - Cousot & Cousot (1977), *Abstract Interpretation* — domain-preserving invariants (bounds, signs, nonnegativity, monotonicity).
   - Daikon (Ernst et al., 2001) — dynamic invariant discovery by testing candidate properties across execution traces.
   - SyGuS (Alur et al., 2013) & CEGIS (Solar-Lezama, 2008) — counterexample-guided refinement of candidate predicates/programs.
4. **Library Learning & Hierarchical Program Synthesis:**
   - DreamCoder (Ellis et al., 2021) — wake-sleep synthesis + library compression/abstraction discovery over repeated sub-expressions.
   - E-graphs / Equality Saturation (`egg`, Willsey et al., 2021) — compact DAG representation of equivalent expressions avoiding exponential tree blow-up.
5. **Contextual Activation / Caching:**
   - Conventional exact-scope inverted/hash indexing, range indexing, decision-tree routing, and last-success caching (established in `astra/activation109`).
