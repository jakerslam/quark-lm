# Foundations 117 · Safe waiting compression

The trigger was repeated enumeration of unchanged physical states while the clock advanced to distant release times. The scoped solution is conventional earliest departure with free waiting. It uses the current physical state and earliest elapsed time, avoiding an extra clock coordinate in the visited key. [Proof and operational scope](../c117/README.md)

The measured corridor has release intervals, later alternatives and reversible detours. Four arms replay the same final objective and timestamp witnesses. The independent exact arm advances integer time and performs zero-duration closure. The eager arm constructs all physical-state/time pairs plus action identity nodes, then calls the original shortest-path host. A separate conventional demand implementation scans all supplied actions, jumps directly to legal starts and retains earliest arrival. The model variant uses typed invocation, indexed guards and predecessor reconstruction. Known availability only is used for this scaling comparison.

|Largest corridor, 12 legs with 24-unit spacing|Work|Median CPU|Python peak allocation|
|---|---|---:|---:|
|Integrated temporal model|12 expanded, 35 generated|0.43 ms|13.9 KiB|
|Conventional free-wait Dijkstra|12 expanded, 35 generated|0.48 ms|2.2 KiB|
|Explicit-time reference|1,873 expanded, 3,549 generated|40.29 ms|123.1 KiB|
|Eager time-expanded graph|8,036 graph vertices, 11,923 arcs|111.31 ms|3,725.7 KiB|

All arms charge input preparation, waiting treatment, witness construction and independent replay. Model loading is outside the warm tournament and measured separately. Each CPU figure is the median of three repeats. Allocation tracing is separate. The explicit oracle's frontier counts the current layer queue. Heap frontiers count live and stale queue entries together, so these counters are not directly comparable. Eager representation size includes identity vertices and graph edges. The model's type checking and returned diagnostics differ from bare procedures. The timings provide implementation diagnostics and do not establish an advantage over the conventional compressed algorithm.

The no-wait counterexample is decisive for scope. Explicit time with later arrivals finds a route that a first-arrival-only algorithm without waiting loses. The current public operator always assumes free waiting. Keep that small contract until a real task requires resource-consuming waiting or events. Do not infer that explicit timed states can always be discarded. [Raw scaling records](../c117/scaling.jsonl)
