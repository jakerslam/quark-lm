# Quark Concept · Foundational autopsy for Cycle 88

Independent research at [10ba197](https://github.com/jakerslam/quark-lm/tree/10ba197), informed by [blind87](https://github.com/jakerslam/quark-lm/tree/0bbedcb/docs/blind87). The branch changes only this research directory. No production, Core or LLM changes.

**Checkpoint decision: retain the trusted knowledge lifecycle, change what the research program rewards, and defer a foundational rewrite.** I would end the current campaign with local transfer demonstrated and a distinct, compounding economic advantage unestablished. Make competent conventional reasoning the starting point for acquisition. Use the next cycle to test whether prior experience makes it cheaper to discover the *next useful distinction* under limited evidence.

### Read in depth

| Document | Purpose |
|---|---|
| [Historical and code autopsy](autopsy.md) | Original ambition, source paths, Cycles 79–87, six independent challenges, ranked explanations |
| [Literature and reuse guide](literature.md) | Ten primary sources, known failures, established algorithms and implementations |
| [Competing hypotheses and frozen design](protocol.md) | Predictions, controls, budgets and decision rule, committed at e804858 |
| [Experimental record](experiments.md) | Prototypes, costs, proofs, failures, limits and follow-up |
| [Second frozen design](acquisition-protocol.md) | Acquiring a hidden joint context, committed at 4e67df9 before that measurement |

## What I think we got wrong

**Interpretation.** A good record of a successful computation is evidence about the past. Its utility as an abstraction depends on which future computations it lets us avoid. Concept has strong machinery for the former and parts of the latter. The earliest questionable assumption is that recurring structure is itself a good unit to promote into future search. It may be a cheap operation a competent algorithm would already do. Conversely, two different histories may leave exactly the same remaining problem. Learning when to forget that difference can be much more valuable than retaining either history.

The original doctrine already distinguishes retained knowledge, applications and evidence. Keep that distinction. Add a test before making a learned object active: **what future choices, calculations or observations become unnecessary, under which assumptions, and for how long?** A successful answer may be a program, a relation between states, a smaller choice set, a conventional index, or a reason to refrain from acquiring anything.

### The shortest counterexample

Two nonadjacent-job schedules have the same best payout so far, 3. One consists of a single 3. The other is 3 followed by 1. Append another 3. The first schedule remains worth 3, the second becomes worth 6. The current answer omitted a distinction that matters. On the other hand, many different payout histories have exactly the same possible future improvements. A learned machine grouped them into four control states plus the running value using only short sequences and final scores.

### What the new experiments established

These are isolated first-principles prototypes with human-specified hypothesis families. They test alternatives to Concept. They are **not results from the production learner**.

| Question | Result | Limit |
|---|---|---|
| Can one method acquire executable generators from outcomes without traces? | An unchanged additive learner recovered navigation, job optimization and bounded inventory. A conventional linear model covered those plus pair counting and arithmetic. Independent checks established equivalence at every finite length under the specified laws. | All have a scalar sequence interface. The algorithms received dense noiseless evidence and a task handle. |
| Does the distinction change later computation? | The independently learned navigation and scheduling models jointly optimized **240/240** unseen constrained plans. Retaining only the best current score solved **17/240**. At length 128, exact merging needed at most 16 live entries among 2^128 possible words. | The generic maximization loop was supplied. A competent handwritten optimizer required only eight entries. Median total CPU per seed including learned setup and independent model checks was 31.10 ms versus 23.10 ms for the supplied optimizer. |
| Did broader representation search pay? | Searching over coefficients also discovered an integer calculator. On the three shared successes it took 236 ms versus 30 ms for fixed additive learning, median combined lifecycle per seed. | The linear control also recovered the calculator. No broad economic win. |
| Can the learned machines improve the next acquisition? | Identifying a new hidden joint context took 1.50 probes versus 1.70 for a short observation table. A stronger table using the shortest equivalent histories also reached **1.50**, at 8.41 ms versus 24.86 ms for a fixed suite generated with learned machines. | This is acquisition of an initial condition. The stronger control was added after the first comparison. No recursive algorithm induction was shown. |
| Does perfect finite fit justify confident reuse? | Three learners fit all 3,280 queue examples and every random length-eight test. All learned a three-place buffer. All failed every length-384 test. Four arrivals followed by four service attempts expose the error. | The evidence is insufficient and the true law needs memory outside the tested finite models. More elaborate routing cannot fix either. |

**The negative result that matters most.** The joint task shows a causal benefit from learned distinctions. A simple conventional algorithm finds precisely those distinctions, and a specialist can use an even better decomposition. Replacing proof fragments with a new population of state machines would repeat the original mistake. The improvement is specific to an operation the representation supports.

## What should survive?

### An architectural subtraction test

| Responsibility | Evidence or intervention | Decision for Cycle 88 |
|---|---|---|
| Proof and evidence authority, scope, contradiction, provenance, alternate support, dependencies | A flawless short fit gave a provably wrong queue. Individual certificates and empirical predictions answer different questions. | **Preserve.** Keep canonical sources separate from derived views. Do not authorize unseen uses from frequency or a model-fit flag. |
| Stored histories, macro lists and separate reflective patterns in the hot path | The new controllers execute a learned update with one indexed transition per input symbol. The strongest short probe planner needs only representative histories. Historical lookup matched every Cycle 85 trace. | **Subtract where redundant.** Choose a single executable view per measured use when adequate. Keep evidence or reconstruction information for audit and revision. These experiments did not test deletion of production records. |
| Per-step search through competing knowledge | Replaced inside each selected machine by a direct transition. One prediction step has no scan over stored histories. | **Restrict, with a boundary.** The study supplies the task handle. It does not solve external selection, fan-out across tasks or invalidation. Do not infer constant-time general activation. |
| Separate controller for each combination | One shared optimizer combined independently fitted components. Deleting either control coordinate cut exact plans to 98 or 56 of 240. | **Preserve the distinctions, share the operator.** The state product can grow multiplicatively. A joint optimizer should be allowed to find a smaller interface. |
| Special-purpose applicability and investment logic | Additive dominance is safe for a sum with the same feasible future. It is unsafe in general for target matching or sign-changing updates. | **Keep explicit requirements.** A cheap guard belongs to the operation's contract. Reuse existing budget and evidence mechanisms. Never require discovery after every success. |
| A universal learned representation or a neural layer | Finite control, linear state and a backlog counter have different boundaries. No continuous search problem was isolated here. | **Defer.** Standard numerical or learned proposals remain legitimate competitors under equal training costs. No new authority or second library is justified. |

### Smallest useful abstraction

**Proposal, not a production schema.** The logical claim to preserve is that, for a stated set of future requirements, two partial computations are interchangeable or one dominates the other. Pair that claim with an executable update or certified transformation, its scope, its evidence and a recovery path. An executor should be able to identify an invalid context and fall back. Some claims need exact proof, others can only propose. Existing Concept facilities already implement much of this boundary.

A shared interface can express ordinary knowledge, reasoning steps and claims about their utility. That does not make all three the same kind of truth. A theorem, a fast implementation and a prediction that using it will pay have different failure modes. Keep one source of authority and allow several replaceable execution methods. A proof-producing conventional solver is a valid component. A learned backend earns deployment by measured savings or expanded validated capability.

## A falsifiable replacement hypothesis

**Prior experience should lower the total cost of acquiring an adequate decision procedure for a new task, given a fixed initial vocabulary, observation contract, and outcome standard.** Count computation, external questions, erroneous commitments, maintenance and newly supplied task-specific code separately. Publish trade-offs by observation price. When one procedure is faster but needs more labels, neither dominates without a declared price. Compare with a conventional portfolio that may also learn, remember, compile, decline and reuse.

This is harder than demonstrating faster retrieval on a fixed library. It is scientifically meaningful even if the winning procedure is already known. The present work passes the frozen local usefulness test and fails the distinct economic test. It has not tested the replacement hypothesis across generations.

## The one next experiment I would fund

**Blind acquisition under hidden changes of memory requirement.** This is a proposed experiment, not a result.

1. An independent author commits sealed task generators and verification before either learner is tuned. Include systems where the current answer suffices, where a small hidden state matters, and where an additional counter is indispensable. Construct paired worlds agreeing on every initial observation but differing later. Vary the observable alphabet and the cost of a query. Include an unrelated second interface such as local grid edits so a string-specific learner cannot stand in for a general architecture.
2. Give both competitors the same typed primitives, reset and observation rights, examples, proof checker, conventional executors and query budget. Include an efficient conventional implementation of finite-state refinement, linear realization, a small guarded register program search, shortest representative lookup and a cost-aware portfolio selector. No authored feature, decomposition or domain label may be added midstream. If new code is needed, record that task as requiring specialization.
3. Run at least three unseen family transitions. Require the system to choose which experiment would distinguish the live alternatives, construct or revise a procedure and use it to solve a new decision problem. Freeze the generated procedure before the independent audit. Include genuinely indistinguishable cases under the budget where abstention is correct. A novel task solution cannot be credited for a privileged verification query.
4. Replay each transition with identical raw earlier examples and the acquired representations erased, with the learned observation policy erased separately, and with matched unrelated memories. Charge the original learning costs in all causal comparisons. Also run a fresh conventional competitor and a continual one. No hyperparameter choices on the sealed tests.
5. **Proposed pass condition to freeze before the study.** At matched exact coverage with no incorrect authoritative commitments, require at least 20% lower median cumulative cost than the strongest continual control at a predeclared query price, a paired interval excluding zero over independently authored task families, and a positive acquisition effect on each of three transitions that disappears with relevant memory removal. Report CPU and query counts separately, plus sensitivity to price and family order. If the only gain comes from improving a weak base solver, install the stronger solver. If a cheaper control reproduces the full effect, retain it and reject the claim of distinct compounding for that suite.

**Checkpoint recommendation.** Preserve the history and verifier. Stop treating a larger verified library, a renamed proof, fewer attempts, or a gain over weak native search as evidence of compounding. Prioritize the cost of learning what can safely be discarded, and the ability to seek evidence when the current representation cannot tell. Do not approve another general-purpose architectural layer on the strength of this study.

## Reproduction

Python 3.12.14 on Linux. Prototype files require only the standard library. From the repository root:

```bash
bash docs/foundations88/reproduce.sh
python -m pytest -q concept/tests/test_autoresearch_cycle{79,80,81,82,83,84,85,86,87}.py
```

The first command writes a fresh result directory and compares every non-timing field with the archived data. All 2,610 records matched on independent replay. The second command needs the repository test environment. 23 tests passed here, with one pytest deprecation warning from a dependency. This was a targeted regression run.

| Files | What they contain |
|---|---|
| [models.py](models.py), [domains.py](domains.py), [plan.py](plan.py), [run.py](run.py) | Learners, teacher laws, independent short checks, joint optimization and seeded runner |
| [raw.jsonl](raw.jsonl), [summary.txt](summary.txt), [summary.py](summary.py) | All timed fits and plans, models, witnesses and aggregates. Timing fields use ns. Prediction status in increasing length blocks of 128 uses 1 for exact, 0 for wrong, a dash for abstention and L for over-budget. Seeds regenerate inputs. |
| [certify.py](certify.py), [audit.jsonl](audit.jsonl) | Independent linear-span checks. For queue, equality is explicitly against capacity three. |
| [acquire.py](acquire.py), [questions.jsonl](questions.jsonl), [questions.py](questions.py), [questions.txt](questions.txt) | Query generation, hidden contexts, proposed probes and class counts |
| [frontier.py](frontier.py), [frontier.jsonl](frontier.jsonl) | Post-result stronger conventional controls |
| [reproduce.sh](reproduce.sh), [compare.py](compare.py) | Re-execution and comparison without overwriting original runs |
