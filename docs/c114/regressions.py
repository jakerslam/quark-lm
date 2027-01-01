"""Model integrity checks, including negative controls."""

import copy
from test_model import load, delivery, Model
from fractions import Fraction


def rejects(task):
    try:
        task()
    except (ValueError, KeyError, TypeError):
        return
    raise AssertionError("invalid model or request accepted")


def main():
    model = load()
    for mode in ("duplicate", "bool-evidence", "dependency", "cycle"):
        rows = model.export()
        if mode == "duplicate":
            rows.append(copy.deepcopy(rows[0]))
        if mode == "bool-evidence":
            record = next(r for r in rows if r["id"] == "logic.not")
            record["evidence"][0][1] = 0
        if mode == "dependency":
            record = next(r for r in rows if r["id"] == "spatial.distance")
            record["dependencies"] = []
        if mode == "cycle":
            record = next(r for r in rows if r["id"] == "spatial.distance")
            record["dependencies"] = ["spatial.distance"]
            record["body"] = ["call", "spatial.distance", ["arg", 0], ["arg", 1]]
        rejects(lambda: Model(rows))
    rejects(lambda: model.call("electrical.current", 12, 0))
    rejects(lambda: model.call("spatial.fits_axis", -1, 2))
    rejects(lambda: model.call("algorithms.shortest_route", [["a", "b", -1]], "a", "b"))
    rejects(lambda: model.call("objects.width", [["x", 1, 3], ["x", 9, 3]], "x"))
    p, e = next(delivery(s) for s in range(200) if delivery(s)[1] is not None)
    a = model.solve(p)
    p["facts"]["voltage"][1] *= 2
    b = model.solve(p)

    def q(x):
        return Fraction(*x["fraction"]) if isinstance(x, dict) else Fraction(x)

    assert q(b["values"]["energy"]) == 4 * q(a["values"]["energy"])
    print("8 invalid inputs rejected; revised voltage recomputed dependent energy")


if __name__ == "__main__":
    main()
