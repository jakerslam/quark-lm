# Independent review of the operational model and corpus

I reviewed the cumulative model, its host functions, generated records, delivery benchmark and raw results in the same workspace, separately from the implementer. This is exploratory AI validation. It does not provide external review or blind confirmation. I supplied example problems before inspecting the implementation. Some became development checks. The seeded challenges below were written separately after seeing the interface.

## Results

- Reconstructed the model from a JSON round trip, then checked **729** linear equations over small signed coefficients by substituting returned exact solutions and checking the degenerate cases.
- Compared the route procedure with independent bounded edge relaxation on **256** directed multigraphs, including loops, zero costs and parallel edges. All results agreed. I checked the returned path itself in every reachable case.
- In **133** reachable graphs I used travel time as the duration of electrical dissipation in two parallel resistors. I checked both execution modes against the sum of the two branch energies. Removing voltage yielded an unresolved request in every case.
- Recomputed every delivery record from the raw graph and facts using exhaustive simple paths, exact fractions and separate deadline, width and budget comparisons. Of 96 problems, 25 were eligible, 62 were ineligible and 9 had no route. Two execution modes give 192 records. The 96 cases vary the facts in one supplied workflow.
- Replayed 48 hoist records and independently checked opposing moments, available energy and finish times. The ideal energy threshold passed in 42 cases and failed in six. The exercise assumes a lever arm numerically equal to the travel distance and treats electrical input energy as an upper bound. It cannot establish that a real motor would lift the load.
- Verified the original reviewer lever example in SI units, including its fractional arm lengths, and the two-predecessor task join. The linear solver can represent indeterminacy in a supplied scalar equation. It does not automatically derive the inverse of Ohm's law. Signed square inversion was outside the reviewed corpus.

## Conventional challenge and accounting

A conventional pass over the supplied topological order reused the same definitions and evaluated each required node at most once. Across the 87 reachable deliveries it matched the memoized model exactly at **1,131 concept calls**. Across all 96 cases, the simple pass made **1,167** calls, the memoized evaluator made **1,176**, and the evaluator without reuse made **2,403**. The nine-call difference is attributable to traversal order before encountering a blocked route. The conventional control reproduced every result. These counts exclude internal host operations and are specific to this corpus.

This supports within-request reuse. It establishes no advantage over conventional graph execution. My control assumes the supplied topological order and does not duplicate signature checking or trace construction, so I do not compare CPU time against it. The paired timing rows measure warm invocation with tracing. Cold validation, corpus construction, the independent checker and reporting are outside those intervals. The script below recomputes both timing sums directly from the raw records.

## Corrections and remaining boundaries

Initial review found Boolean evidence equating true with one, exported definitions aliasing the running model and an invalid direct Boolean fact being reported as verified. I confirmed the corrected behavior. The first benchmark used reference reachability to select the requested outputs. The revised benchmark requests the same outputs in all cases and reports unavailable travel explicitly. I reran on the corrected rows.

A successful result means the supplied recipe executed. Independent expected-value checks establish correctness on these problems. The runtime trusts authors to specify correct units inside definitions and to interpret graph costs as seconds. Finite examples do not establish general law validity. The investigator supplies concept IDs and bindings, with one producer per value. Goal traversal orders computations but does not independently discover the recipe. Legacy records that validate in older interpreters establish preservation in those runtimes only. They should not count toward executable breadth of the new model without an interoperability test.

## Replay

Run this block in `docs/synthetic/cumulative` with assertions enabled and the checked-in delivery and hoist JSONL files present. It leaves the corpus unchanged.

