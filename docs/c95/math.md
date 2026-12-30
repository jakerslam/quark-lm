# Cycle 95 — Mathematical Formulation

## 1. Computational World & Typed Concepts

Let $\mathcal{S}$ be the finite space of typed computational states (key-value maps from typed observable attributes to finite domains: bits $\{0,1\}$, residues $\mathbb{Z}_4$, mode tags, and optional episode trace records).

An **executable concept** $c \in \mathcal{C}$ is a tuple:
$$c = (\text{id}_c,\; \tau^{\text{in}}_c,\; \tau^{\text{out}}_c,\; g_c,\; f_c,\; \kappa_c,\; \text{ast}_c)$$
where:
- $\text{id}_c$ is an opaque identifier (no role/task leakage),
- $\tau^{\text{in}}_c, \tau^{\text{out}}_c$ are public input/output type signatures,
- $g_c : \mathcal{S} \to \{0,1\}$ is a publicly inspectable declarative precondition guard,
- $f_c : \mathcal{S} \to \mathcal{S} \times \mathcal{V}$ is a pure deterministic transition returning next state and typed output,
- $\kappa_c \ge 0$ is the intrinsic execution cost (separate from verification cost $\kappa^{\text{ver}}_c$ and external probe price $\kappa^{\text{probe}} = 1.0\text{ ms}$),
- $\text{ast}_c$ is an optional compositional expression tree over primitives (from which operand roles, prerequisites, and exact equivalence under substitution can be derived structurally).

A **directional guarded computational relationship** is a tuple:
$$e = (\text{id}_e,\; \phi_e,\; c_e,\; \sigma_e,\; \text{ep}_e,\; \text{prov}_e)$$
where:
- $\phi_e : \mathcal{S} \times \mathcal{H} \to \{0,1\}$ is a conjunctive guard predicate over observable state $s \in \mathcal{S}$ and episode history trace $h \in \mathcal{H}$ (projected into type/role-abstracted form $\hat{\phi}_e$ for disjoint-ID transfer),
- $c_e \in \mathcal{C}$ is the proposed target executable concept (directional: $\phi_e \to c_e$),
- $\sigma_e$ is the scope tag (binding validity domain, never silently broadened),
- $\text{ep}_e = (n^+_e, n^-_e, \text{status}_e, \text{last\_ce}_e)$ separates epistemic evidence from priority:
  - **Validity** ($\text{status}_e \in \{\text{hypothesis}, \text{verified}, \text{refuted}, \text{invalidated}\}$): governed strictly by independent verification and counterexamples, never by probability alone.
  - **Relevance** ($\phi_e(s, h) = 1$): whether the guard matches the current state/history.
  - **Confidence** (smoothed Wilson/Beta lower bound on $P(\text{success} \mid \phi_e, \text{scope})$): measures sample adequacy, distinct from universal truth.
  - **Expected utility** $U(e \mid s, h) = \mathbb{E}[\Delta V_{\text{downstream}}(e)] - (\kappa_{c_e} + \kappa^{\text{ver}}_{c_e})$.
  - **Cost** $c_i = \kappa_{c_i} + \kappa^{\text{ver}}_{c_i}$ (plus any probe cost if invoking an external experiment).
- $\text{prov}_e = (\text{discovery\_cause}, \text{logical\_justifications}, \text{dependencies})$ strictly separates *how* $e$ was discovered from *what* logically justifies it (preserving alternative justifications on withdrawal!).

---

## 2. Resistance & Optimal Ordering

### 2.1 Independent Trials (Simple Resistance)
For independent candidate operations $\{1, \dots, m\}$ with fixed test+verify cost $c_i > 0$ and conditional productive probability $p_i = P(\text{success}_i \mid s, G, e)$, stopping at the first verified success, testing $i$ before $j$ yields expected cost:
$$\mathbb{E}[\text{cost}(i,j)] = c_i + (1 - p_i) c_j.$$
By pairwise interchange, $i \prec j$ iff:
$$c_i + (1-p_i)c_j < c_j + (1-p_j)c_i \iff \frac{p_i}{c_i} > \frac{p_j}{c_j} \iff R_i < R_j, \quad R_i = \frac{c_i}{p_i}.$$

### 2.2 When Simple Resistance Fails (Interdependent Information Value)
Suppose an initial diagnostic operation $d$ has high immediate cost $c_d$ and zero direct goal completion probability ($p^{\text{direct}}_d = 0$), so $R_d = \infty$ under naive local resistance — yet executing $d$ partitions the remaining ambiguity set $\mathcal{M}$ into $\{ \mathcal{M}_r \}_r$ reducing downstream search cost from $C(\mathcal{M})$ to $\mathbb{E}_r[C(\mathcal{M}_r)]$. Its net **multi-step value of information** is:
$$\text{VOI}(d) = C(\mathcal{M}) - \mathbb{E}_r[C(\mathcal{M}_r)] - c_d.$$
Whenever $\text{VOI}(d) > 0$, multi-step utility strictly beats greedy $R_i = c_i / p_i$.

