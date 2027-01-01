# Cycle 122 capability gaps

Reference problems were chosen before changing the runtime.

| Task | Observations and independent reference | Cycle 121 gap |
|---|---|---|
| Determine signed acceleration of a loaded cart | Net force −15 N, inertial mass 6 kg. Newton's second law gives −5/2 m/s². | Missing typed relationship and roles |
| Infer inertial mass from a calibration run | Net force and acceleration magnitudes 21 N and 3 m/s². Mass is 7 kg. | Missing typed inverse and roles |
| Estimate heater dissipation from an ammeter and resistance | 3 A through 5 Ω. Joule heating is 45 W. A 15 V observation independently gives 45 W. | Missing resistance path and alternative handling |
| Determine loose-container fill duration | 11 m³ delivered at 4 m³/s. Duration is 11/4 s. | Existing law, missing roles for volume observed directly |
| Decide lift deadline at constant useful mechanical power | 24 N weight, 5 m vertical rise, 8 W useful power. Ideal work is 120 J and duration is 15 s. A 14 s window fails. | Existing work and deadline laws, missing power inversion and bindings |

Stress controls include zero divisors, missing alternatives, equal and disagreeing power predictions, independent same-unit distractors, and closure replay. The ideal lift assumes quasistatic lifting and ignores losses, startup and stopping. All resistor observations must refer to the same passive resistor and steady DC operating point. Complete transfer objectives will come from the reviewer after the core is locked.

A late reuse probe asks how long an ideal power supply can sustain a 9 W load with 47 J usable energy. The exact result is 47/9 seconds. Cycle 121 marks `battery.runtime` unsupported. The energy-to-duration relation already exercised by the lift suffices with one extra electrical role binding. The supplied energy excludes inaccessible reserve and conversion losses. The load draws constant positive power.
