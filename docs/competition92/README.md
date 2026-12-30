# Cycle 92 | Semantic competition

**Partial mitigation.** Two ordinary postings indexes and incremental minimum-cost planning isolated useful knowledge when unrelated storage grew. Increasing the number of truly viable routes restored a large search cost. The result supports H1 at fixed difficulty, H2 on this matrix and H3 for explicit known effects. H4 holds for intermediate state activation in a finite graph. H5 has narrow support from shortcut insertion only.

Square One replay recovered all 125 positive and 125 missing-context results with feedback. At depth 16 and 100,000 records full feedback took 543.280 ms versus 0.227 ms with membership supplied. See replay.txt. The current experiment replaces repeated unary implication scanning with planning on the positive unary sublanguage. Each stored rule has one precondition, one effect and an additive execution price. Indexes derive from these records. Primitive descriptors never count as executable rules.

## Competition and cost

Protocol and generator were committed before five fresh seed draws. Every competing source edge is executable, has a distinct effect and leads to a complete valid proof. Every branch reaches the same goal. We independently sum costs along every generated route to certify optimality, shuffle records and rename vertices before solving. Other library growth consists of disconnected unique implications. This controls storage separately from competition. Every competitive branch is goal-relevant, so relevant population and applicable population covary within the fan. Shared subgoals between alternative paths, confidence and general conjunctive dependencies were outside this design.

At depth four and ten alternatives, forward median CPU was 9 µs for 1,000, 10,000 and 100,000 stored rules. Oracle query cost was 2 µs, satisfying the 5× target narrowly with microsecond resolution. Index setup grew from 0.25 to 55.72 ms. This locality applies to repeated queries. Oracle excludes hidden-membership discovery and setup.

|Alternatives at 100,000 records|Forward µs|Reverse µs|Forward examinations per four-edge proof|Top eight optimal /5|
|---:|---:|---:|---:|---:|
|1|2|2|1|5|
|100|64|62|47|2|
|1,000|591|595|403|0|
|10,000|6727|6891|3274|0|

Forward and reverse each verified the optimum in 50/50 cases. At 100 alternatives, increasing depth from two through eight to 32 raised median forward CPU from 27 through 195 to 1254 µs. Direction alone conferred little benefit on these symmetric fans. Full scan ran only through 10,000 records. Top-eight examines every posting while sorting; its logged counter counts shortlisted entries only. In exact forward search each examined posting is activated for relaxation. Execution uses the selected path of D implications. Selection, state expansion and relaxation are timed together. Costs attached to rules are modeled prices, not CPU delays. Raw timings exclude independent proof scoring. Five timing repetitions except one for full scans.

## Dynamic activation, maintenance and uncertainty

Adding an available unit-cost shortcut then withdrawing it gave the predicted new and restored optimum in all 50 instances. At the largest fan median append and last-entry deletion each took 2 µs. Serialized forward/reverse postings occupied 2,119,173 bytes. This tests local append/pop, fresh computation and static indexes. Arbitrary deletion from a long posting, persistent proof invalidation, confidence changes and frequent mutation streams remain unmeasured. Cost per repeated query including setup is observed build time divided by query count plus observed search time. Cold builds scan the library.

Exploratory NetworkX bidirectional Dijkstra obtained the same independently calculated optimum and recovered after removal of the selected first edge in all 15 additional fans. At 10,000 alternatives its median was 11.256 ms on the competitive graph alone. Implementations and fixtures differ, so this is a correctness and feasibility control. In the conditional dispatch probe the observed context directly selects an action. At 10,000 contexts, static eight-context coverage was 0/320 and indexed access returned the registered action every time. This is table dispatch, and its self-check provides limited evidence about dynamic multi-step planning.

The production agenda triggers on newly established predicates. The watched engine activates a rare prerequisite and waits for missing premises. Both compute positive closure. In this experiment all first rules have the identical available premise. Watching it cannot rank their complete proof prices. The weighted forward agenda is ordinary Dijkstra. There is no independent Concept-specific gain. RETE joins and synthesis would add responsibilities absent from this unary workload.

The separate Genesis replay (epistemic.txt) exercised disputed and negative facts, unknown blockers, exceptions via forbidden context, and typed edge traversal. Its exact flag can survive a disputed premise and clash with an explicit negative consequent. Multiple positive route proofs remain alternatives after removal. Variable joins, revision of signed conclusions and general nonmonotone selection remain unsupported. The competition result covers deterministic positive implications only.

## Decision

Preserve executable prerequisite/effect records, derived forward and reverse postings, and a cost-aware agenda with independently checkable proofs. This isolates small neighborhoods when few alternatives matter. With thousands of applicable routes, deciding which valid proof is cheapest requires reasoning beyond membership lookup. A previously unseen cheap continuation can overturn a locally attractive choice. These measurements establish a bottleneck for the evaluated planners; a lower bound for all workloads or algorithms would require further argument. Repeated identical goals could justify maintaining shortest paths, shifting expenditure into updates. The experiment establishes no architecture-specific advantage or general intellectual accumulation return.

## Reproduction

Use Python 3 and NetworkX 3.6.1 for the optional bidirectional control. From this directory run python3 trial.py > raw.jsonl, python3 summary.py and python3 extra.py. Raw JSON includes all seeds, minimum prices, examined and activated edges, reached states, CPU/wall repetitions, serialized bytes and edit costs. The Square One replay uses its original generator and seeds in a temporary directory. Original artifacts remain on the parent commit.
