# Foundations 124 independent adversarial review

**Do not promote the locked incremental mechanism.** It gave a definitive answer after contradictory evidence arrived. This is a correctness failure regardless of its measured speed. The repeated demand strategies retained the contradiction.

## Independence and evidence

I supplied 24 unique positive seeds and an independent challenge set. I sent SHA-256 digests before the implementation lock, kept the contents outside the shared workspace until `36971c6`, then released them in [reviewer-seeds.json](reviewer-seeds.json) and [reviewer-challenges.json](reviewer-challenges.json). The [replay script](reviewer.py) checks both digests. The implementation author provided the proposed semantics and APIs. This was same-workspace AI review without outside replication.

The scenarios, edits, test of contradiction under a generous budget and producer-permutation requirement were frozen. I wrote the executable adapters after lock. The minimal failure below is a follow-up diagnostic prompted by the blind failures. The preregistration prohibits first-success or budget truncation. There is no finite search cap in these arms, so I tested the mask created by an energy threshold and did not score exhaustion behavior.

## Failure at the original lock

An isolated resistor has measurements of 18 V and 3 A with no resistance reading. Terminal power is 54 W. A subsequent reading of 7 Ω at the same operating point conflicts with those measurements because 3 × 7 ≠ 18. Applying a generous energy budget downstream could hide every difference in power. The preceding conflict check must still run.

| Method | First snapshot | After 7 Ω arrives |
|---|---:|---|
| Global scan | 54 W | Inconsistent |
| Role postings | 54 W | Inconsistent |
| Composite postings | 54 W | Inconsistent |
| Incremental postings | 54 W | **54 W** |

The missing resistance was stored as an unknown in the cache. Updating the leaf evicted its dependents but left the leaf itself cached. Recomputing an upstream value read the obsolete unknown and omitted both resistance-based checks. The normal performance stream follows missing facts with a context switch. That switch clears the cache, masking this defect.

The [locked log](reviewer.txt) records the 14 electrical observations and eight additional edit snapshots in all six producer orders on each of four strategies. These are repeated checks of 22 snapshots, not 528 independent problems. All 396 checks of the three nonincremental arms matched. Incremental mismatched 30 of 84 evidence checks and 18 of 48 edit checks. In that sequence the mismatches were stale unknowns. The smaller added two-update diagnostic demonstrates the more serious false commitment.

## Grounding is a separate result

The three withheld contexts link a sensor to drying, a sampler to an inspection lift and a warning beacon to a uniform traverse. I supplied the high-level measurement-role mapping, obtained each duration from the canonical library and explicitly extracted the singleton from the traverse solution set. The joining code received identified intervals, coverage and charge edges, a device, power, a steady-operation attestation and accounts. It did not discover the coextensive operation, infer a battery identity, or independently choose which scientific inputs determined elapsed time.

Of the 27 tests, the three complete scenarios correctly rejected 48 J against 47 J and accepted 24 J and 42 J at their exact limits. Fifteen missing-link or missing-value cases remained unknown and nine alternative-interval cases remained ambiguous. Equal durations on separate intervals did not license binding. An additional pair of equal-budget accounts remained ambiguous. The API uses the sole linked account. The caller cannot independently request a different account through this interface. Support for explicit account-specific requests should not be inferred.

The original adapter did accept absent identity keys as matching and allowed Boolean true to alias integer 1. It also discarded a named assumption when composing the operational request. These were added boundary probes outside the 27 frozen cases.

## Selection and accounting

The first held-out seed at nominal size 1,000 exposed a useful contrast. Each run has 21 snapshots with two goals per snapshot. The table counts examined producer rows over the complete stream. The incremental column is descriptive only because that arm failed the independent gate.

| Regime | Scan | Role | Composite | Incremental |
|---|---:|---:|---:|---:|
| Electric, unrelated | 65,481 | 126 | 120 | 87 |
| Electric, crowded | 65,481 | 19,929 | 120 | 87 |
| Electric, wide same context | 65,481 | 19,929 | 14,265 | 8,574 |
| Flow, unrelated | 45,552 | 84 | 78 | 57 |
| Flow, crowded | 45,552 | 19,929 | 78 | 57 |
| Flow, wide same context | 45,552 | 19,929 | 14,253 | 8,562 |

Exact context keys eliminate explicitly incompatible postings. They cannot bypass checks of reachable competing alternatives. The wide stress condition repeats the same executable relation and bindings. These synthetic rows do not represent independent bodies of learned knowledge. A conventional system could coalesce certified identical arithmetic while retaining separate provenance. The wide case therefore measures the cost of the chosen record organization and provides no lower bound for conventional retrieval.

The main test matches supplied context, operations and active observations across arms. It includes maintenance, retrieval, validation, serialization and rebuilding the index. The measured per-arm totals exclude common canonical loading, workload generation and oracle construction. Verification compares against precomputed answers. Traced allocations begin after canonical loading and producer construction. The archived replay checks just the first snapshot per restoration. The 100,000-row subset contains only two seed blocks. Do not infer robust uncertainty at that scale, or broad cognitive improvement from warm retrieval counts.

I independently reran 940 earlier expectations, the 288 Cycle 122 requests plus the 56 Cycle 123 reviewer scenarios and 1,024 inverse probes, and the 178 Cycle 123 shared-arm requests against a JSON-restored model. No discrepancy in the unchanged canonical model was observed.


## Separate post-repair evaluation

The repair at `0015f38` evicts the changed key itself before traversing its dependents. The [repaired log](reviewer-repaired.txt) shows zero mismatches across all 528 ordered electrical checks and the correct inconsistent result for the two-update reproducer. Both invalid identity tests were rejected. The supplied assumption was preserved as conditional. All 27 semantic cases remained correct.

The [additional checker](reviewer-repair.py) evaluates every ordered pair on an 18-state grid of positive or missing measurements, in all six producer orders, holding context fixed. The 1,944 transitions yielded 648 unknown, 972 resolved and 324 inconsistent outcomes, all matching independent arithmetic. It also rebuilt the full model and postings from serialized rows and replayed all 21 snapshots for the first seed across two families, three regimes and four strategies, yielding 504 matched snapshots at nominal size 1,000.

This is diagnostic evidence on a repair informed by the failures. The original promotion gate remains failed. No corrected economic advantage follows from the locked timings.

## Reproduction

Run from `docs/f124` with assertions enabled. Counter columns in the logs are retrievals, examined rows, activated rows, attempted executions, evictions and traversed revision edges.

```sh
original="$(mktemp -d)"
for module in siege activation grounding; do
  git show "36971c6:docs/f124/$module.py" > "$original/$module.py"
done
python -B reviewer.py "$original" | diff -u reviewer.txt -
( python -B reviewer.py && python -B reviewer-repair.py ) | diff -u reviewer-repaired.txt -
```
