"""Operational requests, fresh fixtures, replay and before/after checks."""

import json, time, sys
from pathlib import Path
from collections import Counter
from copy import deepcopy

DOCS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DOCS / "synthetic" / "cumulative"))
from model import load, Model
from state_search import plan
from tasks import charging, scheduling, access, loop_fixture, action
from verify import verdict, replay


def request(problem, limit=10000):
    return {
        "facts": {"world": ["state_problem", problem], "limit": ["index", limit]},
        "steps": [
            {
                "out": "solution",
                "concept": "algorithms.guarded_plan",
                "in": ["world", "limit"],
            }
        ],
        "goals": ["solution"],
    }


def main():
    lib = load()
    baseline = lib.call(
        "algorithms.resource_route",
        [
            ["out", "0", "1", 1, 1, 0],
            ["back", "1", "0", 0, 0, 0],
            ["exit", "0", "2", 1, 5, 0],
        ],
        "0",
        "2",
        4,
        4,
        0,
    )
    assert baseline == ("infeasible",)
    restored = Model(json.loads(json.dumps(lib.export(["algorithms.guarded_plan"]))))
    samples = [("cycle", loop_fixture())]
    samples.extend(
        (name, generate(seed))
        for name, generate in (
            ("charging", charging),
            ("scheduling", scheduling),
            ("access", access),
        )
        for seed in range(116000, 116064)
    )
    counts = Counter()
    with open("results.jsonl", "w") as log:
        for family, p in samples:
            t = time.process_time_ns()
            req = request(p)
            ans = lib.solve(req, trace=False)["values"]["solution"]
            elapsed = time.process_time_ns() - t
            assert restored.solve(req, trace=False)["values"]["solution"] == ans
            assert (ans[0], ans[1] if len(ans) > 1 else None) == verdict(p)
            if len(ans) > 1:
                replay(p, ans)
            stats = []
            assert list(plan(p, 10000, stats)[0:2]) == ans[:2]
            counts[family, ans[0]] += 1
            print(json.dumps([family, req, ans, elapsed, stats]), file=log)
    p = loop_fixture()
    answer = lib.solve(request(p))
    assert answer["values"]["solution"][2] == ["out", "back", "charge", "exit"]
    Path("charging-example.json").write_text(json.dumps(request(p), indent=2) + "\n")
    Path("schedule-example.json").write_text(
        json.dumps(request(scheduling(116001)), indent=2) + "\n"
    )
    assert lib.solve(request(p, 0))["values"]["solution"] == ["exhausted"]
    unknown = deepcopy(p)
    unknown["initial"]["energy"] = None
    assert lib.solve(request(unknown))["values"]["solution"] == ["unknown"]
    bad = deepcopy(p)
    bad["initial"]["energy"] = 6
    try:
        lib.solve(request(bad))
    except ValueError:
        pass
    else:
        raise AssertionError("invalid initial energy accepted")
    optional = deepcopy(p)
    optional["actions"].append(
        action("possibly-direct", 0, [], [["node", "set", 2]], None)
    )
    assert lib.solve(request(optional))["values"]["solution"][0] == "feasible"
    metrics = []
    plan(p, 10000, metrics)
    budget = plan(optional, metrics[0]["expanded"])
    assert budget[0] == "feasible_exhausted", budget
    assert verdict(optional) == ("feasible", 3)
    print("before static", baseline, "after", answer["values"]["solution"])
    print(*sorted(counts.items()), sep="\n")
    print("unknown initial, invalid bounds, optional shortcut and exhaustion verified")


if __name__ == "__main__":
    main()
