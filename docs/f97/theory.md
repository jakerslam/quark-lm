# Foundations 97 — Mathematical Analysis of Computational Flow & Intrinsic Selection

## 1. Six Distinct Quantities (Never Conflate Them!)

The physical energy analogy breaks down immediately unless six distinct mathematical quantities are kept strictly separate:

| Quantity | Domain / Units | Conserved? | Meaning in Executable Concept Networks | Valid Authority |
|---|---|---|---|---|
| **Physical energy** | Joules (J) | Yes (thermodynamics) | Real hardware power dissipated by CPU/memory transitions | Hardware reality only; irrelevant to logical semantics |
| **Mathematical energy $E(x)$** | Unitless scalar $\mathbb{R}$ | No (minimized) | Lyapunov / compatibility score ranking candidate configurations (`Hopfield 1982`, `LeCun 2006`) | **Soft ranking only**; low $E$ never proves validity! |
| **Probability mass $P(\cdot)$** | $[0, 1]$, $\sum = 1$ | Normalized | Epistemic or behavioral sampling distribution over next edges/hypotheses | Exploration & Bayesian updating; $P=0.99$ can still be **false** |
| **Activation $a_i(t)$** | $\mathbb{R}_{\ge 0}$ | Optional (dissipated if $\alpha\|W\|<1$) | Working-memory priority / salience of concept $i$ at tick $t$ | Proposal queue ordering only |
| **Information $H, \text{IG}$** | Bits ($\log_2$) | No (created/reduced by obs) | Entropy of surviving hypothesis version space $\mathcal{M}$; $\text{IG}(q) = H(\mathcal{M}) - \mathbb{E}[H(\mathcal{M}\mid q)]$ | Guides paid experiments/probes |
| **Computational cost / budget** | CPU ms, ops, probes, bytes | **Consumed & bounded** | Resource spent executing, propagating, normalizing, verifying, updating | True economic denominator! |

**Conclusion on conservation:** There is **no** valid law requiring "cognitive activation" or "computational energy" to be conserved like physical energy. What *should* be:
- **Strictly bounded/consumed:** execution **budget** $B$ (replenished only by external allocation).
- **Normalized (only when sampling):** categorical probability $P(j\mid i, s, g)$ — and even normalization has a hidden $\Theta(K)$ cost!
- **Monotonically dissipative (for convergence):** spreading activation $a_{t+1} = b + \alpha W a_t$ converges iff $\rho(\alpha W) < 1$ (e.g., $\alpha \|W\|_1 < 1$).
- **Never conflated:** **Validity** (exact verification/proof) is strictly binary/epistemic (`verified`, `refuted`, `unknown`, `invalidated`), completely decoupled from $w_{ij}$, $P$, and $E$.

---

## 2. Formalizing Intrinsic Selection & The Relocation-of-Bottleneck Theorem

Candidate local rule:
$$P(j \mid i, s, g) = \frac{w_{ij}\, a_{ij}(s, g)}{Z_i(s, g)}, \qquad Z_i(s, g) = \sum_{k \in \text{out}(i)} w_{ik}\, a_{ik}(s, g).$$

### Observation (Relocation of the Selection Bottleneck)
If $|\text{out}(i)| = K$ locally applicable outgoing edges and $w_{ik}$ or $a_{ik}(s, g)$ changes per step/state:
1. **Naive normalization + sampling** touches all $K$ edges: $\Theta(K)$ work per step — **identical asymptotic cost to linear scan**! (Directly consistent with Plasticity93: `128` weights scanned, Foundations95: `prob` `4.596 ms` vs `last` `0.795 ms`, and Cycle 96: `weighted` `3.52 ms` vs `loop` `1.89 ms`, `sufficient-coordinate cache` `1.88 ms`.)
2. **Vose alias table (`1991`)**: $O(1)$ sample, **but $O(K)$ rebuild** on *any* weight update or state-dependent mask change $a_{ik}(s,g)$! Only wins when weights and masks are static for $\gg K$ samples.
3. **Fenwick / binary indexed weight tree (BIT)** over static bucket $a_{ik}(s,g)=1$: **$O(\log K)$ sample AND $O(\log K)$ single-edge weight update** (with $m$ temporary local exclusions handled via temp-zero + restore in $O(m \log K)$!).
4. **Sparse mode + negative-evidence exclusion (`winner_hint` + `tried` set)**: $O(1)$ on warm hit, $O(1)$ update, $O(K)$ worst-case cold sweep — **zero normalization overhead**!
5. **Softmax $\exp(\beta w_{ij})$**: strictly more expensive than linear weights (adds `exp` calls per candidate) AND risks premature exponential lock-in on misleading high-conductivity edges unless tempered with exploration or explicit negative exclusion!

