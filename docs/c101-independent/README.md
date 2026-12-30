# Independent Cycle 101 extension: emergent discriminating observations

**The system can derive which observations are selective from its executable concepts without being told the target's roles or useful input coordinates. This helps identify an unknown composition sooner. It does not yet make the graph economically superior to ordinary compilation and indexing.**

This is my own implementation and replay, in response to Jay's request to investigate emergent constraints. The repository already contained [Cycle 101](../c101/README.md) (known-interface preimages) and [Cycle 102](../c102/README.md) (hidden roles, observed-witness search). I did not overwrite either or rerun an identical study as if novel. At checkout 48accfd, their archive checks and C100's checks completed: respectively 4,288 complete-solution runs, 3,104 observed-witness rows, and 730 query-mode rows. The new scalar audit independently reconstructed every grammar and verified 5,880 full query traces and 70,242 observations, including every selected coordinate and exact candidate count. See [frozen protocol](protocol.md), [source](run.py), [seed record](seeds.json), [source hashes](frozen.sha256), [raw archive](raw.gz), [scalar replay](audit.py), [results](results.txt) and [post-lock oracle/rebuild controls](oracle_replay.txt).

## Hypothesis under test

C100 prescribes fragment constraints. C101 derives constraints given known interface assignments. C102 searches hidden-role compositions given a fixed set of observations, but warns that observed agreement may not imply full behavior. I moved constraint selection one step earlier: the system decides **which observation to request**, based on existing executable composition behavior, with no task-provided fragment, role, depth or useful coordinate.

For a currently admissible set of distinct complete behavior classes \(V\), each possible input \(x\) partitions \(V\) by its actual executable output. Let \(V_{x,y}=\{f∈V:f(x)=y\}\). A new observation \((x,y)\) yields the necessary restriction \(V←V_{x,y}\). Before the answer is known, choose the coordinate minimizing \(\sum_y |V_{x,y}|^2\), which minimizes expected residual class count under a uniform class prior. This is a simple conventional active-learning criterion, not an exclusive concept-network computation. The exact intersection follows directly from ordinary composition and equality. The candidate set, not the planted target, determines which coordinate is selective.

The C100 ordered executable graph is the sole program authority in the graph arm. Its original eight C98 bijections are composed unchanged. The library has common syntactic motifs. We supply previously acquired-style executable library members (we do **not** learn these members from raw examples); all roles are unknown at query time. The bounded synthesis grammar allows one, two or three library members with repetition. Thus the number of possible syntaxes is n+n²+n³. Executed 16-state behavior maps, equivalence classes and bitset partitions are derived, rebuildable views. A conditional selection cache remembers previously useful computations keyed by current candidate mask and unused observations. No permanently excluded candidates, learned truth flags, dedicated cognitive module or added fundamental primitive.

The conventional flat baseline uses the same composition kernel, reuses pair maps and runs the same active selection and cache. Global fixed order uses the initial full-catalog discrimination scores (not an arbitrarily poor hand-picked coordinate); random order is a second control. Full grammar materialization and index construction are charged, along with selection, verification, and initial/final serialization. The offline generator uses target membership to construct known-present/absent panels; the solver receives neither the membership label nor the expression. In frozen source the target is an indexable bytes object, with the only read at the selected coordinate. The post-lock replay replaces it with a query-only interface, rejects repeated coordinate accesses and verifies exact matching archived graph traces across all 1,176 graph requests. This is software isolation by interface and review, not a separately enforced process security boundary.

## Results (16 fresh seeds per primary size)

Each arm solves 16 present/8 absent objectives per seed and size. Shortlist time is observations until one behavior class remains or no alternative remains. One surviving behavior does not recover the intended syntax when there are aliases. At four observations counts below concern *conditional* unique identification for known-in-grammar targets. Exact open-world verification requires checking the rest of the domain, and a misleading singleton must be rejected when contradicted.

| Library | Median distinct classes | Active unique by four | Global fixed unique by four | Random unique by four | Mean present probes to shortlist (active / global) |
|---:|---:|---:|---:|---:|---:|
| 8 | 582 | 256/256 | 243/256 | 243/256 | 2.91 / 3.18 |
| 16 | 4,293.5 | 256/256 | 211/256 | 196/256 | 3.63 / 4.01 |
| 24 | 14,185 | 235/256 | 145/256 | 137/256 | 4.07 / 4.73 |
| 32, one stress seed | 29,837 | 10/16 | 4/16 | 6/16 | 4.38 / 6.06 |

