# Do reasoning traces outperform generic generation?

## Protocol fixed before comparison

Replay all 30 framework cases. Add three paired cubic and three paired inverse-square cases using seeds 56–58, eight states from 1–10, query (6,4), baseline s+a and hidden correction zero or twice the action deviation from s³+2s+5 or 7/s²+3. Score perfect prediction on all 20 independent points per case. Primary contrast is ordinary first-hit traces versus input-only breadth-first generation at the same charged candidate and operation ceilings. Also compare an input-only forward scheduler and the previous extended collector at 400 candidates and 100000 operations. Secondary transfer test uses ordinary traces from solving s+a³ on separate coordinates, with controls matched to that solve. Include failed forecasts and unchanged baselines. Inspect changed worlds separately. Use the same prior challenge procedure, one observation maximum, 50000 downstream work units per arm. No second-probe extensions. A useful advantage should survive both controls and extend to fresh changed worlds. These small correlated fixtures support descriptive comparisons only.

## Results

At base 4f2ccc0 with the local post53 investigations, run
`python3 -m concept.benchmarks.post53_generator_control > docs/concept_post53_generator_control.json`.
The ordinary solution is shared across conditions. The trace includes failed attempts. Extended collection suppresses exact answers and keeps extra alternatives. The transfer source solves a separate cubic in the action variable. Breadth enumerates by operator count with commutative symmetry removed. Forward uses the scheduler with a dummy unreachable target and residual joins disabled. Both generators receive only source coordinates. All sources use the same four operators and five leaves. Caps count scheduler evaluations including leaves and Work charges, excluding queue management. They do not equalize wall time. The trace can be a sunk cost when an ordinary solve was already required.

Perfect corrections on the 12 earlier changed worlds and six new changed worlds follow. Every arm preserved the 21 unchanged worlds and failed all three squared-error stress cases. Abstentions revert to the shared baseline.

| Source budget | Trace | Breadth | Forward |
|---|---:|---:|---:|
| First solution (median 11 candidates) | 0/18 | 3/18 | 3/18 |
| Extended (400) | 9/18 | 9/18 | 9/18 |
| Separate cubic solution (289) | 9/18 | 9/18 | 9/18 |

The controls found the square early. The ordinary solve reached a sum via subtraction and doubling, leaving little useful diversity. Extended and transfer successes were identical across sources on corners, squares and interactions. All six new changes failed in every arm. A probe at the query state can fit the wrong scale perfectly. For example on reciprocal cases the residual s(a−3)−7 needs a coefficient 2/s. A constant learned at s=6 fails elsewhere. The inverse-square failures also require state-dependent rescaling of the selected residual. The prior two-probe extension was excluded.

A retrospective rank check on cube_56_2 found s³ at position 144 in extended traces and forward generation, and 91 in breadth. The first two exhausted downstream work. Breadth accepted an earlier residual proportional to the true deviation divided by s. Thus even having the right expression available did not ensure recovery.

Two runs agreed on every common non-timing field. In the archived replay median extended source generation took 36.1/16.3/22.4 ms for trace/breadth/forward. Challenge totals over 42 cases were 1291/951/1299 ms respectively. These are descriptive Python timings with fixed arm order, excluding scoring and diagnostic ranking. No accuracy premium emerged for mining whole traces. The next test should compare verified intermediate dependencies against generic features while varying the probe state independently. This study leaves learned selection and cross-domain transfer open.
