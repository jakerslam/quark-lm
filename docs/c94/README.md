# Cycle 94 · Computational expressiveness

[Preregistered semantics and verdicts](protocol.md) at f77e518. Parent [Cycle 93](../c93/README.md) retains Genesis sources. The [Square One report](../square/README.md) at 9af979e identified a missing feedback path. We execute both pinned trees from Git archives. The production links below deliberately point outside this research checkout.

| System | Highest supported verdict | Reason |
|---|---|---|
| Genesis acd98ad5 | **A · limited symbolic computation** | One pass tests arbitrary finite clauses. With complete Boolean inputs these can express truth tables, but derived results do not automatically feed further rules. |
| Production 10ba197 | **B · compositional computation** | Functionally complete Boolean expressions, checked calls and finite rule closure. The general state replacement loop used here requires additional execution semantics. |
| Synchronous finite registers plus feedback | **C · general bounded computation** | Repeated evaluation commits a vector of computed bits, with computed termination. |
| Circuit controller plus unbounded tape and feedback | **D · conditional computational universality** | The construction below simulates every deterministic binary tape machine. The tape contract supplies essential power. |

I require a represented general transition running until a computed condition for C. A specialized engine iterating to a finite closure alone does not establish this. E remains unproved. The upper bounds below concern the specified fragments. They do not prove impossibility for every conceivable composition of repository services.

## 1–2. Native operations and composition

| Component | Genesis | Production | Host contribution |
|---|---|---|---|
| Descriptor and data | 54 default primitive descriptors, signed property sets, entities, typed edges | Also immutable expression trees, parameters and library entries | IDs, records and lookup. A descriptor has no implicit evaluation rule. |
| Rules | Required properties must be present, forbidden and exceptional ones absent. Emit a consequence record. | Indexed rules can react to new consequences. | Snapshot evaluation or agenda dispatch. No general assignment instruction in either contract. |
| Boolean | Presence clauses on one subject and context | Boolean, VAR, AND, OR, NOT and CALL nest and return bits | Primitive evaluation, lexical argument binding and dependency checks |
| Sets, graph and relations | Set intersection, union and difference on extensions, directed reachability via BFS | Finite binary relations, converse, composition and intersection return relations. Inclusion returns a truth value. | Dedicated set operations, joins and graph search. A predicate result cannot simply occupy a relation slot. |
| State, memory and feedback | Persistent registry and derived cache. Repetition with changed context requires caller action. | Facts and agenda evolve, library and ledger persist, logical calls have local bindings | The external register and tape machines below add a current configuration and a clock. |
| Condition and iteration | Guards select applicable clauses | Guards, eager value selection, bounded dependency evaluation and data-dependent saturation | Host procedures also implement arithmetic, graph traversal and proof search. Their internal loops are specific to those procedures. |

