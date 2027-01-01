# Foundations 116 · Demand-driven state representation

The concrete bottleneck was eager Cartesian expansion. In charging chains of 12, 24 and 48 locations, the eager alternative instantiated complete bounded states using an independent transition compiler, encoded action IDs as intermediate graph vertices and ran the existing shortest-route host. Demand evaluated guarded transitions only for reached exact states. Both used the same facts and deadlines, returned verified witnesses and matched elapsed optima. The eager lowering uses extra graph vertices for exact action identity, which contributes to the overhead.

|Locations, capacity|Demand expanded states|Eager graph arcs|Demand CPU|Eager CPU|Demand peak|Eager peak|
|---|---:|---:|---:|---:|---:|---:|
|12, 20|113|989|1.15 ms|6.25 ms|20.5 KiB|259.7 KiB|
|24, 32|517|3,705|4.91 ms|30.14 ms|63.3 KiB|1,369.9 KiB|
|48, 48|1,788|12,057|16.65 ms|143.24 ms|291.8 KiB|5,134.0 KiB|

These are five-repeat median CPU, separate tracemalloc peak and single formulations at each size. Both arms include representation and witness replay. The eager arc count and demand state count measure different things. The return value is equivalent. Its serialized length is recorded separately. The demand advantage is established lazy generation and source indexing, with no distinctive Concept claim.

**Negative result.** Parent pointers were slightly faster at the largest tested chain than copying the full path into each heap entry. They used more memory in all three cases. At 48 locations the full-history version peaked at 160.5 KiB versus 291.8 KiB for predecessor storage. This workload has a small peak frontier of 68 and short paths. The parent map retains many more explored nodes. Keep compact witness output and the familiar predecessor routine for now. There is no general memory improvement claim. The history variant is an internal diagnostic switch and not a second public API.

Exact-state coverage avoids assuming that more charge always helps. With a non-saturating fixed-size recharge, a return cycle can make a charge legal. The verified optimum in the cycle example requires the same location to recur with a different energy state. Do not import a static route Pareto rule into this operating model.

Scaling still grows with the reachable product of state variables. Intermediate time windows, shared uncertainty and wider interacting configurations have not been priced. Profile a real clock-dependent task before adding heuristics or factored search. [Raw scaling rows](../c116/scaling.jsonl) · [Engineering report](../c116/README.md)
