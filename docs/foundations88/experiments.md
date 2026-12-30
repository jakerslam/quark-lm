# What information does the next computation actually need?

[Initial protocol, frozen at e804858](protocol.md) · [Follow-up, frozen at 4e67df9](acquisition-protocol.md) · [Reproduce](README.md#reproduction)

**Scope.** These are small conventional algorithms written separately from Quark. No production or neural code is imported. The tests ask whether a different unit of learning is useful and where the benefit comes from. They do not time these implementations against an incompatible Concept interface. The hypothesis class, reset convention, solver, exact observations and test families are human choices.

## A concrete example

Consider two work schedules whose best payout so far is 3. With a single job worth 3, accepting it leaves no room for an adjacent job. With jobs worth 3 and then 1, the optimum can end by skipping the second. Append a job worth 3. The first schedule is still worth 3. The second is worth 6. The current answer failed to describe the remaining problem.

Consider the opposite error. The histories [1] and [2,3] have different values, 1 and 3. Their last improvements were both 1. For any appended schedule, their future improvements will agree. Preserving the entire score as an identity splits one reusable control state. The same distinction arises in navigation. Knowing the horizontal coordinate tells us little about the effect of moving forward without knowing the heading.

Could a machine discover those distinctions from scalar outcomes alone?

## A. Learn what can be forgotten

Let f(u) be the final score for a history u and v range over possible future experiments. A raw response row stores f(uv). A centered row stores

```
D(u,v) = f(uv) − f(u).
```

**Theory.** If histories u and t have identical centered rows for *all* continuations, their next increments agree on every action a. Their successors also agree, since D(ua,v) = D(u,av) − D(u,a). Thus an equivalence class determines both the next class and the increment. The running total can be kept separately. For additive maximization, two prefixes with the same remaining choices and the same class have identical future increments, so only the larger accumulated value is needed. This is a dominance proof. It fails for some other objectives, including proximity to a target total. It also requires the admissible continuation set to agree.

**Independent conjecture tested.** A fixed origin for scores can be an accidental source of state growth. Search a slightly larger family in which the next score equals k(a) times the current score plus a class-dependent offset. Subtract k(v)f(u), with k(v) the product over the continuation, to identify a row. Successor closure follows by subtracting k(v) times the one-step residual from the residual at av. Negative gains can reverse ordering, so the joint maximization test uses only verified unit gains. We supplied the family of affine updates. The learner inferred coefficients and states. These are known kinds of representations, not a claim of theoretical priority.

### Protocol in operation

Each teacher received all 3,280 ternary strings through length seven. Each fitter received the same input-output dictionary for that teacher, without labels about domain, latent states, actions or useful intermediate objectives. Fit new models per teacher. The code in [models.py](models.py) is unchanged across tasks. Five seeds permute symbol names and vary test inputs, not the underlying laws. No fitting across the test boundary.

- Observation tables use all 40 histories and 40 probes through length three, plus one-symbol successors of the histories. Reject missing successor classes, inconsistent transitions or failed training replay. Affine search considers 216 gain triples, preferring fewer states, then smaller coefficients.
- The strong linear control selects independent columns of the same response matrix and independent rows of those columns. It solves for the one-step action matrices and readout by rational elimination, then executes sparse exact updates. A finite matrix fit alone does not prove equivalence of the infinite series.
- Other controls are exact lookup, a score-only next-output table, a modal change predictor using up to three recent symbols plus the next symbol, and absolute response classes. Recent context is a deliberately predictive control, allowed to make training errors. Score-only rejects conflicts and abstains on unseen keys. The direct reference receives the task law for free. It is a specialized cost floor in this comparison, not an equal-information learner or a formal lower bound.
- All learned models are serialized and reloaded before execution. Each seed gets 128 distinct problems at each of lengths 8, 24, 96, 384, plus a separate structured stress input. Time includes evidence generation per learner, fitting, replay for induced table and linear models, JSON round trip and execution. Collection is measured once and charged equally. Protocol limits were never reached. Reference checks, reporting, corpus enumeration, imports and untimed diagnostics are outside. No claim of fresh-process persistence, open-world routing or a memory cap.

### Longer input accuracy

Correct scalar answers out of 2,560 per row. A dash means the learner declined the entire row. Lookup declined every unseen problem. The supplied-law algorithms scored 2,560 on every row.

| Teacher | Recent context | Score only | Absolute | Additive | Affine search | Linear |
|---|---:|---:|---:|---:|---:|---:|
| Navigation, left/right/forward | 468 | — | — | 2,560 | 2,560 | 2,560 |
| Maximum nonadjacent job payout | 344 | — | — | 2,560 | 2,560 | 2,560 |
| Bounded inventory | 1,116 | 2,560 | 2,560 | 2,560 | 2,560 | 2,560 |
| A-before-B pairs | 191 | — | — | — | — | 2,560 |
| Increment, double, negate | 206 | 694 | — | — | 2,560 | 2,560 |
| Completed services in unbounded queue | 730 | — | — | 1,313 | 1,313 | 1,313 |

The calculator score-only table abstained 1,866 times. The three queue fits each gave 1,247 wrong answers. The recent-context control always predicts. These distinctions matter to any policy for committing knowledge.

The affine machine found four control states with unit gains for navigation and scheduling, four with zero gains for inventory, and one with gains 1, 2 and −1 in the appropriate symbol order for the calculator. Its fitted JSON was 74–134 bytes on those four tasks, excluding interpreter and evidence. The calculator's integer magnitude is unbounded. One control state does not imply constant bit space. The linear model used dimensions 3, 5, 4, 3 and 2 for the five successful domains.

**Why pairs distinguish representations.** After n A events the answer is zero. Appending B produces n different answers as n varies. No finite set of control states with just the current score register can distinguish every such history. A linear state with coordinates (1, count of A, pair count) suffices. A different representation changes what is possible here. Widening the activation budget cannot repair the missing coordinate.

### Costs at the frozen horizon

Median process CPU ms per seed for all 512 predictions including acquisition and reload. Rejected models and inaccurate queue models are excluded from the comparison. For paired performance compare like coverage only.

| Teacher | Additive | Affine search | Linear | Supplied law |
|---|---:|---:|---:|---:|
| Navigation | 9.15 | 48.35 | 94.39 | 2.85 |
| Scheduling | 11.20 | 51.20 | 159.46 | 8.14 |
| Inventory | 9.59 | 135.25 | 117.26 | 4.26 |
| Pairs | — | — | 95.42 | 2.14 |
| Calculator | — | 73.21 | 77.86 | 2.83 |

For the three shared successes, the median of per-seed totals is 30.03 ms additive, 236.17 affine, 372.62 linear and 15.28 specialized. The wider search gives the calculator an executable algorithm. The linear control covers it as well and also handles pairs. On navigation the affine search spent a median 41.84 ms inducing the same four-state interface that the additive control induced in 2.72 ms. A smaller deployed generator need not be cheaper to discover. Python representation and sparse rational execution matter to timing. Near ties should not be interpreted as scientific differences.

### Independent audit and a hard information limit

The training labels are checked separately, including brute-force job subsets, complex-number rotations, pair enumeration and independent queue simulation in [domains.py](domains.py). Fitted models never see the checks. The stronger [post-fit verifier](certify.py) converts each saved finite machine to one-hot state plus score, or uses its learned linear coordinates directly. It explores the joint reachable linear span with a second, analyst-supplied representation. For each new independent vector it compares readouts and enqueues all three action successors. Agreement on a spanning set with closure under linear updates proves agreement for every finite word under these laws. This argument assumes the reference implements the intended task. For jobs the reference uses the elementary recurrence d' = max(0, next weight − d), with d the last increase in best payout. It follows by comparing skipping the next job with taking it after the previous-but-one optimum.

Of 80 saved models audited, 65 matched the intended laws universally. The other 15 matched a **capacity-three queue** universally. These 15 are failures for the specified unbounded task. The ledger in [audit.jsonl](audit.jsonl) explicitly names the alternative reference. Per-model audit medians are in [summary.txt](summary.txt), separate from the equal-information competition because the audit is privileged.

Four arrivals followed by four service requests give three completions for the learned model and four for the teacher. Length eight is minimal since every shorter input was checked. All 640 random length-eight cases still passed. At lengths 24, 96 and 384 each queue learner succeeded on 570, 103 and zero of 640. On the structured stress sequence each predicted six completions instead of 80.

**Theory.** A queue capped at seven and an unbounded queue agree on every observation supplied and diverge on eight arrivals followed by eight services. Even capacity three agrees through length seven because observing a fourth stored item requires four arrivals and four successful services. No rule using only those observations can guarantee a correct choice between these worlds. Moreover the response matrix for i arrivals followed by j service requests has entries min(i,j). For i,j from 1 to n it factors as the lower triangular all-ones-below-diagonal matrix times its transpose, with unit diagonal. Its rank is n for every n. An exact fixed-dimensional linear realization over the rationals is therefore impossible for this law. The task has a simple algorithm with an unbounded backlog counter and a conditional. **Both evidence and execution language matter.**

## B. New requirement, frozen generators

Learn the robot and scheduler separately. Each step in a new problem permits two symbols. Return a single word maximizing the sum of final horizontal displacement and the optimal job payout induced by the word. There are no joint examples. For each mask the planner keeps the best prefix per pair of learned states. The objective, pair construction and generic maximization loop are supplied. No heading, job recurrence or action meaning enters the learner or [generic planner](plan.py). This is joint optimization using acquired capabilities, not induction of dynamic programming.

| Key used to merge prefixes | Optimal at 10 / 32 / 128 steps, each of 80 | Total lost score | Peak live entries |
|---|---|---:|---:|
| Both learned states | 80 / 80 / 80 | 0 | 16 |
| Navigation only | 60 / 36 / 2 | 393 | 4 |
| Scheduling only | 43 / 13 / 0 | 1,094 | 4 |
| Accumulated score only, retain global best | 15 / 2 / 0 | 3,001 | 1 |
| Handwritten joint optimizer | 80 / 80 / 80 | 0 | 8 |

All 240 learned witnesses were validated by replay. Every length-ten optimum was independently enumerated and checked against an optimizer over heading and whether the previous job was taken. All longer optima used that optimizer. The ablations still evaluate both components, changing only which state distinctions survive merging. Additive and searched models agree. The product explores at most 16 live entries per layer even when there are 2^128 candidate words. This bound concerns active entries, not witness copying or bit complexity. More simultaneous components could multiply the width. The reference can combine the adjacent-job choice directly with the outer optimization. It needs only eight entries. **Even a compact standalone capability can hide a cheaper joint decomposition.**

Median CPU per seed for 48 joint requests, excluding the unrelated scalar test batch:

| Method | Execution | Including both acquisitions and restore | Also charging post-fit equivalence checks |
|---|---:|---:|---:|
| Additive | 20.08 | 30.16 | 31.10 |
| Affine search | 20.40 | 109.60 | 110.54 |
| Supplied optimizer | 23.10 | 23.10 | 23.10 |

The supplied optimizer has free design and no separate learned-model audit. Independent witness scoring is a common external check. No sample-efficient adaptation claim follows from purchasing 6,560 component labels. The important positive is the acquired *decision boundary for merging histories*. The simpler learner matches it.

## C. Can acquired models improve a subsequent acquisition?

[Follow-up protocol](acquisition-protocol.md). This is a narrower question than discovering another algorithm. A new service hides two short independent prehistories, one for each learned objective. A probe resets to those histories and reports only the sum of changes in both scores. Identify its behavioral class in four replies. The learner knows the sum and reset contract. It receives no names for latent states. There are 16 distinct futures per seed, balanced for evaluation. A separate closure check uses the known recurrences.

| Method | Identified after one / two replies | Mean replies actually used | Median CPU for 16 cases with acquisition |
|---|---:|---:|---:|
| Direct table, adaptive, length ≤3 | 24 / 80 | 1.70 | 6.99 ms |
| Learned machines, same menu | 24 / 80 | 1.70 | 12.85 ms |
| Learned machines, adaptive, length ≤6 | 40 / 80 | 1.50 | 60.59 ms |
| Learned machines, fixed discriminating suite, length ≤6 | 40 / 80 | 1.50 | 24.86 ms |
| Random fixed probes, 20 panels per seed | 72 / 386 of 1,600 | 3.27 | 17.28 ms |

Random probes identified 921 of 1,600 after four replies. All other prespecified arms identified every case by two. The long menu selects five-symbol first probes. The adaptive implementation rescans it for each case, whereas the fixed suite pays once. Caching its decision tree could improve the adaptive implementation. These times do not prove an inherent advantage of fixed policies.

**Fairness check added after the result.** The short control leaves observations unused. All prefixes through three permit all four-symbol extensions. With this change the table still uses 1.70 replies. Then keep the shortest observed prefix for each distinct short response vector. All representatives are at most two symbols long. Their labels already include all five-symbol probes. This table identifies 80/80 with **1.50 replies and 8.41 ms**, matching the sample gain without executing a learned generator. For these menus no policy can beat the observed mean under a uniform prior. Even the best first question leaves at least half the cases in nonsingleton response groups for the reduced table, and they need a second question. The bound is menu-specific. The reduction assumes short equivalence remains valid, which the independent closure check confirms here. That assumption would have been unsafe for the queue.

The longer probes use 456 total symbols across 80 cases versus 340 for the original adaptive short table. A lower question count alone need not imply cheaper observation. The control's gain came from the same acquired distinction about equivalent histories. The apparent need to induce and execute a transition system disappeared for this particular information request.

## What the evidence warrants

The frozen usefulness test passed. The independent economic test failed. A common learner crossed several tasks and enabled a different use without joint demonstrations. The tasks all admit a shared sequence interface, the evidence supplied is dense and noiseless, and the analyst chose domains where compact control could plausibly exist. No claim of spontaneous interface discovery, long-term autonomy, universal abstraction, inductive certainty from samples or a uniquely Quark advantage follows.
