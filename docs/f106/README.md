# Foundations 106 · Demand-driven computational activation

The shared planner can defer movement grounding until the object, location, orientation and fuel binding are available. Across 120 exploratory cases, all five implementations matched an independent raw-fact oracle on optimum, impossibility and unknown status. On the sparse panel, demand-driven execution generated 202 movement actions per query versus 15,721 with warm eager grounding and used 4.45 versus 321.26 ms mean end-to-end CPU. Conventional memoized successor generation used 5.89 ms there and was faster than demand-driven execution on the coupled panel. This supports deferred binding over materialization on the tested workloads. It establishes no architectural advantage over lifted planning.

[Method and ledger](method.md) · [Full tournament](results.txt) · [Lifecycle](lifecycle.txt) · [Phase II](phase2.txt) · [Proposed Cycle 106](protocol.md)

## Results

|Panel|Warm eager CPU ms|State-conditioned lazy|Conventional lifted|Demand-driven|
|---|---:|---:|---:|---:|
|Sparse catalog and disconnected arcs|321.26|10.26|5.89|4.45|
|Dense alternatives|18.89|2.53|1.54|1.13|
|Normal resource tasks|8.34|3.54|2.19|1.94|
|Coupled resource, orientation and timing|3.13|1.16|0.84|0.91|
|Small impossible systems|0.45|0.22|0.23|0.11|
|Missing clearance|0.82|0.68|0.66|0.65|

Measured costs include loading as applicable, building indexes, planning, replay and serialization. A separate complete-binding eager posting comparison gave 7.19 ms versus 2.95 ms warm demand on 48 ordinary cases. Warm demand shared validated scoped definitions. Cold demand, including manifest reconstruction, averaged 5.35 ms. An independently restored package replayed its finite evidence for 0.58 ms per restore. The quoted packet sizes are serialized planning data and exclude process overhead and the library.

One session-scoped cache retains checks of immutable expression calls. The revision probe kept 3,938 binding keys, dropped 288 associated with the edited source room and checked all 48 outcomes against complete rebuilding and raw-fact enumeration. Reusable scalar evaluations remained valid with the same definition and operands. Planning frontiers were rebuilt. A changed definition requires a fresh validated library and cache. No cross-version evidence is accepted based only on an ID.

## Phase II campaign

Added four supplied composites and five manifests. The four-domain delivery experiment had 29 verified plans and 51 impossibilities. Removing object qualification made six additional cases solvable. Removing the second aperture condition added eight. Removing the added resource or window prefilter had zero effect. The existing search already models fuel and temporal windows, so the new exports did not independently add demonstrated reasoning capacity there. The initial generator produced 80 impossible cases. Its aggregate is preserved in [phase2-pilot.txt](phase2-pilot.txt). The revised panel includes a deliberately feasible interaction family, so these counts are exploratory.

The smallest supported representation is a finite law, a scoped executable expression, a binding and a generic search agenda. Keep action grounding and scalar cache as derived views. Temporal and object reasoning still depend on supplied encodings. Object classification is separate from instance ID. Mechanics remains a follow-up for which prior geometry, capacity, temporal and object laws are available.

## Replay

Run these commands in docs/f106 using Python 3.12. The scripts regenerate their research outputs. Production sources and the published 105 baseline are outside the change.

```sh
python study.py > results.txt
python phase2.py > phase2.txt
python lifecycle.py > lifecycle.txt
```

The single author performed the checks. External review and the proposed confirmatory lock remain pending.
