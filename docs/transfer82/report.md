# Cycle 82 independent transfer experiment

Base `8ca79a0`. Research harness only. No production or LLM changes.

**Concept can represent and verify more than its current search finds.** The cleanest evidence is a change in how the same paths are parenthesized. With the goal supplied, ordinary proof search verified 0 of 36 implications. Regrouping the paths with existing rules allowed 36 of 36. The harness chose the transformation. The evidence supports representational adequacy for this case, while autonomous strategy selection and positive net returns remain open.

## What transferred

I reused the Cycle 82 benchmark selector with its usual proof checker and promotion policy. In the main trials the selector received a generic pool of 42 novel goals. The intended answer was used for constructing and scoring fixtures only.

* **Nested restrictions.** Write H(X) for R ⊆ X. Each library contained H((A ∩ W) ∘ B) or H(A ∘ (B ∩ W)), where A and B independently denote R or its converse and W ranges over signed walks of lengths 2–5. The missing H(A ∘ B) weakens a constraint inside a composition. I selected up to 12 distinct behavior masks with at least 12 positive observations, excluding the goal mask. These are supplied premises in four related, deliberately favorable families. Seeds 8211, 8221 and 8231 gave 5–12 premises per library. All 12 trials promoted the intended goal, verifying 91 premise links across runs. No counterexamples on 128 separate six-node graphs per trial. Restore preserved certificate counts and promotion authorization. Seeds reuse some premises and observations.
* **Acquired premises.** In one additional library four distinct conjunctions were synthesized and promoted via ordinary `resolve()` from labeled intersections of observation masks. The missing organizer remained absent. Invoking the benchmark then verified 16 links, including all four new premises. The original 12 sufficed alone. This demonstrates compatibility with acquisition and leaves causal dependence on acquired premises unproven.
* **Greater depth.** With B = R ∘ R the default bound of four omitted the target. Ten proof attempts consumed 595 of 847 ms and produced no winner. Raising the bound to five expanded the pool from 42 to 62, recovered all 12 links in 384 ms and spent only 9.5 ms in derivation. Expanding the pool changed proof order and early stopping.
* **Shared suffix without intersections.** Each premise was H(W ∘ R⁻¹) for a different prefix W. H(TOP ∘ R⁻¹) was in the pool and follows by monotonicity. In all three libraries the selector instead verified H(R⁻¹ ∘ TOP) for 8, 10 and 7 of 12 members. Both panel sizes made this choice. A valid alternative can hide missed coverage.

### Isolate the failure

For the suffix test I fixed the intended goal and compared proof strategies on identical premises. CPU milliseconds summed across three libraries include derivation and checking, excluding ranking, registration and restoration.

| Strategy | Verified links | CPU ms |
|---|---:|---:|
| Canonical right-associated form, standard 200-step search | 0/36 | 488.7 |
| Regroup to expose the final factor, then same prover | 36/36 | 30.9 |
| Regroup and instantiate one prover-generated proof per library | 36/36 | 4.1 |

The harness explicitly applies COMP_ASSOC_R2L and TRANS until the suffix is exposed. The replay arm asks the prover about a variable prefix and substitutes each concrete prefix. The unchanged checker validates every complete proof starting from its original premise, including the regrouping steps. This targeted control establishes an avoidable search failure. The researcher supplied the decomposition strategy and seed shape. The timing cannot be extrapolated to unrestricted acquisition.

## Can ordinary reasoning initiate the loop?

On identical restores of the 12-premise first family, I issued 64 selection requests using distinct graphs. Default selection and opt-in cost discovery each accumulated 768 leaf checks and zero operations in the two counters used by the trigger. Neither initiated discovery. Forcing threshold zero with expanded budgets triggered once but the production generator omitted the target. Also enabling relation-left goals experimentally yielded 12 target certificates and zero new tokens. Explicit prerequisite discovery with the expanded goal list likewise yielded 12 links without promotion. The benchmark promoted the missing token.

