"""Independent Cycle 101 extension; standard library; no production changes."""
import gzip, hashlib, json, itertools, pickle, random, secrets, sys, time
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/'c100'))
from experiment import Graph
from substrate import PRIM_FWD_TABLES
D=range(16)
IDENT=bytes(D)
ARMS=('graph-cache','flat-cache','flat-active','flat-global','flat-random')
SIZES=(8,16,24)
CLOCK=time.process_time_ns

def comp(a,b):
    return bytes(b[x] for x in a)

def raw_map(p):
    a=IDENT
    for op in p:
        a=comp(a,PRIM_FWD_TABLES[op])
    return a

def library(seed,n):
    r=random.Random(seed)
    return [(6,7)+tuple((word>>(3*i))&7 for i in range(5)) for word in r.sample(range(8**5),n)]

def graph_compile(lib):
    g=Graph()
    roots=[g.encode(p) for p in lib]
    maps=list(map(bytes,PRIM_FWD_TABLES))
    def get(node):
        while len(maps)<=node:
            a,b=g.nodes[len(maps)]
            maps.append(comp(maps[a],maps[b]))
        return maps[node]
    result={}
    def add(root):
        m=get(root)
        result[m]=result.get(m,0)+1
    for a in roots:
        add(a)
        for b in roots:
            ab=g.compose(a,b)
            add(ab)
            for c in roots:
                add(g.compose(ab,c))
    return (g.nodes,roots),result,len(g.nodes)

def flat_compile(lib):
    maps=list(map(raw_map,lib))
    result={}
    def add(m):
        result[m]=result.get(m,0)+1
    for a in maps:
        add(a)
        for b in maps:
            ab=comp(a,b)
            add(ab)
            for c in maps:
                add(comp(ab,c))
    return lib,result,0

def index(classes):
    posts=[[0]*16 for _ in D]
    for i,m in enumerate(classes):
        bit=1<<i
        for x,y in enumerate(m):
            posts[x][y]|=bit
    return posts

def goal_fixture(seed,lib,allowed):
    r=random.Random(seed^0xfe923b)
    maps=list(map(raw_map,lib))
    goals=[]
    def generate(depth):
        chain=tuple(r.randrange(len(lib)) for _ in range(depth))
        m=IDENT
        for k in chain:m=comp(m,maps[k])
        return m,chain
    for i in range(16):
        m,chain=generate(1+i%3)
        goals.append((m,chain,'present'))
    for i in range(8):
        for _ in range(100000):
            if i<4:m,chain=generate(4+i%2)
            else:
                m=bytes(r.sample(list(D),16));chain=None
            if m not in allowed:
                goals.append((m,chain,'absent'));break
        else:raise RuntimeError('cannot construct absent fixture')
    r.shuffle(goals)
    return goals

def score(mask,post):
    return sum((mask & b).bit_count()**2 for b in post)

def solve(posts,classes,target,mode,cache,global_order,seed):
    # Only read target at the selected observation. Audit gets full table separately.
    mask=(1<<len(classes))-1
    available=(1<<16)-1
    trace=[];scores=0;hits=0;and_ops=0;short=None;cap=None
    rng=random.Random(seed);order=list(D);rng.shuffle(order)
    if mode=='flat-global':order=global_order
    tick=CLOCK()
    while available and mask:
        size=mask.bit_count()
        if size<=1 and short is None:short=len(trace)
        if size<=1:
            x=(available & -available).bit_length()-1
        elif mode in ('graph-cache','flat-cache','flat-active'):
            key=mask,available
            if mode!='flat-active' and key in cache:x=cache[key];hits+=1
            else:
                xs=[x for x in D if available>>x&1]
                x=min(xs,key=lambda x:(score(mask,posts[x]),x))
                scores+=len(xs);and_ops+=len(xs)*16
                if mode!='flat-active':cache[key]=x
        else:
            x=next(x for x in order if available>>x&1)
        available^=1<<x
        y=target[x]
        mask &= posts[x][y];and_ops+=1
        size=mask.bit_count()
        trace.append([x,y,size])
        if len(trace)==4:cap=mask
    total=CLOCK()-tick
    if short is None:short=len(trace)
    if cap is None:cap=mask
    idx=(cap & -cap).bit_length()-1 if cap.bit_count()==1 else None
    final=(mask & -mask).bit_length()-1 if mask.bit_count()==1 else None
    return dict(trace=trace,short=short,cap_count=cap.bit_count(),cap_class=idx,
                final_class=final,scores=scores,cache_hits=hits,ands=and_ops,cpu_ns=total)

def trial(seed,n):
    lib=library(seed,n)
    # Fixture construction separate from timed arms; cannot access goals within solver except one coordinate.
    _,truth,_=flat_compile(lib)
    goals=goal_fixture(seed,lib,truth)
    for mode in random.Random(seed^0x511).sample(list(ARMS),len(ARMS)):
        t=CLOCK()
        authority,counts,nodes=(graph_compile(lib) if mode=='graph-cache' else flat_compile(lib))
        assert sum(counts.values())==n+n*n+n*n*n
        classes=sorted(counts)
        assert counts==truth
        compile_ns=CLOCK()-t
        t=CLOCK();posts=index(classes)
        all_mask=(1<<len(classes))-1
        global_order=sorted(D,key=lambda x:(score(all_mask,posts[x]),x)) if mode=='flat-global' else []
        index_ns=CLOCK()-t
        cache={}
        t=CLOCK(); blob=pickle.dumps((authority,counts,posts,global_order,cache)); serial_ns=CLOCK()-t
        cold_bytes=len(blob)
        rows=[]
        for i,(target,chain,kind) in enumerate(goals):
            row=solve(posts,classes,target,mode,cache,global_order,seed^i)
            row.update(target=list(target),chain=chain,kind=kind)
            rows.append(row)
        t=CLOCK();blob=pickle.dumps((authority,counts,posts,global_order,cache)); final_serial_ns=CLOCK()-t
        yield dict(seed=seed,n=n,mode=mode,classes=len(classes),syntaxes=sum(counts.values()),nodes=nodes,
                   class_hash=hashlib.sha256(b''.join(classes)).hexdigest(),compile_ns=compile_ns,index_ns=index_ns,
                   serial_ns=serial_ns,final_serial_ns=final_serial_ns,cold_bytes=cold_bytes,bytes=len(blob),
                   cache_entries=len(cache),rows=rows)

def main():
    seedfile=HERE/'seeds.json'
    if '--draw' in sys.argv:
        if seedfile.exists():raise RuntimeError('already drawn')
        seedfile.write_text(json.dumps([secrets.randbits(32) for _ in range(16)])+'\n')
    seeds=json.loads(seedfile.read_text())
    with gzip.open(HERE/'raw.gz','wt') as f:
        for seed in seeds:
            for n in SIZES:
                for row in trial(seed,n):f.write(json.dumps(row)+'\n')
            print('completed seed',seed,flush=True)
        for row in trial(seeds[0],32):f.write(json.dumps(row)+'\n')

if __name__=='__main__':main()
