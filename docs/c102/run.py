"""Finite hidden-interface synthesis using the existing executable library."""
import gzip,itertools,json,pickle,random,sys,time
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/'c100'))
from experiment import Graph
from substrate import PRIMS
clock=time.process_time_ns
CAP=20000
ARMS=('scan','random','shared','rewired','last','join','raw','hybrid')
DOMAIN=range(16)

def scalar(seq,x):
    for op in seq:
        x=PRIMS[op](x)
    return x

def fixture(seed,n):
    r=random.Random(seed)
    library=[(6,7)+tuple((word>>(3*i))&7 for i in range(5)) for word in r.sample(range(8**5),n)]
    first,last=r.randrange(n),r.randrange(n)
    tasks=[]
    for t in range(8):
        witness=(first,r.randrange(n),last) if t<4 else tuple(r.randrange(n) for _ in range(3))
        xs=tuple(sorted(r.sample(range(16),6)))
        full=[]
        for x in DOMAIN:
            for i in witness:
                x=scalar(library[i],x)
            full.append(x)
        tasks.append((xs,tuple(full[x] for x in xs),tuple(full),witness))
    return library,tasks

def graph_view(library):
    graph=Graph()
    roots=[graph.encode(p) for p in library]
    return graph,roots,[bytes(graph.execute(root,x) for x in DOMAIN) for root in roots]

def topology(library,arm,rng):
    postings=defaultdict(set)
    for i,p in enumerate(library):
        for pair in set(itertools.pairwise(p[2:])):
            postings[pair].add(i)
    groups=[sorted(v) for _,v in sorted(postings.items())]
    if arm=='rewired':
        # Relabel by a global permutation, preserving all graph degrees.
        ids=rng.sample(range(len(library)),len(library))
        groups=[sorted(ids[i] for i in row) for row in groups]
    return groups

def solve(tables,x,y,arm,groups,hint,rng,allowed=CAP):
    n=len(tables)
    work=terminal=pairs=0
    exhausted=False
    direct=set()
    trace=[]
    def check(words):
        nonlocal work,terminal,exhausted
        if work>=allowed:
            exhausted=True
            return False
        work+=1
        terminal+=1
        out=bytes(x)
        for i in words:
            out=out.translate(tables[i]) if len(tables[i])==256 else bytes(tables[i][v] for v in out)
        return tuple(out)==y

    def short():
        for size in (1,2):
            for words in itertools.product(range(n),repeat=size):
                if check(words):
                    return words
                if exhausted:
                    return None
        return None

    def hint_search():
        nonlocal pairs
        if hint is None or len(hint)!=3:
            return None
        a,_,b=hint
        pairs+=1
        direct.add((a,b))
        for p in range(n):
            if check((a,p,b)):
                return a,p,b
            if exhausted:
                return None
        return None

    found=hint_search() if arm in ('last','hybrid') else None
    if found is None and arm in ('join','raw','hybrid') and not exhausted:
        # Compose from executable maps. A one-stage map may occupy any role.
        goal=defaultdict(list)
        for b,B in enumerate(tables):
            inverse=list(range(16))
            for v,z in enumerate(B):
                inverse[z]=v
            goal[tuple(inverse[z] for z in y)].append(b)
        work+=n
        if x==y:
            pass # Empty program lies outside the declared grammar.
        for a,A in enumerate(tables):
            if work>=allowed:break
            v=tuple(A[t] for t in x)
            work+=1
            for b in goal.get(v,()):
                if check((a,b)):
                    found=a,b
                    break
            if v==y and found is None and check((a,)):
                found=(a,)
            if found:break
            for p,P in enumerate(tables):
                if work>=allowed:break
                work+=1
                pairs+=1
                z=tuple(P[t] for t in v)
                for b in goal.get(z,()):
                    if (a,b) not in direct and check((a,p,b)):
                        found=a,p,b
                        if len(trace)<8:trace.append([v,z,b])
                        break
                    if exhausted:break
                if found:break
            if found:break
        exhausted=found is None and work>=allowed
    elif found is None and not exhausted:
        preferred=[]
        seen=set()
        if arm in ('shared','rewired'):
            for group in groups:
                for a in group:
                    for b in group:
                        if work>=allowed:break
                        work+=1
                        if (a,b) not in seen:
                            seen.add((a,b))
                            preferred.append((a,b))
                        if len(preferred)>=n:break
                    if len(preferred)>=n or work>=allowed:break
                if len(preferred)>=n or work>=allowed:break
        found=short()
        order=list(range(n))
        if arm=='random':rng.shuffle(order)
        if found is None:
            for a,b in itertools.chain(preferred,itertools.product(order,repeat=2)):
                if (a,b) in direct:continue
                direct.add((a,b))
                pairs+=1
                for p in order:
                    if check((a,p,b)):
                        found=a,p,b
                        break
                    if exhausted:break
                if found or exhausted:break
    return dict(found=found,work=work,terminal=terminal,pairs=pairs,exhausted=exhausted,constraints=trace)

def trial(seed,n,arm):
    library,tasks=fixture(seed,n)
    rng=random.Random(seed+11)
    start=clock()
    if arm=='raw':
        authority=library
        tables=[bytes(scalar(p,x) for x in DOMAIN) for p in library]
    else:
        graph,roots,tables=graph_view(library)
        authority=graph.nodes,roots
    groups=topology(library,arm,rng) if arm in ('shared','rewired') else []
    setup=clock()-start
    previous=None
    rows=[]
    for x,y,full,witness in tasks:
        tick=clock()
        wall=time.perf_counter_ns()
        r=solve(tables,x,y,arm,groups,previous,rng)
        if r['found'] and arm in ('last','hybrid'):
            previous=r['found']
        r.update(cpu=clock()-tick,wall=time.perf_counter_ns()-wall,x=x,y=y,witness=witness)
        if r['found']:
            program=tuple(op for i in r['found'] for op in library[i])
            behavior=tuple(scalar(program,x) for x in DOMAIN)
            assert tuple(behavior[i] for i in x)==y
            r['full_match']=behavior==full
        rows.append(r)
    tick=clock()
    size=len(pickle.dumps((authority,tables,groups,previous)))
    serialize=clock()-tick
    return dict(seed=seed,n=n,arm=arm,setup=setup,serialize=serialize,bytes=size,rows=rows)

if __name__=='__main__':
    seeds=json.loads((HERE/'seeds.json').read_text())
    with gzip.open(HERE/'raw.gz','wt') as out:
        for seed in seeds:
            for n in (16,64,256):
                for arm in random.Random(seed+n).sample(ARMS,len(ARMS)):
                    print(json.dumps(trial(seed,n,arm)),file=out)
        for arm in ('scan','join','raw','hybrid'):
            print(json.dumps(trial(seeds[0],1000,arm)),file=out)
