"""Separate diagnostic replay of C99 with corrected cache and fallback accounting."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'c99'))
from experiment import Network,catalog,fragments,eval_seq,clock
import json,pickle,random,tracemalloc
HERE=Path(__file__).parent

def replay(seed,kind):
    rng=random.Random(seed)
    programs=catalog(rng,128,5)
    behavior=list(map(eval_seq,programs))
    queries=[]
    for i in range(32):
        a=rng.randrange(128)
        siblings=[j for j,p in enumerate(programs) if j!=a and set(fragments(p))&set(fragments(programs[a]))]
        b=rng.choice(siblings) if i%2==0 and siblings else rng.randrange(128)
        queries.append((a,b))
    tick=clock()
    net=Network(programs,kind)
    build=clock()-tick
    def snapshot():
        t=clock()
        blob=pickle.dumps(net)
        return [len(blob),clock()-t]
    cold_bytes,cold_serial=snapshot()
    def run():
        start=clock()
        trace=[]
        for a,b in queries:
            neighborhood=net.neighbors(a)
            seen=set(neighborhood)|{a}
            order=neighborhood+[j for j in range(128) if j not in seen]
            tried=[]
            for j in order:
                tried.append(j)
                if eval_seq(net.programs[j])==behavior[b]:break
            trace.append(tried)
        return clock()-start,trace
    cold,trace=run()
    warm_bytes,warm_serial=snapshot()
    warm,check=run()
    assert trace==check
    tick=clock()
    net.insert(128,(0,1,2,3,4))
    net.rebuild()
    net.remove(128)
    net.rebuild()
    edit=clock()-tick
    reconstruct,check=run()
    assert trace==check
    return dict(seed=seed,kind=kind,build=build,cold=cold,warm=warm,edit=edit,reconstruct=reconstruct,
                cold_bytes=cold_bytes,warm_bytes=warm_bytes,cold_serial=cold_serial,warm_serial=warm_serial,
                trace=trace)

if __name__=='__main__':
    import gzip
    archive={}
    with gzip.open(HERE.parent/'c99'/'raw.gz','rt') as f:
        for line in f:
            r=json.loads(line)
            archive[r['seed'],r['kind']]=r['traces']
    for seed in json.loads((HERE.parent/'c99'/'seeds.json').read_text()):
        for kind in random.Random(seed).sample(['explicit','implicit','selective','canonical'],4):
            r=replay(seed,kind)
            assert r.pop('trace')==archive[seed,kind]
            print(json.dumps(r))
    for kind in ('explicit','implicit','selective','canonical'):
        tracemalloc.start()
        replay(0,kind)
        print(json.dumps(dict(kind=kind,diagnostic_peak=tracemalloc.get_traced_memory()[1])))
        tracemalloc.stop()
