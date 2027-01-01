# Independent review of Foundations 125

I found no incorrect definitive result on the two withheld structures. A fixed scheduler often found a slower or more resource-intensive witness. The distinction between feasibility and optimization held under the tested caps. The evidence supports online procedure ordering in a narrow setting. It does not establish transfer of physical or semantic knowledge.

## Independence and checks

I withheld [24 fresh seeds](reviewer-seeds.json) and [two structures with expected outcomes](reviewer-challenges.json) until the implementation lock at `07dd639`. I sent the SHA-256 digests before disclosure. The checker verifies both digests. The implementation author described the canonical families, arm interface, local history and objective contracts. I constructed the actual structures, constraints, expected outcomes and workload edits separately. This is same-workspace AI review. The hypotheses and numerical workloads were frozen before the replay adapter was written.

[reviewer.py](reviewer.py) enumerates simple paths for the nonnegative-cost graph. Removing cycles cannot hurt either cost or clearance. For the separate planning problem it explicitly expands all waiting times and closes zero-duration actions within each time layer. The witness checker independently verifies transitions, elapsed time, resource and state bounds and terminal goals. The reference solver covers the stated fixtures, including the controlled changes, and is not intended as a general planner.

The route includes a zero-cost cycle, an over-budget connection, a width bottleneck and a merge that requires preserving a slower low-energy path. The plan includes competing same-state arrivals with different fuel, a zero-time loop and a narrow action window. These are distinct from the primary generator's linear corridors.

| Base problem | Fixed first witness | Verified global optimum |
|---|---|---|
| Route | 9 s, 3 J | 6 s, 5 J |
| Plan | 9 s | 5 s |

An additional 6 s route consumes 7 J. The exact solver correctly preferred the 5 J tie. I replayed all 24 arm orders across six route and five planning conditions under both contracts. Of the 144 successful early terminations, 16 routes and 28 plans were suboptimal. All 144 exact successes matched the reference. Both contracts reported infeasibility for the remaining 120 orderings each. This gives 528 checks across 11 problem instances. Every result was identical after JSON restoration of the canonical library.

## Termination and revision

- Zero attempts and zero calls for the decomposed search exhausted as expected. One failed arm could not prove infeasibility while alternatives remained. A zero inner expansion limit exhausted both planning contracts.
- A provisional solution retained a feasible status if an unresolved shortcut might improve it. The exact contract calls the full canonical solver. It does not establish adaptive optimization from early success.
- In an extra checkpoint test the fastest prefix consumed 6 J, leaving too little for a 3 J suffix under an 8 J cap. A slower prefix used 2 J. One and two calls exhausted. A third call to the unrestricted solver recovered the 6 s, 5 J route. This is a real limitation of caching one prefix per checkpoint.
- A separately exercised DC request raised inconsistency when a 7 Ω reading was added to 18 V and 3 A. The preexisting canonical consistency calculation provides that behavior. The route and planning scheduler does not implement a general contradiction check.
- In 3,696 forward-and-reverse condition checks across seven policies and 24 seeds, restart exhausted on eight solvable requests and could not certify the negative cases. All non-restart strategies met the expected outcomes. Restored policies produced identical decisions and serialized successor states. The [initial checker run](reviewer-first.txt) stopped because it compared Python tuple-valued history entries to JSON-restored lists. I corrected the checker to compare the portable state including the random generator and to verify actual replay behavior. No experimental implementation or held-out case changed. See [completed output](reviewer.txt).

## Limits of the primary experiment

1. The four-arm generator has overlapping successful pairs. In the ordinary nonrandom shifts the winning sets are {1, 2} and {2, 3}. Arm 2 survives every such shift. This cannot force a stable preference for that arm to become obsolete. The separate disjoint-set diagnostic is important and must be labeled exploratory.
2. The visible terminal energy requirement in failed route corridors exceeds the entire budget. Likewise the planning stock threshold exceeds initial stock, which only decreases. An ordinary bound can often reject a losing path without adaptive history. The post-lock bound control tests exactly this effect. These tasks measure ordering of researcher-defined partitions. They provide weaker evidence for local stochastic reasoning within a plan.
3. The aligned transfer experiment retains both the arm identity vocabulary and favorable positions. Its reversed counterpart rotates the labels. A transferred policy also carries the training RNG state. Any transfer result combines reuse of labels, statistics and a different exploration sequence. The same seed alone does not isolate the causal effect of the learned statistics.
4. The cost proxy debits prefix setup to the first attempted arm even when later arms reuse the prefix. It measures calls, submitted rows and successful witness lengths. It omits several internal costs including planner expansions. It is an ordering signal rather than a measurement of intrinsic procedure cost. The unchanged exact engines have different capabilities and no interruptible per-expansion cap for routes.
5. CPU comparisons should preserve equal coverage and objective guarantees. The full-graph comparator gets a stronger solution and can avoid validating arm metadata. Stream rows record elapsed physical time and summary statistics but generally omit the path itself. The independent archive replay therefore checks achievable times and scheduler decisions. It cannot reconstruct the original in-memory witness identities.

## Archive recomputation

The [second checker](reviewer-recompute.py) imports neither the experiment nor the planner. It reconstructs the policy choices, exploration decisions, work updates and success conditions directly from the controlled generator specification and seeds. It compares the logged status, physical duration, attempt count, canonical calls and submitted row count. It independently sums the billed CPU and wall phases. It cannot remeasure the experiment's original clocks. Paired seed calculations use the recorded phase times.

All 472,320 checked result rows matched. These comprise 466,944 ordinary stream requests, 2,304 scaling requests and 3,072 warm or cold transfer evaluations, with repeated requests under multiple policies. In each family the restart arm verified 24,440 of 24,576 ordinary stream requests. Every other tested policy verified 24,576. Median paired CPU savings of cost-sensitive ordering versus last success were negative in every one of the 16 ordinary family-by-regime groups. This contradicts the proposed distinctive economic advantage under these conditions. See [recomputed results](reviewer-recompute.txt).

I also reran the existing Foundations 124 regression script and the repaired challenge replay, including the 940 historical checks, 288 Cycle 122 cases, 178 Cycle 123 cases, 1,024 inverse probes and the previous contradiction and revision controls. No discrepancy was observed.

From `docs/f125`, with Python assertions enabled, run

```sh
python -B reviewer.py | diff -u reviewer.txt -
python -B reviewer-recompute.py confirmatory.jsonl.gz | diff -u reviewer-recompute.txt -
```
