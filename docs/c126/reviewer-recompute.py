"""Independent checks of the archived capability and route tournament records."""

from fractions import Fraction as Q
from pathlib import Path
from statistics import median
from collections import Counter,defaultdict
import gzip,json,sys

here=Path(__file__).resolve().parent
seeds=json.loads((here/'reviewer-seeds.json').read_text())
assert len(set(seeds))==24

def rational(v):
    return Q(*v['fraction']) if type(v) is dict else v

def recompute(q):
    role=q['objective'].split('.')[-1]
    data={r['role'].split('.')[-1]:rational(r['value']) for r in q['facts']}
    assert len(data)==len(q['facts'])
    if 'r3' in data:
        a,b,c=[data[k] for k in ('r1','r2','r3')]
        assert min(a,b,c)>0 and data['steady'] and data['duration']>=0
        x=Q(data['voltage'],a+b)
        y=Q(data['voltage'],c)
        p=(a+b)*x*x+c*y*y
        e=p*data['duration']
        return dict(power=p,energy=e,within_budget=e<=data['budget'])[role]
    assert data['constant'] and data['duration']>=0
    v,a,t=[data[k] for k in ('initial_velocity','acceleration','duration')]
    return dict(displacement=v*t+Q(a*t*t,2),final_velocity=v+a*t)[role]

def caps(path):
    result={}
    for raw in path.read_text().splitlines():
        seed,q,ref,value,*times=json.loads(raw)
        k=seed,q['objective']
        assert k not in result and seed in seeds
        want=recompute(q)
        assert want==rational(value)==rational(ref)
        assert (type(want) is bool)==(type(value) is bool)
        result[k]=q,value
    assert len(result)==24*5
    print(path.name,len(result),'independent equations passed')
    return result

def routes(path):
    ledger=defaultdict(dict)
    stats=Counter()
    with gzip.open(path,'rt') as f:
        assert 'canonical_load' in json.loads(next(f))
        for raw in f:
            record=json.loads(raw)
            kind,mode,regime,seed=[record[k] for k in ('kind','mode','regime','seed')]
            k=kind+'/'+mode
            assert seed in seeds and seed not in ledger[regime,k]
            work=record['rows']
            assert len(work)==128
            for i,row in enumerate(work):
                stats[row['status']]+=1
                st=row['stats']
                assert st.get('calls',0)<=12 and st.get('attempts',0)<=8
                old=regime!='switch' or i<48 or i>=96
                new=i>=48 and (regime!='switch' or i<96)
                viable={'road0.0':4} if old else {}
                if new:viable['road1.0']=4 if regime=='equal' else 2
                if mode=='relaxed':
                    # Each distractor only reaches the target via a mandatory over-budget edge.
                    assert row['rejected']==(24 if regime=='crowded' else 5)-(not new)-len(viable)
                if row['status']=='verified':
                    assert row['witness_edge'] in viable and viable[row['witness_edge']]==row['elapsed']
                    if kind=='direct':assert row['elapsed']==min(viable.values())
                else:
                    assert row['status']=='exhausted' and row['witness_edge'] is None
            times=[sum(record[x][j] for x in ('init','export','restore'))+
                   sum(row['screening_ns'][j]+row['work_ns'][j] for row in work)
                   for j in (0,1)]
            assert record['lifecycle_ns']==times
            ledger[regime,k][seed]=(times[0],sum(r['status']=='verified' for r in work),
                                    sum(r['witness_edge']=='road1.0' for r in work[48:]),
                                    sum(r['explore'] for r in work))
    print('archived streams',sum(map(len,ledger.values())),'requests',dict(stats))
    assert len(ledger)==6*10 and all(len(v)==24 for v in ledger.values())
    for regime in sorted({r for r,k in ledger}):
        complete=[]
        for r,k in sorted(ledger):
            if r!=regime:continue
            runs=ledger[r,k]
            cpu,verified,alt,probes=zip(*runs.values())
            if sum(verified)==3072 and k.split('/')[0] in ('fixed','uniform','last','direct'):
                complete.append((median(cpu),k))
            print(r,k,'CPU ms median',round(median(cpu)/1e6,3),'verified',sum(verified),
                  'new path',sum(alt),'exploration',sum(probes))
        best=min(complete)[1]
        for k in ['eps05/relaxed','eps20/relaxed','novel/relaxed']:
            x=ledger[regime,k]
            y=ledger[regime,best]
            ds=sorted(1-x[s][0]/y[s][0] for s in seeds)
            print('paired CPU saving vs best complete',regime,k,best,
                  'median %',round(median(ds)*100,2),'central sign interval %',round(ds[6]*100,2),round(ds[-7]*100,2))

if __name__=='__main__':
    assert caps(here/'capability-locked.jsonl')==caps(here/'capability-raw.jsonl')
    if len(sys.argv)>1:routes(Path(sys.argv[1]))