**Practical rule:** *To avoid relocating the selection bottleneck into normalization, factor state-dependent applicability $a_{ij}(s,g)$ into a derived key/posting index where possible, and pair it with either an $O(\log K)$ Fenwick/segment tree (if weighted sampling is actually needed, using $O(m \log K)$ temp-zero/restore for small exclusion sets) or an $O(1)$ sparse winner + bounded exclusion set.*

---

## 3. Adaptive Conductivity & Why Frequency ≠ Validity

Candidate update rule:
$$w_{ij}^{t+1} = \operatorname{clip}\!\left[w_{ij}^{t} + \eta\,\Delta_{ij}^{t} - \lambda\,w_{ij}^{t},\; w_{\min},\; w_{\max}\right].$$

### Structural Failure Modes of Scalar Conductivity $w_{ij}$
1. **Conflation of 7 distinct quantities:** frequency of use, predictive reliability $P(\text{ok}\mid\phi)$, logical validity (universal vs. finite), conditional applicability $\phi(s,g)$, expected downstream utility $U$, execution/verification cost $c$, and epistemic confidence $n$. Collapsing all 7 into one scalar $w_{ij}$ makes it mathematically impossible to distinguish:
   - a **valid, rarely needed** relationship (high validity, low frequency — decay $\lambda$ wrongly erases it!),
   - a **misleading shortcut** (succeeds 90% locally, catastrophic failure on corner case — positive $\Delta$ locks it in!),
   - a **temporarily expensive enabler** (low immediate reward, huge downstream savings — greedy $w/c$ suppresses it!).
