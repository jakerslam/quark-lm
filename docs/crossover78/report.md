# Cycle 78 crossover audit

Baseline 985d000. Research only. [Frozen protocol](protocol.md) committed at 9840a5d before running the tournaments. Follow-ups are exploratory. All times are local milliseconds unless specified.

## 1. The 1.51× result did not replicate reliably

[Gate 3](../../concept/benchmarks/autoresearch_cycle78.py) counts a fitted conjunction as correct and times synthesis alone. We replayed the high stream in the same order with the same 18 initial tokens. Discovery was off in both principal arms. The counterexample corpus argument to disabled discovery is omitted. Three repeats alternate arm order. Medians of total setup, solving, promotion and saves are below. Restarted arms save at 64, restore through stdin in a new interpreter and save again at 128. Live controls save only at the end. Fixture generation, process startup, transfer and retrospective auditing are outside this timer. Parent process wall times include startup, regenerated fixtures and transfer.

| [128 requests](high.json) | Primitive | Retention | Primitive / retention | Parent wall P/R |
|---|---:|---:|---:|---:|
| Live | 1288 | 1388 | 0.93× | 1368 / 1465 |
| Restart | 1663 | 1554 | 1.07× | 1865 / 1721 |
| Restart with scalar sharing | 628 | 678 | 0.93× | 777 / 836 |

Live synthesis alone was 1286 vs 1385. Restart totals by trial were 1722/1374, 1663/1564 and 1540/1554. With scalar sharing they were 609/663, 628/697 and 774/678. Small sample, noisy host, one fixed stream. The direction changes. There is no evidence here that restoration itself helps.

All arms returned 96 answers and abstained on both transitivity families (32). Every answer agreed on every one of 4,096 loop-free directed four-node graphs and 512 seeded five-node graphs allowing loops. An independent set evaluator checked returned conjunctions after all searches, with no retries, feedback or timed verification credit. Target syntax comes from the benchmark. This is finite evidence, not proof.

The apparent six tasks collapse substantially. Coreflexivity implies symmetry and density, so 64 requests reduce to the same existing atom. Only 32 ask for symmetry plus density. The first promotes one new expression. The other 31 save 11 exams each, accounting for the entire 672 → 331 difference. In a separate 16-request trace, 84 → 51 exams coincided with **31,814 → 33,850 top-level graph evaluations**. The positive filter and negative masks run before candidate combination in [relations.py](../../concept/tokens/relations.py). Retention makes that stage larger.

Scalar sharing is a benchmark adapter keyed by fixed live graph objects and exact expression within a single immutable one-variable segment. No cross-restart cache. The [exploratory packed primitive control](packed.json) instead builds graph-content keys and predicate columns lazily with shared subexpression evaluation. It encountered all 512 graphs in each half. It returned identical ordered primitive answers including misses in three runs, median 78.4 ms including rebuilding both halves, about 252 ms parent wall. This is a frozen-library implementation, not a drop-in learner or a matched packed retention comparison. Its benefit depends on repeating graphs and excludes mutation handling. The matched scalar control already suffices to reject a reliable crossover.

## 2. More search saved, no increasing economic advantage

[Depth replay](depth.json), 24 requests per cell per trial. Three shuffle seeds, all 512 training graphs each time. Same audit as above, 24/24 in every cell. Controlled prefixes of r3, w, x from the original fixture. Every conjunct has an independent removal witness. These are wider expressions, not separate acquisition generations. One starting corpus per cell, no midstream restore. The first depth run overlapped index profiling and is [preserved separately](depth_concurrent.json). The table uses the isolated rerun.

| Conjuncts | Exams P/R | Stock P/R | Shared P/R |
|---|---:|---:|---:|
| 1 | 48 / 48 | 270 / 281 | 109 / 117 |
| 2 | 264 / 103 | 357 / 455 | 143 / 213 |
| 3 | 840 / 127 | 495 / 639 | 173 / 240 |

At width three, reuse cut exams by 85% but increased shared time by 39%. Width one promotes no new token. Widths two and three each retain one compound. Beyond width three and on independent streams the outcome remains open.

## 3. Selective activation exists but needs useful guards

[Existing cached prerequisite index](index.json), exhaustive parity on all 512 graphs for each of eight synthetic libraries. Rows store edge count, applicable count, goal-relevant count, leaf, authorization, guard and step checks, indexed and exhaustive microseconds. Direct checks measure applicability only, indexed checks additionally request symmetry relevance. No unmatched applicable sets. With 9/19/109/209 mixed tokens, mean leaf checks were 8.27/18.27/108.27/208.27. The index ordinarily visits almost everything. Goal filtering happens after applicability. The conjunction solver itself still scans its eligible library.

[Exploratory outlier ablation](follow.json). Adding symmetry to every template did not create a global guard because canonicalizing intersection with EMPTY erases its visible symmetry factor. Omitting that one predicate diagnostically cut mean visits from 108.73 to 13.50. Keeping it and running existing direct proof discovery yielded 20 certificates, 11.55 visits and exact parity, at 5377 ms of preparation. No deletion recommended. The plain mixed library with proof discovery fell from 108.27 to 62.99 checks. Selection depends on the evidence and the distribution of guards.

[Actual acquired-token test](activation.json). Acquire symmetry+density through ordinary synthesis, restore, add 100 competitors, and query the first positive observation on each of the 31 repeats without supplying the token ID. Score its survival afterward. Exact applicable sets matched exhaustive checks. Discovery produced 46 certificates. Average visits dropped from 119 to 82.71 and the learned token survived 31/31. Mean survivors were still 74.48. Setup cost 2944 ms. Mean query 0.744 ms versus 1.152 ms exhaustive, implying roughly 7,200 similar queries to pay back preparation if the library stays fixed and the gap persists. No measured break-even. This measures necessary-condition filtering, not unique selection or faster end-to-end learning. Competitors are synthetic. The two screening runs use the same tasks, without repeated timing trials.

## Recommendation

Use the existing checked implications to reject entire groups on positive evidence before evaluating remaining predicates. Compare against packed primitive columns and derive exact compound columns by bitwise intersection when the left side and context match. Test new graph corpora, including an all-new-graphs arm, and vary revision frequency. Charge refresh and proof costs and compare audited answers. Do not expand the architecture on these results.

## Reproduction

Run from the repository root in order. The index follow-up includes the outlier intervention. The concurrent depth file is archival only. Main replay records are target label, returned expression strings, exams, elapsed solve milliseconds and audit disagreements (null for abstention). Activation rows are survivor count, leaf checks, acquired-token survival, indexed and exhaustive microseconds.

```sh
python3 -m concept.benchmarks.crossover78
python3 -m concept.benchmarks.crossover78 depth
python3 -m concept.benchmarks.crossover78_index
python3 -m concept.benchmarks.crossover78_index follow
python3 -m concept.benchmarks.crossover78_packed
python3 -m concept.benchmarks.crossover78_activation
python3 -m concept.benchmarks.crossover78_check
python3 -m pytest -q concept/tests/test_polish78.py
```
