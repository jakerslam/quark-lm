"""Structured dogfood using the F124 identity join and canonical role catalog."""

import json
from pathlib import Path
import sys

from capabilities import RUNTIME, answer, load
from formulation import catalog, solve

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[0]/"f124"))
from grounding import binding


def integrated(model, task):
    """Bind all consumer roles to the interval whose identity was explicitly supplied."""
    interval=task["fill_interval"]
    process=task["process"]
    # The linked value can be derived even though it is not supplied as a fact.
    evidence=task["evidence"]
    if interval in evidence.get("durations", {}):
        raise ValueError("fill duration is derived from the reservoir")
    links=binding(process,dict(evidence,durations=evidence.get("durations",{}) | {interval:True}),
                  need_account=True)
    if links["status"]!="bound":
        return links
    if links["covers"]["identity"]!=interval:
        return dict(status="unsupported",requirement="matching reservoir interval")
    rows=json.loads((RUNTIME/"roles.json").read_text())
    mappings={"mixed.duration":"reservoir.duration","kinematics.duration":"reservoir.duration"}
    adapted=[[out,op,*[mappings.get(role,role) for role in inputs]] for out,op,*inputs in rows]
    anchored={"mixed.duration","mixed.budget","kinematics.duration"}
    if any(fact["role"] in anchored for fact in task["facts"]):
        raise ValueError("linked quantities must enter through relational evidence")
    facts=task["facts"]+[dict(id="linked-energy-account",role="mixed.budget",type="J",
                              value=links["charges"]["value"])]
    registry=catalog(model,adapted)
    objectives=("mixed.within_budget","kinematics.displacement","kinematics.final_velocity",
                "reservoir.duration")
    return {goal:solve(model,dict(objective=goal,facts=facts,assumptions=task.get("assumptions",[])),registry) for goal in objectives}


def sample():
    fields=[
        ("reservoir.length","m",2),("reservoir.width","m",3),("reservoir.depth","m",5),
        ("reservoir.rate","m3/s",5),("mixed.r1","ohm",3),("mixed.r2","ohm",5),
        ("mixed.r3","ohm",8),("mixed.voltage","V",12),("mixed.steady","bool",True),
        ("kinematics.initial_velocity","m/s",-2),("kinematics.acceleration","m/s2",1),
        ("kinematics.constant","bool",True)]
    return dict(process="conveyor-cell",fill_interval="fill",facts=[
        dict(id=key,role=key,type=kind,value=value) for key,kind,value in fields],
        evidence=dict(covers=[["conveyor-cell","fill"]],charges=[["conveyor-cell","mains"]],
                      budgets={"mains":216,"spare":900}))


if __name__=="__main__":
    path=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"integrated-example.json"
    task=json.loads(path.read_text()) if path.exists() else sample()
    if not path.exists():
        path.write_text(json.dumps(task,indent=2)+"\n")
    results=integrated(load(),task)
    expected={"mixed.within_budget":True,"kinematics.displacement":6,"kinematics.final_velocity":4,
              "reservoir.duration":6}
    assert {k:answer(results[k],k) for k in expected}==expected
    assert integrated(load(),task | {"evidence":task["evidence"] |
           {"covers":[["conveyor-cell","fill"],["conveyor-cell","second"]]}})["status"]=="ambiguous"
    scoped = dict(task, assumptions=["steady operating conditions"])
    assert all(r["status"] == "conditional" and r["assumptions"] == scoped["assumptions"]
               for r in integrated(load(), scoped).values())
    print(json.dumps(expected,indent=2))
