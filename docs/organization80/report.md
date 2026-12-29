# Cycle 80 — what survives heterogeneous knowledge?

Independent Astra experiments at [3be7f97](https://github.com/jakerslam/quark-lm/commit/3be7f97). No production or LLM changes.

**Local maintenance and secondary discrimination both worked under controlled conditions.** Neither is evidence that the learner independently chooses an economical organization. The strongest negative finding is that the near-flat warm curve disappears with behavioral diversity. The strongest positive finding is that a local update can reproduce the entire production view, including newly implied memberships, without scanning every expression again.

## 1. Warm retrieval

The [published generator](../../concept/benchmarks/autoresearch_cycle80.py#L37) conjoins symmetry with an inclusion into a signed walk. On a symmetric graph every reverse step equals a forward step. On other graphs the conjunction is already false. The 10,000 paths have lengths 2 through 15. For any odd length, backtracking witnesses the inclusion for every edge. This gives at most eight distinct predicates across all graphs. [On our diagnostic panel](diversity.json) there were three. This count excludes the base tokens and outlier.

We generated pairs of signed walk inclusions, retaining a pair only if its truth vector differed from every primitive clause and earlier pair. We used all 512 three-node relations and 1,200 unique six-node relations. The 508 candidate clauses had 461 distinct signatures. The nested libraries have 100, 1,000 and 10,000 behaviorally distinct compounds plus nine seed tokens in the same scope. Every compound received two production-verified construction certificates. This is a supplied stress library. Distinct behavior is established on that panel, with no claim of uniform sampling, distinctness on every query, or diversity across domains.

Warm CPU milliseconds per request. The first two columns show how the verified policy scales. The last two compare the same 10,000-compound workload with conventional indexing and screening disabled.

| Probe | Verified 100 | Verified 10,000 | Structural 10,000 | Unscreened 10,000 |
|---|---:|---:|---:|---:|
| Density | 27.52 | 1,078.58 | 1,080.58 | 4,064.32 |
| Symmetry | 16.09 | 883.32 | 901.24 | 2,134.24 |
| Mixed paths | 78.85 | 4,817.61 | 4,955.20 | 9,591.43 |
| Broad | 14.16 | 2,791.06 | 2,813.41 | 1,481.19 |

At the largest size screening was 2.0–3.8× faster on selective probes and 1.88× slower on the broad probe. Warm verified latency grew approximately 39–197× across 100× compound growth. Density still required 503 prerequisite evaluations and 860 atom evaluations, despite excluding 9,147 atoms. The broad query rejected zero through 505 shared checks.

These are process CPU medians of five alternating warm calls per indexed policy and three separate warm calls per unscreened control. The control omits certificates and disables both prerequisite screening and implication pruning, retaining component derivation and caching. Runs overlapped on a shared machine. Relative timings are descriptive, especially across separate runs. Identical views and exact evaluation counts provide stronger comparisons than timing noise.

The first three queries use 12 positives and 12 negatives. The broad query uses a complete graph and a single negative. This deliberately underdetermined case tests how much work survives a permissive positive. The first three draw respectively from density, symmetry and a compound on a separate five-node graph sample. The density and symmetry queries reuse three-node graphs from the diversity panel. These are retrieval benchmarks. Success means the identical ordered synthesis result under matched controls, without claiming identification of a unique hidden predicate.

## 2. Does proof-based organization outperform structural indexing?

**No independent advantage on this scaling test.** The structural arm derives edges by flattening literal intersections. Both arms use the same eligibility checks, production ranking, component reuse, positive screening, negative evaluation, conjunction search and warm cache. The only intervention is the edge source at view construction. Each pair of complete views compared equal before timing. Each query returned the same answer as the no-screening control with the same component ordering. In a preliminary broad query, disabling component ordering too changed the selected fitting singleton from symmetry to density. This is why the control retains that optimization.

At 10,000 compounds the cold build plus first density query took 18.36 s via certificates versus 13.55 s via syntax. Fixture insertion and proof creation took another 40.76 s across the three batches, shared by both arms in this experiment. That cost is excluded from warm timings. A standalone structural index could omit proof registration. The equivalence is expected for projection proofs. The next experiment tests a consequence absent from the literal structure.

## 3. Secondary discrimination from acquired compounds

Concept learned 15 distinct density-and-path expressions from observations using ordinary synthesis and promotion. The vocabulary supplied the primitive path tests. Training used all 512 three-node graphs plus 300 five-node graphs. All 15 recovered the intended AST and passed 512 separate six-node checks each. In an earlier pilot, making the secondary predicate available before acquisition produced one alternative fitting AST. We therefore isolate organization by introducing that predicate after acquisition.

The primary condition is density, R ⊆ R². The secondary Q is R ⊆ R⁻¹ ∘ TOP. It says every node with an outgoing edge has an incoming edge. A walk obligation beginning with a reverse step entails Q. **Q was supplied as a live candidate. Concept discovered which compounds imply it.** The caller requested discovery over all live goals and provided no membership list. Production used 128 internal prover calls, verified 29 new relationships and directly linked 11 of 15 learned compounds to Q. All 11 links survived serialization and restore. Q occurs in none of their literal clauses.

We tested eight panels per condition, each with 12 positives satisfying density and 12 matched negatives. Only the positive stratum changes between paired panels. The control removing Q drops incoming implications to Q in the derived view while retaining its token and other proofs. The primary-only and primary-plus-Q arms isolate the potential of that one additional condition.

| View | Excluded when Q fails | Shared tests when Q fails | Median ms, Q fails | Median ms, Q holds |
|---|---:|---:|---:|---:|
| Primary alone | 0 | 1 | 1.52 | 2.97 |
| Primary plus learned Q links | 12 | 2 | 1.56 | 3.13 |
| Full, Q links removed | 29 | 14 | 1.53 | 3.02 |
| Full verified | 31 | 5 | 1.39 | 3.13 |
| Literal intersections | 30 | 16 | 1.59 | 3.05 |
| Literal plus path endpoints | 31 | 2 | 1.13 | 2.89 |

Exclusions count all tokens including Q itself. Q removed 11 compounds in the isolated test, zero when it held. In the full view other guards already rejected most of them. Q saved nine shared tests but only two additional exclusions at the median. Primary-plus-Q alone did not reliably reduce latency. The conventional endpoint control indexes necessary domain and range conditions from the first and last path steps. It uses supplied relation-algebra knowledge. The verified arm beat it in only two of 16 panels. Discovery alone cost 2.69 seconds. All timings are warm medians of per-panel medians. Small differences should be treated cautiously.

## 4. Incremental feasibility

Cycle 80 production invalidates its derived view on a revision change. [The prototype](incremental.py) updates that same view outside production, consuming the known mutation and existing certificate index. No alternate authority or additional solver is used. It maintains ID order, component maps, ranked atoms, inverse memberships and family ranks. Every update was followed by an ordinary cache hit, a separate forced rebuild and exact equality checks on the complete view and answer, except for the hit indicator.

| Controlled mutations | Median local update | Median next query | Median rebuild and query | Aggregate speedup including query |
|---|---:|---:|---:|---:|
| 15 actual production acquisitions | 0.37 ms | 1.71 ms | 6.40 ms | 2.80× |
| 1,000-compound fixture, four inserts, withdrawal and reinstatement | 1.17 ms | 112.92 ms | 2,234.20 ms | 18.45× |

Both arms start after the same mutation. These are maintenance and next-query comparisons, excluding acquisition itself. The larger fixture paid 2.96 seconds for the initial view plus 26.85 ms for auxiliary indexes. A separate unhandled scope change correctly missed the cache. The withdrawal changed the token's epistemic status for the test.

[Separate implication propagation](propagation.py) took the 29 newly appended certificates from production discovery. For an edge A ⇒ B it linked the existing ancestors of A to the descendants of B and reranked affected families. Five families changed and 11 links were reached indirectly during the update. The 1.64 ms maintenance step produced the same complete view and both query results as rebuilding. This test includes no deletion of transitive links.

**Boundary.** A benchmark harness reports exact changes in a single-writer run. It controls publication of the new revision tag. Cycle 80 does not expose a complete mutation journal. The leaf experiment assumes unique expressions without incoming dependencies. The propagation experiment assumes append-only verified edges with live endpoints. Sorted Python lists can still shift linearly, and large affected families may require large updates. No general constant-time claim follows. Unsupported changes must invalidate the view. Alternative proofs, cyclic deletions, duplicate expressions, scope moves and concurrent publication need separate tests before production use.

## Decision

Prioritize a revision-linked change journal with a conservative rebuild fallback. Test it against clean rebuilds after every mixed mutation. Independently measure whether nonliteral relationships save enough downstream work to justify discovery against a strong structural index. Count incremental maintenance separately from work still spent evaluating surviving expressions. The evidence supports local engineering improvements and learned conditional membership. It leaves an economic advantage from acquired semantic organization unestablished.

## Reproduce

Use Python 3.12, from the repository root with assertions enabled. The full scaling run takes several minutes. The tests below cover Cycles 78–80 only. All ten passed, with one deprecation warning.

```sh
export PYTHONPATH="$PWD:$PYTHONPATH" PYTHONHASHSEED=0 OMP_NUM_THREADS=1
python -m pytest -q concept/tests/test_autoresearch_cycle{78,79,80}.py
cd docs/organization80
python diversity.py > diversity.json
python experiment.py > scaling.jsonl
python unscreened.py > unscreened.jsonl
python secondary.py > panels.json
python incremental.py > incremental.json
python propagation.py > proofs.json
python summary.py
```

[Scaling](scaling.jsonl) · [Unscreened](unscreened.jsonl) · [Secondary controls](panels.json) · [Local updates](incremental.json) · [Propagation](proofs.json) · [Validation](summary.py)
