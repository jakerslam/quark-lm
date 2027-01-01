import json,sys,time
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"synthetic"/"cumulative"))
from formulation import load,formulate,catalog
from model import Model
from fixtures import fixture,FAMILIES

def forward(p,rules):
    facts={f["id"]:[f["type"],f["value"]] for f in p["facts"]}
    bound={f["role"]:f["id"] for f in p["facts"]}
    steps=[]
    while p["objective"] not in bound:
        before=len(steps)
        for out,(op,ins) in rules.items():
            if out not in bound and all(k in bound for k in ins):
                key="derived:"+out
                steps.append(dict(out=key,concept=op,**{"in":[bound[k] for k in ins]}))
                bound[out]=key
        if len(steps)==before:raise AssertionError("incomplete fixture")
    return dict(facts=facts,steps=steps,goals=[bound[p["objective"]]])

def main():
    start=time.process_time_ns()
    model=load()
    reg=catalog(model)
    setup=time.process_time_ns()-start
    restored=Model(json.loads(json.dumps(model.export())))
    count=Counter()
    with open("raw.jsonl","w") as out:
        for seed in json.load(open("seeds.json")):
            for family in FAMILIES:
                p,want=fixture(seed,family)
                rules,types=reg
                local={k:v for k,v in rules.items() if k.split(".")[0]==family}
                for arm in ("full","local","forward"):
                    start=time.process_time_ns()
                    if arm=="forward":
                        task=forward(p,rules);n=None
                    else:
                        result=formulate(model,p,reg if arm=="full" else (local,types))
                        assert result["status"]=="formulated"
                        task,n=result["recipe"],result["candidates"]
                    prep=time.process_time_ns()-start
                    tick=time.process_time_ns()
                    r=model.solve(task)
                    cpu=time.process_time_ns()-tick
                    assert list(r["values"].values())==[want]
                    assert restored.solve(task)==r
                    print(json.dumps([seed,family,arm,p,want,n,prep,cpu,r]),file=out)
                    count[family,arm]+=1
                erased=dict(p,facts=[dict(f,role=None) for f in p["facts"]])
                assert formulate(model,erased,reg)["status"]=="unknown"
                f=next(f for f in p["facts"] if f["role"]!="unrelated")
                duplicate=dict(p,facts=[*p["facts"],dict(f,id="duplicate")])
                assert formulate(model,duplicate,reg)["status"]=="ambiguous"
                renamed=dict(p,facts=[dict(f,id="renamed/"+f["id"]) for f in reversed(p["facts"])])
                assert list(model.solve(formulate(model,renamed,reg)["recipe"])["values"].values())==[want]
                if family=="reservoir":Path("example.json").write_text(json.dumps(p,indent=2)+"\n")
    print("model and role index CPU ns",setup)
    print(*sorted(count.items()),sep="\n")
    rows=list(map(json.loads,open("raw.jsonl")))
    for a in ("full","local","forward"):
        q=[x for x in rows if x[2]==a]
        print(a,"formulate/execute CPU ms",sum(x[6] for x in q)/1e6,sum(x[7] for x in q)/1e6)
if __name__=="__main__":main()
