# Finding a disagreement directly at b0611fe

Run `python3 -m concept.benchmarks.post53_disagreement` with the [candidate collector](../concept/benchmarks/post53_experiments.py) and [transition fixture](../concept/benchmarks/post53_transitions.py). [Runner](../concept/benchmarks/post53_disagreement.py) · [Raw trials](concept_post53_disagreement.json)

## Method and limits

The production scheduler generates programs. The previous exploratory collector continues past the first solution with three alternatives per behavior and 400 candidates. No hidden law enters experiment selection. Fix a legal reset state and use scoped substitution and derive_exact_poly to group provably polynomial predictions by their exact action coefficients. For each distinct pair subtract the polynomials. A new small adapter solves the linear or quadratic equality exactly, using rational discriminants and integer roots. Exclude their union, then evaluate one representative per class at the first remaining integer action and verify each difference with the existing NONZERO predicate. This is a new inverse step for a supported fragment. Stock Concept does not perform this loop on its own.

The constraint is stricter than finding any disagreement. It seeks a different output for every distinct supported class. A failure to separate all classes may still permit a useful partial split. Classes are local to a state. Unsupported programs remain live and are checked against the selected observation. The method assumes a controllable scalar state and action, deterministic outcomes and a finite ordered integer domain. It does not solve arbitrary programs or optimize experimental costs. With h distinct polynomial classes, there are h(h−1)/2 equations and at most h(h−1) forbidden actions. For a contiguous range, checking membership until a gap need not scan the full domain. An arbitrary supplied list may still require visiting every entry. No function execution is needed for rejected roots.

## Results

At state 3, the first two allowed actions 0 and 1 are exactly the excluded roots in each collection. With only those two choices there is no separation. On ranges of size 20, 1000 and one billion, each solver picked action 2. Only the symbolic and early-stop methods ran at one billion. The original 20 state-action pool also yielded a witness at the first state −2 and action −2. Three extra training sets with observed action pairs (−1,1), (0,2) and (1,2) produced actions 0, 1 and 0. These checks guard against a fixed response.

| Family | Fits | Unsupported | Classes | Constraint µs | Early stop µs | Exhaustive µs |
|---|---:|---:|---:|---:|---:|---:|
| Addition |122|20|4|82.6|88.7|640.2|
| Subtraction |140|26|5|143.2|139.7|1036.8|
| Multiplication |65|33|6|197.9|164.4|1256.2|

Medians after one warmup, five shuffled repetitions at 20 actions. Same projected representatives and separation objective. Times include root solving and verification, exclude shared search (24–30 ms) and projection (1.1–2.4 ms). Primitive counts exclude symbolic work. Ordered early stopping tried three actions. Shuffled early stopping averaged 1.07 over 30 orders. For the 20-action fixture 18 choices separate all supported classes. One cheap sample is therefore highly competitive. This is a different objective from the prior full-pool minimax ranking.

The six paired simulated worlds supplied one independent result each after selection. Fresh ordinary synthesis on the augmented observations passed 30/30 per world. The probe does not claim unique identification, superiority over random sampling, or that every surviving program is correct. Validation checked agreement with enumerated witnesses, where run, and exact roots for 728 nonzero polynomials with integer coefficients in [−4,4]. A useful next test would compare simple sampling and symbolic exclusion on restricted, expensive or noisy experiments. Reuse exact descriptors across episodes before spending more computation on query selection.
