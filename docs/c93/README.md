# Cycle 93 | Does a connection earn its activation cost?

**Partial.** Experience predicted economical routes under stable context and helped after reversal. A four-entry conventional memory achieved cheaper exact reasoning. Dense ranking failed the primary examination target.

## Historical autopsy

At 10ba197, concept/connectivity/edges.py separates TypedEdge semantic confidence, usage and lifecycle. SparseGraph gates trainable transmission by an activation logit, can mark low-strength edges pruned, and can reactivate them. Genesis II (5ede3aa) introduced sparse connectivity. Genesis III (20aeaf4) conditioned gates on queries and compared loop/vectorized execution. III.1 (bcd1fa3) investigated genuine sparse execution. The archived connectivity tournament reported MSE 0.73743 for static semantic connectivity and 0.73659 for trainable semantic connectivity on six edges, versus 1.96299 for static random. This supports the supplied wiring on that prediction task. It gives little evidence for online credit assignment on verified proofs. These files survived to the production reference. Later selection work includes selective synthesis, acquired procedures and deterministic predicate indexes. The record gives no basis to infer abandonment. Cycle 89 found additional evaluation cache maintenance could cost more than replay saved. Cycle 90's conventional extrapolator matched acquired inquiry. Square One and Cycle 92 showed indexed activation can isolate neighborhoods while viable competition raises optimality costs.

## Frozen tournament

Eight entropy seeds after protocol and source lock. Each arm saw 160 episodes per width. Stable goal/context pairs were followed by shuffled identities with shared role labels, contextual reversal, a new optimal role in half the contexts, then independent random winners. All eligible routes require the shared input, two branches and a conjunctive join. Execution costs are exposed on evaluation. A public lower bound of six permits exact stopping. Each episode has exactly one minimum. An exhaustive independent price calculation verifies selected witnesses. All 35,840 exact proofs attained the minimum. All 35,840 bounded witnesses were valid. Bounded search tried up to four and had no optimality guarantee above six.

Contextual plasticity updates only evaluated roles by half the difference between the observed terminal reward and current score. Reward is +1 for attaining the bound and −1 for a verified higher price. Inefficient paths remain valid. The alternatives were global and goal tables, local reward, uniform participation, positive-only credit, fixed random exploration, shifted roles, identity-specific learning, neutral ordering, context-wise last winner and conventional sample mean reward. Literal cache uses task identity. Exact fallback continues to the remaining branches. A global shortcut to optimum exists here because the generator guarantees the bound is tight. A* with the same bound amounts to branch-and-bound ordering in this symmetric one-decision fragment. No multistep TD learner or neural controller was needed.

## Outcomes

At 128 roles the context arm evaluated 1.0 route per transfer request, versus 64.6 neutral, 7.8 global, 48.2 local credit and 64.6 literal cache. However it inspected 128 weights before evaluating the selected route. Ranking plus evaluations averaged 129 versus 64.6 neutral. Common construction of the role posting scans every route as well and is charged in CPU. Thus the 50% examination reduction failed. The terminal reward helps choose upstream branches, but this test learns one role per complete path. It cannot distinguish true edge-level temporal credit from remembering a productive subpath. The role vocabulary and context key are supplied. Transfer establishes reuse across reordered instances, not autonomous discovery of an abstract pattern.

During the final eight reversal episodes median evaluations were 1 contextual, 4 global and 55.44 neutral. The last-winner control also reached 1. During insertion the contextual method averaged 2.5, positive-only 10.4 and neutral 100.8. In the random phase context used 70 evaluations versus neutral 69. No uncertainty detector was demonstrated. Additional 10% random exploration did not improve the stable transfer metric. In bounded mode, contextual ordering found the optimum on 224/1280 episodes at width 128 versus 45 neutral and 161 last-winner. Bounded feedback frequently misses the optimum before exhaustion.

|128-role arm|Median cumulative priced ms|Final policy bytes|
|---|---:|---:|
|Neutral|13.033|18|
|Global|8.662|2342|
|Contextual EMA|12.064|10882|
|Conventional context sample mean|12.190|see raw|
|Contextual last winner|4.782|52|

Price is process CPU plus 1 µs per evaluated route. Per-episode CPU includes posting setup, ordering, evaluation, proof replay, learning and serialization. Shared fixture generation and external audit excluded. Raw rows also provide CPU directly. Rewards price reasoning discovery, not the sum of simulated execution prices across failed alternatives. Context saved median 6.49% vs neutral at width 128 (paired bootstrap 95% interval 5.21–8.04%), reached sustained cumulative break-even by episodes 9–19 across seeds, and cost 157% more than last-winner (149–169% more). At width 16 the savings vs neutral interval crossed zero; six seeds ended without sustained break-even. No width achieved break-even against last-winner. Timings include Python's per-episode serialization, a deliberately expensive persistence schedule. Only the two widths were measured. The 20% distinctive advantage criterion failed.

## Verdict and subtraction

H1 supported for expensive evaluations, failed for all inspections. H2 supported for path quality; global costs less overall. H3 partial for downstream rewards, unresolved for separate contributors and equivalent alternatives. H4 partial for reusable supplied roles. H5 supported on reversal and insertion; random contexts provide no advantage. H6 depends on width, observation price and comparator. H7 failed. A/B partial, C positive at width 128 against neutral only among the primary neutral comparisons, D failed. Retain a verified bound, an exact fallback and a context-wise last successful role for this fragment. Confidence and proof stay with executable knowledge. Mutable priorities need no authority over truth.

## Limits and reproduction

This narrow test has one shared prerequisite topology, deterministic costs and independent branches. It does not measure arbitrary structural transfer, learned abstractions, stochastic execution, forgetting across extended absences, equivalent optimal paths, large sparse libraries or long dependency chains. Identity is normalized to supplied roles. Insertions rebuild the episode posting. No persistent graph-repair benchmark. The ablations train separate policies; randomized end-state weights, raw-history reconstruction and deletions of individual highly reinforced edges were not confirmatory arms. Every optimal route here is uniquely necessary for minimum price by construction; alternatives remain sufficient for valid proofs. Biologically inspired pruning has no evidenced role on this workload.

From docs/c93 use Python 3.13. Run python3 run.py in a disposable copy, then python3 audit.py and python3 summarize.py. Frozen seed list, raw.gz, results.txt and audit.txt accompany the scripts. Raw row order is phase, episode, width, ranking inspections, evaluations, obtained price, reference price, CPU ns, serialized bytes, posting ns, ordering ns, evaluation ns, verification ns, update and serialization ns, selected role. Paired bootstrap uses 5000 draws. Scope is an isolated research adapter to the preceding activation benchmark.
