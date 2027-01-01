"""Controls for tempting unsound interval and witness rules."""

from copy import deepcopy
from bench import mid_action, verdict, apply, satisfied
from search import solve, replay
from intervals import Arithmetic

if __name__ == "__main__":
    p = mid_action()
    successes = []
    for t in range(5):
        timed = deepcopy(p)
        timed["actions"][0].update(earliest=t, latest_start=t)
        if verdict(timed)[0] == "optimal":
            successes.append(t)
    assert successes == [2]
    print("Reset legal at every tested tick; only start 2 permits the final action.")
    p["actions"].append(
        dict(
            id="optional",
            duration=1,
            guards=[],
            effects=[["done", "set", 1]],
            enabled=None,
        )
    )
    full, metrics = solve(p, "direct", Arithmetic(), apply, satisfied)
    assert full[:2] == ("feasible", 5)
    limited, _ = solve(
        p, "direct", Arithmetic(), apply, satisfied, limit=metrics[0]["expanded"]
    )
    assert limited[0] == "feasible_exhausted"
    assert solve(p, "direct", Arithmetic(), apply, satisfied, limit=0)[0] == (
        "exhausted",
    )
    p["initial"]["level"] = None
    assert solve(p, "direct", Arithmetic(), apply, satisfied)[0] == ("unknown",)
    span = {
        "bounds": {"x": [0, 2]},
        "initial": {"x": 0},
        "idle": {"x": 2},
        "actions": [],
        "goal": [["x", "eq", 1]],
        "deadline": 1,
    }
    try:
        replay(
            span, ("optimal", 0.5, [("$idle", 0, 0.5)], [("x", 1)]), apply, satisfied
        )
    except AssertionError:
        pass
    else:
        raise AssertionError("non-integer time accepted")
    print(
        "Unknown, resource-bounded exact search, cap split and fractional replay controls passed."
    )