Sources include [Genesis registry](../../concept/ontology/registry.py), [logic](../../concept/operators/logic.py) and [sets](../../concept/operators/sets.py). Genesis III added rule slots, III.1 exposed DNF, Nano introduced persistent rules and Cycle 5 added indexed chaining. Production [indexed_engine](https://github.com/jakerslam/quark-lm/blob/10ba197/concept/architecture/indexed_engine.py#L149) consumes an agenda. [run_expression](https://github.com/jakerslam/quark-lm/blob/10ba197/concept/tokens/recursive_library.py) dispatches domains and rejects recursive logical CALL cycles, absent dependencies and invalid operators. [Relations](https://github.com/jakerslam/quark-lm/blob/10ba197/concept/tokens/relations.py) include dedicated finite evaluation and proof algorithms. Cycle 93's route selection presupposes an executor.

Operationally, Genesis maps subject facts F and supplied context C to all eligible conclusions D(F∪C) in a snapshot. The diagnostic closure starts with C and repeatedly unions these conclusions until stable. Limit this interpretation to positive clauses. With p implying q and absence of q implying z, the first pass emits q and z, the next emits only q. Blind union retains a stale z. Native property truth also distinguishes explicit false, unknown and disputed. A total Boolean encoding must specify absent input bits as zero.

[Genesis measurements](genesis.json) show a 16-edge chain reaches only its first consequence natively, and reaches the end after 16 productive external rounds. Production reached the goal from facts 0 and 9 with 16 and 7 rule evaluations respectively, and returned unknown on empty input. A fixed vocabulary with m possible new facts bounds inflationary progress by m additions. A recorded sequence of time-indexed facts needs fresh indices and a current-index rule to simulate arbitrary updates. Static labels eventually run out.

## 3–4. Boolean and arithmetic construction

[Expressions, complete tables and profiles](circuits.json) and [construction](circuits.py). Keys below are lexicographic input bits from all-zero to all-one. Juxtaposition means AND, ! means NOT, + means Boolean OR defined by De Morgan. A selector's first argument is the control.

| Operation | Expression | Output sequence |
|---|---|---|
| NOT | !a | 10 |
| AND | ab | 0001 |
| OR | !((!a)(!b)) | 0111 |
| NAND | !(ab) | 1110 |
| NOR | !(a+b) | 1000 |
| XOR | (a+b) !(ab) | 0110 |
| Equal | !(a XOR b) | 1001 |
| Select | ab + (!a)c | 01010011 |
| Full sum | (a XOR b) XOR c | 01101001 |
| Full carry | ab + (a XOR b)c | 00010111 |

For any finite Boolean function, AND the appropriate signed literals for each accepting input row and OR those minterms. Constants cover empty cases. This proves completeness of AND and NOT with wiring and fan-out. Genesis can directly encode each minterm with required and absent inputs and combine them by common consequent. That gives extensional completeness on total bits at potentially exponential description cost. Genesis lacks the native intermediate wiring of a gate network.

Half addition returns XOR and AND. Ripple the full carry from low to high. Increment sets initial carry and adds zeros. Subtract by complementing the second word and adding one. The final carry signals unsigned greater-or-equal, combined with inequality to get strict greater. A nested selector chooses difference, increment or sum according to the computed comparison. Multiplication ANDs partial rows, shifts via wiring and reuses addition. Python builds finite expressions, supplies input bits, calls the ordinary evaluator for each output and decodes them. Python integer arithmetic appears in the independent oracle. Modular outputs wrap at width w, products use 2w bits.

All eight word operations agreed for all ordered pairs at widths 1, 2 and 3 and 13 cases at width 6 including seeded random inputs. Total 776 checks. MUX evaluates both arms. Even a discarded invalid child raises invalid_logic_op. Lazy execution would require another contract.

## 5–6. State and control

The one-bit update selects new data on write and otherwise returns the previous bit. Eight cases and all 32 five-pulse traces of a two-bit enabled counter passed. The caller supplies retention between evaluations. In [loops.py](loops.py) a program is a halt root h and output vector F over current register bits s. On h(s)=1 return s, else simultaneously replace s by F(s) and repeat. All roots read the old bits. The host tests only the computed halt signal and watchdog. The caller builds a fixed-width circuit once, independent of the number of ticks. This is the C extension.

[Full traces](loops.jsonl) matched separate integer machines on 102 cases and 262 transitions. Five-bit registers suffice for these ranges.

* Repeated increment decrements x and increments y until x is zero. Repeated addition decrements x and adds y into the accumulator. Both cover 0 through 5 squared.
* Subtractive Euclid branches on the carry of subtraction, reducing the larger positive operand until equality. All 25 positive pairs through five agree with math.gcd. Zero is outside this program's contract.
* Factorial for 0 through 4 starts with (n,1,n,0). Inner steps add the current product to a temporary sum and decrement the inner count. When empty the circuit loads that sum, decrements the outer count, reloads the inner count and clears the sum. All outcomes agree with math.factorial. At larger inputs overflow changes the result.

A fixed unrolling of k steps misses a countdown from k+1. A watchdog caps observation, while the same transition roots serve different run lengths. With b bits at most 2^b configurations exist, so a deterministic repeated nonhalting configuration cycles. A current-state implementation needs two vectors of O(b) bits. Keeping all T states needs O(Tb) bits and an index. Archived traces pay the latter cost for verification.

## 7–8. Conditional simulation proof and host boundary

[Compiler, executor and independent table machine](tape.py) · [90 complete traces](tape.jsonl) · [Independent challenge](review.md).

Take any finite deterministic single-tape machine with finite controls Q, one halt H and total transition function δ on nonhalting controls and binary symbols. Use a two-way tape with blank zero and finite initial support. Encode control as one-hot bits, head as signed position and cells by the set of positions carrying one. Input is an initial configuration. For variable-length bit strings requiring boundaries, encode each data bit b by 1b and terminate by 00. Decode output by the source convention.

For every row (q,b) compile the guard q AND (scan if b=1 else NOT scan). The next-control root for j is the OR of guards whose destination is j. The write and right roots OR guards whose output bit and direction respectively are one and right. Empty OR is false. Only native AND, NOT, variables and literals remain. The compiler requires disjoint reserved names and complete tables. Rename finite state IDs first. The construction uses a finite linear number of guards and Boolean operators in the number of rows, including the one-hot outputs.

At entry test H, including initial halt. Otherwise read the scanned bit. Exactly one guard holds by one-hot validity and determinism. Hence all three outputs coincide with δ. Commit the written bit at the old head, move by one according to right and replace control simultaneously. All other cells persist. Exactly one next state holds. Induction gives identical configurations at every step, identical halting time and identical output, including preservation of divergence in the uncapped model. One source step costs one finite target tick. A finite watchdog gives only a prefix.

Binary machines suffice for arbitrary finite alphabets. Encode tape symbols as equal-width blocks with blank all zeros. Finite control stores the offset and block contents while scanning, rewrites the block and aligns to the next block. A stationary move is a move out and back with an auxiliary state preserving the neighboring cell. Each source step requires finitely many binary steps bounded by a machine-specific constant. Thus the compiler covers a universal model under ideal unbounded time and storage. Finite tests exercise the translation. The proof rests on the invariant.

The target executor never reads δ. The table belongs to compilation and the independent reference. The Python dictionary, tape set, address movement, halt check and repeated calls supply **new** execution semantics. Native gate roots calculate the program-dependent outputs. A Python dispatcher interpreting a supplied instruction table directly would instead supply the controller too. The resulting extension is a conventional tape machine with a combinational controller. It establishes D, with no novelty claim for the formalism.

Across 32 binary increments, nine unary countdowns, 48 seeded machines and one growing writer, all 631 steps matched including control, head and every nonblank location. 72 runs halted within fuel. The writer left 64 marked cells in 64 steps. Finite Python memory and recursion depth constrain the actual interpreter. Arbitrarily large compiled disjunctions in the mathematical family assume adequate expression-evaluation space.

## 9. Subtraction and resources

[Controls](controls.py) and [results](controls.json) exhaust closure over the two projections and both constants. AND with NOT and OR with NOT each reached all 16 binary truth vectors. AND alone reached five, NOT alone six and AND with OR six. Monotone gates preserve input order and cannot complement. NOT alone cannot mix inputs. Thus two operator kinds suffice and are minimal within the native AND/OR/NOT vocabulary. NAND is derived. Inlining XOR still passed all rows without CALL. Graph algorithms and numeric convenience operators were absent from all circuit paths.

Positive unary implication closure distributes over union of input facts, so it cannot require both independent inputs for conjunction. Static reachability likewise computes path existence for supplied edges. It cannot by itself write a new tape. Precomputing a configuration graph transfers transition construction to the caller. Removing the clock leaves one evaluation. Removing persistent storage prevents a second step from observing a write. Freezing movement at one cell yields finite control times two cell values. Restricting to n cells gives at most |Q| n 2^n configurations. Removing dependence of next control and movement on observed data fixes the control path for each starting state. Removing a dedicated if opcode costs nothing because MUX suffices. Fuel 0, 1 and 2 truncated the test carry chain, fuel 3 halted. These are dependencies of the construction, not a global minimality theorem.

| Width | Word checks | Encoded suite bytes | Multiplication AND + NOT visits | CALL visits | Peak traced multiply bytes |
|---|---:|---:|---:|---:|---:|
| 1 | 32 | 3,774 | 43 | 28 | 2,840 |
| 2 | 128 | 12,765 | 703 | 428 | 4,296 |
| 3 | 512 | 43,344 | 3,798 | 2,280 | 6,280 |
| 6 | 104 | 548,640 | 65,313 | 38,868 | 13,288 |

Single observed process CPU totals for the arithmetic batches were about 1.82 s vs 0.10 ms for direct Python references. Independent root evaluation revisits shared expressions. The register runs consumed 280.5 ms vs 0.213 ms for traced integer controls. Tape execution consumed 39.3 ms vs 1.07 ms for direct dispatch. The writer's instrumented peak of 79,864 bytes includes both traces and the reference. Figures combine dispatch, allocation and instrumentation. Input setup, proof of correctness and trace capture differ by measurement. These are descriptive implementation costs, not complexity lower bounds.

## 10. Architectural decision

The native logical language resembles an acyclic Boolean dataflow graph. Its CALL mechanism resembles first-order expansion. General lambda evaluation would additionally need higher-order application and recursion or equivalent self-application. Indexed closure resembles finite propositional Datalog or monotone production rules. It has less general binding than Datalog with variable joins. Relational algebra provides typed finite transformations. Rewrite search is bounded by its host strategy. A general term-rewriting machine would need recursively applicable rules and unbounded terms. Explicit finite feedback yields an FSM or fixed-width register machine. An unbounded register machine would require expandable values and represented conditional jumps. The tape construction supplies an alternative sufficient basis.

Bits, gates, selectors and procedures share the expression language. Edges are dependencies through arguments and CALL. Current configurations, memory updates and the timing of commits need explicit operational meaning. Storing them as arbitrary metadata cannot provide that meaning. The smallest practical change supported here is a typed simultaneous next-state vector, a halt bit and an externally enforced step cap. Keep trace records separate from executable state. Add a read/write cell and local head motion only if unbounded-machine semantics are a requirement. A separate graph solver, arithmetic opcode family and unrestricted recursion are unnecessary for this construction.

## Replay

Run `bash docs/c94/reproduce.sh` from a full clone on this branch with Python 3.12 and production dependencies including torch for the indexed engine import. The script extracts both pinned trees into temporary directories, runs the checks and compares every field except timing and allocation peaks. Tests require Python assertions enabled. All five archived outputs matched on replay.
