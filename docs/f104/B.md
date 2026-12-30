# 104B · What opens a door?

**Verified map constraints delivered most of the selection gain.** The identical classification without geometric distance reproduced every eligible set. Multiple investigative slots were generally more expensive than one good preference on these small graphs.

## Separating traversal and execution

[Isolated probe](extra.py) and [results](extra.txt). With the same 100,000 header transitions, median of five passes was 7.32 ms for navigation, 9.80 for navigation and inspecting the first operator, 11.54 for executing every hundredth body and 54.05 for executing all bodies. This is a hot deterministic walk with repeated states. Payloads are ten-step programs acting on all sixteen inputs. Python vectorized byte translation is used. Deferral is valid only for visits that do not require the result. The conventional graph is the same lazy implementation.

## A map derived from an executable suffix

[Source](doors.py) · [Summary](B.txt) · [Actual answer sets and counters](traces.jsonl). A catalog contains distinct sequences of ten Cycle 98 primitives. Goal g is known on the full domain. Both program i and suffix b are unknown. For each of eight possible last operations, pull the goal back through its inverse. Retain program i if its outputs agree with that intermediate requirement at chosen coordinates. Then execute the whole proposed composition and verify every output. Enumerate every valid explanation. The test is necessary because the suffix is bijective. Noninjective extensions would need all predecessors.

In a sample of up to 256 catalog programs greedily add the coordinate minimizing the sum of squared signature-bin sizes. This is conventional partition selection. The learner chooses test inputs, the investigator supplies the decomposition, finite grammar, sample rule and access to the complete target. Uncertainty in the selectivity estimate only affects choice of tests. Every catalog assignment is exact. A signature names a region with an append-only local ordinal. The outgoing list indexes coordinates from a common origin. A movable view sorts within each region and repairs all references. Shuffling randomly permutes the same set of occupied tuples, preserving edge order, payload IDs, credentials and posting membership. No-proof retains coordinates and removes access to the semantic filter. Post and region deliberately implement identical nongeometric controls. The initial pilot used different address shapes under shuffling. That confound is preserved in pilot.py and pilot.jsonl. All arm-level proposal, visit and solution counts agree after repair.

|10,000 programs, 16 goals|Records visited|Full executions|Query ms|Lifecycle ms|Snapshot B|
|---|---:|---:|---:|---:|---:|
|Eager|1,280,000|1,280,000|696.66|707.26|130,110|
|Lazy scalar prefix checks|1,280,000|5,314|453.80|464.18|130,110|
|Header scan|1,280,000|5,314|79.20|97.93|180,139|
|Grid without filter|1,280,000|1,280,000|839.83|866.48|292,065|
|Learned grid|5,491|5,491|4.11|31.72|292,065|
|Shuffled coordinates|5,491|5,491|5.27|36.97|292,065|
|Movable view|5,491|5,491|3.18|36.75|322,065|
|Learned postings|5,491|5,491|3.28|26.52|162,025|
|Natural first two inputs|5,314|5,314|2.94|22.42|162,025|
|Memoized whole behavior|32.5|32.5|0.11|25.25|351,284|

Exact query timings are in B.txt. Medians of four streams. Fractional entries come from even sample counts. Lifecycle includes shared program generation, feature selection, building, resolving, execution, verification and one serialization. Query includes map preparation. The header and lazy arms use natural tests. Lazy accesses all bodies, including about 1.36 million scalar tests. The learned score costs about 3.29 ms for the grid. A conjunction of separate postings produced the same answers but consulted about 77,797 smallest-list entries before candidate checks. One additional traced run peaked at 2.73 MB grid, 1.68 MB posting and 5.25 MB full memo including setup. Snapshot sizes exclude transient evidence and test generation.

Increasing learned signature width from one to four dropped median executions from 80,669 to 72. Total cost reached its best measured learned-posting value at width three, 26.24 ms. This does not beat natural order at width two. The main grid spends extra work resolving an address already identified by a semantic key. It does not use Euclidean distance to determine eligibility. C tests actual displacement use.

