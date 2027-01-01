"""Locked C122 independent challenges, exact physical references and replay."""
from pathlib import Path
from hashlib import sha256
from fractions import Fraction
import json, sys
from copy import deepcopy

ROOT = Path(__file__).resolve().parent
HASHES = {
    "holdout":"e7369a2a8fb65afe80328ede83f999e8ebbacc6ec5a900ab0b3bb2555d35690e",
    "lift":"6aeec1a54eba74d9486d1633d0e1534bcff5623e3d5e418fddf1216c812efc26",
    "transfer":"54ce96618c35ec76cacedabb0192ff8dcad7be0afc31e23b7a23b26557bbbca1",
}
def cases():
    for group,digest in HASHES.items():
        content=(ROOT/f"reviewer-{group}.jsonl").read_bytes()
        assert sha256(content).hexdigest()==digest
        yield from map(json.loads,content.splitlines())

def adapt(q):
    req=deepcopy(q)
    goal=req["objective"]
    names={"kinematics.acceleration":"accel.value","kinematics.mass":"mass.value",
           "load.dissipation":"resistor.power","batch.duration":"fill.duration"}
    if goal in names:
        req["objective"]=names[goal]
        for fact in req["facts"]:
            key=fact["role"]
            root=req["objective"].split(".")[0]
            fact["role"]=root+"."+("net_force" if key=="force" else key)
    return req

def decode(v):
    if type(v)==dict:
        return Fraction(*v["fraction"])
    return v

def confirm(r):
    q=r["query"]
    obs={a["role"]:a["value"] for a in q["facts"]}
    x=decode(r["reference"])
    if x=="ambiguous":
        assert len({f["value"] for f in q["facts"] if f["role"]=="voltage"})==2
    elif x=="unknown":
        assert (obs.get("mass",1) is None or obs.get("rate",1) is None
             or obs.get("lift.available_time",1) is None or
             ("current" in obs and "voltage" not in obs and "resistance" not in obs))
    elif x=="invalid":
        assert any(obs.get(k,1)<=0 for k in ("mass","rate","resistance","lift.power"))
    elif x=="inconsistent":
        if "acceleration" in obs:
            assert obs["force"] and not obs["acceleration"]
        else:
            assert obs["voltage"]!=obs["resistance"]*obs["current"]
    elif x=="underdetermined":
        assert obs["force"]==obs["acceleration"]==0
    elif q["objective"]=="kinematics.mass":
        assert x>0 and x*obs["acceleration"]==obs["force"]
    elif q["objective"]=="kinematics.acceleration":
        assert obs["mass"]>0 and x*obs["mass"]==obs["force"]
    elif q["objective"]=="load.dissipation":
        assert x==obs["current"]*18
        assert obs.get("voltage") in (18,None)
        assert obs.get("resistance",6)*obs["current"]==18
    elif q["objective"]=="batch.duration":
        assert obs["rate"]>0 and x*obs["rate"]==obs["volume"]
    elif q["objective"]=="lift.on_time":
        assert x is (obs["lift.power"]*obs["lift.available_time"]>=obs["lift.weight"]*obs["lift.rise"])
    elif q["objective"]=="heated_batch.admissible":
        assert obs["length"]*obs["width"]*obs["depth"]==obs["rate"]*12
        assert obs.get("resistance",6)*obs["current"]==obs.get("voltage",12)==12
        assert x is (obs["deadline"]>=obs["start"]+12 and obs["budget"]>=24*12)
    else: raise AssertionError(r)

def baseline():
    from formulation import solve
    from model import load
    lib=load()
    for row in cases():
        confirm(row)
        result=solve(lib,adapt(row["query"]))
        print(row["id"],result["status"])
        assert result["status"]=="unsupported"