There are three independent gates in this example. The cost signal misses leaf work, default candidate generation excludes the needed orientation, and certificate retention alone does not register a new expression. See [production generation and trigger](../../concept/tokens/relations.py#L3420), the generator call near line 515 and [benchmark registration](../../concept/benchmarks/autoresearch_cycle82.py#L150). This test covers a particular ungrouped selection workload. Other workloads can activate ordinary discovery.

## Which costs can be avoided?

Across the 12 nested trials, using 64 randomly sampled observations instead of all 512 three-node and 200 five-node graphs reduced acquisition CPU from 2,153 to 312 ms, **6.9×**, with identical verified link sets. Full-panel direct derivation took just 43 ms. Sampling changes ranking evidence while every accepted proof still requires verification. Opportunistic subtree substitution and rechecking saved 34 of 91 direct calls at the cost of 189 replay attempts, taking 291 ms overall. The small timing difference is inconclusive.

On the original Cycle 82 fixture the panel change switched winners and changed coverage from 5 to 21 links. Its 15 synthesis calls returned 12 distinct IDs. A smaller panel cannot generally guarantee equivalent organization. A conventional shortlist from deleting one intersection operand proposed 1–3 goals in the first seed of each nested family and also solved the deeper case. It proposed nothing on the original or suffix libraries. That shortcut encodes the fixture's structure.

### Matched end-to-end workload

Seed 8241, four fresh libraries plus a symmetry token, 128 requests each. Each request has six symmetric positives and twelve nonsymmetric negatives. Half the requests per library satisfy the intended prerequisite on every positive and half fail it on all positives. This is a controlled easy-answer workload. All six arms returned the same symmetry expression on every request. Query order across arms was randomized within each request, witness caching disabled. CPU totals include incremental investment, one serialization and restore, a cold query and 127 warm queries per library. Common preexisting library setup and workload generation excluded. One timing run per condition, so small differences are uncertain.

| Arm | Investment ms | Restart ms | Total ms | Positive atom evaluations |
|---|---:|---:|---:|---:|
| No discovery | 0 | 6 | 1,361 | 4,480 |
| Full | 755 | 136 | 2,188 | 2,496 |
| 64 observations | 140 | 63 | 1,530 | 2,496 |
| 64 plus replay | 130 | 56 | 1,536 | 2,496 |
| Structural projection | 0 | 6 | 1,401 | 2,496 |
| Full with certificates removed before restart | 757 | 6 | 2,112 | 4,992 |

The structural arm computes monotone projections during the first query using the same evaluator and cache. It carries no persistent proof evidence. The removal control retains the promoted token. Certificates halve positive atom evaluations versus removal, yet the cheapest learned arm still costs **12% more** than no discovery. Full discovery reduced failing-query execution from 111 to 56 ms across libraries. Passing queries dominated execution at roughly 1,240 ms in both arms. Even eliminating all failing-query time could not alone repay the sampled arm's investment over this horizon.

**Incremental maintenance caveat.** The original fixture timed 0.264 ms inside the propagation attempt. Its warm view was discarded, as in all 12 full transfer trials. [The helper](../../concept/tokens/relations.py#L2350) requires both endpoints in the prior atom set. A novel promoted goal fails this check and the benchmark evicts the view. The reported propagation duration excludes rebuilding. The matched workload explicitly charges a cold query after restart.

## Priorities for the six remaining cycles

1. Test whether Concept can choose regrouping or reuse from failed proof traces on unseen forms. Count strategy selection and failed attempts. Compare against a conventional normalizer.
2. Connect measured repeated work to goal generation and promotion through ordinary requests. Include streams where abstention wins and require persistence after restoration.
3. Lock the checkpoint comparison before tuning. Match answers and budgets against no discovery and structural indexing, vary rejection frequency and reuse horizon, and charge maintenance. Report verified coverage separately from total CPU.

## Reproduce

Python 3.12.14 in the repository environment. Run from repository root. The scripts overwrite the recorded JSONL files. CPU values vary by host. Use the outer CPU measurements for comparisons, since benchmark-internal wall times exclude some preparation.

```bash
export PYTHONPATH="$PWD:$PYTHONPATH" PYTHONHASHSEED=0 OMP_NUM_THREADS=1
python -m pytest -q concept/tests/test_autoresearch_cycle{81,82}.py
cd docs/transfer82
for name in transfer initiation stress economy shortlist suffix
do
    python "$name.py" > "$name.jsonl" || exit 1
done
python summarize.py
cat initiation.jsonl
```
