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