# The three teacher-supplied connectors are outside the canonical role table.
CONNECTORS=[
    ["heated_batch.heating","electrical.energy","resistor.power","reservoir.duration"],
    ["heated_batch.within_budget","electrical.energy_within","heated_batch.heating","heated_batch.budget"],
    ["heated_batch.admissible","logic.and","heated_batch.within_budget","reservoir.on_time"],
]
def transfer(q):
    req=deepcopy(q)
    for fact in req["facts"]:
        field=fact["role"]
        prefix=("reservoir" if field in ("length","width","depth","rate","start","deadline")
                else "resistor" if field in ("voltage","current","resistance")
                else "heated_batch")
        fact["role"]=prefix+"."+field
    return req

def closure(rows,objective):
    required={objective}
    while True:
        deps={k for target,_,*args in rows if target in required for k in args}
        if deps<=required:break
        required.update(deps)
    return [r for r in rows if r[0] in required]


def diagnostic(lib):
    from itertools import product
    from collections import Counter
    from formulation import solve
    counts=Counter()
    failures=[]
    for v,i,r in product([None,-6,-2,0,2,6],[None,-3,-1,0,1,3],[None,1,2,3,6]):
        # Solve directly for a finite positive resistance and consistent current.
        if sum(x is None for x in [v,i,r])>=2:continue
        facts=[dict(id=k,type=unit,role="resistor."+k,value=x) for k,unit,x in
               [("voltage","V",v),("current","A",i),("resistance","ohm",r)] if x is not None]
        q=dict(objective="resistor.power",facts=facts)
        if r is None:
            plausible=(v==i==0 or v*i>0)
            p=v*i
        else:
            actual=Fraction(v,r) if i is None else i
            plausible=(v is None or v==actual*r)
            p=actual*actual*r
        reply=solve(lib,q)
        values=reply.get("values",{})
        counts[("valid" if plausible else "impossible",reply["status"])]+=1
        if (bool(values)!=plausible or values and decode(values[q["objective"]])!=p):
            failures.append((v,i,r,reply["status"],values))
    print("extra resistor checks",sum(counts.values()),dict(counts))
    print("violations",len(failures),failures[:5])
    assert not failures


def extract(reply):
    status=reply["status"]
    if status=="formulated":
        assert reply["answer"]["status"]=="evaluated"
        return next(iter(reply["answer"]["values"].values()))
    if status=="verified":
        return next(iter(reply["values"].values()))
    return status

def run():
    from formulation import solve,catalog
    from model import load,Model
    runtime=ROOT.parent/"synthetic"/"cumulative"
    edges=json.loads((runtime/"roles.json").read_text())
    model=load()
    restored=Model(json.loads(json.dumps(model.export())))
    assert restored.records==model.records
    for name in model.records:
        pack=Model(json.loads(json.dumps(model.export([name]))))
        assert pack.records[name]==model.records[name]
    print("records",len(model.records),"roles",len(edges))
    used={}
    for row in cases():
        confirm(row)
        q=adapt(row["query"])
        x=row["id"].startswith("X")
        if x:
            q=transfer(q)
            assert solve(model,q)["status"]=="unsupported"
        rules=edges+CONNECTORS if x else edges
        result=solve(model,q,catalog(model,rules))
        actual=extract(result)
        print(row["id"],row["reference"],actual)
        need=closure(rules,q["objective"])
        packed=json.dumps([model.export({r[1] for r in need}),need])
        defs,law=json.loads(packed)
        subset=Model(defs)
        used[q["objective"]]=(len(defs),len(law))
        q["facts"].reverse()
        for i,f in enumerate(q["facts"]):f["id"]="renamed-"+str(i)
        for runtime in (restored,subset):
            val=solve(runtime,q,catalog(runtime,law[::-1]))
            assert extract(val)==actual
        if type(row["reference"])!=str:
            assert type(actual)==type(row["reference"]) and actual==row["reference"]
        else:
            expected={"M1":"blocked","M2":"blocked","P8":"inconsistent"}.get(
                row["id"],"blocked" if row["reference"]=="invalid" else row["reference"])
            assert actual==expected
    print("definition and rule closure sizes",used)
    diagnostic(model)

if __name__=="__main__":
    sys.path.insert(0,str(ROOT.parent/"synthetic"/"cumulative"))
    run()
