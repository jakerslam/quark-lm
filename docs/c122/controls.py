"""Checks for rejected simplifications and fresh-process portable execution."""

import json
import subprocess
import sys

from tournament import HERE, RUNTIME, build, fixtures, value
from formulation import catalog, solve
from model import load
from reviewer import CONNECTORS, cases, closure, transfer


def main():
    model = load()
    roles = json.loads((RUNTIME / "roles.json").read_text())
    locked = catalog(model, roles)
    goal = "resistor.power"
    request, _ = build(goal, [("voltage", "V", 19), ("current", "A", 0),
                              ("resistance", "ohm", 5)], None)
    first = [row for row in roles if row[0] != goal or row[1] == "electrical.dissipation_ir"]
    assert value(solve(model, request, catalog(model, first)), goal) == 0
    assert solve(model, request, locked)["status"] == "inconsistent"

    timed, expected = next(pair for pair in fixtures() if pair[0]["objective"] == "lift.on_time")
    assert value(solve(model, timed, locked), timed["objective"]) is expected
    conditional = solve(model, dict(timed, assumptions=["Power stays constant"]), locked)
    assert conditional["status"] == "conditional"
    assert conditional["answer"]["values"] == {"derived:lift.on_time": expected}
    (HERE / "lift-example.json").write_text(json.dumps(timed, indent=2) + "\n")

    valid = next(row for row in cases() if row["query"]["objective"] == "heated_batch.admissible"
                 and row["reference"] is True)
    query = transfer(valid["query"])
    needed = closure(roles + CONNECTORS, query["objective"])
    roots = {row[1] for row in needed}
    cargo = dict(records=model.export(roots), roles=needed, query=query)
    answer = subprocess.check_output(
        [sys.executable, "-B", "-c",
         "import json,sys; from model import Model; from formulation import solve,catalog; "
         "p=json.load(sys.stdin); m=Model(p['records']); "
         "print(json.dumps(solve(m,p['query'],catalog(m,p['roles']))['values']))"],
        input=json.dumps(cargo), text=True, cwd=RUNTIME,
    )
    assert json.loads(answer) == {query["objective"]: True}
    print("Single producer hid resistor contradiction. Full role graph detected it.")
    print("Conditional assumption preserved explicitly.")
    print("Fresh interpreter restored", len(cargo["records"]), "definitions and", len(needed),
          "role rows for the withheld cross-domain objective.")


if __name__ == "__main__":
    main()
