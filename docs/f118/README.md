# Foundations 118 · Wait expansion under changing resources

[Operational contract](../c118/README.md) · [Tourney data](../c118/scaling.jsonl)

The measured bottleneck is real in long idle stretches. When idle alters resource levels, a legal wait creates a different state at a new time. The Cycle 117 earliest-time proof no longer applies. Dropping the later copy of the same physical state loses the permanent transport counterexample.

We tested a separate simple release jump. When no known action can start before the minimum declared release, and the goal does not reference any idle-changing slot, there is no legal action or goal in the open interval. Constant signed deltas keep each variable between its endpoints. The jump can therefore reconstruct the same legal unit ticks, or reject the full jump if it hits a bound and nothing can happen earlier. This prototype uses only fully observed availability. It preserves one explicit action per unit wait in the returned witness and charges expansion, construction and independent replay. It delegates every other time step to exact time-state search. A jump to the next release without the goal restriction could miss a valid goal reached by waiting alone. A jump based on the currently true guards alone could miss a guard enabled by an intermediate tick.

|World|Arm|Expanded|CPU ms|Peak KiB|
|---|---|---:|---:|---:|
|Release at 2,048|Integrated|2,049|10.30|762|
|Release at 2,048|Conventional exact heap|2,050|8.02|1,121|
|Release at 2,048|Conservative release jump|3|2.19|135|
|Release at 512, with an early zero-duration action|Integrated|513|2.88|68|
|Release at 512, with an early zero-duration action|Conventional exact heap|514|2.69|128|
|Release at 512, with an early zero-duration action|Conservative release jump|514|2.92|128|

Numbers use five repeats and separate tracemalloc. An exact-time tie can change which states are popped before the first goal. Equal elapsed optima and witness replay are the correctness match. Output remains about 45 KB in the longest example because the requested witness preserves every tick. The peak figure includes construction of the witness and verification. No timing win over ordinary exact-time search is claimed for the integrated planner.

Keep the event rule outside the canonical model until the cost of long waits appears in a mixed operational corpus. A next iteration could derive exact intervals for changing numerical guards and emit a verified run-length wait witness. Both require careful equivalence tests. This scoped negative result avoids an extra temporal subsystem while identifying a useful optimization when the premises actually hold.
