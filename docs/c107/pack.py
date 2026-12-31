"""Export new scoped executable laws using the existing portable format."""

import json
from pathlib import Path
from engine import model

PATH = Path(__file__).with_name("dynamic.json")


def definition():
    a = lambda i: ["arg", i]
    return dict(
        id="mechanics.balance_at",
        version=1,
        category="mechanics",
        status="supplied_checked",
        provenance="researcher-supplied quasistatic law",
        inputs=[[1, 4], [2, 3], [1, 4], [4, 6]],
        scope="Load at zero, fulcrum p, counterweight x > p. Forces N and positions dm.",
        body=[
            "call",
            "mechanics.equilibrium",
            a(0),
            a(1),
            a(2),
            ["call", "math.sub", a(3), a(1)],
        ],
        dependencies=["mechanics.equilibrium", "math.sub"],
        evidence=[[[2, 2, 2, 4], True], [[1, 3, 1, 4], False]],
    )


def load():
    lib = model()
    lib.import_records(json.loads(PATH.read_text()))
    return lib


if __name__ == "__main__":
    PATH.write_text(json.dumps([definition()], indent=2) + "\n")
    lib = load()
    for f in range(1, 5):
        for p in (2, 3):
            for effort in range(1, 5):
                for x in (4, 5, 6):
                    assert lib.call("mechanics.balance_at", f, p, effort, x) == (
                        f * p == effort * (x - p)
                    )
