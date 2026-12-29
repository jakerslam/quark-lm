# Cycle 76 in sustained use

Astra • pinned to 35e15c9399eb0e8ba48492c73e6d0de06e6c5990 • Concept only

**Keep the integrated loop. The evidence supports retaining expressions. It does not yet support routine proof discovery after acquisition.** In two mixed streams, seven of 32 new tasks used an earlier compound as a clause. No proof from a newly acquired premise saved a candidate in either stream. A separate positive control shows that the production interface can do this under a favorable equivalent encoding.

## What actually happened in the original loop

[Instrumented replay](original.py) adds output fields to the original fresh-process benchmark without changing the requests. [Trace](original.json) reproduces 10, 11, 12 tokens and 7, 11, 15 proofs. Generation two pruned precisely **empty ⇒ coreflexive**. Both expressions were in the starting library. Generation three registered an exact AST copy of `tok:b:dense` under a digest ID. If R ⊆ R², composition gives R² ⊆ R³, so density already implies the third target's other clause. The three target behaviors differ from one another but only two extend the original vocabulary. The duplicate involves the benchmark's custom seed IDs. This does not establish duplication with canonical seeds. The original verification examples still influence synthesis in this reproduction.

## Protocol

[Stream runner](run.py) · [seed 760](stream760.json) · [seed 761](stream761.json)

* Each 32-request stream starts with the same nine benchmark tokens plus six signed-path predicates to avoid exhausting the tiny base grammar. All have a common left side R. A plus denotes a forward edge and a minus a reversed edge. These are supplied primitives. Only production `resolve()` chooses compounds, promotes them, discovers goals and retains proofs. No teacher expression, goal list or per-task discovery decision goes into a request.
* Each of four blocks contains three distinct new pairs, one new triple, two revisits, a base-density request and the same disjunction (symmetry or density) as an unsuccessful search probe. We sample without replacement within each stream from 32 pair and 14 triple behaviors distinct on training data. Seeds share a domain, examples and some targets. This measures repeated use within unary relations, with deliberately redundant work. It cannot establish cross-domain transfer.
* Every request gets all 512 three-node graphs and 128 unique four-node graphs, labeled by independent reachability code. No verification or audit data enter the learner. Each selected expression is evaluated after serialization on a fixed panel of 512 unique five-node graphs. The panel is reused across tasks. Audits never update state. The eight unresolved disjunction requests are reported separately.
* Each step runs in a fresh interpreter. Only serialized learner state continues per arm. All four arms see identical observations in shuffled arm execution order. Static disables promotion. Default enables promotion and leaves discovery unspecified. Full also enables discovery unconditionally. No-prune keeps discovery and disables implication pruning. Bound both outer attempts and internal proof calls at 16 per invocation. Each step also restores a separate full-state copy and removes certificates with post-seed premise IDs before resolving, keeping every expression. This tests immediate pruning attribution, without charging diagnostic reruns to the deployed policy.
* CPU is process time for restore, resolve including discovery, and serialization. It excludes interpreter startup, transport, teacher work, audit scoring, fixture creation and diagnostic controls. One timing per request and arm on a shared host. Interpret large differences and exact counts. Small timing differences are inconclusive.

## Results over 64 requests

| Policy | Fully correct on panel | Unresolved | Candidate exams | CPU seconds |
|---|---:|---:|---:|---:|
| Static seeds | 55 | 8 | 10,049 | 6.04 |
| Retain, default discovery behavior | 56 | 8 | 28,600 | 15.00 |
| Retain and discover, pruning off | 56 | 8 | 28,600 | 57.40 |
| Retain and discover, pruning on | 56 | 8 | 28,326 | 57.65 |

**Expression reuse mattered.** Revisits fell from 998 examinations to 268. At request 28 of seed 760 the static learner matched training labels but made five errors on the audit panel. It chose density with paths --+ and +--. Retention let the learner combine density with the previously acquired pair -++ and +--, recovering the target. [Exhaustive post-hoc comparison](witness.py) distinguishes the fits on 456 of 65,536 four-node graphs. This single favorable tie-break persisted with discovery off. It is weak evidence of improved generalization.

