# Does reflection buy something a conventional index cannot?

Independent experiment against Cycle 85, `fd35d5b`. The question is whether a learned decision about when to invoke verification improves the cost of **acquiring a new index**. This is one controlled workload with two measurements, building and using the index, plus a diagnostic of how the ordinary interface initiates that same task.

**Result.** The common implication was useful. A conventional optimizer discovered it cheaply. A lookup classifier reproduced all 120 guided proof traces and certificates. In this workload the bottleneck is the cost of constructing evidence and the decision to pay that cost. The representational and proposal mechanisms were sufficient.

## Falsifiable claim

If reflective acquisition adds leverage beyond conventional classification and rewrite compilation here, then after paying for training, Concept should reach the same verified coverage and exact downstream answers for less CPU than both controls on unseen libraries. Removing guidance should cost additional attempts. The second prediction held. The first failed. This test cannot establish a universal limit on reflection or a computational separation from all possible classifiers.

## One workload

Given a directed network, return **every** retained predicate that holds. Each predicate requires every edge to have a two-hop alternative through one shared intermediate vertex. The first hop must also satisfy walk W, the second walk V. Additional, differently placed walk constraints must hold. In relation algebra the core of each premise is

```
R ⊆ (R ∩ W) ∘ (R ∩ V)
```

The common necessary condition is R ⊆ R ∘ R. Neither local deletion by itself gives the condition. It is absent as a standalone conjunct in all test premises. Failure rules out the entire family. A literal subexpression index can share calculations but needs an implication or equivalent transformation to skip the family this way.

The challenge to the hypothesis is that an ordinary optimizer can exploit exactly this structure. The conventional proposal routine enumerates conjunction projections on both sides of each composition, counts support across predicates and breaks ties by expression size and text. It receives no target. The conventional proof macro recursively applies intersection elimination, monotonicity and transitivity and passes the resulting certificates through Concept's checker. It uses no fixed walk, target, sign or position. The same proposal routine supplies every proof arm to isolate subsequent acquisition. Every arm compiles expressions to the same memoized DAG over integer bit rows, including the unguarded control. Failing a guard skips only verified members. A missing proof always falls back to evaluation.

Five seeds, 851–855. Per seed, eight training premises use length-two walks. Twenty-four test premises use lengths three through five with one to three additional conjuncts. Training and test expressions are distinct within seed. The generators share their construction family and position schedule. This tests structural transfer within a family. Inputs are constructed, and each seed represents a separate run. No claim of 120 independent families. Each run has 512 distinct nine-node graphs at varying densities. Every arm returned the identical full set on every graph. An independent check against the production set evaluator covered all 61,440 predicate decisions. Audit execution is outside the timer.

## Acquisition and use

CPU milliseconds, medians across five randomized arm orders. Attempts and links are sums over five runs. Build includes training where applicable, goal selection, proof construction, final verification and in-memory index compilation. Totals include build. The test starts with supplied predicates and ends in memory. No persistence, premise synthesis or production ledger costs are claimed.

| Method | Attempts | Links | Build | 16 queries | 128 | 512 |
|---|---:|---:|---:|---:|---:|---:|
| Shared DAG | 0 | 0 | 1.2 | 10.6 | 71.2 | 281.2 |
| Verified conventional macro | 120 | 120 | 4.7 | 11.3 | 44.5 | 159.9 |
| Native search | 333 | 120 | 460.8 | 467.0 | 507.9 | 627.6 |
| Protected search, empty guidance | 333 | 120 | 460.7 | 465.8 | 495.5 | 627.6 |
| Cycle 85 reflection | 247 | 120 | 495.5 | 506.1 | 536.1 | 655.5 |
| Lookup classifier | 247 | 120 | 495.3 | 500.7 | 533.1 | 649.9 |

The guard rejected 1,339 of 2,560 queries. The macro saved 43% relative to the unguarded DAG at 512 queries. At 16 queries the median advantage disappeared. Reflection lost to the macro on every seed. The comparison of small timing differences is descriptive only. These are CPU measurements with one timing per seed, no enforced wall-time cutoff. Search used the same 40-state, 64-step configuration and eight protected fallback states where applicable. Macro and DAG can finish early. All results are compared at equal output quality.

**What learning contributed.** Both trained arms gather native positive and negative verification outcomes. The classifier counts normalized depth-three state and goal pairs, retaining those with at least two observations and zero failures. It performs no pairwise anti-unification. Both use the production protected scheduler. The classifier and reflection produced identical patterns for every seed. A separate replay compared the ordered verification observations and resulting proof steps for every test premise. All matched exactly. This equivalence is stronger evidence than similar times. The classifier shares Concept's features and execution primitives, isolating the incremental value of reflective induction.

Removing guidance increased attempts from 247 to 333. Excluding training, median subsequent build fell from 461 to 413 ms with reflection. Paying for training reversed the gain. Training could be amortized over additional libraries, but the classifier would obtain the same opportunity. Once the identical index exists, adding downstream queries cannot create a systematic execution advantage over that index.

## Isolate identification from investment

In a separate diagnostic on the same five libraries, I registered the predicates and issued the first 16 ordinary selection requests through [resolve](../../concept/tokens/relations.py#L3909). The ordinary API has its own discovery and selection paths. Its counters are separate from the timed DAG experiment.

| Intervention | Trigger | Target certificates per library | Promoted |
|---|---|---:|---|
| Defaults | None | 0 | No |
| Enable cost trigger, relation-left grammar and promotion | Request 7 | 6 | Yes |
| Issue discovery on request 7 with correct goal supplied | Explicit | 6 | Yes |

The latter two arms share 16 goals, 24 proof attempts and 24 internal calls as ceilings. Only graphs already seen were supplied. Giving the answer to the proposal stage yielded no additional links. In an earlier unmatched diagnostic, explicit discovery with its larger default limits obtained 12 links per library. That difference cannot be attributed to better goal selection. Both runs are retained. The ordinary trigger does not train the Cycle 85 classifier in this experiment. The timed experiment explicitly invokes the strategy helpers.

**Architectural conclusion.** The missing demonstrated capability is choosing a cost-effective route to verified coverage. A trigger can fire on accumulated work without predicting whether further investment is justified. These data show a meaningful choice between abstaining and compiling, alongside an expensive general proof path. They do not establish that a better investment policy alone would make the general path competitive.

**Checkpoint criterion.** Keep the exact-answer and certificate requirements. On a blinded continuation of this same task, allow the conventional competitor to choose the DAG, compile a projection or use the same learned lookup with fallback. Charge all attempts, including abandoned compilation. Vary reuse duration without revealing it. Credit a distinct reflective advantage only if reflection lowers total cost versus that competitor at matched coverage on new structures, and removing its acquired information removes the gain. The present family fails this test already. No workload establishing unique semantic advantage was found here.

## Reproduction

Run from the repository root with Python 3.12 and project dependencies. Rerunning overwrites timing files. The two trigger commands preserve matched and exploratory limits respectively.

```bash
export PYTHONPATH="$PWD:$PYTHONPATH" PYTHONHASHSEED=0
python -m pytest -q concept/tests/test_autoresearch_cycle85.py
cd docs/reflect
python run.py > results.jsonl
python trace.py > trace.jsonl
python trigger.py > equal.jsonl
python trigger.py --defaults > trigger.jsonl
python summary.py
cat trace.jsonl
```
