import json
from pathlib import Path
from statistics import mean, median

data = list(map(json.loads, Path("questions.jsonl").read_text().splitlines()))
assert len(data) == 120
for arm in ["table", "compiled", "long", "fixed", "random"]:
    rows = [x for x in data if x["arm"] == arm]
    trials = [t for x in rows for t in x["tests"]]
    assert len(trials) == (1600 if arm == "random" else 80)
    print(
        arm,
        "classes",
        {r["classes"] for r in rows},
        "cases",
        len(trials),
        "unique after 0..4",
        [
            sum(t["sizes"][min(i, len(t["sizes"]) - 1)] == 1 for t in trials)
            for i in range(5)
        ],
        "mean questions",
        mean(len(t["questions"]) for t in trials),
        "median setup/execution/total ms",
        *(
            round(median(x) / 1e6, 3)
            for x in (
                [r["setup"] for r in rows],
                [r["total"] - r["evidence"] - r["setup"] for r in rows],
                [r["total"] for r in rows],
            )
        ),
    )
data = list(map(json.loads, Path("frontier.jsonl").read_text().splitlines()))
for shrink in (False, True):
    rows = [x for x in data if x["shrink"] == shrink]
    trials = [t for x in rows for t in x["tests"]]
    print(
        "extended table",
        "shrink",
        shrink,
        "limits",
        [x["limit"] for x in rows],
        "mean lower bound",
        mean(x["lower_bound"] for x in rows),
        "mean questions",
        mean(len(t["questions"]) for t in trials),
        "identified",
        sum(t["sizes"][-1] == 1 for t in trials),
        "median total ms",
        round(median(x["total"] for x in rows) / 1e6, 3),
    )
