# When does acquired knowledge help Concept search?

**Decision — keep the selector experimental.** Recent successful programs improved coverage when problems repeated familiar structures. They did not establish a general advantage on unfamiliar structures. The strongest evidence concerns search order. No experiment here shows an independent advantage from executing the acquired unary library.

This is a benchmark experiment on Cycle 64 (f6c7082), outside the LLM and production reasoning path. The benchmark controls the search and supplies two predicate schemas. Neither ordinary autonomous discovery of these schemas nor a change to resolve() is claimed.

## Controls

I reproduced the original 41/70 primitive and 33/70 all-composite scores. Removing whole-path converse duplicates gave 42 and 37. Trying only paths using every available relation raised the primitive baseline to **45/70**. This assumes every role matters, as it does in the generator. The original hindsight score of 46 concerns a different set of schedules and does not bound these experiments.

Each arm can try 128 candidates and spend 2,048 uncached algebra operations including verification in the new experiments. The first fit to 12 examples gets eight validation cases. A validated answer is saved, restored, checked on 16 independent larger graphs and revoked in a fork. A solve requires passing the entire audit. A training conflict per seed is included in costs and excluded from coverage. Every arm rejected every conflict. Search sees opaque names and labeled graphs. The generator alone knows the target word. The two schemas test transitivity and symmetry, both invariant under whole-path converse.

## Offline experiments

| Test | Converse primitives | All roles | All helpers | Learned order | Same order from primitive training |
|---|---:|---:|---:|---:|---:|
| Historical / 70 | 42 | 45 | 37 | 52 | 52 |
| Recurring / 280 | 174 | 185 | 154 | 211 | 211 |
| Unfamiliar / 280 | 52 | 62 | 17 | 52 | 52 |

The first [protocol](protocol.md) learned a frequency order from eight separate seeds. Removing helper dependencies and inlining the proposed words also reproduced these scores. On recurring families the integrated arm saved about 172 ms of query time against all-role primitives. Its measured training stages alone cost 1.42 s, before per-seed bank setup. Against unfamiliar structures it lost ten solves. The historical rerun is diagnostic because the families were already known.

The [second experiment](second.md) used separate test seeds. A router learned from validation credit and operator costs using arity and positive-example graph density. It solved 199/280 recurring and 70/280 unfamiliar problems. A global order followed by all-role primitives reached 211 and 71. All-role primitives alone reached 181 and 72. Fitting and calibration took 6.81 s. Density did not justify the additional machinery.

## Online experiment

The [online policy](online.md) starts empty and uses only the arity of the current query to retrieve recommendations. For each arity it remembers the last 32 outcomes, including failures. After two validated hits, a predicate and path can move forward in both role assignments. At most ten candidates move ahead of the all-role primitive stream. Remaining candidates retain their relative order, with duplicates skipped. Every proposal is evaluated again. The within-window control restricts promotion to candidates already in the first 128. Each arm has an independent history and a cached primitive schedule.

| Stream | Schedule | Solved | Gains / losses vs primitives | Audit errors | Operations | Median ms |
|---|---|---:|---:|---:|---:|---:|
| fresh | All-role primitives | 170/280 | 0 / 0 | 6 | 134,102 | 1,572 |
| fresh | Within window | 184/280 | 17 / 3 | 5 | 124,396 | 1,581 |
| fresh | Replay | 192/280 | 26 / 4 | 5 | 123,321 | 1,853 |
| novel | All-role primitives | 73/280 | 0 / 0 | 7 | 236,807 | 2,914 |
| novel | Within window | 73/280 | 0 / 0 | 7 | 236,203 | 2,933 |
| novel | Replay | 73/280 | 0 / 0 | 7 | 236,226 | 3,022 |
| mixed | All-role primitives | 243/560 | 0 / 0 | 13 | 370,909 | 6,003 |
| mixed | Within window | 255/560 | 15 / 3 | 12 | 365,778 | 5,630 |
| mixed | Replay | 257/560 | 17 / 3 | 12 | 366,512 | 5,006 |

On recurring problems, replay gained 26 solves and lost four. Reordering the same primitive window accounted for 14 of the net 22 additional solves in aggregate. Independent histories mean the remaining eight cannot be attributed to eight particular out-of-window calls. Replay cut algebra operations by 8.0% but took longer at the median. These process timings include proposal construction, history updates, execution, validation, persistence, audit and revocation. They exclude fixture generation. Three cold passes rotated arm order and reproduced every non-timing field. Shared machine timing varied, so the data do not establish a wall-clock saving.

**The clearest failure is selection.** Replay promoted paths on 263 recurring problems and solved 161 during the promoted prefix. On unfamiliar problems it promoted paths 128 times and solved zero during that prefix. The primitive continuation recovered exactly the baseline solve set. Arity and recent frequency detect recurrence only weakly. A first training fit can still stop the search before a better primitive answer.

Each unfamiliar batch uses 14 distinct two-role words of lengths 3–5, excluding original and first-stage learned shapes under role exchange and converse. Words may recur across seeds. Recurring batches include unary problems, so the regimes also differ in arity. Mixed alternates five-seed blocks of these same samples. It is a drift check and adds no independent evidence. Sequential outcomes share history. No independent-trial significance claim is intended.

An initial run treated an audit timeout as a failed validation. The final run records validation before the audit via an optional benchmark callback. Seed 65415, task 8 exhausted the budget during audit for all three arms. This counts as unsolved and separately as incomplete, outside the audit-error column. The correction changed replay history without changing coverage. In the first offline study the only timeout was during search. Audit errors are validation successes that subsequently failed held examples. Finite validation remains fallible.

## Recommendation

Keep primitive reasoning as the default. The next test should require a proposed path to predict the current training labels better per unit of work than competing primitive prefixes, charging both probes against the same limits and sharing their cached evaluations. Include irrelevant input roles, separate unseen shapes across the entire stream, and compare to primitives given exactly the same probes. Require net gains on unfamiliar structures, including total time and audit failures, before integrating a selector.

## Reproduction

Run from the repository root. The first two files include offline setup measurements in their headers. Costs in the summary are per evaluation suite and exclude those separately listed costs. Each online pass starts cold. The relevance_report command regenerates the [paired summary](summary.json) from the checked-in logs without rerunning the experiments.

```sh
python -m concept.benchmarks.cycle64.relevance > docs/relevance64/trials.jsonl
python -m concept.benchmarks.cycle64.conditional > docs/relevance64/conditional.jsonl
python -m concept.benchmarks.cycle64.online > docs/relevance64/online.jsonl
python -m concept.benchmarks.cycle64.relevance_report > docs/relevance64/summary.json
python -m pytest -q concept/tests
```
