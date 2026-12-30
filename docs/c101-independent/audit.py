"""Separate scalar replay, no imports from experimental run or its graph."""
import gzip,json,hashlib,itertools,random,sys,statistics
from pathlib import Path
from collections import defaultdict, Counter
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/'c98'))
from substrate import PRIMS
D=list(range(16))
def reconstruct(seed,n):
    r=random.Random(seed)
    lib=[(6,7)+tuple((word>>(3*i))&7 for i in range(5)) for word in r.sample(range(8**5),n)]
    def scalar(p,x):
        for op in p:x=PRIMS[op](x)
        return x
    maps=[tuple(scalar(p,x) for x in D) for p in lib]
    classes=Counter()
    for k in (1,2,3):
        for indices in itertools.product(range(n),repeat=k):
            v=D
            for z in indices:v=[maps[z][x] for x in v]
            classes[tuple(v)]+=1
    return classes
def objective(classes,x):
    return sum(v*v for v in Counter(c[x] for c in classes).values())
def main():
    records=defaultdict(dict)
    for line in gzip.open(HERE/'raw.gz','rt'):
        r=json.loads(line);records[r['seed'],r['n']][r['mode']]=r
    observations=0;queries=0
    for (seed,n),arms in records.items():
        counts=reconstruct(seed,n);classes=sorted(counts)
        assert len(arms)==5
        for mode,r in arms.items():
            assert len(classes)==r['classes'] and sum(counts.values())==r['syntaxes']
            assert hashlib.sha256(b''.join(bytes(c) for c in classes)).hexdigest()==r['class_hash']
            assert len(r['rows'])==24
            for i,w in enumerate(r['rows']):
                queries+=1
                target=tuple(w['target'])
                assert (target in counts)==(w['kind']=='present')
                cand=classes[:];available=set(D);cap=None;short=None
                order=D[:];random.Random(seed^i).shuffle(order)
                if mode=='flat-global':order=sorted(D,key=lambda x:(objective(classes,x),x))
                for j,(x,y,remaining) in enumerate(w['trace']):
                    observations+=1
                    assert x in available and target[x]==y
                    if len(cand)<=1:
                        if short is None:short=j
                        assert x==min(available)
                    elif 'cache' in mode or mode=='flat-active':
                        assert x==min(available,key=lambda x:(objective(cand,x),x))
                    else:assert x==next(x for x in order if x in available)
                    available.remove(x)
                    cand=[c for c in cand if c[x]==y]
                    assert len(cand)==remaining
                    if target in counts:assert target in cand
                    if j==3:cap=cand[:]
                if cap is None:cap=cand
                if short is None:short=len(w['trace'])
                assert short==w['short']
                assert len(cap)==w['cap_count']
                assert w['cap_class']==(classes.index(cap[0]) if len(cap)==1 else None)
                assert cand==([target] if target in counts else [])
                assert w['final_class']==(classes.index(target) if target in counts else None)
                if cand:assert not available
            # Same exact graph/flat active policy, independent representation.
        for a in ('flat-cache','flat-active'):
            for g,f in zip(arms['graph-cache']['rows'],arms[a]['rows']):
                assert (g['target'],g['trace'],g['short'],g['final_class'])==(f['target'],f['trace'],f['short'],f['final_class'])
    print('Verified',queries,'full query traces;',observations,'observations; graph and flat active traces identical.')
    def med(xs):return statistics.median(xs)
    def lifecycle(r):return (r['compile_ns']+r['index_ns']+r['serial_ns']+r['final_serial_ns']+sum(q['cpu_ns'] for q in r['rows']))/1e6
    for n in sorted({n for _,n in records}):
        group=[arms for (seed,size),arms in records.items() if size==n]
        print('\nSIZE',n,'seeds',len(group),'median classes',med([g['graph-cache']['classes'] for g in group]),'syntax',group[0]['graph-cache']['syntaxes'])
        for mode in group[0]:
            rows=[q for g in group for q in g[mode]['rows']]
            present=[q for q in rows if q['kind']=='present']
            absent=[q for q in rows if q['kind']=='absent']
            print(mode,'median life ms',round(med([lifecycle(g[mode]) for g in group]),3),
                  'mean shortlist present',round(statistics.mean(q['short'] for q in present),3),
                  'median shortlist present',med([q['short'] for q in present]),
                  'unique by4',sum(q['cap_count']==1 for q in present),'/',len(present),
                  'absent false singleton4',sum(q['cap_count']==1 for q in absent),'/',len(absent),
                  'mean full present',round(statistics.mean(len(q['trace']) for q in present),3),
                  'mean absent rejection',round(statistics.mean(len(q['trace']) for q in absent),3),
                  'score eval median/stream',med([sum(q['scores'] for q in g[mode]['rows']) for g in group]),
                  'hit median',med([sum(q['cache_hits'] for q in g[mode]['rows']) for g in group]),
                  'median bytes',med([g[mode]['bytes'] for g in group]))
        pairs=[1-lifecycle(g['graph-cache'])/lifecycle(g['flat-cache']) for g in group]
        rng=random.Random(101)
        boot=sorted(med(rng.choices(pairs,k=len(pairs))) for _ in range(5000))
        shortlist=[1-sum(q['short'] for q in g['graph-cache']['rows'] if q['kind']=='present')/sum(q['short'] for q in g['flat-global']['rows'] if q['kind']=='present') for g in group]
        print('graph vs flat same-cache paired lifecycle savings',med(pairs),'95% CI',boot[125],boot[4874])
        print('active vs global paired shortlist savings',med(shortlist))
if __name__=='__main__':main()
