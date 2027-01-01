"""Source of new portable records. Review generated packs as data."""

import json
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
packs = defaultdict(list)


def A(i):
    return ["arg", i]


def H(op, *args):
    return ["host", op, *args]


def C(op, *args):
    return ["call", op, *args]


def add(key, inputs, out, body, ex, scope):
    deps = set()

    def scan(e):
        if e[0] == "call":
            deps.add(e[1])
        if e[0] in ("call", "host"):
            for x in e[2:]:
                scan(x)

    scan(body)
    packs[key.split(".")[0]].append(
        dict(
            id=key,
            version=1,
            inputs=inputs,
            output=out,
            body=body,
            dependencies=sorted(deps),
            evidence=ex,
            scope=scope,
            provenance="researcher supplied",
        )
    )


def binary(key, op, inputs, out, ex, scope):
    add(key, inputs, out, H(op, A(0), A(1)), ex, scope)


def build():
    if packs:
        raise RuntimeError("build expects fresh process")
    for n, host, inputs, out, ex in [
        ("sum", "add", ["scalar"] * 2, "scalar", [[[-2, 3], 1]]),
        ("difference", "sub", ["scalar"] * 2, "scalar", [[[2, 5], -3]]),
        ("product", "mul", ["scalar"] * 2, "scalar", [[[-2, 5], -10]]),
        (
            "ratio",
            "quotient",
            ["scalar"] * 2,
            "scalar",
            [[[1, 2], {"fraction": [1, 2]}]],
        ),
        ("at_most", "le", ["scalar"] * 2, "bool", [[[2, 1], False]]),
    ]:
        binary("math." + n, host, inputs, out, ex, "Exact rational scalar semantics")
    add(
        "math.linear",
        ["scalar"] * 3,
        "solution",
        H("linear", A(0), A(1), A(2)),
        [
            [[2, 1, 10], ["singleton", {"fraction": [9, 2]}]],
            [[0, 2, 2], ["all"]],
            [[0, 2, 1], ["empty"]],
        ],
        "Solve ax+b=c over rationals",
    )
    for n in ("and", "or"):
        binary(
            "logic." + n,
            n,
            ["bool"] * 2,
            "bool",
            [[[True, False], n == "or"]],
            "Conservative missing-input propagation by caller",
        )
    add(
        "logic.not",
        ["bool"],
        "bool",
        H("not", A(0)),
        [[[True], False]],
        "Boolean negation",
    )
    add(
        "algorithms.shortest_route",
        ["graph", "id", "id"],
        "route",
        H("route", A(0), A(1), A(2)),
        [
            [
                [[["a", "b", 3], ["a", "c", 1], ["c", "b", 1]], "a", "b"],
                [2, ["a", "c", "b"]],
            ],
            [[[], "a", "b"], None],
        ],
        "Directed multigraph with nonnegative integer costs and string vertices",
    )
    add(
        "algorithms.route_duration",
        ["route"],
        "s",
        H("route_duration", A(0)),
        [[[[5, ["a", "b"]]], 5]],
        "Known reachable route whose weights are seconds",
    )
    binary(
        "spatial.displacement",
        "sub",
        ["m", "m"],
        "m",
        [[[2, 3], -1]],
        "Signed difference x minus reference",
    )
    add(
        "spatial.distance",
        ["m", "m"],
        "m",
        H("abs", C("spatial.displacement", A(0), A(1))),
        [[[2, 3], 1]],
        "One-dimensional distance",
    )
    add(
        "spatial.area",
        ["m", "m"],
        "m2",
        H("mul", H("nonnegative", A(0)), H("nonnegative", A(1))),
        [[[3, 4], 12]],
        "Rectangle",
    )
    add(
        "spatial.volume",
        ["m", "m", "m"],
        "m3",
        H("mul", C("spatial.area", A(0), A(1)), H("nonnegative", A(2))),
        [[[3, 4, 2], 24]],
        "Rectangular tank",
    )
    add(
        "spatial.fits_axis",
        ["m", "m"],
        "bool",
        H("le", H("nonnegative", A(0)), H("nonnegative", A(1))),
        [[[5, 3], False]],
        "Nonnegative extent and aperture along a known axis",
    )
    add(
        "temporal.fill_duration",
        ["m3", "m3/s"],
        "s",
        H("quotient", H("nonnegative", A(0)), H("positive", A(1))),
        [[[24, 2], 12]],
        "Constant positive inflow",
    )
    add(
        "temporal.finish",
        ["s", "s"],
        "s",
        H("add", A(0), H("nonnegative", A(1))),
        [[[3, 8], 11]],
        "Sequential start plus duration",
    )
    binary(
        "temporal.join",
        "max",
        ["s", "s"],
        "s",
        [[[3, 5], 5]],
        "Earliest start after both supplied predecessor finish times",
    )
    binary(
        "temporal.by_deadline",
        "le",
        ["s", "s"],
        "bool",
        [[[4, 5], True]],
        "Finish no later than deadline",
    )
    for field, typ, unit in ((1, "width", "m"), (2, "weight", "N")):
        add(
            "objects." + typ,
            ["objects", "id"],
            unit,
            H("nonnegative", H("property", A(0), A(1), ["literal", field])),
            [[[[["x", 4, 6]], "x"], 4 if field == 1 else 6]],
            "Records [ID, width in m, weight in N]",
        )
    binary(
        "mechanics.moment_si",
        "mul",
        ["N", "m"],
        "N*m",
        [[[12, -4], -48]],
        "Signed perpendicular arm, static",
    )
    binary(
        "mechanics.net_moment",
        "add",
        ["N*m"] * 2,
        "N*m",
        [[[-12, 16], 4]],
        "Add torque contributions",
    )
    add(
        "mechanics.equilibrium_si",
        ["N*m"],
        "bool",
        H("eq", A(0), ["literal", 0]),
        [[[0], True], [[1], False]],
        "Zero net torque under supplied constraints",
    )
    add(
        "mechanics.required_arm",
        ["N*m", "N"],
        "m",
        H("quotient", H("nonnegative", A(0)), H("positive", A(1))),
        [[[72, 12], 6]],
        "Moment magnitude divided by positive opposing load",
    )
    binary(
        "mechanics.work",
        "mul",
        ["N", "m"],
        "J",
        [[[3, 4], 12]],
        "Constant force parallel to displacement",
    )
    add(
        "electrical.current",
        ["V", "ohm"],
        "A",
        H("quotient", A(0), H("positive", A(1))),
        [[[12, 6], 2]],
        "Ideal DC Ohm law, positive resistor",
    )
    binary(
        "electrical.power",
        "mul",
        ["V", "A"],
        "W",
        [[[12, 2], 24]],
        "DC electrical power",
    )
    add(
        "electrical.parallel",
        ["ohm", "ohm"],
        "ohm",
        H(
            "quotient",
            H("mul", H("positive", A(0)), H("positive", A(1))),
            H("add", A(0), A(1)),
        ),
        [[[6, 3], 2]],
        "Two positive resistors in parallel",
    )
    add(
        "electrical.energy",
        ["W", "s"],
        "J",
        H("mul", A(0), H("nonnegative", A(1))),
        [[[72, 90], 6480]],
        "Constant power interval",
    )
    binary(
        "electrical.energy_within",
        "le",
        ["J", "J"],
        "bool",
        [[[2, 5], True]],
        "Consumption within supplied budget",
    )
    add(
        "algorithms.resource_route",
        ["resource_graph", "id", "id", "J", "s", "m"],
        "resource_route",
        H("resource_route", *(A(i) for i in range(6))),
        [
            [
                [
                    [["fast", "a", "b", 2, 8, 4], ["safe", "a", "b", 3, 2, 4]],
                    "a",
                    "b",
                    3,
                    4,
                    2,
                ],
                ["optimal", 3, 2, ["safe"]],
            ],
            [[[["unread", "a", "b", None, 1, 4]], "a", "b", 3, 4, 2], ["unknown"]],
        ],
        "Directed additive nonnegative integer durations and joules. Edges carry independent aperture observations. Minimize time then energy. Unknowns permit only certified bounds.",
    )
    binary(
        "temporal.remaining",
        "sub",
        ["s", "s"],
        "s",
        [[[12, 4], 8]],
        "Deadline minus absolute release time; may be negative",
    )
    probe = {
        "bounds": {"x": [0, 2]},
        "initial": {"x": 0},
        "goal": [["x", "eq", 2]],
        "deadline": 2,
        "actions": [
            {"id": "step", "duration": 1, "guards": [], "effects": [["x", "add", 1]]}
        ],
    }
    timed_probe = {
        **probe,
        "deadline": 6,
        "actions": [
            {
                **probe["actions"][0],
                "earliest": 4,
                "latest_start": 5,
                "latest_finish": 6,
            }
        ],
    }
    idle_probe = {**probe, "actions": [], "idle": {"x": 1}}
    add(
        "algorithms.guarded_plan",
        ["state_problem", "index"],
        "state_plan",
        H("guarded_plan", A(0), A(1)),
        [
            [[probe, 4], ["optimal", 2, ["step", "step"], [["x", 2]]]],
            [[probe, 0], ["exhausted"]],
            [
                [idle_probe, 2],
                ["optimal", 2, [["$idle", 0, 1], ["$idle", 1, 2]], [["x", 2]]],
            ],
            [
                [timed_probe, 4],
                ["optimal", 6, [["step", 4, 5], ["step", 5, 6]], [["x", 2]]],
            ],
        ],
        "Deterministic bounded integer state, conjunction guards, simultaneous constant writes or increments, nonnegative duration; inclusive optional earliest/latest start and latest finish, free unchanged-state waiting by default or explicit per-tick idle deltas, optional static action availability only",
    )
    (ROOT / "packs").mkdir(exist_ok=True)
    files = []
    for key, records in sorted(packs.items()):
        path = f"packs/{key}.json"
        (ROOT / path).write_text(json.dumps(records, indent=2) + "\n")
        files.append(path)
    manifest = dict(
        name="Concept Cumulative 118",
        format=1,
        parent="550b2ce",
        packs=files,
        heritage=[
            "../knowledge/math.json",
            "../knowledge/spatial.json",
            "../knowledge/phase2.json",
            "../../f107/mechanics.json",
            "../../c107/dynamic.json",
            "../../c108/mechanics.json",
            "../../c111/exec_laws_pack.json",
        ],
        runtime="model.py",
        limitations=[
            "supplied typed recipes",
            "finite directed routing",
            "exact rational arithmetic",
        ],
    )
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    build()
