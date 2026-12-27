# Quark Architecture Principles: Concept & Core

Formalized in AutoResearch Cycle 17.

## 1. Concept — Primary Intelligence
**Concept** owns the core reasoning and learning machinery and must remain completely operable with Core disconnected (zero PyTorch required for pure-Python execution):
- Conceptual representation, ontology URIs, and typed scene/object graphs.
- Deduction (`WatchedRuleEngine`), induction, and relational program synthesis.
- Autonomous abstraction discovery (typed anti-unification + validation + promotion).
- Selective cognitive activation (`SelectiveCognitiveIndex`).
- Persistent JSON intelligence (`CognitiveTokenLibrary`, `RelationalTokenLibrary`).
- Verification and explicit uncertainty (`unknown`, `AmbiguousSelection`, `InvalidOperation`, `budget_exhausted`).

## 2. Specialized Neural Mechanisms — Optional Internal Assistance
Compact, task-specific neural components (e.g., `neural_ranker.py` — 1,698 params exported to pure JSON) may assist with capability ranking, ambiguity triage, and search ordering whenever measured efficiency gains justify their cost.

## 3. Core — Optional Neural Assistant
**Core** (e.g. Quark Micro V4/V5) is an optional assistant for:
- Translating ambiguous natural language ↔ canonical conceptual structures.
- Proposing hypotheses or ranking reasoning pathways when scenes/queries are messy.
- Communicating verified Concept conclusions fluently.

Core is **never** required for Concept's deduction, execution, verification, or persistent acquisition.