### 2.3 Uncertainty-Directed Inquiry (Paid Distinguishing Probes)
Given a small explicit hypothesis version space $\mathcal{M}$ of candidate guards consistent with observed history:
$$\text{IG}(q) = H(\mathcal{M}) - \mathbb{E}_{y \sim q}[H(\mathcal{M} \mid q(x)=y)], \quad \text{score}(q) = \frac{\text{IG}(q)}{\kappa^{\text{probe}}_q}.$$
When multiple hypotheses agree on the optimal next action, **decision value** (expected regret reduction) dominates raw entropy reduction. Only verified execution discharges the goal; probability never certifies truth.

### 2.4 Associative Propagation Contraction & Cycle Guard
For linear spreading activation $a_{t+1} = b + \alpha W a_t$, convergence to the unique fixed point $(I - \alpha W)^{-1} b$ is guaranteed iff $\alpha \|W\| < 1$ for a compatible matrix norm (or spectral radius $\rho(\alpha W) < 1$). Even at convergence, associative activation carries **no soundness guarantee** for conjunctions, variable bindings, or proofs: every proposed operation must pass exact verification, and recurrent execution must track visited `(state_sig, unresolved_goal_sig)` pairs to guarantee termination on cyclic traps (`u → v → u`).

---

## 3. Contradiction-Triggered Partition Refinement & Structural Abstraction

Given an inconsistent outcome on relationship $e = (\phi_e \to c_e)$ producing a positive trace $\tau^+$ (where $c_e$ verified) and a counterexample trace $\tau^-$ (where $c_e$ failed, or another concept $c'$ verified):
1. Identify the minimal distinguishing predicate set $\Delta(\tau^+, \tau^-)$ over observable predicates (state bits, history event types/outputs, intermediate computation outputs, composed equivalence bits).
   - **Trace-focused priority (`concept_ard`):** check predicates causally produced/consumed on the active execution trace before scanning unrelated static attributes; fall back to the full attribute pool if trace predicates fail to separate $\tau^+$ from $\tau^-$.
2. If $\Delta(\tau^+, \tau^-) = \emptyset$:
   - Check whether a **paid distinguishing probe** can observe an additional predicate outside passive history.
   - If not, mark the discrepancy **`unrepresentable_or_ambiguous`** — do **not** emit a false verified rule!
3. Otherwise, induce the smallest conjunctive guard $\psi$ separating positive and negative examples in the current evidence window (consistent version space), record provenance linking $\psi$ to its counterexample pair, mark the old overly-broad relationship `refuted`/`narrowed` (retaining any independent valid alternative justifications), and index the new directional edge under its public input type & guard postings.
4. For transfer across disjoint IDs, project concrete IDs to their public type-role signature $\hat{\phi}(\cdot)$ — strictly keeping scope explicit so unverified cross-scope application remains `hypothesis` until verified.

---

## 4. Well-Founded Revision Semantics

On environmental mutation (withdrawal or substitution of concept $c$):
- Compute the least fixed point of grounded relationships starting only from uncontradicted base axioms and independently verified conclusions (matching Cycle 61–87 `DependencyLedger` semantics).
- Any relationship whose sole justification depends on a withdrawn/refuted link is marked `invalidated` (removing its fast-path hint).
- Relationships with a surviving **alternative justification** remain `verified` (no collateral forgetting!).
- Unrelated relationships remain completely untouched.

---

## 5. Scaling: Theoretical vs. Measured vs. Extrapolated

For library size $N$ concepts, bucket width $K$ alternatives per input type, active guard depth $d$, and branching factor $b$:
- `full_scan`: theoretical $\Theta(N)$ per query.
- `type_guard_index` (postings on public input type + guard): theoretical $\Theta(1)$ bucket lookup + $\Theta(K)$ scan inside active bucket; $\Theta(N)$ cold build; $\Theta(1)$ append / amortized maintenance.
- `concept_ard` (type postings + sparse directional hint + guarded postings tree):
  - Warm hit: theoretical $\Theta(d)$ check + $1$ execution (independent of $N$ and $K$!).
  - Warm miss / cold: theoretical $\Theta(d + K)$ (independent of $N$!).
  - Maintenance on local update: $\Theta(1)$ hint overwrite / $\Theta(d)$ guard insertion.
  - Discovery on contradiction: $\Theta(|E_{\text{local}}| \cdot |A_{\text{trace}}|)$, where $|A_{\text{trace}}|$ is the trace-active attribute count (vs. $|A_{\text{all}}|$ for exhaustive feature scan).
- `prob_strength` (full bucket re-sort): theoretical $\Theta(K \log K)$ per query (plus $\Theta(K)$ score reads).

All three categories (**theoretical**, **measured**, **extrapolated**) will be reported in separate columns in the final report.
