"""Exploratory checks for stable identity, inherited context and resolution."""
from collections import defaultdict
from dataclasses import dataclass
from time import process_time_ns as cpu
import json
import pickle
import random

REGIONS = {('matter',):{'domain':'material'}, ('matter','metal'):{'unit':'grams'},
           ('matter','plant'):{'unit':'grams'}, ('tool',):{'domain':'artifact'},
           ('tool','cut'):{'unit':'millimeters'}}

def inherited(path):
    props={}
    for depth in range(1,len(path)+1):
        props.update(REGIONS.get(path[:depth],{}))
    return props

def identity(seed):
    rng=random.Random(seed)
    start=cpu()
    ids={i:(rng.choice([('matter','metal'),('matter','plant'),('tool','cut')]),
             rng.choice(('red','blue','white')),rng.randrange(10)) for i in range(3000)}
    ids[1]=ids[0]
    canonical_setup=cpu()-start
    start=cpu()
    flat={i:dict(inherited(region), color=color, rank=rank) for i,(region,color,rank) in ids.items()}
    flat_setup=cpu()-start
    start=cpu()
    region_index=defaultdict(set)
    properties=defaultdict(set)
    for i,(region,color,rank) in ids.items():
        region_index[region].add(i)
        properties[color,rank].add(i)
    indexed_setup=cpu()-start
    probes=[(rng.choice(('grams','millimeters')),rng.choice(('red','blue','white')),rng.randrange(10))
            for _ in range(48)]
    start=cpu()
    scanned=[{i for i,p in flat.items() if (p['unit'],p['color'],p['rank'])==q} for q in probes]
    scan=cpu()-start
    start=cpu()
    flattened_index=defaultdict(set)
    for i,p in flat.items():
        flattened_index[p['unit'],p['color'],p['rank']].add(i)
    flat_index_setup=cpu()-start
    start=cpu()
    flat_hits=[flattened_index.get(q,set()) for q in probes]
    flat_index_query=cpu()-start
    start=cpu()
    hierarchical=[]
    for unit,color,rank in probes:
        members=properties[color,rank]
        hierarchical.append({i for i in members if inherited(ids[i][0])['unit']==unit})
    nested_query=cpu()-start
    assert scanned==flat_hits==hierarchical
    first=ids[0]
    assert first==ids[1] and 0 != 1
    # Both layouts leave the two object identities independently addressable.
    start=cpu()
    region,color,rank=first
    properties[color,rank].remove(0)
    revised=(rank+1)%10
    ids[0]=(region,color,revised)
    properties[color,revised].add(0)
    edit_nested=cpu()-start
    start=cpu()
    unit=inherited(region)['unit']
    flattened_index[unit,color,rank].remove(0)
    flat[0]['rank']=revised
    flattened_index[unit,color,revised].add(0)
    edit_flat=cpu()-start
    assert ids[1]==first and 1 in properties[color,rank] and 0 not in properties[color,rank]
    assert 0 in flattened_index[unit,color,revised] and 1 in flattened_index[unit,color,rank]
    assert set.union(*region_index.values())==set(ids)
    return dict(seed=seed,kind='identity',checks=len(probes),setup_ns=[canonical_setup+indexed_setup,flat_setup,flat_setup+flat_index_setup],
                query_ns=[nested_query,scan,flat_index_query],edit_ns=[edit_nested,edit_flat],
                bytes=[len(pickle.dumps((ids,REGIONS,region_index,properties))),
                       len(pickle.dumps(flat)),len(pickle.dumps((flat,flattened_index)))])

@dataclass
class Operation:
    identifier: str
    surface: dict
    body: tuple | None = None

def evaluate(body,value):
    cost=0
    for name,operand in body:
        if name=='add':
            value+=operand
        elif name=='multiply':
            value*=operand
        else:
            raise ValueError(name)
        cost+=1
    return value,cost

def abstraction():
    operation=Operation('affine', {x:2*x+1 for x in range(16)})
    references={'card':operation.identifier,'metric':operation.identifier}
    scope=range(-8,16)
    certificate={x:2*x+1 for x in scope}
    candidates=[(('add',1),('multiply',2)), (('multiply',2),('add',1))]
    for body in candidates:
        if all(evaluate(body,x)[0]==y for x,y in certificate.items()):
            assert all(evaluate(body,x)[0]==y for x,y in operation.surface.items())
            operation.body=body
    assert operation.body==candidates[1] and set(references.values())=={operation.identifier}
    results=[]
    for mode in ('surface','expanded','adaptive'):
        count=0
        start=cpu()
        outputs=[]
        for x in scope:
            if mode=='surface' or (mode=='adaptive' and x in operation.surface):
                outputs.append(operation.surface.get(x))
                count+=1
            else:
                y,steps=evaluate(operation.body,x)
                outputs.append(y)
                count+=steps
        elapsed=cpu()-start
        assert all(got is None or got==certificate[x] for x,got in zip(scope,outputs))
        results.append(dict(mode=mode,verified=sum(x is not None for x in outputs),operations=count,query_ns=elapsed))
    return dict(kind='abstraction',identity=operation.identifier,body=operation.body,results=results,
                certificate_cases=len(certificate),wrong_definition_rejected=True)

if __name__=='__main__':
    for seed in range(10501,10509):
        print(json.dumps(identity(seed)))
    print(json.dumps(abstraction()))
