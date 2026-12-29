# Do Concept's composites function as higher-level objects?

**Partly.** Cycle 63 retains an addressable property and its lineage. During relational search, it usually rebuilds and walks an expanded expression. Following verified links directly is cheaper than current search. A primitive learner can recover the same balanced structures without the history on the power curriculum. There is no demonstrated general economic advantage from acquiring that hierarchy.

Scope is the unary relational path at 5e6614c. No production changes. See [freeze](protocol.md), [primary experiment](trials.json), [controls](controls.json), [cross-candidate follow-up](followup.json) and [final counterfactual](balance.json).

## 1 · Compression

[Ranking](../../concept/tokens/relations.py#L661) uses shallow fields. [Binding](../../concept/tokens/relations.py#L711) recursively substitutes through each selected body. [Evaluation](../../concept/tokens/relations.py#L28) recursively visits both children even when identical. [Persistence](../../concept/tokens/canonical_dag.py#L112) already interns subtrees. Node sharing in storage does not imply shared evaluation.

For seed 64021 the 32-step statement has 191 tree occurrences, 49 distinct live objects and only eight distinct structural nodes. After restoration it has eight objects but still 191 traversal occurrences. Across that learner's eleven tokens, compact JSON for ID-to-expression bodies was 12,056 bytes versus 1,319 for ID-to-root bodies and exact application references. Re-expansion recovered the original expression. Those two figures omit shared metadata. Actual compressed stock storage including metadata was 2,761 bytes. We did not replace that archive or demonstrate a 9× persistent-system reduction.

## 2 · Execution

Five seeds, one warmup and five shuffled timed trials per condition. Times sum per-seed medians in ms. Counts come from separate instrumented searches. Each step includes restoration or initialization, preparation, solving, training and validation checks, winner serialization, restoration, independent testing and revocation on a fork. Failed steps charged. Dataset generation excluded. The experimental harness resolves using the existing grammar and requires identical token IDs, exam counts, acceptance and independent outcomes within each family of implementations. Changes to the search representation are isolated to the benchmark. Winners remain ordinary inlined Concept tokens.

| Six stages 1–32 | Correct | Total ms | COMP executed in search | Substitution nodes rebuilt |
|---|---:|---:|---:|---:|
| Stock | 30/30 | 388.24 | 19,215 | 4,700 |
| Exact parent links | 30/30 | 272.82 | 2,995 | 800 |
| Local shared evaluation | 30/30 | 295.03 | 2,995 | 4,700 |
| Parameterized template | 30/30 | 319.31 | 10,335 | 460 |
| Template plus sharing | 30/30 | 283.45 | 2,995 | 460 |
| Forward primitive | 30/30 | 335.68 | 18,675 | outside substitution |
| Forward plus sharing | 30/30 | 297.76 | 7,485 | outside substitution |

**16,220 of 19,215 stock compositions (84.4%)** repeated a structurally identical computation within a single evaluation on the same graph and binding. This is neither the fraction of elapsed time nor a count of all repeats across examples. Rebuilt counts exclude REL leaves and include link checks. Exact links reduced the sum of median search times from 141.2 to 27.7 ms. Verification, storage and revision together still took about 237 ms. Median traced Python peaks were about 504 KiB stock and 506 KiB linked. No material peak reduction.

* Exact links check authorized parent and constructor identities and verify exact substitution equality before interpreting a lineage edge. Apply the constructor to the current input, then continue through the parent. Ordinary logical or discovery edges alone are insufficient. Unproven links fall back to the body.
* Local sharing reuses immutable structural terms only within one evaluation. Templates bind the new argument once, then run the existing predicate. Combined uses both. None learns additional parameters. All use existing primitive semantics.
* Exact links exceeded 15% savings versus stock on all five seeds. Against locally shared forward search the saving was only 8.4% overall. The stronger controls below reverse the comparison.

## 3 · Selection

Freeze five acquired predicates, change observations and names, then query lengths 1–32. All five exposed yielded 30/30 verified results in 275 exams. Restricting existing shallow ranking to two yielded 19/30 in 348 exams, first only 10/30 in 315, last only 15/30 and random one 14/30. Fallback synthesis remained available. Rank truncation can increase total work. Shallow ranking is possible. Reliable narrow activation using current fields is unproven. The link experiment itself reads bodies to check links, so it does not establish opaque retrieval.

## 4 · Primitive competence

An independent finite check passed 1,573,888 comparisons. Identity and converse were checked over all 512 binary graphs on three vertices. Native and shared composition, intersection and inclusion were compared with independent set computations on all 262,144 ordered graph pairs. This establishes strong local correctness within that domain. No inference about missing information, causality or arbitrary program synthesis follows.

On the alternate stream of 1, symmetry, shared origin, shared destination, 2, 3 and 5, stock and all learned variants got 25/35. Links took 39.97 ms versus stock 48.65 and local sharing 53.26. Wide primitive search got 33/35 in 33.97 ms. Three and five remain missing in learned substitution. On the power sequence the same wide arm got only 15/30. Primitive controls have supplied transitivity and symmetry schemas, and forward search has a favorable path prior. These are demanding diagnostic alternatives. Neither is an autonomous grammar learner.

## 5 · Minimality and falsification

Exploratory follow-up shared intermediate sets across candidate predicates within one frozen training graph. No predicate answers were stored. The primitive control now beat links with ordinary verification. Switching all arms to shared verification made links look better. To isolate tree shape, the final control only reassociated the winning primitive COMP chain before promotion, preserving edge order. It received no ancestors. Every one of the 25 post-root token IDs then matched its learned counterpart. Lineage and evidence still differ.

| Final paired comparison, all 30/30 | Native verification ms | Shared verification ms |
|---|---:|---:|
| Checked parent links | 264.09 | 113.36 |
| Forward with shared prefixes | 233.32 | 165.94 |
| Same forward search, balanced winner | 242.79 | **95.25** |

Balancing changes which subexpressions are identical. It helps when verification exploits sharing and costs extra under native traversal. The balanced primitive arm was faster than links on every seed with shared verification. At length 32 the learned condition examined 30 predicates versus 63 forward. Fewer exams did not pay for the complete lifecycle. Follow-ups are diagnostic, not independent confirmations. The threshold against the strongest comparable control failed.

## Cycle 64 decision

Keep composite identity for evidence, reuse and revision. Test one execution improvement before adding cognitive machinery. Evaluate exact shared subexpressions once per frozen binding during verification as well as search, retaining independent verification examples and an uncached differential oracle. Use direct links only when the executable correspondence is checked. Benchmark overhead on small mixed expressions where memoization already lost. Retain balanced primitive controls. Do not build another authoritative store or infer relevance from depth.

The next decisive test is whether learned structure helps **choose** a useful decomposition when multiple non-equivalent directions, roles and predicates are plausible. Freeze unfamiliar, non-power tasks and compare the same evaluator with and without access to ancestor choices, with both arms allowed identical balancing and sharing. Measure full cost and remove each selected ancestor. That isolates intellectual contribution from execution engineering.

## Reproduction

Run from the branch root in the Cycle 63 Python environment. The scripts use private functions and isolated copies of the pinned resolver. Follow-up patches are process-local and intended for serial execution. Durations vary. The measurements do not establish a scaling law.

```sh
python3 -m concept.benchmarks.pre64 > docs/pre64/trials.json
python3 -m concept.benchmarks.pre64_controls > docs/pre64/controls.json
python3 -m concept.benchmarks.pre64_followup > docs/pre64/followup.json
python3 -m concept.benchmarks.pre64_balance > docs/pre64/balance.json
python3 -m pytest -q concept/tests/test*63.py concept/benchmarks/astra62/test_audit.py
```

Focused regressions passed 19/19. No production code changed. Drivers are [primary](../../concept/benchmarks/pre64.py), [finite and selection controls](../../concept/benchmarks/pre64_controls.py), [follow-up](../../concept/benchmarks/pre64_followup.py) and [balance](../../concept/benchmarks/pre64_balance.py).
