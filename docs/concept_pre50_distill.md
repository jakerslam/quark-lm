# Before Cycle 50 — extracting useful primitives

Exploratory probe on da53cfd. Run `python3 -m concept.benchmarks.pre50_distill` from the repository root. [Source](../concept/benchmarks/pre50_distill.py) · [Measurements](concept_pre50_distill.json)

## Structural bootstrap

Four isolated empty learners synthesized x²+2x, x²−2x, (x+1)² and x²−1 from five observations each. The experiment mined proper subtrees from verified solutions, descending through addition and subtraction. It inverted each parent observation using the computed sibling value and checked the child's output on two held rows. Exact recurring syntax across distinct parents produced doubling (three) and squaring (four). Neither was a task label. Mining took 0.21 ms after 6.30 ms of initial solving. These residuals depend on sibling correctness. They certify consistency with the accepted decomposition and cannot independently establish an intermediate's intended meaning. The fixture has pure arithmetic and no repeated variable scopes. Production extraction needs typed scoped identities and dependency checks.

This gets started from easy nearby successes. For cold problems with no complete solution, test retaining bounded partial expressions from ordinary failed searches, joining complementary outputs and promoting only after independent whole-program verification. Charge failed attempts. Compare with identical partial-expression budgets and no reuse. This remains untested.

## Utility and distillation

Identical Cycle 49 scheduler options, 400 candidates and 100000 charged operations per query. Four shuffled rounds (seed 50), no warmup removal. Times sum per-query medians including index creation and verification. Bytes measure one serialized active learner before downstream acquisition. Each arm verified seven of eight and failed 1/(x+2).

| Active knowledge | Candidates evaluated | Charged operations | ms | Bytes |
|---|---:|---:|---:|---:|
| Empty |732|19270|59.07|334|
| Four parents |601|13907|53.97|2483|
| Parents and both parts |624|26993|69.28|3412|
| Both parts |584|26801|64.05|1474|
| Doubling |793|38662|85.14|978|
| Squaring |544|12415|43.10|978|

After inspecting the initial results we added three disjoint calibration problems x²+x, x²+1, x²−x. This is a post hoc, square-heavy workload. Among four primitive subsets, minimizing failures then operations selected squaring (65 versus 275 both, 485 empty, 875 doubling). Exhaustive calibration took 8.93 ms. Mining and selection together consume most of the 10.87 ms suite saving over parents. With originals retained, 2483 + 978 = 3461 bytes before linkage and audit metadata. Active reduction does not establish total compression. Dropping parents from activation can lose direct access to their meanings. Never delete them on this evidence.

In a separate replay each arm solved and promoted x³+x and executed it on (x³+x)² with fresh inputs. Both searches together cost 1627 operations with parents, 1151 with squaring, 3052 with both parts. Median elapsed including promotion was 8.56, 5.56 and 9.75 ms respectively. Every arm succeeded. This tests acquisition cost under different prior knowledge, without ablating the intermediate promotion. No new reachability or long-run acceleration established.

## Next decisive test

Freeze mixed streams including linear, nonlinear, rational and unrelated goals before selecting any components. Compare full memory, pruning alone, extracted components, and a reversible shared graph with goal-conditioned activation. Keep semantic roots and evidence, encode repeated subtrees once, and validate restored outputs and failure behavior. Use occasional matched replay with and without a component including descendants, measuring lost solutions first, then downstream acquisition and reasoning time net of mining, probes, indexing and restoration. Include pairs of components because utility depends on neighbors. Reserve untouched future blocks for decisions already frozen. Track new structures discovered, old capabilities retained and complete archive bytes at each generation. Avoid exhaustive subset search at scale.
