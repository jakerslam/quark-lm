# Cycle 119 · Event-directed reasoning and computational elimination

**Exact event intervals eliminate forced idle ticks, with no demonstrated advantage from reusing the cumulative knowledge layer over ordinary arithmetic.** The proof permits jumping only across waits where no action is legal and the goal is false. When an action is legal, the search still considers waiting one tick. It never forces the first legal action.

[Foundations 119 and proof](../f119/README.md) · [Independent review](independent-review.md) · [Acquisition ledger](acquisition.md) · [Dependency inventory](inventory.md)

## What changed

The verified baseline is Cycle 118 e7a443f484f3fe70f4198dd2b7200d887acff463. The candidate evaluates exact integer preimages on the idle trajectory using signed rates, temporal bounds, action guards and action effects. It locates the first possible decision without stepping through every intermediate state. The conventional control calculates the same event with an independent integer inequality routine.

All six arms matched on 108 distinct benchmark worlds, including transportation, scheduling, access, and scaled waits. There were 36 optimal, 62 scoped infeasible and 10 unknown outcomes. A separate optional-action probe distinguishes a feasible known witness from exhausted or uncertain optimality. All earlier outcomes and witness formats were preserved across 940 archived requests. The independent reviewer matched all six arms on 2,024 further distinct worlds and checked exact rounding, small budgets and compressed replay.

## What eliminated work

|World|Cycle 118 exact|Interval specialization|Independent integer events|Interpretation|
|---|---:|---:|---:|---|
|Sparse, 16,384 idle ticks|16,385 expansions, 76.40 ms|3 expansions, 0.056 ms|3 expansions, 0.048 ms|Numerical guard onset is found without ticks. The release-only arm still expanded 16,386 states.|
|Mixed, 64-tick scale|125 expansions, 0.55 ms|30 expansions, 0.37 ms|30 expansions, 0.43 ms|Intervals skip some gaps while retaining actual choices.|
|Dense, 1,024-tick scale|1,025 expansions, 4.89 ms|1,026 expansions, 13.43 ms|1,026 expansions, 13.85 ms|An always available action prevents the proof. Interval computation becomes overhead.|

CPU figures include search, witness construction and independent compressed replay. The exact arm uses the canonical runtime and compresses its emitted unit ticks for matched output. The candidate arms are experimental Python search with raw reachable-state checks. Their small differences in expansion counts arise from equal-time traversal order. Diagnostic instrumentation is included. Warm model costs, compilation costs, and separately traced allocations are recorded in the raw data. These are controlled workload contrasts, not a broad speedup claim.

At 16,384 ticks, the serialized action witness went from **387,408 bytes to 45 bytes**. On a separate check, independent replay took about 17.55 ms for ticks and 0.006 ms for the interval witness. The tick verifier consumes an already reconstructed trace. Run-length re-expansion still costs linear work and is recorded separately. The cumulative model continues returning its original witness format.

## Compositional result and decision

The experiment reuses the existing portable `math.difference` and `math.ratio` definitions. Interpreted dispatch consumed a median 39.65 ms across 1,536 event probes. Checked specialization took 7.02 ms, plain rational arithmetic 7.98 ms, and a matched integer scalar adaptation 6.47 ms. The measured retrieval, validation and binding cost was about 0.142 ms for that microbenchmark. Specialization repaid its setup after about seven probes versus interpreted composition alone. It showed no recurring advantage over the integer control. An independent scalar control also favored integer division.

No operational optimization was promoted. The skip proof is sound in the declared scope and useful on long and mixed waits. The dense negative result, output-contract change, and lack of advantage over an ordinary control argue for keeping these mechanisms as research artifacts until an opt-in use case repays the full cost. The canonical model remains at 35 executable definitions, 25,962 Python source bytes and 24,475 pack bytes. No runtime dependency or source was added there.

The next question is whether a cheap structural certificate can select profitable jumps without repeatedly testing densely available actions. The simplest target is safe removal of true identity actions or a request-level gate that falls back to exact search after repeated zero-length opportunities. Compare to conventional integer intervals with the same permissions. The accepted experiment does not demonstrate autonomous discovery or computational compounding.

## Reproduce

From docs/c119 with Python 3.12 and assertions enabled:

```sh
python bench.py > run.txt
python report.py > summary.txt
python micro.py > micro.json
python witness.py > witness.txt
python adversarial.py > adversarial.txt
python prior.py > prior.txt
python legacy.py > legacy.json
```

[Inputs](worlds.jsonl) · [Raw arm traces](raw.jsonl.gz) · [Scaling results](summary.txt) · [Arithmetic microbenchmark](micro.json) · [Witness check](witness.txt). Production and the canonical operational model are unchanged. Independent review was performed in the same research environment. There was no external replication.
