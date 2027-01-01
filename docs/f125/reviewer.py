"""Recompute withheld route and timed-planning answers without the search engine."""
from hashlib import sha256
from pathlib import Path
from copy import deepcopy
from itertools import permutations
from collections import Counter
import json,sys
HERE=Path(__file__).resolve().parent

def frozen(path,digest):
    b=(HERE/path).read_bytes()
    assert sha256(b).hexdigest()==digest
    return json.loads(b)

seeds=frozen('reviewer-seeds.json','d9810af8242b6b34d08738f1b139fd98626949828d7ec37454b835ff3dce5dab')
locked=frozen('reviewer-challenges.json','dc26e8ff592b2a737bc6a6c750105a322d811d05788c8007d75e52e66ca2227a')

def request(family,parts=(0,1,2,3)):
    f=locked['route' if family=='route' else 'planning']
    edges=family=='route'
    p=(dict(source=f['start'],target=f['goal'],deadline=f['deadline'],
            width=f['width'],budget=f['budget']) if edges else deepcopy(f['world']))
    selected=[deepcopy(f['parts'][i]) for i in parts]
    p['edges' if edges else 'actions']=[r for part in selected for r in part]
    arms=[dict(key='choice'+str(i),enabled=True,
               ids=[x[0] if edges else x['id'] for x in part]) for i,part in zip(parts,selected)]
    return dict(family=family,problem=p,arms=arms)

def route(p):
    # Removing any cycle cannot increase either nonnegative cost.
    routes=[]
    def extend(node,t,e,seen):
        if node==p['target']:
            routes.append((t,e))
            return
        for k,u,v,dt,de,width in p['edges']:
            if u!=node or v in seen or width<p['width']:continue
            if t+dt<=p['deadline'] and e+de<=p['budget']:
                extend(v,t+dt,e+de,seen|{v})
    extend(p['source'],0,0,{p['source']})
    return list(min(routes)) if routes else None

def advance(p,s,t,a):
    if not a.get('enabled',True):return
    if any(s[k]!=x for k,op,x in a['guards']):return
    n=s.copy()
    for k,op,x in a['effects']:n[k]=x if op=='set' else s[k]+x
    end=t+a['duration']
    if t<a.get('earliest',0) or t>a.get('latest_start',p['deadline']):return
    if end>min(p['deadline'],a.get('latest_finish',p['deadline'])):return
    if any(not lo<=n[k]<=hi for k,(lo,hi) in p['bounds'].items()):return
    return end,n

def planning(p):
    # Every admissible waiting time and all zero-duration successors.
    def state(s):return tuple(sorted(s.items()))
    layers=[set() for _ in range(p['deadline']+1)]
    layers[0].add(state(p['initial']))
    for t,layer in enumerate(layers):
        seen=set()
        while layer:
            row=layer.pop()
            if row in seen:continue
            seen.add(row)
            s=dict(row)
            if s['node']==9:return t
            if t<p['deadline']:layers[t+1].add(row)
            for a in p['actions']:
                r=advance(p,s,t,a)
                if r is not None:layers[r[0]].add(state(r[1]))
    return None

def references(family):
    f=locked['route' if family=='route' else 'planning']
    solve=route if family=='route' else planning
    for i,want in enumerate(f['optimal_by_part']):
        assert solve(request(family,[i])['problem'])==want
    assert solve(request(family)['problem'])==f['best']
    yield request(family),f['best']
    for key,value,want in f['changes']:
        q=request(family)
        if key=='fuel':q['problem']['initial'][key]=value
        else:q['problem'][key]=value
        assert solve(q['problem'])==want
        yield q,want

def witness(q,ans):
    p=q["problem"]
    if q["family"]=="route":
        _,t,e,path=ans
        rows={r[0]:r for r in p['edges']}
        node,used,elapsed=p["source"],0,0
        for name in path:
            _,u,v,d,c,w=rows[name]
            assert node==u and w>=p['width']
            node=v
            used+=c
            elapsed+=d
        assert node==p['target'] and t==elapsed<=p['deadline'] and e==used<=p['budget']
        return [t,e]
    _,t,path,final=ans
    acts={a['id']:a for a in p["actions"]}
    s=p['initial'].copy()
    now=0
    for step in path:
        if isinstance(step,str):
            name,start=step,now
            end=start+acts[name]['duration']
        else:name,start,end=step
        assert type(start) is type(end) is int and start>=now
        now,s=advance(p,s,start,acts[name])
        assert now==end
    assert now==t and s==dict(final) and s['node']==9
    return t

