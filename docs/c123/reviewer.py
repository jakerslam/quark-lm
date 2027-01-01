"""Independent frozen-inverse, scope and previously withheld composition checks."""
from collections import Counter
from pathlib import Path
from fractions import Fraction
from hashlib import sha256
from copy import deepcopy
from random import Random
import sys,json

ROOT=Path(__file__).resolve().parent
RUNTIME=ROOT.parent/'synthetic'/'cumulative'
FROZEN={
    'inverses':'74d5d4663885743f846027f2749a6d69d5e31d6c98dc7bbdcf56357c43032dd7',
    'scope':'8f3cf5cdc1a83f96799a20f27a17a49f3c7378f3b8b567d49969e85e57fe0037',
    'unseen':'1cf5808a590b749ef35c171341806f158d3a96ca81314dbc83e21ed2b2cd8ce3',
}
INVERSES={
    'mass.solutions':('mass.net_force','mass.acceleration','positive'),
    'motion.elapsed':('motion.displacement','motion.velocity','nonnegative'),
    'flow.required_rate':('flow.target_change','flow.duration','nonnegative'),
    'power.solutions':('power.energy','power.duration','nonnegative'),
}
FLAGS={'flow.required_rate':['flow.constant'],'motion.elapsed':['motion.uniform'],
       'power.solutions':['power.constant'],'netflow.change':['netflow.constant'],
       'plan.within_budget':['plan.steady_1','plan.steady_2'],'batch.lift_setting':['netflow.constant','power.constant']}

def prepare(group,row):
    # Explicit researcher attestations of conditions in the frozen descriptions.
    q=deepcopy(row['query'])
    if group!='scope' or row['code'].startswith('S'):
        for n,role in enumerate(FLAGS.get(q['objective'],())):
            q['facts'].append(dict(id='subject-to-'+str(n),role=role,type='bool',value=True))
    return q

def cases():
    for key,digest in FROZEN.items():
        content=(ROOT/f'reviewer-{key}.jsonl').read_bytes()
        assert sha256(content).hexdigest()==digest
        for row in map(json.loads,content.splitlines()):
            yield key,row,prepare(key,row)

def baseline():
    from model import load
    from formulation import solve
    lib=load()
    for _,row,q in cases():
        result=solve(lib,q)
        assert result['status']=='unsupported'
        print(row['code'],result['status'])

def decode(v):
    if isinstance(v,dict):return Fraction(*v['fraction'])
    return v

def inverse(total,coefficient,domain,answer):
    # A nonzero multiplier is injective. Check singleton existence by substitution.
    # For a missing root, inspect the sign constraint without forming a quotient.
    if coefficient==0:
        expected=['domain',domain] if total==0 else ['empty']
        assert answer==expected
    elif total*coefficient<0 or (total==0 and domain=='positive'):
        assert answer==['empty']
    else:
        tag,x=answer
        value=Fraction(decode(x))
        assert tag=='singleton' and coefficient*value==total
        assert value>0 if domain=='positive' else value>=0

def fresh(lib):
    from formulation import solve,catalog
    from model import encode
    # The seed was drawn after d0e4496. Each inverse gets the same magnitude pool.
    rng=Random(1344936225286051)
    rows=json.loads((RUNTIME/'roles.json').read_text())
    registry=catalog(lib,rows)
    pool=[]
    for i in range(256):
        def mag():
            p=0 if rng.randrange(5)==0 else rng.randrange(1,10**6)*(2**71 if i%9==0 else 1)
            return Fraction(p,rng.randrange(1,29))
        pool.append((mag(),mag()))
    templates={q['objective']:q for _,row,q in cases() if row['code'] in ('M0','V0','E0','T0')}
    for g,(name,alternate,kind) in INVERSES.items():
        counts=Counter()
        for x,y in pool:
            if name.startswith(('mass.','motion.')):
                x*=rng.choice([-1,1])
                y*=rng.choice([-1,1])
            q=deepcopy(templates[g])
            for item in q['facts']:
                if item['role']==name:item['value']=encode(x)
                if item['role']==alternate:item['value']=encode(y)
            rng.shuffle(q['facts'])
            ans=result(solve(lib,q,registry))
            inverse(x,y,kind,ans)
            counts[ans[0]]+=1
        print('extra inverse tests',g,dict(counts))
    for group,row,q in cases():
        if row['code'] not in ('N2','N3','S0'):continue
        for flag in FLAGS[q['objective']]:
            for state in (False,None):
                trial=deepcopy(q)
                for f in trial['facts']:
                    if f['role']==flag:f['value']=state
                assert result(solve(lib,trial,registry))==('unknown' if state is None else 'blocked')
    print('zero duration, zero net rate and interval applicability tests passed')