```python
from fractions import Fraction as Q
from itertools import product
from model import load,Model
from random import Random
import json

m = Model(json.loads(json.dumps(load().export())))
for a,b,c in product(range(-4,5),repeat=3):
    result = m.call('math.linear',a,b,c)
    if a:
        assert result[0]=='singleton' and a*result[1]+b==c
    else:
        assert result==(('all',) if b==c else ('empty',))

def step(out,concept,*args):
    return {'out':out,'concept':concept,'in':list(args)}

def exact(q):
    return q.numerator if q.denominator==1 else {'fraction':[q.numerator,q.denominator]}

r=Random(11485)
vertices='ABCDEF'
reachable=0
for sample in range(256):
    edges=[(r.choice(vertices),r.choice(vertices),r.randrange(10)) for _ in range(r.randrange(25))]
    shortest={'A':0}
    for _ in range(5):
        previous=shortest.copy()
        for a,b,cost in edges:
            if a in previous:
                shortest[b]=min(shortest.get(b,999),previous[a]+cost)
    route=m.call('algorithms.shortest_route',edges,'A','F')
    if 'F' not in shortest:
        assert route is None
        continue
    reachable+=1
    d,path=route
    assert path[0]=='A' and path[-1]=='F' and d==shortest['F']
    assert d==sum(min(c for a,b,c in edges if (a,b)==(u,v)) for u,v in zip(path,path[1:]))
    volt,R,S=(r.randrange(1,70) for _ in range(3))
    problem=dict(facts={'graph':['graph',edges], 'start':['id','A'], 'stop':['id','F'],
                        'v':['V',volt], 'r':['ohm',R], 's':['ohm',S]},
                 steps=[step('route','algorithms.shortest_route','graph','start','stop'),
                        step('t','algorithms.route_duration','route'),
                        step('eq','electrical.parallel','r','s'),
                        step('i','electrical.current','v','eq'),
                        step('p','electrical.power','v','i'),
                        step('e','electrical.energy','p','t')],
                 goals=['e','t'])
    # Resistive heat in the two independent branches over the shortest trip.
    heat=shortest['F']*(Q(volt**2,R)+Q(volt**2,S))
    for memo in (True,False):
        answer=m.solve(problem,memo=memo)
        assert answer['values']=={'e':exact(heat),'t':shortest['F']}
    del problem['facts']['v']
    assert m.solve(problem)['status']=='unknown'
print('729 equations and 256 graphs. Reachable graphs:',reachable)

from collections import Counter
from pathlib import Path
from model import encode
from kernel import Unavailable
rows=list(map(json.loads,Path('../../c114/cases.jsonl').read_text().splitlines()))
calls=Counter()
elapsed=Counter()
score=Counter()
def enumerate_paths(edges,history):
    if history[-1]=='d':
        yield 0
    for u,v,t in edges:
        if u==history[-1] and v not in history:
            for tail in enumerate_paths(edges,history+[v]):
                yield t+tail
def topo(problem):
    # Choose ancestors, then run each once in the supplied topological order.
    required=set(problem['goals'])
    for step in reversed(problem['steps']):
        if step['out'] in required:required.update(step['in'])
    vals={k:x[1] for k,x in problem['facts'].items()}
    ops=Counter()
    for step in problem['steps']:
        if step['out'] not in required:continue
        try:vals[step['out']]=m.call(step['concept'],*(vals[k] for k in step['in']),counter=ops)
        except Unavailable:break
    return {k:encode(vals[k]) for k in problem['goals'] if k in vals},ops
for seed,memo,task,_,result,cpu in rows:
    facts={k:x[1] for k,x in task['facts'].items()}
    dist=min(enumerate_paths(facts['graph'],['a']),default=None)
    values,ops=topo(task)
    assert values==result['values']
    if memo:calls['topo']+=sum(ops.values())
    if dist is None:
        assert result['status']=='blocked' and result['values']=={'route':None}
        category='unreachable'
    else:
        voltage=facts['voltage']
        current=Q(voltage,facts['ra'])+Q(voltage,facts['rb'])
        heat=current*dist*voltage
        end=dist+facts['ready']
        ok=heat<=facts['limit'] and facts['items'][0][1]<=facts['aperture'] and end<=facts['deadline']
        path=values['route'][1]
        assert path[0]=='a' and path[-1]=='d'
        assert dist==sum(min(t for a,b,t in facts['graph'] if a==u and b==v) for u,v in zip(path,path[1:]))
        assert values['route'][0]==dist and values['energy']==exact(heat)
        assert values['allowed'] is ok and values['current']==exact(current) and values['finish']==end
        assert values==result['values']
        if memo:
            assert ops==result['calls']
            calls['topo_reachable']+=sum(ops.values())
        category='eligible' if ok else 'ineligible'
    calls[memo]+=sum(result['calls'].values())
    elapsed[memo]+=cpu
    if memo:score[category]+=1
print(score,calls,elapsed)

def reject(thunk):
    try:thunk()
    except ValueError:return
    raise AssertionError('invalid binding accepted')

valid=dict(id="test",version=1,inputs=["bool"],output="bool",body=["arg",0],dependencies=[],evidence=[[[True],True]],scope='Boolean identity',provenance='test')
reject(lambda: Model([{**valid,"evidence":[[[True],1]]}]))
v=Model([valid])
valid["body"]=["literal",False]
v.export()[0]['body']=['literal',False]
assert v.call("test",True) is True
reject(lambda: v.solve(dict(steps=[],goals=['t'],facts={'t':['bool',37]})))
reject(lambda: m.call('spatial.fits_axis',-1,0))
reject(lambda: m.call('mechanics.required_arm',-2,1))
reject(lambda: m.call('math.ratio',1,0))
reject(lambda: m.call('algorithms.shortest_route',[['x','y',-1]],'x','y'))
assert m.call('temporal.finish',m.call('temporal.join',3,5),2)==7
assert m.call('mechanics.required_arm',m.call('mechanics.moment_si',18,Q(2,5)),12)==Q(3,5)
print('Boundary checks passed')

def q(v):
    return Q(*v['fraction']) if isinstance(v,dict) else Q(v)
lift=Counter()
for line in Path('../../c114/hoist.jsonl').read_text().splitlines():
    seed,p,stored=json.loads(line)
    assert json.loads(json.dumps(m.solve(p)))==stored
    f={name:v[1] for name,v in p['facts'].items()}
    ans=stored['values']
    assert q(ans['arm'])*f['counter']==f['f']*f['lever']
    assert ans['finish']-f['dt']==max(f['prepA'],f['prepB'])
    assert ans['enough'] is (f['f']*f['x']*f['r'] <= f['v']**2*f['dt'])
    lift[ans['enough']]+=1
print(lift)
```
