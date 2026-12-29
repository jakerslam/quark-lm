"""Recompute report statistics and cross-check online and offline outcomes."""
import json
from pathlib import Path
from statistics import median

cases = json.loads(Path(__file__).with_name("data.json").read_text())
rows = [row for case in cases for row in case["rows"]]
assert len(rows) == 24
for k in rows[0]["ranks"]:
    x = [r["ranks"][k] for r in rows]
    print(k, [sum(r["ranks"][k] <= 20 for r in rows if r["step"] == step)
              for step in range(1, 4)], median(x), sum(x))
deltas = [r["off_ranks"]["verified"] - r["off_ranks"]["delete_all"] for r in rows]
print("off", sum(d > 0 for d in deltas), sum(deltas), median(deltas))
for arm in cases[0]["online"]:
    runs = [c["online"][arm] for c in cases]
    strategy, limit = arm.split("_")
    for c, run in zip(cases, runs):
        if strategy != "cross":
            key = "delete_all" if strategy == "plain" else strategy
            for row, exams in zip(c["rows"], run["exams"][1:]):
                assert exams == min(int(limit), row["ranks"][key])
    print(arm, sum(len(run["learned"]) == 4 for run in runs),
          sum(sum(run["exams"]) for run in runs), round(median(run["cpu_s"] for run in runs)*1000, 2))