CONNECTORS=[
    ['transfer.duration','temporal.fill_duration','netflow.change','transfer.rate'],
    ['batch.lift_setting','electrical.draw_solutions','lift.work','transfer.duration','power.constant'],
]
def result(r):
    if r['status']=='formulated':
        return next(iter(r['answer']['values'].values()))
    if r['status']=='verified':
        return next(iter(r['values'].values()))
    return r['status']

def historical(model,restored):
    from formulation import solve
    archive=(ROOT.parent/'c122'/'tournament.jsonl').read_text()
    counted=set()
    for index,arm,q,expected,logged,_ in map(json.loads,archive.splitlines()):
        assert logged==expected
        if arm!='demand':continue
        assert index not in counted
        counted.add(index)
        actual=result(solve(model,q))
        assert type(actual)==type(expected) and actual==expected
        assert result(solve(restored,q))==actual
    assert len(counted)==288
    print('archived C122 cases',len(counted))

def subtree(edges,goal):
    required={goal}
    while True:
        deps={x for name,op,*args in edges if name in required for x in args}
        if deps<=required:break
        required.update(deps)
    return [row for row in edges if row[0] in required]

def replay():
    from model import load,Model
    from formulation import solve,catalog
    lib=load()
    rules=json.loads((RUNTIME/'roles.json').read_text())
    restored=Model(json.loads(json.dumps(lib.export())))
    assert restored.records==lib.records
    historical(lib,restored)
    counts=Counter()
    for group,row,q in cases():
        g=q['objective']
        extra=group=='unseen'
        if extra:assert solve(lib,q)['status']=='unsupported'
        edges=rules+CONNECTORS if extra else rules
        r=solve(lib,q,catalog(lib,edges))
        outcome=result(r)
        expected=row['reference']
        print(row['code'],expected,outcome)
        if expected=='outside':assert outcome=='blocked'
        elif isinstance(expected,list):
            if expected[0]=='singleton':
                assert outcome[0]=='singleton' and Fraction(expected[1])==decode(outcome[1])
            else:assert outcome==expected
            facts={e['role']:e['value'] for e in q['facts']}
            if g in INVERSES:
                total,factor,kind=INVERSES[g]
                inverse(facts[total],facts[factor],kind,outcome)
            else:
                elapsed=Fraction((facts['netflow.in']-facts['netflow.out'])*facts['netflow.duration'],facts['transfer.rate'])
                inverse(facts['lift.weight']*facts['lift.rise'],elapsed,'nonnegative',outcome)
        else:assert type(outcome)==type(expected) and outcome==expected
        counts[group,'calls']+=1
        if type(expected)!=str:counts[group,'answered']+=1
        laws=subtree(edges,g)
        definitions=lib.export({law[1] for law in laws})
        subset,portable=json.loads(json.dumps([definitions,laws]))
        smaller=Model(subset)
        if row['code']=='B0':
            print('transfer definitions, edges',len(definitions),len(laws))
        q['facts'].reverse()
        for j,f in enumerate(q['facts']):f['id']='rebound'+str(j)
        for engine in (restored,smaller):
            assert result(solve(engine,q,catalog(engine,portable[::-1])))==outcome
        if row['code']=='N3':
            for fact in q['facts']:
                if fact['role']=='netflow.constant':fact['value']=False
            assert result(solve(lib,q))=='blocked'
            print('variable flow at zero duration blocked')
    print('totals',dict(counts))
    return lib

if __name__=='__main__':
    sys.path.insert(0,str(RUNTIME))
    fresh(replay())
