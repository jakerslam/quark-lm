# Earlier work and provenance

The original Foundations 105 workspace, scripts and raw traces could not be recovered from the visible workspace, Git refs or session history. This table records results from the user-supplied progress transcript. They are separate from the new continuation measurements.

|Earlier work|Reported result|
|---|---|
|Planner corrections|The prototype could rotate past the deadline or omit transitions anchored on unknown state. The corrected version matched a separate reference on 240 cases.|
|First cross-domain panel|One of 39 successful plans used rotation.|
|Harder delivery|14 of 53 successes depended on rotation. More deadline time rescued 14 initially impossible cases. Conventional caching cut mean CPU from 10.79 to 5.72 ms at unchanged search work.|
|Revision|Invalidating the chosen object yielded 41 alternative plans and 12 failures across 53 successful cases.|
|Combined planning|At 3,000 states, checking irreversible choices settled all 40 cases. Disabling it left 16 unresolved, all settled at a higher cap. A* with the check averaged 641 states. Its ablation left 10 negative cases unresolved.|
|Fixture audit|The 80 harder delivery and 40 combined cases had distinct specifications. The abstraction panel used nine distinct inputs across 24 runs.|

[Cycle 104](https://github.com/jakerslam/quark-lm/blob/8b1015f/docs/c104/README.md) remains the published confirmatory report. Its archived reporter reproduced 4.737% paired savings against source memoization across 48 histories, with a 95% interval of −1.098% to 10.865%. The 20% economic test failed. The separate post-lock scope probe found useful local transport in all 12 partial systems after revision. The archived statistics were replayed without retiming the trials or rerunning the scope search. [Replay](c104-replay.txt)