2. **Low-initial-conductivity trap (the Cycle 96 `K=128` problem):**
   Suppose the true edge $e^*$ starts at $w_{e^*} = \epsilon \ll w_{\text{decoy}}$ among $K-1$ misleading edges each at $w_d = 1$.
   - Under **stochastic sampling without exclusion**, expected trials to hit $e^*$ is $O(K / \epsilon)$ — **catastrophically worse** than blind uniform scan $O(K)$!
   - Under **negative-evidence dampening** ($w_d \leftarrow \gamma w_d$, $\gamma \in [0, 1)$) **without** hard local exclusion (`tried` set), strong misleading edges still get re-sampled repeatedly until $\gamma^m \approx \epsilon$, costing $\Omega(\log(1/\epsilon)/\log(1/\gamma))$ wasted retries *per decoy*.
   - Under **persistent local exclusion** (`tried` set within episode, equivalent to setting $w_d = 0$ temporarily on failure — i.e., **$\gamma = 0$** locally!), every decoy is tried **at most once** per state, collapsing discovery to $\le K$ regardless of $\epsilon$!
   - **Under `max_attempts = 10` and `K = 128`**, by a **uniform-average / minimax bound**, *no* online algorithm without prior structural/type/constraint narrowing can exceed $10/128 = 7.8\%$ average single-episode success on a uniformly hidden winner (deterministic worst case is $0\%$). Cross-episode persistent exclusion finds the winner in at most $\lceil 128 / 10 \rceil = 13$ episodes **per cue** (up to $13 \cdot C$ episodes across $C$ independent cues — e.g. $52$ for $C=4$, and $208 > 96$ for Cycle 96's $C=16$!).

---

## 4. Credit Assignment Analysis (Terminal-Only Verification)

Given a trajectory $\tau = (e_1, e_2, \dots, e_T)$ ending in verified terminal outcome $R \in \{0, 1\}$ (with **no** intermediate correctness oracle):

| Method | Update on Terminal $R$ | Irrelevant Intermediates | Joint Contributors | Misleading Shortcut | Expensive Enabler | Overhead |
|---|---|---|---|---|---|---|
| **Uniform path** | $\Delta_e = \eta (2R-1)$ for all $e \in \tau$ | Wrongly reinforces noise steps! | Credits all equally | Breaks on terminal fail | Neutral | $O(T)$ |
| **Local predictive** | Update only $e_t$ predicting next observed state | Needs local signal (not terminal-only!) | Misses long-range credit | Fast local fix | Blind to downstream | $O(1)$ |
| **Eligibility traces (TD($\lambda$))** | $z_t = \gamma\lambda z_{t-1} + \mathbf{1}_{e_t}$; $\Delta = \eta \delta_t z_t$ | Partially discounted by $\gamma\lambda$ | Credits late > early | Slowly demoted | Discounted away if early! | $O(T)$ |
| **Counterfactual / leave-one-out** | Remove $e_t$, re-run verify; $\Delta_e = R(\tau) - R(\tau \setminus \{e_t\})$ | **Zeros out irrelevant steps!** | Exact attribution | Caught | Recognized! | $O(T \cdot C_{\text{verify}})$ (**expensive!**) |
| **Dependency / dataflow attribution** | Trace which outputs feed the verified terminal check; credit only causal ancestors! | **Eliminates dead-code steps for free!** | Credits all true ancestors | Caught via counterexample | **Credits early enabler!** | $O(T)$ trace edges |
| **Evidence-backed conditional revision** | Keep valid scope; on failure, record counterexample and refine guard $\phi_e$ rather than blindly shrinking $w_e$ | Immune once isolated | Preserves joint guards | Splits context on CE | Separate utility vs validity | $O(|E_{\text{local}}|)$ on CE |

**Critical insight:** Under **terminal-only** verification, *pure scalar eligibility traces* **cannot** cleanly distinguish a causal step from a harmless passenger step on the same path, whereas **dynamic dataflow dependency tracing** drops *unreferenced* dead-code steps at $O(T)$ tracing overhead with zero extra oracle calls — **caveat:** static syntactic dataflow can still have false positives (e.g., `x * 0` or unused struct fields) and does *not* by itself reject misleading shortcuts (which counterfactual LOO catches at $O(T)$ extra verification calls!).

---

## 5. Bidirectional Reasoning, Noninvertibility & 5-State Epistemic Output

For a composed pathway $y = f_d(\dots f_2(f_1(x)))$, forward propagation computes reachable values/states $S_t$, while backward propagation computes **preimage requirement sets**:
$$R_{t-1} = f_t^{-1}(R_t) = \{ s \in \text{Dom}_{t-1} : f_t(s) \in R_t \}$$
for deterministic functions, or existentially $\{ s \in \text{Dom}_{t-1} : \exists y \in R_t,\; (s, y) \in f_t \}$ for general nondeterministic/one-to-many relations.

### Handling Noninvertible, Many-to-One, Lossy, Conditional, & Stateful Operations
| Operation Class | Example | Exact Backward Propagation | Trap to Avoid |
|---|---|---|---|
| **Bijective / invertible** | `x + 5`, `XOR(x, m)`, `ROT_L(x)` | Exact unique inverse $x = f^{-1}(y)$ | None |
| **Many-to-one / lossy** | `x % 4`, `AND(a, b) = 0`, `x // 2` | **Constraint / candidate set** $\{s : f(s) \in R_t\}$ (e.g., `AND(a,b)=0 ⇒ (a,b) ∈ {(0,0),(0,1),(1,0)}`) | Fabricating a single arbitrary predecessor! |
| **One-to-many / nondeterministic** | Branching rule / relational table | Union of valid preimages intersected with active constraints | Picking first match and dropping alternatives |
| **Conditional / guarded** | `if g(s): f1(s) else f2(s)` | Split: $(g \cap f_1^{-1}(R)) \cup (\neg g \cap f_2^{-1}(R))$ | Propagating through inactive branch |
| **Stateful** | Accumulator / tape / register update | Augment node key with full required state `(s_vars, unresolved_goals)` | Conflating two distinct histories at the same partial value! |

**Mandatory 5-state epistemic output:** Every solver MUST distinguish:
1. **`verified`** — exact witness/pathway checked by the independent verifier.
2. **`possible`** — satisfies propagated local constraints, not yet globally verified.
3. **`insufficient_information`** — multiple conflicting solutions survive constraints (underdetermined; needs additional evidence/probe).
4. **`inconsistent_constraints`** — forward $\cap$ backward = $\emptyset$ (unsatisfiable!).
5. **`budget_exhausted`** — search cap hit before proving either existence or emptiness (never claim unsatisfiability on timeout!).

---

## 6. Simultaneous Constraints ($A \land B \to C$) & Distributed Pathways

- **Why pairwise edges fail:** Two independent pairwise edges $A \to C$ and $B \to C$ assign positive activation whenever *either* $A$ or $B$ holds — violating XOR / AND gates (proven in Cycle 95 `F2_conjunction`, where single-feature ID3/cue got `0.48–0.64` while conjunctive guards got `1.00`). Compound conditions must be represented as **guarded/factor/hyperedge expressions** using Concept's existing compositional Boolean primitives (`AND`, `OR`, `NOT`, `EQ`), not flattened pairwise weights.
- **Distributed pathways (classical path-integral view):**
  - *Value:* Memoizing shared intermediate states `(state_sig, goal_sig)` turns a tree of $b^d$ paths into a DAG (classic DP / forward–backward table).
  - *Hard constraint:* Merging two paths at node $v$ is **sound** only if the remaining obligations and state history affecting future transitions are identical (if a hidden register or unresolved subgoal differs, merging creates silent state corruption!).
  - *Quantum distinction:* Classical path summation cannot reproduce destructive phase interference of wrong pathways; zero asymptotic quantum speedup exists on classical hardware.

---

## 7. Exploration vs. Premature Convergence & External Orchestration Audit

Comparing the 3 relationship-formation strategies:
1. **Random exploration:** Unbiased coverage; expected cost $\Theta(N_{\text{absent}})$ — prohibitive when library grows dense (`K=128`, `N=100,000`).
2. **Structural exploration** (shared primitives, matching I/O types, common AST subexpressions, behavioral signature similarity): Dramatically narrows candidate pairs to structurally compatible ones — **high prior precision** when syntax correlates with function, **blind spot** when syntactically distant ops collaborate (e.g., an unrelated-looking masking op).
3. **Goal-directed exploration** (unmet backward requirements, failed guard counterexamples, residual mismatches): Proposes new edges **strictly where the network actually failed**, avoiding idle graph bloat. **Best hybrid:** goal-directed trigger $\to$ structural candidate ranking $\to$ bounded random fallback (guaranteeing completeness!).

**External orchestration vs. intrinsic dynamics (strict separation):**
- **Minimum generic runtime required** (cannot be eliminated): clock/dispatch queue, execution evaluator, state commit, cycle-guard `visited` set, verifier interface, and update hook.
- **Local rule (genuinely intrinsic to edges/nodes):** firing enabled outgoing/guarded edges, updating local conductivity/exclusion on feedback, intersecting forward/backward sets at a node.
- **External / task-specific (must NOT be mislabeled intrinsic):** researcher-supplied cue schemas, hardcoded stage orders, problem-specific heuristics, or hand-written proof macros.

---

## 8. Open-Ended Cognition Without a Reliable Verifier

When no exact terminal oracle exists (explanation, design, prediction, multi-objective trade-offs):
- **Expected Information Gain** $\text{IG}(q)$ selects experiments that collapse model ambiguity even without a "right answer".
- **Partial / Pareto verification** retains non-dominated candidate sets instead of collapsing to one scalar weight.
- **Epistemic boundary:** Subjective preference or high probability/low energy **must never** be promoted to `verified` factual status. Where no falsifiable test exists, the substrate should output `possible` / `insufficient_information` and request discriminating evidence.
