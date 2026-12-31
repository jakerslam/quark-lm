"""Selection pressure, closed-domain verification and controlled model changes."""

from dataclasses import replace
from itertools import product
from collections import Counter
from mechanics import model, Library
from worlds import configuration, fixture
from planner import Problem, Search
from oracle import solve
from run import evaluate
import json


def main():
    lib = model()
    for a, b, c, d in product(range(1, 9), repeat=4):
        assert lib.call("mechanics.equilibrium", a, b, c, d) == (a * b == c * d)
    for n, mu, f in product(range(1, 9), repeat=3):
        assert lib.call("mechanics.traction", n, mu, f) == (n * mu <= f)
    # Port the same stable executable records and validate the dependency closure.
    exported = lib.export(
        [
            "mechanics.equilibrium",
            "mechanics.traction",
            "spatial.rectangle",
            "objects.admissible",
            "temporal.window",
        ]
    )
    restored = Library()
    restored.import_records(json.loads(json.dumps(exported)))
    assert len(restored.records) == len(exported)
    # Native host comparison is supplied. Attach a law equivalent on the same finite domain.
    refined = restored.export(list(restored.records))
    record = next(x for x in refined if x["id"] == "mechanics.traction")
    record["body"] = [
        "call",
        "math.le",
        ["call", "math.mul", ["arg", 0], ["arg", 1]],
        ["arg", 2],
    ]
    record["dependencies"] = ["math.mul", "math.le"]
    record["inputs"] = [[1, 4], [1, 8], [1, 8]]
    trial = Library()
    trial.import_records(refined)
    for args in product(range(1, 5), range(1, 9), range(1, 9)):
        assert trial.call("mechanics.traction", *args) == lib.call(
            "mechanics.traction", *args
        )
    try:
        restored.import_records([record])
    except ValueError:
        pass
    else:
        raise AssertionError("same version conflict accepted")
    # Contradictory goal on a single finite state slot.
    assert Search(Problem((0,), ((0, 0), (0, 1)), 2, ())).run(20)[0] == "contradiction"
    print(
        "4096 equilibrium checks, 512 traction checks, dependency closure and scoped alternative verified",
        len(exported),
    )
    totals = Counter()
    blocked = replace(fixture(10801, "coupled"), inspection=False)
    result, _ = evaluate(configuration(blocked, "coupled"), lib, "full")
    assert result[:2] == solve(blocked, "coupled") == ("impossible", None)
    for seed in range(10800, 10824):
        w = fixture(seed, "coupled")
        for mode in ("identity", "shorter-deadline", "relaxed-windows"):
            changed = (
                w
                if mode == "identity"
                else (
                    replace(w, deadline=max(1, w.deadline - 4))
                    if mode == "shorter-deadline"
                    else replace(w, tracks=tuple((*e[:6], 0, 16) for e in w.tracks))
                )
            )
            answer, stats = evaluate(configuration(changed, "coupled"), lib, "full")
            assert answer[:2] == solve(changed, "coupled")
            totals[mode, answer[0]] += 1
    print("temporal revision", totals)

    for noise, collisions in [
        (0, 0),
        (100, 0),
        (1000, 0),
        (10000, 0),
        (0, 100),
        (0, 1000),
        (0, 10000),
    ]:
        for memo in ("full", "no-cache"):
            counts = Counter()
            for seed in range(10830, 10838):
                w = fixture(seed, "reconnect")
                a, m = evaluate(
                    configuration(w, "reconnect", noise, collisions), lib, memo
                )
                assert a[:2] == solve(w, "reconnect")
                counts.update(m[-1])
                counts["ground_ns"] += m[0]
            print(noise, collisions, memo, dict(counts))


if __name__ == "__main__":
    main()
