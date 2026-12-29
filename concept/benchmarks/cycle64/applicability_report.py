"""Aggregate the applicability pilot with controls included in costs."""
import json
from statistics import median
from .applicability import ARMS


def summarize(rows, arm, cap):
    trials = [x["arms"][arm]["result"] for x in rows]
    base = [x["arms"]["primitive"]["result"] for x in rows]
    times = [round(sum(x["arms"][arm]["times"][i] for x in rows)/1e6, 2) for i in range(3)]
    assert all(x["ops"] <= 2048 and x["built"] <= cap for x in trials)
    return dict(
        solved=sum(x["correct"] for x in trials),
        wins=sum(x["correct"] and not b["correct"] for x, b in zip(trials, base)),
        losses=sum(b["correct"] and not x["correct"] for x, b in zip(trials, base)),
        errors=sum(x["accepted"] and not x["correct"] and not x.get("limit") for x in trials),
        limits=sum(bool(x.get("limit")) for x in trials),
        incomplete=sum(x["accepted"] and bool(x.get("limit")) for x in trials),
        validation_failures=sum("word" in x and not x["accepted"] and not x.get("limit")
                                for x in trials),
        affected=sum(bool(x["skipped"]) for x, row in zip(trials, rows) if row["word"]),
        **{k: sum(x[k] for x in trials) for k in ("built", "skipped", "ops")},
        median_ms=median(times), passes_ms=times,
    )


def read(name, cap, arms):
    with open(f"docs/applicability64/{name}.jsonl") as f:
        report = {"acquisition": json.loads(next(f))}
        rows = list(map(json.loads, f))
    for n in (2, 3):
        group = [r for r in rows if r["roles"] == n]
        assert len(group) == 90 and sum(bool(x["word"]) for x in group) == 84
        report[n] = dict(checked=sum(x["checked"] for x in group),
                         arms={arm: summarize(group, arm, cap) for arm in arms})
    return report


if __name__ == "__main__":
    print(json.dumps(dict(primary=read("trials", 128, ARMS),
                          extended=read("extended", 512, ("primitive", "empty", "learned"))),
                     indent=2))
