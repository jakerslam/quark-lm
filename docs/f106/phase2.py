"""Phase II pack generation, bounded verification, import and revision probes."""
import copy,json,random
from pathlib import Path
from time import process_time_ns as clock
from activation import build,reproduce
from domain import generate,interaction,library_for
from domain_oracle import oracle
from library import Library,load_model
from collections import Counter

ROOT=Path(__file__).resolve().parent
def populate():
    arg=lambda n:["arg",n]
    call=lambda name,*args:["call",name,*args]
    def record(key,args,body,deps,checks,scope):
        return dict(id=key,version=1,category=key.split(".")[0],scope=scope,inputs=args,
                    body=body,dependencies=deps,evidence=checks,
                    provenance="researcher-supplied composition",status="supplied_checked")
    rows=[
        record("math.balance",[[0,32]]*3,call("math.le",call("math.add",arg(0),arg(1)),arg(2)),
               ["math.le","math.add"],[[[2,3,5],True],[[3,3,5],False]],"Two additive demands under a common capacity"),
        record("spatial.rectangle",[[1,8]]*2+[[0,1]]+[[1,8]]*2,
               ["if",call("spatial.fit",arg(0),arg(1),arg(2),arg(3)),
                call("spatial.fit",arg(1),arg(0),arg(2),arg(4)),["literal",False]],
               ["spatial.fit"],[[[2,4,0,2,4],True],[[2,4,1,2,4],False]],"Two-dimensional static aperture compatibility"),
        record("temporal.window",[[0,32]]*3,call("math.le",call("math.add",arg(0),arg(1)),arg(2)),
               ["math.le","math.add"],[[[3,2,5],True],[[3,2,4],False]],"Finishing a task by a deadline given an admissible start"),
        record("objects.admissible",[[0,4]]*2+[[0,32]]*2,
               ["if",call("math.eq",arg(0),arg(1)),call("math.le",arg(2),arg(3)),["literal",False]],
               ["math.eq","math.le"],[[[1,1,4,4],True],[[2,1,1,4],False]],"Match required class and capacity. Instance identity is external."),
    ]
    root=ROOT.parent/"synthetic"
    (root/"knowledge"/"phase2.json").write_text(json.dumps(rows,indent=2)+"\n")
    for name,concept in [("spatial106","spatial.rectangle"),("math106","math.balance"),("temporal106","temporal.window"),("objects106","objects.admissible"),("phase2",None)]:
        manifest=dict(name=name,format=1,packs=["math","spatial","phase2"],concepts=[concept] if concept else [x["id"] for x in rows]+["math.sub","spatial.fit"],optional=[],assumptions=["bounded integers","trusted observations"],runtime="Foundations 105 plus demand-driven movement",verification="docs/f106/phase2.py",limitations="Static apertures, integer time and immutable object properties")
        (root/"manifests"/(name+".json")).write_text(json.dumps(manifest,indent=2)+"\n")

def integrate(lib,seed,remove=None):
    r=random.Random(seed)
    original=interaction(seed) if seed%2==0 else generate("resource",seed)
    props=[(r.randrange(2),r.randint(1,6)) for _ in original.objects]
    limit=r.randint(3,6)
    if seed%4==0:props[0]=(1,limit)
    gates=[r.choice((4,6,8,8,8)) for _ in original.edges]
    if seed%4==0:gates=[8]*len(gates)
    known=range(len(props))
    allowed=tuple(i for i in known if remove=="objects" or lib.call("objects.admissible",props[i][0],1,props[i][1],limit))
    # Represent height as a second local gate. Restrict the relaxation experiment to
    # edges with identical clearance across eligible objects and orientations.
    selected=[]
    direct=[]
    for edge,g in zip(original.edges,gates):
        _,_,_,width,dt,energy,first,last=edge
        fits=remove=="geometry" or g>=max(max(x) for x in original.objects)
        assert fits==(remove=="geometry" or all(lib.call("spatial.rectangle",*obj,a,8,g) for obj in original.objects for a in (0,1)))
        supply=remove=="resource" or lib.call("math.balance",energy,1,original.fuel)
        timely=remove=="time" or lib.call("temporal.window",first,dt,last if last is not None else original.horizon)
        if fits and supply and timely:selected.append(edge)
        if (remove=="geometry" or all(max(x)<=g for x in original.objects)) and (remove=="resource" or energy+1<=original.fuel) and (remove=="time" or first+dt<=(last if last is not None else original.horizon)):
            direct.append(edge)
    assert selected==direct
    assert allowed==tuple(i for i,(tag,w) in enumerate(props) if remove=="objects" or tag==1 and w<=limit)
    from dataclasses import replace
    return replace(original,edges=tuple(selected),allowed=allowed)

def main():
    populate()
    start=clock()
    for _ in range(100):
        lib=load_model("phase2")
    print("100 cold loads ms",(clock()-start)/1e6,"definitions",len(lib.records))
    base=library_for("resource")
    retained=copy.deepcopy(base.records)
    new=[r for r in lib.export(["objects.admissible","temporal.window"]) if r["id"] not in retained]
    start=clock()
    base.import_records(new)
    print("incremental addition with baseline full revalidation ms",(clock()-start)/1e6,"new records",len(new))
    # Conflicting same-ID definition and failed evidence are transactional.
    for name in ("conflict","evidence"):
        edit=copy.deepcopy(new[0])
        saved=copy.deepcopy(base.records)
        if name=="evidence":edit["id"]="invalid.fixture"
        edit["evidence"][0][1]=not edit["evidence"][0][1]
        try:base.import_records([edit])
        except ValueError:assert saved==base.records
        else:raise AssertionError(name)
    results=Counter()
    for seed in range(10700,10780):
        full=integrate(lib,seed)
        for removed in (None,"objects","geometry","resource","time"):
            case=full if removed is None else integrate(lib,seed,removed)
            search,_=build(case,lib,"demand")
            answer=search.run(10000)
            assert answer[:2]==oracle(case)
            if answer[0]=="solved":assert reproduce(search,case,lib,answer[2])==answer[1]
            results[removed,answer[0]]+=1
        if full.edges:
            from dataclasses import replace
            changed=replace(full,edges=tuple(replace_edge(e) for e in full.edges))
            search,_=build(changed,lib,"demand")
            assert search.run(10000)[:2]==oracle(changed)
    print(results)
def replace_edge(e):
    return (*e[:3],1,*e[4:])
if __name__=="__main__":main()
