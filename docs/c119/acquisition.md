# Cycle 119 · Acquisition-cost ledger

|Item|Observation|Attribution|
|---|---|---|
|Existing executable knowledge|Two scalar definitions, exact difference and ratio, used in the interpreted bound calculation.|Reused directly with ordinary model dispatch.|
|Existing research components|Cycle 118 raw transition verifier and exact planner, temporal effects and resource bounds. Cycle 113 motivates limited specialization.|Reused evaluation and contracts. Those do not prove the new skip rule.|
|New executable canonical knowledge|Zero records, source bytes and pack bytes unchanged.|Prototype intentionally isolated.|
|New relationships and implementation|Integer interval intersection, equivalence of the composed preimages, proof of a forced idle prefix, and compressed replay. Experimental source snapshots are 3,861 bytes for intervals.py, 2,199 for independent integer control, and 5,380 for search.py containing search and verification.|Most intellectual effort went into the new rule and counterexamples. The arithmetic library avoids rewriting some scalar semantics. The byte comparison is descriptive.|
|Measured retrieval/specialization|38,841 ns export and 103,414 ns validation and binding in the microbenchmark.|One-time in a loaded interpreter. This is semantic-shape checking and limited binding, without a compiler for arbitrary definitions.|
|Recurring inference|39.65 ms interpreted vs 7.02 ms specialized vs 6.47 ms matched integer over 1,536 event probes.|Reuse is expressively adequate. It carries no measured end-to-end benefit over direct integer computation.|
|Verification effort|108 published worlds, 648 arms, 2,024 additional reviewer worlds, independent interval probes, 940 regressions, fractional-witness rejection and interior-only controls.|Both implementations require verification. An existing arithmetic law does not imply this planning proof.|
|Work eliminated|16,385 to three expansions in the sparse 16,384-tick panel. No benefit in dense states. Mixed 64-tick panel reduces 125 to 30.|Conventional event computation reproduces the effect.|
|Which tasks became solvable|No new finite task semantics relative to exact Cycle 118. Some long horizons become much cheaper to settle experimentally, but no public model promotion.|Computational elimination under a proved scope.|
|Unmeasured inputs|Wall-clock engineering effort, development inference or token expenditure, long-lived compilation/invalidations and repeated catalog growth.|Do not assign zero cost or infer a declining acquisition curve.|

The reusable scalar definitions supply a short implementation path for formula evaluation. The conventional control is smaller and avoids interpreter overhead. Existing knowledge did not remove the need to design the integer preimages, prove safe elimination, or build an independent verifier. No experimental evidence ties the savings to a distinct architectural property or shows that acquiring the next capability will be cheaper. Preserve paired histories, source deltas and correctness coverage for the later Cycles 114–119 assessment.