At size 24, active selection identified 235/256 (91.8%) in four observations, versus 145/256 (56.6%) for globally ordered coordinates: +35.2 percentage points, at the same observation budget. Across the primary panel, active gave 747/768 versus 599/768. The seed-paired median shortlist reduction at size 24 was 13.42%, short of the frozen >=20% gate. The one-seed stress is diagnostic, not confirmatory.

**Do not confuse a selective shortlist with truth.** At size 24, 49 of 128 out-of-grammar objectives had a misleading active singleton after four queries. Full-domain verification rejected them. All present goals are verified over all 16 coordinates; active selection provides no positive open-world evidence-budget reduction at that full verification contract. Mean absent rejection was 4.43 observations active versus 4.28 global. An absent goal can remain plausible longer when we search for a unique explanation rather than a counterexample.

### Economics (median CPU ms over complete 24-goal stream)

| Library | Graph active cache | Flat identical active cache | Flat active, uncached | Flat global fixed | Flat random |
|---:|---:|---:|---:|---:|---:|
| 8 | 4.12 | 3.19 | 5.10 | 2.14 | 2.08 |
| 16 | 30.33 | 25.72 | 26.90 | 21.16 | 20.87 |
| 24 | 130.64 | 102.04 | 110.79 | 90.56 | 92.84 |
| 32, one seed | 553.50 | 419.75 | 417.89 | 505.98 | 414.45 |

At size 24 the paired median graph savings against same-cache conventional flat compilation is **−32.09%** (seed-bootstrap 95% interval −47.13% to −16.20%). The architecture-specific economics gate fails. Same graph and conventional active selection yield exactly the same logical traces. The cache reduces median score evaluations per stream (size 24: 1,404 uncached to 813.5 cached; 37.5 cache hits), which is ordinary reusable computation. The median serialized size at 24 is 922,731.5 graph bytes vs 822,423.5 same-cache flat bytes. Neither results nor timing support intrinsic economic advantage. Timing covers an upfront full enumeration of the grammar, plus equal verification/serialization costs, and includes a symmetric equality assertion against fixture ground truth in compilation. The linked raw per-phase CPU gives the exact scope. No memory peak, energy or scaling beyond the finite study is measured.

## Gates and recommendation

| Gate | Decision |
|---|---|
| Exact reachability, ambiguity, absence | Pass in bounded grammar, with exact full-domain replay. |
| Autonomous discriminating observation choice | Pass scoped; coordinates selected from existing behavior without supplied task constraints. |
| Unfamiliar hidden-role selectivity | Partial: greater four-probe coverage, but primary 20% median observation-savings gate fails. |
| Standalone economic advantage | Fail; matched conventional control duplicates behavior and is less expensive. |
| Minimality | Pass for this scoped derivation: existing primitives/ordered composition and conventional set/query logic. |
| Cumulative autonomous acquisition | Unestablished; library is supplied and full grammar precomputed. Rebuild control handles one-member growth, not learned concept acquisition. |
| Arbitrary-world extrapolation | Unestablished; 16-state exhaustive behavior and bounded grammar only. |

The primary solver returns a behavioral class, not a recovered program ID. A separate post-lock witness replay constructs a class-to-existing-root derived view and executes returned witnesses through the original C100 Graph.execute (784/784 exact full-domain matches; size-24 view build median 37.645 ms, see [witness replay](witness_replay.txt)); the optional view and its additional rebuild cost are excluded from primary timing. No inference of the planted syntax is claimed.

The most important next question is not whether a network can compute a good partition **after exhaustive materialization**. It is whether a previously acquired executable relationship can reduce the cost of discovering that partition before enumerating candidate compositions. An appropriate follow-up would pit a lazy topology-local derivation against a matched factorized meet-in-the-middle/active learner, charge all discovery and failure costs, and explicitly test acquisition with one useful relationship causally enabling discovery of the next. Raw-table reuse must receive the same privileges. A hidden shortcut, a handpicked partition, or a smaller disjoint benchmark cannot count as independent discovery.

## Reproduce

Use Python 3.12+ stdlib from repo root. Preserve the archived raw results before retiming. Run `python3 docs/c101-independent/run.py` (uses frozen seeds; `--draw` is only for a new empty experiment directory), then `python3 docs/c101-independent/audit.py`, `python3 docs/c101-independent/oracle_replay.py`, and `python3 docs/c101-independent/witness_replay.py`. Verify frozen files from the directory with `sha256sum -c frozen.sha256`. I conducted this experiment and the independent scalar implementation myself; it has no separately appointed external review. No production code changes.