At 100,000 points four goals gave 14,172 grid and posting candidates, 272 versus 219 ms total. The largest stress panel ran conventional postings and full memo at one million, four goals and eight suffixes. Learned postings checked 119,519 candidates for 927 valid answers. Full memo verified just 927. Natural two-test indexing cost 2.43 s total versus 2.65 learned and 3.11 full memo. Only 364,541 distinct behaviors existed before suffixes. The largest alias class had 962 members. These are measured finite catalogs, not a solution to arbitrary exponential grammar growth.

## Evolving the map

[Dynamic experiment](dynamic.py) tracks all 8,000 program/suffix possibilities for 1,000 points. On each query add one observed coordinate, intersect exact postings and retain all alternatives. The first fixed-order trace narrowed to 534, 36, 18 and 14, then one at observation 13. Certification still required 16. Contradiction ends the query at an empty set. All three policies returned identical final sets.

Adaptive rescoring shortened present-case singleton time from 6.71 to 5.46 probes on average within the median stream, charging 16 for unresolved aliases. It paid 255 ms in selection alone versus 0.07 ms for fixed order. The absent control modified the last coordinate, confounding observed probe savings. Moving the corrupted coordinate randomly gave 227.5 adaptive versus 225.5 fixed probes per stream and 284 versus 33 ms total. This diagnostic explicitly materializes possibilities. It gives no acquisition or scalability credit. [Initial traces](maps.jsonl) · [shifted](maps-shift.jsonl) · [summary](more.txt).

## Threads

[Source](threads.py) · [Recovery traces](paths.jsonl). A thread holds an explicit continuation stack, current vertex, register and a trail of relative hops and operation IDs. One shared visited set keys on vertex and register within the current objective. Terminal replay verifies the path from the original input. A cycle with a new register may remain useful. A source cursor defers branches without preallocating a thread for each. The ordered root list still exists. Active stacks yield after one attempted edge. There is no hardware parallelism. The cap counts simultaneous lanes, not the number of stack records. Fuel is 2,048 trials per problem.

Each of eight seeds supplies 32 goals, including four impossible ones, a target change, cycles, dead ends, merged corridors, multiple explanations and rare valid branches at root positions 9 and 37. Exact reachability is independently checked before timing. A global root winner count or a sparse preference conditioned on terminal vertex and initial register can change order only. The static top-k root truncation called beam is a deliberately incomplete beam at the first level. Best-first is a separate unbounded-priority-frontier comparator using the same fuel.

|Active limit|1|2|4|8|16|32|
|---|---:|---:|---:|---:|---:|---:|
|Fixed attempts|10,550|10,890|11,564|12,705|14,432|16,040|
|Context attempts|7,065|7,744|9,104|10,933|13,605|15,820|
|Local count attempts|4,933|5,745|7,230|9,606|13,350|15,793|
|Peak pending records, local count|10|18|28|44|60|91|
|Solved by truncated root beam of 28|4|4|4|4|18|18|

All nontruncating methods solved all reachable tasks. Single-lane weighting took 7.06 ms including learning, scheduling, telemetry and replay, versus 14.58 fixed. Best-first used 4,351 attempts and 8.24 ms with 186 pending records. Local weighting at 32 lanes generated 5,790 duplicate arrivals and retained up to 378 visited states at the median. The slot cap did not bound memory. Trails are for replay and backtracking, not computational inverses. There is no automatic inverse navigation, learned stop rule or persistent branch exclusion across changed goals.

**Subtraction.** Keep lazy access, smallest valid posting, ordinary map intersection, one resumable cursor, scoped visited state and a cheap preferred successor. Treat additional lanes as a latency experiment with measured hardware parallelism. Avoid complete rescoring unless probes are expensive enough to repay it.