from loop import Limits,Policy,load,solve,verify_route,verify_plan
from model import Model

def unknown_probe(model,family):
    q=request(family)
    if family=="route":
        q["problem"]["edges"].append(["latent","origin","home",None,1,4])
    else:
        q['problem']['actions'].append(dict(id='latent',duration=1,guards=[],effects=[['node','set',9]],enabled=None))
    out=solve(model,q,Policy("fixed",0),contract="exact")
    print(family,"latent shortcut",out["status"])
    assert out["status"]=="feasible"
    witness(q,out["witness"])

def prefix_probe(model):
    q=request('route',[3])
    q['arms'][0].update(checkpoint='spur',prefix_ids=['fa','fb'],ids=['fc'])
    for calls in (1,2,3):
        out=solve(model,q,Policy("fixed",0),Limits(calls=calls))
        print("one-prefix probe",calls,out["status"],out["stats"])
        assert out['stats']['calls']<=calls
        if calls<=2:assert out["status"]=="exhausted"
        else:assert out['status']=="verified" and witness(q,out["witness"])==[6,5]

def tests(lib):
    restored=Model(json.loads(json.dumps(lib.export())))
    for family in ['route','plan']:
        summary=Counter()
        for q,best in references(family):
            for order in permutations(q['arms']):
                trial=dict(q,arms=list(order))
                for contract in ['witness','exact']:
                    out=solve(lib,trial,Policy('fixed',0),Limits(),contract,trace=True)
                    assert out==solve(restored,trial,Policy('fixed',0),Limits(),contract,trace=True)
                    summary[contract,out['status']]+=1
                    if best is None:
                        assert out['status']=='infeasible' and out['witness'] is None
                        continue
                    cost=witness(q,out['witness'])
                    if contract=='exact':
                        assert out['status']=='optimal' and cost==best,(best,out)
                    else:
                        assert out['status']=='verified'
                        if cost!=best:summary['suboptimal but valid']+=1
        print(family,'permutations',dict(summary))
        q=request(family)
        for cap in [Limits(attempts=0),Limits(calls=0),Limits(attempts=1)]:
            out=solve(lib,q,Policy("fixed",0),cap)
            print(family,cap,out["status"],out["witness"])
            if cap.calls*cap.attempts==0:assert out["status"]=="exhausted"
            else:
                assert out["status"]=="verified"
                assert witness(q,out["witness"]) in (9,[9,3])
        dead=request(family,[1,0,2,3])
        assert solve(lib,dead,Policy("fixed",0),Limits(attempts=1))["status"]=="exhausted"
        if family=="plan":
            for kind in ("witness","exact"):
                out=solve(lib,q,Policy("fixed",0),Limits(expansions=0),kind)
                assert out["status"]=="exhausted"
                print("inner zero expansion",kind,out["status"])
        unknown_probe(lib,family)
        simulation=Counter()
        for seed in seeds:
            for name in ("last","success","cost","ucb","fixed","uniform","restart"):
                policy=Policy(name,seed)
                contexts=list(references(family))
                for trial,best in contexts+contexts[::-1]:
                    before=Policy.restore(policy.portable())
                    output=solve(lib,trial,policy,trace=True)
                    assert solve(lib,trial,before,trace=True)==output
                    assert policy.portable()==before.portable()
                    trace=output["trace"]
                    assert output["stats"].get("attempts",0)<=8 and output["stats"].get("calls",0)<=12
                    if name!='restart':
                        assert len(set(x[0] for x in trace))==len(trace)
                    if output["status"]=="verified":
                        assert best is not None
                        witness(trial,output["witness"])
                    elif output["status"]=="infeasible":
                        assert best is None
                    else:assert output["status"]=="exhausted"
                    simulation[name,output["status"]]+=1
        print(family,"warm streams",dict(simulation))
    prefix_probe(lib)
    from formulation import solve as conceptual
    query=dict(objective='resistor.power',facts=[
        dict(id='V',role='resistor.voltage',type='V',value=18),
        dict(id='I',role='resistor.current',type='A',value=3)])
    assert conceptual(lib,query)['status']=='verified'
    query['facts'].append(dict(id='R',role='resistor.resistance',type='ohm',value=7))
    assert conceptual(lib,query)['status']=='inconsistent'
    print('independent DC consistency check passed')

if __name__=="__main__":tests(load())
