# Concept cognitive specification

## Design principles

Start with the foundational operation and use the smallest sufficient mechanism. Add complexity when controlled evidence shows a useful contribution. Compose learned intelligence recursively and share common structure while preserving semantic identities. Select relevant paths and learn from ordinary verified use. Keep failures scoped to their evidence and conditions. Inspect dependencies, assumptions, uncertainty, verification and costs down to foundational operations. Investigate persistent bottlenecks with competing explanations. Keep representations portable across implementations.

These principles apply to future Concept development. Core is optional and does not establish truth.

## Representations

An expression is a literal, a typed parameter reference or an operation with ordered arguments. A call names a definition and supplies arguments in its declared order. A definition has a stable identifier, a domain, typed parameters, a body, dependencies and validation evidence. A source identity retains provenance, its original body, its current body and independent observations. Distinct source identities may share a definition.

The portable graph encoding uses UTF-8 JSON. Expression nodes can be stored once and referenced by the first 24 hexadecimal characters of the SHA-256 digest of their sorted-key JSON representation. Literal rationals use a numerator and a positive denominator. The graph includes source records, definitions, a rewrite journal and learning events. A reader must reject missing references, hash mismatches, dependency cycles and invalid evidence. Schema version 1 describes the current experimental encoding.

## Execution

Arguments are evaluated in the caller before binding to the callee's parameters. Parameter names are scoped to the callee. Arithmetic uses exact rational values. Division by zero is an error. A missing dependency or incompatible argument is an error. Definitions must not invoke arbitrary host code. The logical adapter evaluates Boolean operations eagerly. The spatial adapter uses the existing sequential grid interpreter and propagates invalid operations.

The experiment factors structurally matching expressions and parameterizes differing numeric literals. Normalization is limited to total linear arithmetic over exact numbers. Calls, division and conditional behavior are preserved. Rewrites must expand to the same expression after normalization. A journal permits reversal. This is a bounded procedure and does not establish arbitrary semantic equivalence.

## Verification and learning

Observations used to select a program and observations used to validate it are separate. A validated source records the supplied evidence. A factored definition requires support from distinct expanded source programs and an exact expansion check. An execution trace describes operations actually performed. A counterfactual replay is labeled separately. A proposed query carries no evidential weight until an external observation is supplied.

## Inspector

The read-only inspector provides execution records, nested calls, bindings, results, provenance, dependency decomposition, learning history and operation counts. Summary and full traces have different costs. The current implementation records arithmetic call trees and supports retrospective replays. Spatial execution uses the existing flat trace interface.

## Current boundaries

Numeric synthesis uses bounded forward search and uniquely invertible binary goals. Logical and spatial factoring currently uses supplied programs. The system has no general theorem prover, unrestricted higher-order inference or autonomous natural-language interface. Search and trace budgets are finite. No neural model is required.

## Constructive reasoning and shared matching (Cycle 30)

A goal is a vector of required results over independently supplied environments. A bounded constructor maintains a bank of evaluated expressions indexed by their observation vectors. A goal can be resolved by a bank entry or by selecting an operation and an anchor, deriving a missing operand and recursively resolving it. Numeric inversions are used only where uniquely defined on every observation. Boolean inversion enumerates a bounded set of compatible vectors. All proposed expressions are checked by execution. Agreement on observations does not establish general equivalence. Depth, candidate and primitive limits bound construction. Shared goals can reuse bank entries. Unresolved goals remain unresolved.

Structural correspondence preserves operator order, arity, typed variables and consistent repeated bindings. It supports explicit operator correspondences and role constraints. The same matcher checks literal parameter bindings during factoring and proposes analogies. Cross-domain execution additionally requires supplied semantic roles, dimension checks and independent observations. Structural agreement alone grants no semantic equivalence.

Verified programs may reuse an existing implementation when exact total linear forms agree or expanded typed structures are identical. Source identities and evidence remain distinct. Factoring is reversible. The experimental persistence envelope separates active nodes and identities from audit evidence and history. The archive binds to the active representation by SHA-256. Both byte counts and the complete envelope are measured. A reader rejoins and validates the original graph before execution.

Search events describe actual bounded exploration. A separately recorded execution expands the selected expression and its calls. Trace limits may omit explored branches. Counterfactuals and privileged diagnostic witnesses must be labeled. The inspector exposes a versioned machine-readable search record. Numeric construction is general across arithmetic operations, and the same bank and refinement mechanism supports a bounded Boolean adapter. Semantic role discovery remains outside the current implementation.

Parameterized family discovery reuses the verified source programs and the
Cycle 28 family learner. A family is admitted only after exact structural
binding and independent execution checks. The shared warm library is supplied
to each library-based comparison. Inference solves linear constraints on the
family's parameters from observations, records the bindings and executes the
resulting call. A failed or underdetermined inference supplies no conclusion.
The portable learner envelope additionally retains learning events and cost
counters. Restoring it verifies the archive binding and graph evidence before
rebuilding the retrieval index.
