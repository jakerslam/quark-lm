# Cycle 98 — Mathematical Formulation

## 1. Substrate & Architectural Levels

Let $\mathcal{P} = \{p_0, \dots, p_7\}$ be the fixed basis of 8 total deterministic functions $p_i : \{0, \dots, 15\} \to \{0, \dots, 15\}$.
A **program / composite concept** $u$ is a finite composition sequence $\sigma(u) = (o_1, \dots, o_L)$ expanding transparently to a primitive sequence $\bar{\sigma}(u) \in \mathcal{P}^+$, with exact extensional behavior vector:
$$\beta(u) = \big(\bar{\sigma}(u)(0),\, \bar{\sigma}(u)(1),\, \dots,\, \bar{\sigma}(u)(15)\big) \in \{0, \dots, 15\}^{16}.$$

A **topological concept network** (Level 0) is a graph $G = (V, E)$ where $V = \mathcal{P} \cup \mathcal{C}_{\text{catalog}} \cup \mathcal{C}_{\text{acquired}}$ and edges $(u, v) \in E$ connect concepts without requiring separate scoring controllers.
- **Level 0 (pure topology):** unweighted adjacency `adj[u]`, bounded degree $d(u) \le d_{\max}$.
- **Level 1 (relational dynamics):** optional directionality and scalar resistance $R(e \mid s, g)$ or weight $w(u, v) \in [w_{\min}, w_{\max}]$, with optional Boltzmann sampling:
  $$P(e \mid s, g) = \frac{\exp(-R(e \mid s, g)/T)}{\sum_{e' \in \text{out}(u)} \exp(-R(e' \mid s, g)/T)}.$$
- **Level 2 (composition-derived applicability):** behavior signature derived solely from running an existing composite concept on a tiny probe input (e.g., $\beta(u)[0] \bmod 4$) — zero new metadata schema.
- **Level 3/4 (explicit applicability):** dedicated `(pre_mask, post_mask, required_primitives)` schema maintained separately (retained ONLY if it beats Levels 0 and 2 on both proposals and total lifecycle cost!).

---

## 2. Degree-Preserving Randomization (Null Topology Control)

To prove a topology carries **structural information** rather than merely higher degree or more edges, `degree_matched_random` applies **Maslov–Sneppen edge-swapping** to `shared_subexpr`:
Given two edges $(u, v), (x, y) \in E$ with distinct endpoints and $(u, y), (x, v) \notin E$, replace them with $(u, y), (x, v)$. Repeat $10 \cdot |E|$ attempted swaps. This preserves the **exact** degree $d(v)$ of every single node $v \in V$ and exact edge count $|E|$, destroying only structural correlation.

---

## 3. Selection vs. Execution Decomposition

Let $n_{\text{prop}}(q)$ be the number of candidate programs proposed & checked before verifying the first solution for query $q$.
- **Equalized discovery cost:** $C_{\text{sel}}(q) = n_{\text{prop}}(q) \cdot 1.0$ (independent of whether a rejected candidate executes in 1 lookup via compiled cache or 6 primitive vector steps!).
- **Raw execution cost:** $C_{\text{exec}}(q) = \sum_{k=1}^{n_{\text{prop}}(q)} \text{vec\_steps}(c_k)$.
- **Cycle 97's failure mode quantified:** On sibling transfer, fragment compilation reduced $C_{\text{exec}}(q)$ by $27.84\%$ while reducing $C_{\text{sel}}(q)$ by **$0.0\%$** (`13,543 / 13,889 = 97.5%` of saved steps occurred on rejected candidates!).
- Cycle 98 requires reductions in **$C_{\text{sel}}(q)$** itself!

---

## 4. Realized Lifecycle Utility (Zero Double-Counting)

For an acquired structure $K$ (composite + topology edges) evaluated over workload horizon $H$:
$$U(K) = C_{\text{without } K}(H) - C_{\text{with } K}(H) - C_{\text{acquisition}}(K) - C_{\text{maintenance}}(K)$$
where $C_{\text{with } K}(H)$ excludes $K$'s own acquisition and maintenance costs (which are subtracted explicitly once), and $C_{\text{without } K}(H)$ runs the identical executor, exclusion logic, and catalog without $K$.

---

## 5. Bidirectional Topology Intersection on Total 4-Bit Functions

Given start value $x_0$ and desired goal value $y^* = \beta(p^*)[x_0]$ (or full/partial target behavior $\beta^*$):
- **Forward reachable set (depth 1–2):** $F(x_0) = \{ (o_1, \dots, o_k)(x_0) \}$.
- **Backward preimage set (depth 1–2):** $B(y^*) = \{ s : \exists (o'_1, \dots, o'_m),\; (o'_1, \dots, o'_m)(s) = y^* \}$ (all 8 primitives in Cycle 98 except `sq_mix`? Check exact bijectivity on `0..15`! Wait: `gcd(5, 16) = 1`, so `x -> (5x + 1) mod 16` IS bijective on `0..15` too — exact inverse table computed directly by the substrate's finite relation definition!).
- Meeting at $F \cap B$ narrows candidate composition space from $b^d$ to $O(b^{d/2})$ **without** running a separate global scorer over `K` unrelated programs.

---

## 6. Complexity Accounting

Track six explicit counts across every configuration:
1. Fundamental computational primitives (`8`)
2. Fundamental relational primitives (`1`: `link(u, v)`)
3. Execution rules (`4`: `expand`, `verify`, `exclude`, `commit`)
4. Specialized controllers (`0` for Level 0)
5. Independent architectural subsystems (`1` core loop)
6. Task-specific mechanisms (`0`)
