"""Independent post-lock replay. Frozen seeds and scenarios were committed by digest."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'synthetic'/'cumulative'))
if len(sys.argv)>1:sys.path.insert(0,sys.argv[1])
from formulation import load,solve,catalog

def frozen(name,expected):
    blob=(HERE/name).read_bytes()
    assert sha256(blob).hexdigest()==expected
    return json.loads(blob)

seeds=frozen("reviewer-seeds.json","64e3c9d47618f68f5c15896d4b7560e5987eca90e8a40f143f4e5b5a896811f2")
challenge=frozen("reviewer-challenges.json","fcfb8eb9727f1bcb1bc681484d87a7f6eddaeedc7f589e90816d17d4cedd7d1c")

def derive_durations(lib):
    # The reviewer assigns measurements to process roles and takes the unique
    # time from a solution set only after verifying existence and uniqueness.
    cases=[
        ("fill.duration",[("volume","m3",30),("rate","m3/s",5)]),
        ("lift.duration",[("weight","N",12),("rise","m",4),("power","W",6)]),
        ("motion.elapsed",[("displacement","m",-35),("velocity","m/s",-5),("uniform","bool",True)])]
    for specification,(goal,rows) in zip(challenge['settings'],cases,strict=True):
        prefix=goal.split('.')[0]+'.'
        query={'objective':goal,'facts':[dict(id=str(k),type=t,role=prefix+name,value=v)
                                          for k,(name,t,v) in enumerate(rows)]}
        answer=solve(lib,query)['answer']['values']['derived:'+goal]
        if isinstance(answer,list):
            assert answer[0]=='singleton'
            answer=answer[1]
        assert answer==specification['duration']
        assert (specification['power']*answer<=specification['budget']) is specification['admit']
        yield specification,answer

def readings(test,time,variant):
    p,i=test['process'],test['interval']
    a,other="requested account","decoy account"
    spare=time+1 if test['admit'] else time-1
    durations={i:time,"other":spare,"equal":time}
    budgets={a:test['budget'],other:999}
    covers=[(p,i),("unrelated","other")]
    charges=[(p,a),("unrelated",other)]
    if variant=='no_cover':covers.pop(0)
    elif variant=='cross_device':covers[0]=('different',i)
    elif variant=='wrong_account':charges[0]=('different',a)
    elif variant=='missing_duration':durations.pop(i)
    elif variant=='non_unique_equal':covers.append((p,'equal'))
    elif variant=='non_unique_unequal':covers.append((p,'other'))
    elif variant=='partial_second':covers.append((p,'missing'))
    elif variant=='missing_both':
        covers.pop(0)
        charges.pop(0)
    else:assert variant=='full'
    return p,a,covers,charges,durations,budgets

from activation import Rule,Catalog,Investigation
from itertools import permutations

def power_rows():
    return [
        Rule("draw",11,("v","i"),"electrical.dissipation_vi"),
        Rule("draw",11,("i","r"),"electrical.dissipation_ir"),
        Rule("draw",11,("v","r"),"electrical.dissipation_vr")]

def circuits(lib):
    calls=Counter()
    mismatches=Counter()
    extra=[
        Rule("draw",72,("other","j"),"electrical.dissipation_vi"),
        Rule("usage",None,("draw","seconds"),"electrical.energy"),
        Rule("safe",None,("usage","budget"),"electrical.energy_within")]
    for order in permutations(power_rows()):
        for mode in ("scan","role","composite","incremental"):
            index=Catalog(lib,[*extra,*order],mode)
            test=Investigation(index)
            for volts,current,ohms,out,watts in challenge["electric"]:
                evidence=dict(seconds=2,budget=10000,other=100,j=40)
                evidence.update((k,v) for k,v in zip(("v","i","r"),(volts,current,ohms)) if v is not None)
                test.update(evidence,11)
                answer=test.need("safe")
                value=test.need("draw")
                if out=="verified":
                    ok=answer==("value",True) and value==("value",watts)
                elif out=="inconsistent":
                    ok=answer[0]==value[0]=="inconsistent"
                elif out=="conflict":
                    ok=answer[0]==value[0] and value[0] in {"inconsistent","blocked"}
                else:
                    ok=answer[0]==value[0]=="unknown"
                if not ok:
                    mismatches[mode,"evidence",volts,current,ohms,out,answer,value]+=1
                calls["evidence"]+=1
            # Reset between the ordered observational cases and revision stream.
            test=Investigation(index)
            for context,patch,want in [
                (11,dict(v=18,i=3),("value",True)),
                (11,dict(v=18),("unknown",None)),
                (11,dict(v=18,i=3),("value",True)),
                (11,dict(v=18,i=3,r=7),("inconsistent",None)),
                (11,dict(v=18,i=3,r=6),("value",True)),
                (None,dict(v=18,i=3,r=6),("unknown_scope",None)),
                (72,dict(v=18,i=3,r=6),("value",False)),
                (11,dict(v=18,i=3,r=6),("value",True))]:
                facts=dict(seconds=2,budget=200,other=100,j=40,**patch)
                test.update(facts,context)
                actual=test.need("safe")
                if actual!=want:mismatches[mode,"edits",str(patch),want,actual]+=1
                calls["edits"]+=1
    for issue,n in mismatches.items(): print("mismatch",n,issue)
    print("total mismatches",sum(mismatches.values()))
    print("DC checks across six permutations and four strategies",dict(calls))

from grounding import binding,evaluate
from siege import library,stream
def grounding_checks(lib):
    summary=Counter()
    for test,duration in derive_durations(lib):
        for variant,_,expect in challenge["variants"]:
            p,a,covers,charges,durations,budgets=readings(test,duration,variant)
            evidence=dict(covers=covers,charges=charges,durations=durations,budgets=budgets)
            task=dict(process=p,objective="session.admissible",facts=[
                dict(id="obs1",role="session.power",type="W",value=test["power"]),
                dict(id="obs2",role="session.steady",type="bool",value=True)])
            bound=binding(p,evidence,True)
            out=evaluate(lib,task,evidence)
            if expect=="result":
                assert bound["covers"]["identity"]==test["interval"]
                assert bound["charges"]["identity"]==a
                actual=out["answer"]["values"]["derived:session.admissible"]
                assert actual is test["admit"]
            else:
                assert bound["status"]==out["status"]==expect
                actual=out["status"]
            summary[expect]+=1
            print("link",p,variant,actual)
    print("semantic summary",dict(summary))

def maintenance(lib):
    for family in ("electric","flow"):
        for regime in ("unrelated","crowded","wide"):
            rows=library(family,1000,regime,len(lib.records))
            for mode in ("scan","role","composite","incremental"):
                engine=Investigation(Catalog(lib,rows,mode))
                for facts,ctx,goals,ref in stream(family,seeds[0]):
                    engine.update(facts,ctx)
                    assert [engine.need(g) for g in goals]==ref
                print("counts",family,regime,mode,*[engine.cost[k] for k in
                    ("retrievals","examined","activated","executed","evictions","revision_edges")])

def boundary(lib):
    task=dict(process="a",objective="session.admissible",facts=[
        dict(id="p",role="session.power",type="W",value=8),
        dict(id="s",role="session.steady",type="bool",value=True)])
    ev=dict(covers=[("a","run")],durations={"run":5},charges=[("a","battery")],budgets={"battery":40})
    for identity,edge in ((True,1),(None,None)):
        try:
            record=binding(identity,dict(covers=[(edge,"run")],durations={"run":5}))
        except ValueError:record="rejected"
        print("identity",identity,edge,record)
    print("caller assumption",evaluate(lib,dict(task,assumptions=["ideal duty"]),ev)["status"])
    contradictory=dict(ev,charges=[("a","battery"),("a","second")],budgets={"battery":40,"second":40})
    assert evaluate(lib,task,contradictory)["status"]=="ambiguous"
    assert evaluate(lib,task,dict(ev,covers=[]))["status"]=="unknown"
    assert evaluate(lib,task,dict(ev,charges=[]))["status"]=="unknown"
    print("additional link checks passed")

if __name__=="__main__":
    lib=load()
    grounding_checks(lib)
    circuits(lib)
    maintenance(lib)
    boundary(lib)
    for mode in ("scan","role","composite","incremental"):
        e=Investigation(Catalog(lib,power_rows(),mode))
        e.update(dict(v=18,i=3),11)
        original=e.need("draw")
        e.update(dict(v=18,i=3,r=7),11)
        print("conflicting update",mode,original,e.need("draw"))
