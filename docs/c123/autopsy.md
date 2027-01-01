# Cycle 123 baseline and development targets

Published Cycle 122 was verified at `e9d9d72`. Its signed acceleration law already supports force along one axis. Its positive-magnitude mass inverse blocks both 0 N / 0 m/s² and 5 N / 0 m/s². The first admits every positive mass. The second admits none. Keep the old numeric objective for callers expecting a quotient and add a separate set-valued objective.

The model already has an exact linear solution set with singleton, all and empty tags. A proportional inverse is the zero-offset case. Intersect its result with the unknown's allowed domain. Verify singleton results by substitution. For zero coefficient the original equation is an identity or a contradiction regardless of the candidate, so finite sampling does not justify the complete set.

| Frozen target | Problem stated before implementation | Reference |
|---|---|---|
| Mass alternatives | Cart stationary with zero net force, then zero acceleration under 5 N | Every positive mass, then no mass |
| Required inflow rate | Deliver 17 m³ in 6 s at a constant rate | 17/6 m³/s |
| Consistent draw | Consume 19 J in 4 s at constant draw | 19/4 W |
| Elapsed uniform travel | Move −9 m along an axis at −4 m/s | 9/4 s |
| Net transfer | Inflow 4 m³/s and outflow 7 m³/s for 3 s | −9 m³ net change, with no inference about initial volume or feasibility |
| Sequenced electrical work | Two intervals draw 6 W for 4 s and 2 W for 5 s. Budget 33 J | 34 J total and budget fails |

Existing product bodies in energy, work and scalar arithmetic are computational relatives. Work need not be a rate-times-time calculation. Energy budgets and time deadlines use related order comparisons with different unit and semantic restrictions. The new direct constant-rate relationship should share a scalar computation while preserving typed wrappers. Net transfer is signed. Draw and supply magnitudes are nonnegative. Interval start timestamps are not durations.

The Cycle 122 transfer supplied three connectors. Sharing a duration expressed a problem fact about concurrency. Comparing consumed energy against the applicable budget expressed both a reusable computation and a task-specific binding. Conjoining successful checks expressed the objective. None of these facts follows solely from the units of the available measurements.
