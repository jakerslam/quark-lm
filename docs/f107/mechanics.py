"""Portable records extending the existing Concept library."""

from pathlib import Path
import json, sys

DOCS = Path(__file__).resolve().parents[1]
sys.path += [str(DOCS / "synthetic"), str(DOCS / "f105")]
from library import Library, load_model, read

PACK = Path(__file__).with_name("mechanics.json")


def definitions():
    def arg(i):
        return ["arg", i]

    def call(name, *args):
        return ["call", name, *args]

    def record(name, n, body, dependencies, evidence, scope):
        return dict(
            id=f"mechanics.{name}",
            version=1,
            category="mechanics",
            status="supplied_checked",
            provenance="supplied idealized mechanics",
            scope=scope,
            inputs=[[1, 8]] * n,
            body=body,
            dependencies=dependencies,
            evidence=evidence,
        )

    return [
        record(
            "moment",
            2,
            call("math.mul", arg(0), arg(1)),
            ["math.mul"],
            [[[3, 4], 12], [[8, 8], 64]],
            "Point load in N times perpendicular arm in dm gives N dm",
        ),
        record(
            "equilibrium",
            4,
            [
                "kernel",
                "eq",
                call("mechanics.moment", arg(0), arg(1)),
                call("mechanics.moment", arg(2), arg(3)),
            ],
            ["mechanics.moment"],
            [[[2, 3, 3, 2], True], [[2, 2, 3, 2], False]],
            "Ideal rigid massless lever, opposite vertical weights",
        ),
        record(
            "traction",
            3,
            ["kernel", "le", call("math.mul", arg(0), arg(1)), arg(2)],
            ["math.mul"],
            [[[2, 3, 6], True], [[3, 3, 8], False]],
            "Level track. Ratio mu=arg1/4. Last argument is 4 times applied force in N",
        ),
    ]


def supplied():
    lib = load_model("phase2")
    source = load_model("mathematics")
    lib.import_records(source.export(["math.mul", "math.eq", "math.affine"]))
    return lib


def model():
    lib = supplied()
    lib.import_records(read(PACK))
    return lib


if __name__ == "__main__":
    PACK.write_text(json.dumps(definitions(), indent=2) + "\n")
    lib = model()
    shipped = lib.export(
        [
            "mechanics.traction",
            "mechanics.equilibrium",
            "spatial.rectangle",
            "temporal.window",
            "objects.admissible",
        ]
    )
    other = Library()
    other.import_records(shipped)
    assert shipped == other.export([r["id"] for r in shipped])
