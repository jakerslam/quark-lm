"""Post-lock diagnostics. Change success sets and check a conventional bound."""

import json
from pathlib import Path
from statistics import median, mean
from random import Random
from time import process_time_ns

from loop import Policy, load
from tournament import block, route, schedule, sample, requests
from loop import Limits

HERE=Path(__file__).resolve().parent


def shallow_order(task):
    """Fixture-specific lower bound using mandatory steps or all nonincreasing stock."""
    problem = task["problem"]
    if task["family"] == "route":
        rows = {row[0]: row for row in problem["edges"]}
        # Each arm in this fixture is one simple suffix chain.
        return sorted(task["arms"], key=lambda arm: any(
            rows[edge][4] > problem["budget"] for edge in arm["ids"]))
    rows = {action["id"]: action for action in problem["actions"]}
    assert all(effect[0] != "stock" or effect[1] == "add" and effect[2] <= 0
               for action in rows.values() for effect in action["effects"])
    return sorted(task["arms"], key=lambda arm: any(
        key == "stock" and op == "ge" and value > problem["initial"]["stock"]
        for name in arm["ids"] for key,op,value in rows[name]["guards"]))


def main():
    model=load()
    seeds=json.loads((HERE/"reviewer-seeds.json").read_text())
    with (HERE/"diagnostic-raw.jsonl").open("w") as raw:
        for family, generate in (("route",route),("plan",schedule)):
            results={arm:[] for arm in ("fixed","last","success","cost","ucb","direct","bound")}
            for seed in seeds:
                tasks=[]
                for i in range(96):
                    phase = i // 32
                    winner = 2 if phase == 1 else 0
                    problem, arms=generate(4,3,winner,seed+i)
                    tasks.append(dict(family=family,problem=problem,arms=arms,context="same"))
                for arm in results:
                    if arm == "bound":
                        tick=process_time_ns()
                        ordered=[dict(task,arms=shallow_order(task)) for task in tasks]
                        prep=process_time_ns()-tick
                        result=sample(model,ordered,"fixed",seed)
                        result["lifecycle_ns"][0]+=prep
                    else:
                        result=sample(model,tasks,arm,seed)
                    windows=[]
                    for index in (0,32,64):
                        for span in ((index,index+5),(index+5,index+32)):
                            windows.append(mean(r[2].get("attempts",0) for r in result["rows"][slice(*span)]))
                    results[arm].append((result["lifecycle_ns"][0],windows))
                    print(json.dumps([family,seed,arm,result]),file=raw)
            for arm, values in results.items():
                print(family,arm,round(median(t[0] for t in values)/1e6,3),
                      [round(mean(s),3) for s in zip(*(v[1] for v in values))])
def transfer_control():
    model = load()
    seeds = json.loads((HERE/"reviewer-seeds.json").read_text())
    for condition in ("aligned","reversed"):
        scores=[]
        for seed in seeds:
            prior=Policy("cost",seed)
            training=block(model,list(requests(seed,"route","stable",100)),prior,Limits())
            prior.rng.setstate(Random(seed).getstate())
            target=list(requests(seed+201,"plan","stable",32))
            if condition == "reversed":
                for request in target:
                    for arm in request["arms"]:
                        arm["key"]="arm"+str((int(arm["key"][3:])+2)%4)
            warm=sample(model,target,"cost",seed,prior=prior)
            cold=sample(model,target,"cost",seed)
            loops=lambda outcome:mean(r[2].get("attempts",0) for r in outcome["rows"])
            scores.append((loops(cold),loops(warm),cold["lifecycle_ns"][0],warm["lifecycle_ns"][0],
                           sum(r[1][0] for r in training)))
        cols=list(zip(*scores))
        print("matched initial RNG transfer",condition,"cold/warm mean attempts",
              round(mean(cols[0]),4),round(mean(cols[1]),4),"median CPU ms cold/warm/training",
              *[round(median(col)/1e6,3) for col in cols[2:]])


if __name__=="__main__":
    main()
    transfer_control()
