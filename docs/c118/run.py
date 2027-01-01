"""Cycle 118 public requests, independent oracle and prior-output replay."""

from pathlib import Path
from collections import Counter
from copy import deepcopy
import json, sys, time

DOCS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DOCS / "synthetic" / "cumulative"))
from model import load, Model
from state_search import plan
from oracle import verdict, replay
from fixtures import generate, merge, act


def request(p, limit=10000):
    return dict(
        facts={"world": ["state_problem", p], "limit": ["index", limit]},
        steps=[
            {
                "out": "solution",
                "concept": "algorithms.guarded_plan",
                "in": ["world", "limit"],
            }
        ],
        goals=["solution"],
    )


def fixtures():
    yield "later-only", merge()
    yield "earlier-wins", merge(3)
    yield "depletion", merge(10, 2)
    p = merge()
    p["actions"].append(act("maybe", 0, [], [["loc", "set", 2]], enabled=None))
    yield "optional shortcut", p
    p = deepcopy(p)
    p["initial"]["energy"] = None
    yield "missing measurement", p
    goal = dict(
        bounds={"x": [0, 3], "y": [0, 3], "flag": [0, 1]},
        initial={"x": 0, "y": 3, "flag": 0},
        goal=[["x", "eq", 3], ["y", "eq", 0]],
        idle={"x": 1, "y": -1},
        deadline=3,
        actions=[],
    )
    yield "wait is goal", goal
    switch = deepcopy(goal)
    switch.update(
        deadline=4,
        goal=[["x", "eq", 2], ["y", "eq", 1], ["flag", "eq", 1]],
        actions=[
            act(
                "reset",
                0,
                [["x", "eq", 2], ["y", "eq", 1], ["flag", "eq", 0]],
                [["x", "set", 0], ["y", "set", 3], ["flag", "set", 1]],
                earliest=2,
                latest_finish=2,
            ),
            act("zero loop", 0, [], []),
        ],
    )
    yield "zero duration reset", switch
    shield = deepcopy(goal)
    shield.update(
        actions=[
            act("occupied", 2, [], [["flag", "set", 1]], latest_start=0),
            act(
                "final",
                0,
                [["x", "eq", 0], ["y", "eq", 3], ["flag", "eq", 1]],
                [["x", "set", 3], ["y", "set", 0]],
            ),
        ]
    )
    yield "idle suspended during action", shield


def main():
    lib = load()
    portable = Model(json.loads(json.dumps(lib.export(["algorithms.guarded_plan"]))))
    records = [("control", label, p) for label, p in fixtures()]
    records.extend(
        (family, str(seed), generate(seed, family))
        for family in ("transport", "scheduling", "access")
        for seed in range(118000, 118064)
    )
    counts = Counter()
    with open("results.jsonl", "w") as log:
        for family, label, p in records:
            req = request(p)
            start = time.process_time_ns()
            r = lib.solve(req, trace=False)["values"]["solution"]
            elapsed = time.process_time_ns() - start
            assert (r[0], r[1] if len(r) > 1 else None) == verdict(p), (
                label,
                r,
                verdict(p),
            )
            if len(r) > 1:
                replay(p, r)
            assert r == portable.solve(req)["values"]["solution"]
            metrics = []
            assert json.loads(json.dumps(plan(p, 10000, metrics, histories=True))) == r
            counts[family, r[0]] += 1
            print(json.dumps([family, label, req, r, elapsed, metrics]), file=log)
            if label in ("later-only", "zero duration reset"):
                stem = "transport" if label == "later-only" else "wait-goal"
                Path(f"{stem}-example.json").write_text(
                    json.dumps(req, indent=2) + "\n"
                )
            if family == "control":
                print(label, r)
    assert lib.solve(request(merge(), 0))["values"]["solution"] == ["exhausted"]
    opt = next(p for n, p in fixtures() if n == "optional shortcut")
    metrics = []
    plan(opt, 100, metrics)
    assert (
        lib.solve(request(opt, metrics[0]["expanded"]))["values"]["solution"][0]
        == "feasible_exhausted"
    )
    for idle in (None, [], {"energy": True}, {"missing": 1}, {"energy": 1.5}):
        p = merge()
        p["idle"] = idle
        try:
            lib.solve(request(p))
        except ValueError:
            pass
        else:
            raise AssertionError("invalid idle specification admitted")
    p = merge()
    p["actions"].append(act("$idle", 1, [], []))
    try:
        lib.solve(request(p))
    except ValueError:
        pass
    else:
        raise AssertionError("reserved action accepted")
    del p["idle"]
    old = lib.solve(request(p))
    p["idle"] = {"energy": 0}
    assert lib.solve(request(p)) == old
    for key, n in sorted(counts.items()):
        print(*key, n)
    print("distinct", len({json.dumps(p, sort_keys=True) for f, n, p in records}))
    print("budget controls, malformed idle, zero idle and reserved identity checked")


def prior():
    lib = load()
    rows116 = [
        (row[1], row[2])
        for line in (DOCS / "c116" / "results.jsonl").read_text().splitlines()
        if (row := json.loads(line))
    ]
    rows117 = [
        (row[2], row[3])
        for line in (DOCS / "c117" / "results.jsonl").read_text().splitlines()
        if (row := json.loads(line))
    ]
    for req, answer in rows116 + rows117:
        for trace in (False, True):
            assert lib.solve(req, trace=trace)["values"]["solution"] == answer
    print(
        len(rows116),
        len(rows117),
        "exact historical guarded results in both response modes",
    )


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "prior":
        prior()
    else:
        main()
