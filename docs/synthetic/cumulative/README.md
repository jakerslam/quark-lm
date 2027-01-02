# Canonical synthetic Concept model

[Manifest](manifest.json) · [Cycle 114 evidence and playbook](../../c114/README.md)

This experimental model is loaded from independent domain packs. Its formulas use declared input and output quantities, explicitly referenced dependencies and a small practical host vocabulary. Definitions contain bounded evidence, scope and provenance. Former-format knowledge remains accessible at the source paths in the manifest under native validation. It is separate from the new typed recipe runtime.

From this directory:

```sh
python model.py inspect
python model.py inspect electrical
python model.py export electrical.parallel electrical.current
python model.py solve ../../c114/delivery-example.json
```

Use `Model(json.loads(exported_text))` to restore an exported closure. Standalone packs load their dependency closures. `build.py` is the source generator for the existing JSON data. A problem specifies typed facts, named invocation steps and output goals. A fact is a pair of a quantity tag and value. Exact fractions may use an object with a `fraction` pair. Duplicate producers, incompatible bindings and cyclic reachable recipes are rejected. Unknown referenced facts yield an unknown status. An unreachable route is a legitimate route output and blocks a later request for its duration. Traces record evaluated values. External checks establish verification.

The recipe format describes a preformulated problem. It has no implicit unit conversions, dynamic solver dispatch, alternative producers, generalized theorem prover or automatic authority for supplied facts. Legacy scopes and present SI scopes are distinct.

## Cycle 115

`algorithms.resource_route` resolves directed alternatives with integer seconds, integer joules and per-edge clearance. Input edge rows are `[id, from, to, seconds, joules, clearance]`, with null marking a missing edge observation. The operator minimizes elapsed time and then consumed energy within the given limits, returning an exact edge witness when supported. Missing facts can leave optimality unresolved. See the [contract and benchmark](../../c115/README.md).

Use `python model.py solve ../../c115/route-example.json --compact` to omit the intermediate trace while retaining results and operation counts. Full tracing remains the default.

## Cycle 116

`algorithms.guarded_plan` accepts a bounded integer state problem and an expansion cap. Supplied actions have static Boolean or unresolved availability, conjunctive guards, simultaneous assignments or increments and nonnegative durations. The solver returns a scoped status, elapsed time, action IDs and final values for verified witnesses. No clock-valued action guards or implicit recharge semantics are supplied.

Try `python model.py solve ../../c116/charging-example.json --compact`. The [Cycle 116 contract and evaluation](../../c116/README.md) explain bounds, uncertainty and exhaustion.

## Cycle 117

Existing `algorithms.guarded_plan` actions may declare nonnegative integer `earliest`, `latest_start` and `latest_finish` bounds. All boundaries are inclusive. Waiting is implicit and changes no physical state. Timed results return `[action_id, start, finish]` entries, while old untimed requests keep their action-ID lists. Static optional availability is supported. Unknown time bounds, resource-consuming waits and autonomous events are outside scope.

Try `python model.py solve ../../c117/charging-example.json --compact`. The [Cycle 117 contract](../../c117/README.md) explains exact replay, dominance and supported statuses.

## Cycle 118

Guarded state problems can add `idle`, a map of bounded state-slot names to signed integer deltas per idle tick. Nonzero idle generates explicit one-unit `$idle` actions and keeps distinct time/state pairs. Ordinary actions do not apply idle deltas during their durations. Each step must satisfy bounds and the global deadline. Empty or all-zero idle keeps the Cycle 117 free-wait contract.

Try `python model.py solve ../../c118/transport-example.json --compact`. The [Cycle 118 report](../../c118/README.md) describes uncertainty, output format, and independent costs.

## Cycle 122

The optional [formulation interface](formulation.py) can bind six additional objectives over exact typed observations. The [Cycle 122 report](../../c122/README.md) gives physical scopes, portable replay and measured costs. Try `python formulation.py ../../c122/lift-example.json` from this directory.

Each producer is still an ordinary canonical definition. When several producers are reachable, formulation returns an executable alternative plan and `solve` checks the values at each intermediate role. The registry groups producers by role. Caller-provided facts need explicit role names and may only bind observed leaves.

## Cycle 123

The [Cycle 123 model](../../c123/README.md) adds constrained inverses, signed net volume change, and two-interval energy feasibility. The structured formulation interface uses explicit constant-rate attestations where needed. A mass solution is tagged as `["singleton", value]`, `["domain", "positive"]`, or `["empty"]`. Quantities whose valid domain includes zero can return `["domain", "nonnegative"]`. Try `python formulation.py ../../c123/plan-example.json` from this directory.

## Cycle 126

The [Cycle 126 report](../../c126/README.md) introduces an ideal mixed series-parallel circuit and signed constant-acceleration kinematics. The canonical resolver uses the existing typed roles and execution contract. Run `python ../../c126/integration.py` from this directory to replay the linked reservoir, circuit and motion example.
