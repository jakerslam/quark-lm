import json
from collections import Counter
from pathlib import Path
from statistics import median

rows = list(map(json.loads, Path("raw.jsonl").read_text().splitlines()))
fits = [x for x in rows if x["kind"] == "fit"]
plans = [x for x in rows if x["kind"] == "plan"]
checks = list(map(json.loads, Path("audit.jsonl").read_text().splitlines()))
assert len(fits) == 240 and len({(x["seed"], x["arm"], x["name"]) for x in fits}) == 240
assert len(plans) == 2160 and all(not x["late"] for x in rows)
print(
    "Fit: correct/abstain/train correct per seed (median), states, bytes, evidence, induction, save+load, execution, total, separate universal audit (ms)"
)
for name in dict.fromkeys(x["name"] for x in fits):
    for arm in [
        "lookup",
        "recent",
        "score",
        "absolute",
        "additive",
        "affine",
        "linear",
        "known",
    ]:
        r = [x for x in fits if x["arm"] == arm and x["name"] == name]
        cs = [x for x in checks if x["arm"] == arm and x["name"] == name]
        print(
            name,
            arm,
            sum(x["status"].count("1") for x in r),
            sum(x["status"].count("-") for x in r),
            *(
                median(x[k] or 0 for x in r)
                for k in ["train_exact", "states", "saved_bytes"]
            ),
            *(
                round(median(x[k] for x in r) / 1e6, 3)
                for k in ["collect", "build", "restore", "execute", "total"]
            ),
            round(median(x["ns"] for x in cs) / 1e6, 3) if cs else "-",
        )
    for arm in ("affine", "linear"):
        r = [x for x in fits if x["arm"] == arm and x["name"] == name]
        print(
            name,
            arm,
            "by length",
            *(
                sum(x["status"][i : i + 128].count("1") for x in r)
                for i in range(0, 512, 128)
            ),
            "stress",
            sum(x["stress"] == x["expected"] for x in r),
        )
print("Audit", Counter((x["name"], x["equal"]) for x in checks))
print(
    "Planning: exact by length, total regret, max width, total transitions attempted, median per-seed CPU ms execution / with two fits / also audits"
)
for arm in sorted({x["arm"] for x in plans}):
    r = [x for x in plans if x["arm"] == arm]
    timings = []
    for s in range(8801, 8806):
        run = sum(x["execute"] for x in r if x["seed"] == s)

        def involved(x, s=s, arm=arm):
            return (
                x["arm"] == arm.split("-")[0]
                and x["seed"] == s
                and x["name"] in ("robot", "jobs")
            )

        fit = sum(x["total"] - x["execute"] for x in fits if involved(x))
        audit = sum(x["ns"] for x in checks if involved(x))
        timings.append((run, run + fit, run + fit + audit))
    print(
        arm,
        *(
            sum(x["value"] == x["optimum"] for x in r if x["n"] == n)
            for n in (10, 32, 128)
        ),
        sum(x["optimum"] - x["value"] for x in r),
        max(x["peak"] for x in r),
        sum(x["trials"] for x in r),
        *(round(median(c) / 1e6, 3) for c in zip(*timings)),
    )