**Search costs grew.** Both libraries grew from 15 to 32 tokens including one duplicate density token. The identical failed query cost 1,141 → 2,025 → 3,277 → 4,961 examinations in each full stream. It cost 575 every time with static seeds. New tasks also cost more examinations with full retention (5,234 versus 4,435). [Synthesis](../../concept/tokens/relations.py#L1740) evaluates every distinct atom on every observation before testing even the first singleton. Implication checks can save a mask intersection after those evaluations. They do not save atom evaluation or combination enumeration.

| Block across both streams | Full CPU ms/request | Default CPU ms/request | Internal prover calls | New certificates |
|---|---:|---:|---:|---:|
| 1 | 675 | 132 | 180 | 30 |
| 2 | 896 | 221 | 154 | 0 |
| 3 | 1,123 | 304 | 161 | 0 |
| 4 | 909 | 281 | 161 | 0 |

CPU fluctuated. The fixed failure probe gives the clearest evidence of growing work. Discovery consumed 40.78 of 57.65 seconds. Full restore and save together cost 1.72 seconds. The 274 pruned candidates were 0.96% of examinations without pruning, including 192 on failures. All came from the same starting implication as the original benchmark. The three retaining arms selected identical expressions on every request.

## Does the loop learn when to invest?

With promotion enabled alone, there were zero discovery calls. With the flag enabled, discovery ran on all 56 successful requests including reuse. Fifty calls added no certificates. Each stream stopped adding proofs after request three. Every certificate came from a seed premise. The [post-promotion call](../../concept/tokens/relations.py#L1863) fixes requirement-conditioned ranking. The separate economic ranking orders goals once discovery has already been requested. It cannot decline this investment.

[Fixed-state probe](repeat.py) · [call trace](repeat.json). Repeat the same symmetry-and-density request eight times with the original seeds and a fixed 128-graph sample. Test both warm memory and serialization/restoration before each call. In both cases the certificate increments were 7, 4, 4, 0, 0, 0, 0, 0. Each of the last five requests issued the identical sequence of 12 unsuccessful prover calls with identical bounds. The system remembers successes but does not use these misses to avoid repeating that work. Failure under a bound is inconclusive about mathematical validity.

## A positive control for learned proof use

The [goal generator](../../concept/tokens/relations.py#L342) limits right sides to R, identity or empty. Of 48 generated goals only empty and coreflexive match the 15 starting atoms. No new intersection can match a goal directly. Every signed path conjunction holds on a universal relation with two nodes, which is neither empty nor coreflexive. Consequently no sound implication from these newly learned compounds can prune via either eligible atom. **The main stream alone cannot distinguish a broken feedback path from a vocabulary mismatch.**

[Paired experiment](orientation.py) · [trace](orientation.json). Keep the nine original seeds plus two path atoms and preserve IDs and ordering. Compare each inclusion A ⊆ B with the equivalent converse inclusion A⁻¹ ⊆ B⁻¹. Symmetry becomes R⁻¹ ⊆ R, now an eligible goal. The first acquired symmetry-and-density expression produced a verified implication to symmetry. After restoration, removing only post-seed premise certificates raised examinations from 83 to 84 on the third successful acquisition and from 432 to 444 on the failed probe. The original orientation saved zero in both comparisons. Both versions passed all three audit panels.

This is a real, representation-sensitive pruning effect. The proof projects a conjunct. Search selects the same answers with it removed. There is no demonstrated chain of successive semantic improvements or evidence that the learner chose the favorable encoding itself.

## Cycle 77 decision

Test one change in policy before expanding discovery. Let recurring search costs trigger a bounded attempt for a consequence that can actually match a live atom. Record unsuccessful attempts with their premise, goal, proof bounds and relevant library revision. Reconsider after relevant evidence or resources change. Keep this scheduling information outside truth judgments. Compare against never discovering, always discovering and cheap structural elimination of redundant conjuncts. Require a gain in total CPU at equal audit outcomes on unfamiliar streams, with proof attribution to newly learned premises.

## Reproduction

From the repository root with Concept dependencies installed, Python 3.12.14. Run with assertions enabled. Timings vary.

```sh
export PYTHONPATH="$PWD:$PYTHONPATH" PYTHONHASHSEED=0 OMP_NUM_THREADS=1
python -m pytest -q concept/tests
cd docs/dogfood76
python original.py > original.json
python run.py 760
python run.py 761
python orientation.py > orientation.json
python repeat.py > repeat.json
python witness.py
python summary.py
```

Regression result at the pinned revision was 149 passed and three subtests passed, with one deprecation warning. [Summary checks](summary.py) recompute the counts from saved traces. No production or LLM changes.
