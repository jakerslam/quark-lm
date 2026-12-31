# Foundations 113 — Dual-Representation Executable Knowledge Protocol

- **Companion:** [Cycle 113 Protocol](../c113/protocol.md) · [Autopsy](../c113/autopsy.md) · [Spec](../c113/spec.md) · [Literature](../c113/literature.md)
- **Baseline:** [Foundations 112](../f112/README.md) (`e273179`).

## Research Question
Can Concept maintain **one** authoritative inspectable conceptual definition inside `ExecLibrary` while deriving disposable, hash-locked **compiled execution artifacts** and **compositional proof certificates** — achieving native execution speed and incremental verification without splitting knowledge into disconnected authoritative stores or introducing a heavyweight fixed-stage controller?

## Key Principle
Relative primitiveness: inspect, compose, verify, and revise the AST; execute the compiled callable; validate certificates compositionally. On `revise()` or `delete()`, invalidate all three coherently via the same dependency graph.
