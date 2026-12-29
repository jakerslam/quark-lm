# Can current observations rule out unfamiliar paths?

## What was acquired

A small experimental learner chose two rules from eight supplied graph properties. It observed all 256 pairs of two-node relations and 1,000 sampled pairs on 3–6 nodes, independently of the search tasks. For each property it counted failures under left and right composition and failures to imply each predicate. It chose the most frequent property with zero failures on both tests. The resulting rules were reused unchanged on every task.

* **Transitivity** — If a contiguous segment is a complete rectangle of edges, every path containing it is transitive. This includes the empty relation. The learner observed 361 supporting transitions.
* **Symmetry** — If a segment is empty, every path containing it is symmetric. The learner observed 76 supporting transitions. Rectangles alone failed to imply symmetry in 166 observations.

Here is the reason for the first rule. For a segment with edges A × B, arbitrary preceding and following paths L and R give exactly the product of the nodes that can reach A through L and those reachable from B through R. Every such product is transitive. If x reaches y and y reaches z, then x belongs to the source set and z to the target set, so x reaches z. Empty segments stay empty under composition. Both properties survive converse. These arguments hold for all path lengths. They are human checks, since finite induction alone would be unsafe grounds for exclusion.

On a **negative** training graph the requested predicate must be false. One segment forcing it true therefore rules out an entire family on this query. The same segment in a positive example provides no such exclusion. No completed solutions, historical frequencies, task identifiers or held labels enter selection.

This establishes a limited form of applicability reasoning in a benchmark learner. Researchers supplied the features (including rectangularity), closure test, two predicate schemas, segment grammar, and proof checks. The learner selected the implications. Concept's ordinary resolve() did not invent the features, prove the implications or acquire them as cognitive tokens. No production change was made.

## Frozen test

The [protocol](protocol.md) uses 84 different two-role targets of length 3–5, disjoint up to converse and renaming from Cycle 64 and the first replay training shapes. Each was repeated with a distractor relation. These are paired stress tests. The two-role schedule requires both inputs, while the distractor schedule allows any subset. This prevents using the generator's relevant-role identities. Every schedule checks sparse negatives first, skips converse duplicates, shares subexpressions, and stops at the first training fit. Validation and restored audit are independent. Each set includes six extra conflicts in costs only.

A reusable index maps one- and two-step segments to masks over 512 ordered path descriptors. Screening happens before building the full candidate expression. It still costs work to index the descriptors and evaluate the short segments. All probes count toward 2,048 uncached algebra operations through audit. Feature extraction and mask work count in elapsed time. Median milliseconds cover three rotated passes with matching outcomes, excluding generation, independent checks, one-time fitting (34 ms) and shared index setup (11 ms). The probe control computes the same masks and discards them. The empty control uses the same feature extractor, so a dedicated empty-only implementation could be cheaper.

| Two relevant inputs | Solved / 84 | Expressions built | Operations | Median ms |
|---|---:|---:|---:|---:|
| Primitive | 9 | 7,948 | 115,753 | 1,059 |
| Probe only | 9 | 7,947 | 116,591 | 1,155 |
| Empty rule | 11 | 7,682 | 118,662 | 1,150 |
| Learned, same 128 descriptors | 9 | 6,237 | 112,006 | 1,123 |
| Learned, refill to 128 expressions | 12 | 7,113 | 124,406 | 1,243 |

The fixed window removed 21.5% of constructions but only 3.2% of algebra operations. Skipped candidates often fail cheaply on the very first example. Refilling produced three extra solves with zero losses. Two were also found by the empty rule. On seed 65506 the learned screen reached a symmetry solution at descriptor 470 after skipping 387 candidates. Eliminating transitivity candidates freed room to discover a solution of a different kind.

With a distractor every arm solved 3/84. At fixed reach the filter cut constructions from 10,153 to 8,002 and operations from 135,951 to 130,847. Median time rose from 1,031 to 1,106 ms. Refilling took 1,306 ms and hit the operation limit 41 times versus nine for primitives.

An independent left-to-right evaluator found a contradictory training example for all 7,010 distinct query-candidate exclusions across the primary arms, including controls. Every arm rejected all conflicts. Each primary arm admitted one answer on the two-input suite that failed audit, and had one incomplete audit on the distractor suite. No incorrect or incomplete answer earned credit.

## Follow-up after seeing the results

I raised the construction cap to 512 for all three schedules while retaining the same 512 descriptors and 2,048-operation limit. This isolates the effect of the original construction cap. This diagnostic uses the same examples.

| Schedule | Two inputs solved | Operations | Median ms | With distractor solved | Operations | Median ms |
|---|---:|---:|---:|---:|---:|---:|
| Primitive | 11 | 132,798 | 1,168 | 3 | 160,240 | 1,170 |
| Empty rule | 12 | 130,228 | 1,218 | 3 | 160,591 | 1,283 |
| Learned | 12 | 128,700 | 1,152 | 3 | 159,848 | 1,280 |

Primitives recovered two of the three extra solves. The empty rule reached the same remaining solution as the learned screen. The small two-input time difference is less than fitting cost and timing varies across passes. A single additional solve is insufficient evidence of a general advantage. The study uses a fixed descriptor pool and does not establish scaling with library size.

## Decision

Keep this as an experiment. The transferable insight is that a local property preserved by extension can certify incompatibility before a complete expression exists. The next narrow test should remove the supplied rectangle feature. Ask whether Concept can construct it from projection, product and equality, then recover its closure and implication on separate data. Compare against empty-only screening with the larger window. Require a checkable proof before any hard exclusion. For economics, measure reuse of evidence already computed during ordinary evaluation, since eager probing erased the fixed-window savings.

## Reproduce

See [measurements](summary.json), [primary trials](trials.jsonl), [extended trials](extended.jsonl) and [source](../../concept/benchmarks/cycle64/applicability.py).

```sh
python -m concept.benchmarks.cycle64.applicability > docs/applicability64/trials.jsonl
python -m concept.benchmarks.cycle64.applicability --extended > docs/applicability64/extended.jsonl
python -m concept.benchmarks.cycle64.applicability_report > docs/applicability64/summary.json
python -m pytest -q concept/tests
```
