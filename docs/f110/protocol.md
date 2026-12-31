# Foundations 110 — Unified Relational Cognition v2 Protocol

- **Companion:** [Cycle 110 Protocol](../c110/protocol.md) · [Autopsy](../c110/autopsy.md) · [Formulation Spec](../c110/spec.md)
- **Baseline:** `docs/f109/` (`RelationalMap` + resumable `RelationalThread` on `cycle109/factored-relational-cognition` `80abe4a`).

## Research Question

Foundations 109 showed that a single evolving `RelationalMap` and resumable `RelationalThread` could execute forward and backward constraint propagation over a **pre-formulated** model (`1.181×` of `lifted_regression`, `24/24` suspend/resume parity).

Foundations 110 asks the harder architectural question:

> Can computational **formulation itself** — relevance retrieval, variable classification, role binding, lowering verification, equivalence derivation, applicability checking, procedure dispatch, partial-result integration, and verification — run as ordinary conceptual objectives inside `RelationalMap` v2 + `RelationalThread` v2, without making the architecture meaningfully slower or more complex than straightforward imperative orchestration?

## Comparison Arms (Honest Test Against Plain Orchestration!)

1. **`imperative_orchestrator`** — Clean straight-line Python function calling `retrieve → bind → formulate → check_lowering → rewrite → select → execute → verify`.
2. **`unified_thread_v2`** — `RelationalMap` v2 (storing objective, raw facts, derived variables, candidate bindings, lowering result, derived equivalences, active procedure queue, partial results, provenance) driven by a resumable `RelationalThread` v2 whose agenda treats each formulation/solving stage as an unresolved conceptual objective that can suspend, serialize (`pickle`), resume, branch, and integrate partial results (e.g., lowered sub-model + sequential fallback).

## Quantitative Evaluation

- **Parity:** `100%` exact agreement with `imperative_orchestrator` across Suite 1 formulation, Suite 3 hybrid lowering, Suite 6 online adaptation, and Suite 7 DC circuits.
- **Suspend/resume:** Round-trip `pickle` suspension mid-formulation (after binding / before execution AND mid-search) with `100%` exact resumed parity and genuinely suspended count disclosed.
- **Overhead vs simplicity:** Measure CPU ratio `unified_thread_v2 / imperative_orchestrator` and LOC/complexity delta. Explicitly report if straightforward imperative orchestration is simpler, faster, or equally capable — do **not** claim human-like metacognition from a resumable task agenda!
