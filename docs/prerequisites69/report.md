# Shared prerequisites across different expressions

**Cycle 69 at abedaac.** The existing components can discover a useful shared necessary condition when a benchmark coordinates them. The ordinary learner does not yet retain and exploit that distinction on its own. The economic benefit depends strongly on the workload.

## What the experiment supplied

I provided seven unary relation predicates as library fixtures, their bindings, the original bounded grammar, and a procedure for comparing candidate consequences. I also supplied the code for grouping, ranking, saving proofs and scheduling evaluation. The predicates are mathematical conditions for applicability. The learner did not acquire the seven inputs from experience. They are registered as active fixtures for this experiment. Their status and counts are fixture metadata.

The search used Cycle 66's term enumerator, prover and checker and Cycle 69's canonicalizer. No candidate goal was specified by name. It enumerated 54 distinct normalized subset expressions and omitted copies of inputs and empirically constant goals. All 512 directed graphs on three nodes served as counterexample filters. A finite test could eliminate a hypothesis but never authorize one. The prover attempted 32 implications. Five candidate groups passed the requirement of at least two checked proofs. The benchmark ranked each by the number of covered predicates times the number of counterexamples to its conclusion, with smaller expressions preferred on ties. This ranks potential exclusions, not actual execution cost.

## What the machinery found

The highest scoring condition was **transitivity**, R composed with R ⊆ R. Its proof group contained five dissimilar input formulas.

| Predicate | Expression |
|---|---|
| Empty | R ⊆ ∅ |
| Only self-loops | R ⊆ identity |
| Complete rectangle | (R ∘ universal) ∘ R ⊆ R |
| All sources for each occupied destination | universal ∘ R ⊆ R |
| All destinations for each occupied source | R ∘ universal ⊆ R |

When the observed relation violates transitivity, all five predicates are impossible. The independent symmetry and functionality tests remain eligible. For example, the chain a → b → c without a → c fails transitivity but is functional. If transitivity holds, all seven still need their individual checks. There is no shared literal conjunct across the five. The previous issue with rectangularity was overcome here by canonicalization before proving.

## What survived

* **Ordinary learner.** All seven token definitions survived serialization. The Cycle 69 selection index accepts a bare relation on the left of SUBSET. Only two of seven expressions met that constraint. It derived no common guard. Against the broader seven-predicate task, ordinary resolve returned the complete set on 374/512 graphs, with 194 missing token matches and zero extras, both before and after restoration. This is a coverage boundary of the index. It does not mean the missing predicates were false.
* **Experimental retrieval.** A separate 6,377-byte certificate file carried the implication proofs. A fresh interpreter restored the learner and rechecked the certificates in about 0.66 ms excluding learner restore. Missing or damaged proofs removed the corresponding exclusion permission. Across the baseline, restored plan and five single-proof removals, 3,584 decisions matched direct evaluation. Another 512 matched after revoking the rectangle token. Authorization was checked at the start of each read-only batch. The certificate archive is external to the 1,079-byte learner snapshot. This demonstrates recoverable proof-backed distinctions but leaves automatic production retention unproven.

## Selection cost

Seven predicates were evaluated for many independent graph bindings. This scales the number of observations, not the number of distinct predicate families. The timers include relation packing, residual evaluation and result construction. Both sides use identical input order and authorization. Input generation and oracle comparisons are excluded. A test passes only if the entire set of matching token IDs agrees.

The [frozen comparison](protocol.md) used shared-expression evaluation and a compiled row index that short-circuits subset tests. On 256 sparse 17-node bindings, the compiled baseline took 3.02 ms and the guarded evaluator took 1.53 ms. On property-rich examples it took 30.54 ms and 34.38 ms respectively. The latter contain deliberately constructed examples including rectangles and ideals.

I added two stronger conventional controls. The first exploited row and column patterns specialized to these seven predicates. Over 1,024 fresh sparse bindings the condition cut median time from 8.05 to 5.82 ms. Only four token matches existed. On mixed inputs with 1,420 matches the condition increased time from 11.87 to 16.19 ms. A tighter control returned compact bitmaps, sharing all checks for the five covered positions. Both arms have the same optimized predicate implementations. The proof arm alone adds the compiled transitivity test. This last benchmark fixes the discovered group for speed and asserts it before execution.

| Share deliberately satisfying one of the five | Bindings with any match / 2,048 | Conventional bitmap ms | With proof ms |
|---:|---:|---:|---:|
| 0% | 14 | 14.60 | 12.63 |
| 1% | 31 | 21.88 | 18.64 |
| 5% | 114 | 19.67 | 19.39 |
| 10% | 230 | 14.45 | 17.89 |
| 25% | 532 | 14.60 | 18.67 |
| 50% | 1,048 | 20.83 | 33.13 |
| 100% | 2,048 | 25.80 | 45.43 |

These are medians of ten alternating passes on each batch. The small difference at 5% is inconclusive. Changing the mixture changes graph density and the work of individual tests. No universal crossover threshold is implied.

Discovery cost 655.79 ms. Encoding, rechecking and the incremental compilation cost bring the measured setup to approximately 657 ms. This excludes file I/O and process startup. On the first 524,288 fresh sparse bindings, conventional selection took 3,348 ms and guarded selection took 2,941 ms. The 408 ms gross saving did not cover discovery. Only 2,829 inputs returned a match. The long streams checked exact bitmap parity on every input. The smaller comparisons also checked against direct expression evaluation.

On the [independent longer stream](long.json) the first measured checkpoint above setup cost was **655,360 bindings**. At 1,310,720 bindings the conventional index used **9.722 s** and proof-based selection used **8.404 s**, or **9.061 s including setup**. That is about **6.8% net time saved** on this run. Only 7,086 bindings (0.54%) had any match. Both streams alternated arm order across fresh batches of 2,048 graphs. Wall time varied with shared machine load. Treat the observed break-even as workload-specific.

## Interpretation

This is positive evidence for the narrower hypothesis that a proof can add economically useful exclusions beyond an optimized conventional index. It is negative evidence for unconditional use. The seven fixed predicates, external proof archive and manually coordinated search do not establish autonomous improvement as a knowledge library grows. Neither a user task nor linguistic understanding is implied by a successful predicate match.

The next decisive test is to let ordinary selection decide whether to evaluate a retained condition from measured costs and past rejection rates. Change the workload without announcing the change. Compare against the same bitmap index and an always-on guard. Require revalidation after restoration, preservation of unrelated matches and net savings after learning. That isolates the missing decision of when reasoning about applicability is itself worth the cost.

## Reproduction

Run in the repository root, in order. Each invocation starts a new interpreter. The first writes a learner snapshot and separate certificate archive. Subsequent runs reload both. The measured timings are machine dependent.

```sh
python -m concept.benchmarks.prerequisites69
python -m concept.benchmarks.prerequisites69_control
python -m concept.benchmarks.prerequisites69_stream
python -m concept.benchmarks.prerequisites69_stream --long
python -m pytest -q concept/tests
```

[Protocol](protocol.md) · [Discovery and native checks](results.json) · [Learner](learner.json) · [Certificates](proofs.json) · [Specialized control](control.json) · [Mixture sweep](stream.json) · [Long stream](long.json)
