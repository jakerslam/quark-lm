# Cycle 122 · Capability Density II

Concept now solves six additional structured objectives using seven typed definitions and ten role contracts. It passed all 288 generated cases across those objectives and preserved all 940 historical operational expectations. The independently specified direct tests covered five objectives. A withheld cross-domain objective worked after three extra role connections were supplied outside the canonical catalog.

[Initial capability gaps](gaps.md) · [Independent review](independent-review.md) · [Working lift request](lift-example.json) · [Regression results](regression.txt)

## Capability and knowledge ledger

| Previously unsupported objective | Minimum retained addition | What it enables |
|---|---|---|
| Signed linear acceleration | Typed Newtonian force-to-acceleration ratio and one contract | Exact signed and fractional acceleration from net force and positive inertial mass |
| Inertial mass | Typed inverse and one contract | Calibration from positive nonzero force and acceleration magnitudes |
| Steady DC resistor dissipation | Three typed producers and three contracts | Any pair of voltage, current and resistance can suffice. When all three are known their independent predictions must agree. Existing terminal power and Ohm's law are reused. |
| Fill time from an observed volume | One role contract | Reuses constant-inflow duration without constructing a rectangular geometry. |
| Ideal lift deadline | Guarded lift-work wrapper, one energy-duration definition and three contracts | Combines an existing work law, constant useful mechanical power and an existing deadline relation. Weight and rise are nonnegative. |
| Constant-load runtime | One role contract | Reuses the lift's exact energy-to-duration relationship for electrical energy. Usable energy and positive steady load power are supplied. |

Lift work and lift duration can also be queried as intermediates. These objectives are known-law engineering additions. Mass and acceleration get distinct unit tags. There are still eight packs. The electrical and lift cases are idealized quantitative relationships, with no equipment or safety inference.

The main experiment uses 48 seeded instances per objective. The reference checks use exact arithmetic and include an energy inequality evaluated independently from the lift recipe. The independent reviewer separately specified 25 direct and four transfer requests before lock. Twelve direct determinate cases passed and 13 safely declined. The reviewer also tested 165 signed and zero electrical combinations against consistency with a finite positive resistance. All 59 valid cases returned correct power. All 106 impossible cases were rejected.

## Formulation and transfer

The existing requirement interface still compiles ordinary single-producer recipes. The conventional alternative evaluator checks demand-reachable producers in dependency order, settling each role once. It executes each viable branch through the canonical evaluator. Agreement is checked before a downstream comparison can hide a conflict. The single-producer ablation returned 0 W for an impossible voltage/current/resistance triple. The full graph rejected it.

An explicitly labeled assumption makes a successful result conditional. Missing facts produce unknown, duplicate observations produce ambiguous, failed physical guards block execution, and conflicting viable routes produce inconsistent. Broken registry definitions, cycles and malformed inputs are errors. Some invalid and incompatible observations share a status depending on which branches are available. In particular, the mass inverse safely blocks both a zero/zero underdetermination and a nonzero/zero contradiction. It does not return a physical solution set for those cases. Structured role labels still carry authority, and a caller who mislabels a same-unit fact can get a different answer.

The reviewer withheld a requirement for simultaneously filling a rectangular tank by a deadline and powering a resistor throughout the fill within a shared energy budget. At the implementation lock the objective was unsupported. Three reviewer-supplied connectors bound fill duration to heating energy, heating energy to a budget comparison, and that comparison to a deadline conjunction. Three determinate cases and a nested conflict passed using the already existing execution machinery. A fresh interpreter replayed the exported closure of 13 definitions and 10 role contracts. No task-local executable definition was introduced. The reviewer supplied the objective topology and premises, so this demonstrates execution of unfamiliar compositions with explicit semantic connections.

The late battery-runtime exercise reused the same energy-duration relationship without changing the evaluator. No autonomous relationship or role construction was attempted or promoted. The most consequential capability gap remains establishing trustworthy semantic bindings and scope from observations. The next expansion should test competing rate/accumulation objectives across electrical, flow and motion problems, including unknown and nonunique inverse outcomes and independently verified applicability.

## Footprint and matched cost

The [matched benchmark](matched.py) alternated fresh process pairs on 344 archived bound recipes and 192 archived role requests. [Raw trials](matched.json) and [medians](matched.txt) record both sides. Source bytes cover all Python files in the canonical runtime directory. Retained and peak memory use Python allocations measured by tracemalloc. CPU excludes interpreter startup and imports. Loading includes validation of definition evidence and role catalog construction. Restoration times include parsing the exported model and validating it again.

| Metric | Cycle 121 | Cycle 122 |
|---|---:|---:|
| Executable definitions | 35 | 42 |
| Runtime source bytes | 39,788 | 44,032 |
| Knowledge-pack bytes | 24,475 | 30,167 |
| Role metadata bytes | 1,028 | 1,830 |
| Compact portable definition bytes | 10,708 | 13,365 |
| Model and roles retained bytes | 96,972 | 122,517 |
| Model and roles load peak bytes | 129,626 | 161,188 |
| Query peak bytes, 344 answers and 192 plans held together | 1,125,112 | 1,131,040 |
| Initialization CPU, ms | 5.82 | 7.77 |
| Definition restoration CPU, ms | 4.03 | 3.92 |
| 344 bound recipes CPU, ms | 62.86 | 59.25 |
| 192 formulations CPU, ms | 6.82 | 7.67 |
| 192 formulated recipe execution CPU, ms | 13.39 | 15.12 |
| 536 reference checks CPU, ms | 9.16 | 10.62 |

The paired sample shows a larger resident library and a higher initialization cost. The archived formulation and formulated execution medians rose about 13%. The 344 already-bound requests were slightly faster in this sample. This is a local benchmark, with no production performance claim.

The [new tournament](tournament.txt) compares demand resolution with precompiled conventional forward dataflow given the same semantic edges, observations, evaluator and conflict checks. Both solved 288/288. The [explicit plan control](explicit.txt) measures warm execution with all appropriate paths already supplied and separately charges preparing those plans. The reviewer also used a direct resistor consistency calculation as a conventional constraint control. These results establish no distinct reasoning-economics advantage for backward formulation. Profile of the full tournament showed export/restoration, especially deep copying and validation, dominated the test harness. Ordinary execution excludes those deliberately repeated closure checks. Among query phases, execution was larger than formulation on the matched workloads. No persistent caching was added.

We retained the ordinary exact evaluator, eight-pack layout, planner and knowledge store. Fill required metadata only. The electrical rules compose existing terminal power and current where possible. Lift guards wrap existing work, and one inverse duration law supports both mechanical and electrical objectives. A single-producer simplification failed the contradiction control. No global formulation search, new planner or parallel knowledge authority was added.

## Replay

Use an ordinary Python interpreter with assertions enabled. Run from the directories shown below. The baseline is `96882d0` and the core implementation lock is `6717bb9`.

```sh
cd docs/c122
python tournament.py
python controls.py | diff -u controls.txt -
PYTHONPATH=../synthetic/cumulative python reviewer.py | diff -u reviewer-after.txt -
python matched.py --baseline "$C121/docs/synthetic/cumulative"
python explicit.py
cd ../c119
python prior.py | diff -u ../c122/regression.txt -
```

To run the shipped example from `docs/synthetic/cumulative`, use `python formulation.py ../../c122/lift-example.json`. The [review script](reviewer.py) and [fresh-process control](controls.py) show how to replay the withheld cross-domain composition. The historical Cycle 121 formulation artifacts can be rerun on their pinned checkout, where the earlier single-producer registry format is available.
