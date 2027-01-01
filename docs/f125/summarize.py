"""Summarize paired full-run rows without pooling requests as independent samples."""

import gzip
import json
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean, median
import sys


def cpu(run):
    return run["lifecycle_ns"][0]


def verified(run):
    return sum(row[0] == "verified" for row in run["rows"])


def calls(run):
    return mean(row[2].get("calls", 0) for row in run["rows"])


def loops(run):
    return mean(row[2].get("attempts", 0) for row in run["rows"])


def checkpoints(run):
    # Fixed windows: first, 2–10, 11–100, and 101–128.
    return [mean(row[2].get("attempts", 0) for row in run["rows"][a:b])
            for a,b in ((0,1),(1,10),(10,100),(100,128))]


def break_even(treatment, control):
    phases = ("setup", "export", "restore")
    balance = sum(control[p][0]-treatment[p][0] for p in phases)
    cum = []
    for a,b in zip(treatment["rows"],control["rows"]):
        balance += b[1][0]-a[1][0]
        cum.append(balance)
    if cum[-1] <= 0 or verified(treatment) < verified(control):
        return None
    return next(i + 1 for i in range(len(cum)) if min(cum[i:]) > 0)


def interval(paired):
    rng = Random(125)
    distribution = sorted(median(rng.choices(paired,k=len(paired))) for _ in range(2000))
    return tuple(round(x, 3) for x in (median(paired),distribution[50],distribution[1949]))


def main(path):
    with gzip.open(path, "rt") as src:
        records = list(map(json.loads,src))
    by_group=defaultdict(dict)
    for row in records:
        section = row["section"]
        if section == "stream":
            by_group[section,row["family"],row["regime"]][row["seed"],row["arm"]] = row
        elif section == "scale":
            by_group[section,row["family"],f'{row["width"]}x{row["depth"]}'][row["seed"],row["arm"]] = row
    print("records",len(records),"scored requests",
          sum(len(r.get("rows",[])) for r in records if "rows" in r))
    for (section,family,regime), paired in sorted(by_group.items()):
        arms=sorted({arm for _,arm in paired})
        seeds=sorted({seed for seed,_ in paired})
        assert len(seeds) == (24 if section=="stream" else 2)
        print("\n",section,family,regime)
        print("arm verified rate median CPU ms attempts calls preference entries state bytes breakpoint windows")
        for arm in arms:
            rows=[paired[s,arm] for s in seeds]
            points = [break_even(paired[s,arm],paired[s,"uniform"]) for s in seeds] if arm!="uniform" else []
            resolved = [p for p in points if p is not None]
            stats = [round(x,3) for x in (
                mean(verified(r)/len(r["rows"]) for r in rows),
                median(cpu(r) for r in rows)/1e6,
                mean(loops(r) for r in rows),mean(calls(r) for r in rows),
                median(r["preference_entries"] for r in rows),
                median(r["state_payload_bytes"] for r in rows))]
            print(arm,*stats,(len(resolved),median(resolved) if resolved else None),
                  [round(mean(x),3) for x in zip(*(checkpoints(r) for r in rows))]
                  if section=="stream" else [])
        if section=="stream":
            for comparison in ("direct","last","success","uniform","ucb"):
                gains=[100*(1-cpu(paired[s,"cost"])/cpu(paired[s,comparison])) for s in seeds]
                print(f"cost vs {comparison} paired saving %, median and 95% interval",interval(gains))
            memory = {arm: next((r["memory"] for (s,a),r in paired.items() if a==arm and r["memory"]), None)
                      for arm in arms}
            if any(memory.values()):
                print("traced memory per arm",memory)
    for condition in ("aligned","reversed"):
        rows=[r for r in records if r["section"]=="transfer" and r["condition"]==condition]
        print("\ntransfer",condition,"n",len(rows))
        for arm in ("cold","warm"):
            print(arm,"median CPU ms",round(median(cpu(r[arm]) for r in rows)/1e6,3),
                  "attempts",round(mean(loops(r[arm]) for r in rows),3),
                  "verified",sum(verified(r[arm]) for r in rows))
        print("paired warm saving %",interval([100*(1-cpu(r["warm"])/cpu(r["cold"])) for r in rows]))
        print("including training paired saving %",interval([
            100*(1-(cpu(r["warm"])+r["training_cpu"])/cpu(r["cold"])) for r in rows]))


if __name__=="__main__":
    main(Path(sys.argv[1]))
