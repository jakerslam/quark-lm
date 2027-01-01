"""Cycle 117 operational requests and exact-time oracle agreement."""

from pathlib import Path
from collections import Counter
import json, sys, time
from copy import deepcopy

DOCS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DOCS / "synthetic" / "cumulative"))
from model import load, Model
from state_search import plan
from worlds import fixed, make, act
from exact import verdict, replay, exact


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


def main():
    m = load()
    portable = Model(json.loads(json.dumps(m.export(["algorithms.guarded_plan"]))))
    fixed_cases = list(fixed())
    rows = [("control", name, p) for name, p, e in fixed_cases]
    rows.extend(
        (family, str(s), make(s, family))
        for family in ("charging", "scheduling", "access")
        for s in range(117100, 117164)
    )
    stats = Counter()
    with open("results.jsonl", "w") as out:
        for family, name, p in rows:
            req = request(p)
            t = time.process_time_ns()
            answer = m.solve(req, trace=False)["values"]["solution"]
            elapsed = time.process_time_ns() - t
            reference = verdict(p)
            assert (answer[0], answer[1] if len(answer) > 1 else None) == reference, (
                name,
                answer,
                reference,
            )
            if len(answer) > 1:
                replay(p, answer)
            assert portable.solve(req, trace=False)["values"]["solution"] == answer
            hist = plan(p, 10000, histories=True)
            assert json.loads(json.dumps(hist)) == answer
            stats[family, answer[0]] += 1
            print(json.dumps([family, name, req, answer, elapsed]), file=out)
    waiting = next(p for n, p, e in fixed_cases if n == "waiting")
    r = m.solve(request(waiting))
    assert r["values"]["solution"][2][1] == ["charge", 8, 10]
    assert exact(waiting, wait=False) is None
    competing = next(p for n, p, e in fixed_cases if n == "competing arrivals")
    assert exact(competing, wait=False)[0] == 11
    Path("charging-example.json").write_text(
        json.dumps(request(waiting), indent=2) + "\n"
    )
    for family in ("scheduling", "access"):
        p = next(p for f, n, p in rows if f == family and verdict(p)[0] == "optimal")
        Path(f"{family}-example.json").write_text(
            json.dumps(request(p), indent=2) + "\n"
        )
    assert m.solve(request(waiting, 0))["values"]["solution"] == ["exhausted"]
    opc = next(p for n, p, e in fixed_cases if n == "optional improvement")
    metrics = []
    plan(opc, 100, metrics)
    assert (
        m.solve(request(opc, metrics[0]["expanded"]))["values"]["solution"][0]
        == "feasible_exhausted"
    )
    invalid = [
        {"earliest": -1},
        {"latest_start": True},
        {"latest_finish": None},
        {"wait_cost": 1},
        {"windows": [[1, 4]]},
    ]
    for fields in invalid:
        p = deepcopy(waiting)
        p["actions"][0].update(fields)
        try:
            m.solve(request(p))
        except ValueError:
            pass
        else:
            raise AssertionError("unsupported fields accepted")
    long = dict(
        bounds={"done": [0, 1]},
        initial={"done": 0},
        goal=[["done", "eq", 1]],
        deadline=10**12,
        actions=[
            act(
                "event",
                0,
                [],
                [["done", "set", 1]],
                earliest=10**12,
                latest_finish=10**12,
            )
        ],
    )
    assert m.solve(request(long, 1))["values"]["solution"][1] == 10**12
    for key, value in sorted(stats.items()):
        print(*key, value)
    print(
        "distinct world count", len({json.dumps(p, sort_keys=True) for _, _, p in rows})
    )
    print(
        "timestamp replay, no-wait control, capped states, 10^12 wait, and invalid schemas verified"
    )


if __name__ == "__main__":
    main()
