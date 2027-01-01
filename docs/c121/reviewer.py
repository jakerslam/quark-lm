"""Replay the locked role tests and post-lock diagnostic interventions."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
import json
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT.parent / "synthetic" / "cumulative"
sys.path.insert(0, str(RUNTIME))
from formulation import catalog, formulate
from model import Model, load

LOCK = "823b51f1c93eb9187828870c300b9d4af4931bab78f35a33d1f93e587d03db22"


def request(row):
    q = deepcopy({k: row[k] for k in ("objective", "facts")})
    if q["objective"] == "circuit.within_budget":
        q["objective"] = "circuit.parallel_within_budget"
    return q


def run(lib, query, rules=None):
    try:
        f = formulate(lib, query, rules)
        if f["status"] != "formulated":
            return f["status"]
        recipe = f["recipe"]
        answer = lib.solve(recipe)
        assert answer["status"] == "evaluated"
        assert answer["values"] == lib.solve(recipe, trace=False)["values"]
        return answer["values"][recipe["goals"][0]]
    except ValueError:
        return "invalid"


def main():
    blob = (ROOT / "reviewer-holdout.jsonl").read_bytes()
    assert sha256(blob).hexdigest() == LOCK
    rows = [json.loads(s) for s in blob.splitlines()]
    locked = {r["id"]: request(r) for r in rows}
    lib = load()
    rules = json.loads((RUNTIME / "roles.json").read_text())
    sub = Model(json.loads(json.dumps(lib.export({row[1] for row in rules}))))
    restored = catalog(sub, rules[::-1])
    print("case", "reference", "result")
    for row in rows:
        q = request(row)
        value = run(lib, q)
        print(row["id"], row["expected"], value)
        q["facts"].reverse()
        for i, f in enumerate(q["facts"]):
            f["id"] = "new-" + str(i)
        assert run(sub, q, restored) == value
        if row["id"].startswith("X"):
            assert value == "unsupported"
        elif row["expected"] == "unresolved":
            assert value in ("unknown", "ambiguous")
        else:
            assert value == row["expected"]

    # No changes to installed roles. Probe how much the supplied authority matters.
    removals = Counter()
    for i in range(len(rules)):
        reduced = catalog(lib, rules[:i] + rules[i+1:])
        for row in rows:
            if type(row["expected"]) is bool and not row["id"].startswith("X"):
                out = run(lib, request(row), reduced)
                removals["unresolved" if type(out) is not bool else "answered"] += 1
                assert type(out) is not bool or out is row["expected"]
    print("one-edge deletions across ten complete cases", dict(removals))
    swap = deepcopy(rules)
    for law in swap:
        law[2:] = [{"reservoir.start":"reservoir.deadline",
                    "reservoir.deadline":"reservoir.start"}.get(x, x) for x in law[2:]]
    corrupt = catalog(lib, swap)
    print("same-unit law corruption", [(k, run(lib, locked[k]), run(lib, locked[k], corrupt))
                                       for k in ("R0", "R3")])

    # Extra field that contradicts an implicit assumption of the objective.
    q = deepcopy(locked["E1"])
    q["facts"].append(dict(id="wiring", role="circuit.topology", type="id", value="series"))
    v = run(lib, q)
    print("series declaration", v, "series physics", Fraction(9*9*9, 3+9) <= 323)

    # Explicit teacher intervention after unassisted measurement.
    taught = []
    for out, name, *inputs in rules:
        if not out.startswith(("reservoir.", "circuit.")) or out in (
                "reservoir.finish", "reservoir.on_time"):
            continue
        def translate(x):
            if x == "circuit.parallel_within_budget":
                return "heated_tank.within_budget"
            return "heated_tank." + x.split(".", 1)[1]
        taught.append([translate(out), name, *map(translate, inputs)])
    registry = catalog(lib, taught)
    print("externally taught edges", len(taught))
    for k in ("X0", "X1"):
        value = run(lib, locked[k], registry)
        print("assisted", k, value)
        assert value is (k == "X0")


if __name__ == "__main__":
    main()
