# Quark Concept — Future State-Transition Intelligence Specification (Cycle 53, 5%)

Status: **Specification only** — no predictive subsystem implemented in Cycle 53.

## 1. Goal

Extend the existing **Relationships / Applications / Evidence** model to reason over time, actions, interventions, and counterfactual predictions — without inventing a separate predictive database.

## 2. Representing Transitions Using Existing Primitives

| Temporal Concept | Representation in Concept |
|---|---|
| **State at time `t`** | Scoped immutable map of entity/property bindings (`dict[str, ExactValue \| Unknown]`) |
| **Transition relationship** | Typed `CognitiveToken` / relation mapping `(state_t, action_or_event) → delta_state` (with preconditions & invariants) |
| **Temporal constraint** | Persistent `Requirement` linking `state_t`, `action`, and `state_{t+1}` |
| **Intervention** | Explicit `do(var = val)` override inside an `Application`, distinguished from observational conditioning |
| **Competing hypotheses** | Multiple validated or provisional transition tokens sharing the same observed prefix (preserved until disambiguated!) |
| **Evidence** | Episode-tagged `(state_t, action, observed_state_{t+1}, is_intervention, lineage_id)` deduplicated independently |

## 3. Core Distinctions

1. **Observation vs. intervention:** An observational match (`P(Y | X)`) never silently promotes to a causal rule (`P(Y | do(X))`).
2. **State identity vs. property value:** Entities retain stable IDs across time steps even as their properties mutate.
3. **Hypothesis vs. verified rule:** Proposed transitions remain `hypothesis` until tested on independent held-out transitions (and ideally active interventions).

## 4. Controlled Future Benchmark Progression (Cycle 54+)

1. **Deterministic grid/register transitions** (known action, fully observed state) — exact rule recovery & multi-step rollout.
2. **Partially observed state** — persistent requirements identify latent state variables and preserve competing hypotheses.
3. **Interventional disambiguation** — choose a bounded informative experiment `do(action)` whose predicted outcomes maximally separate competing transition hypotheses.
4. **Reusable transition composition** — acquire sub-skills and compose macro-actions across unfamiliar initial states and goals.
5. **Independent held-out verification** — score exact predicted values, abstention on unidentifiable transitions, and sample efficiency vs. small neural baselines.
