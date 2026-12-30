"""Finite compositional constraints. All timing fields use process CPU ns."""
import gzip,itertools,json,pickle,random,sys,time
from collections import defaultdict
from pathlib import Path

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/'c100'))
from experiment import Graph
from substrate import PRIMS, eval_seq

clock=time.process_time_ns
DOMAIN=range(16)

def scalar(program,x):
    for op in program:
        x=PRIMS[op](x)
    return x

def observe(prefix,middle,suffix,coordinates):
    return tuple(scalar(suffix,scalar(middle,scalar(prefix,x))) for x in coordinates)

def learn(signature):
    probes=0
    for length in (1,2):
        for p in itertools.product(range(8),repeat=length):
            probes+=1
            if eval_seq(p)==signature:
                return p,probes
    raise AssertionError('outside grammar')

def fixture(seed,n):
    rng=random.Random(seed)
    # A common pair in every middle creates the hub. All expanded strings are unique.
    programs=[(6,7)+tuple((k>>(3*i))&7 for i in range(6))
              for k in rng.sample(range(8**6),n)]
    wrappers=[tuple(rng.randrange(8) for _ in range(2)) for _ in range(6)]
    queries=[]
    for t in range(32):
        scope=t//16
        x=tuple(sorted(rng.sample(range(16),3)))
        y=observe(*[wrappers[2*scope],programs[rng.randrange(n)],wrappers[2*scope+1],x])
        queries.append((scope,x,y))
    return programs,wrappers,queries

def create(graph,roots):
    maps=[bytes(graph.execute(root,x) for x in DOMAIN) for root in roots]
    postings=[[set() for _ in DOMAIN] for _ in DOMAIN]
    for i,table in enumerate(maps):
        for x,y in enumerate(table):
            postings[x][y].add(i)
    return postings

def preimages(table):
    return [tuple(x for x in DOMAIN if table[x]==y) for y in DOMAIN]

def joint(postings,left,right,coordinates,values):
    # Seed from the smallest allowed union. Other conditions check its members.
    clauses=[(left[x],right[y]) for x,y in zip(coordinates,values)]
    clauses.sort(key=lambda c:sum(len(postings[c[0]][z]) for z in c[1]))
    source,allowed=clauses[0]
    candidates=sorted(i for z in allowed for i in postings[source][z])
    reads=len(candidates)
    passed=[]
    for i in candidates:
        for x,options in clauses[1:]:
            keep=False
            for z in options:
                reads+=1
                if i in postings[x][z]:
                    keep=True
                    break
            if not keep:
                break
        else:
            passed.append(i)
    return passed,reads,clauses

def run(seed,n,arm):
    programs,wrappers,queries=fixture(seed,n)
    signatures=list(map(eval_seq,wrappers))
    tick=clock()
    g=Graph()
    roots=[g.encode(p) for p in programs]
    build=clock()-tick
    learned={}
    acquisitions=0
    tries=0
    wrappers_cpu=0
    def bind(scope):
        nonlocal tries,acquisitions,wrappers_cpu
        tick=clock()
        for i in (2*scope,2*scope+1):
            p,attempts=learn(signatures[i])
            tries+=attempts
            acquisitions+=1
            learned[i]=g.encode(p)
        wrappers_cpu+=clock()-tick
    bind(2) # irrelevant acquired knowledge shared by all arms
    tick=clock()
    postings=create(g,roots) if arm=='join' else None
    topology=None
    if arm=='topology':
        topology=defaultdict(list)
        for i,program in enumerate(programs):
            for pair in set(itertools.pairwise(program)):
                topology[pair].append(i)
    index_time=clock()-tick
    tick=clock()
    saved=len(pickle.dumps((g.nodes,roots,postings,topology,learned)))
    serial=clock()-tick
    total_build=build+wrappers_cpu+index_time+serial
    rows=[]
    context=None
    old_scope=None
    for scope,x,y in queries:
        tick=clock()
        wall=time.perf_counter_ns()
        prep=0
        inspected=0
        clauses=[]
        if scope!=old_scope:
            begin=clock()
            bind(scope)
            prefix,suffix=learned[2*scope],learned[2*scope+1]
            observed_left=[g.execute(prefix,v) for v in DOMAIN]
            observed_right=[g.execute(suffix,v) for v in DOMAIN]
            if arm=='material':
                context=[[set() for _ in DOMAIN] for _ in DOMAIN]
                for i,mid in enumerate(roots):
                    for v in DOMAIN:
                        context[v][g.execute(suffix,g.execute(mid,g.execute(prefix,v)))].add(i)
            if arm=='join':
                context=preimages(observed_right)
            prep=clock()-begin
            old_scope=scope
        if arm=='join':
            cand,inspected,clauses=joint(postings,observed_left,context,x,y)
        elif arm=='material':
            cand,inspected,clauses=joint(context,list(DOMAIN),[(v,) for v in DOMAIN],x,y)
        elif arm=='topology':
            probes=set(itertools.pairwise(g.expand(prefix)))|set(itertools.pairwise(g.expand(suffix)))
            preferred=sorted({i for p in probes for i in topology.get(p,())})
            seen=set(preferred)
            inspected=sum(len(topology.get(p,())) for p in probes)+n
            cand=preferred+[i for i in range(n) if i not in seen]
        else:
            cand=range(n)
            inspected=n
        select=clock()-tick-prep
        found=[]
        primitive_calls=0
        v0=clock()
        for i in cand:
            mid=roots[i]
            primitive_calls+=len(x)
            if tuple(g.execute(suffix,g.execute(mid,g.execute(prefix,t))) for t in x)==y:
                found.append(i)
        verify=clock()-v0
        cpu=clock()-tick
        rows.append(dict(scope=scope,x=x,y=y,clauses=clauses,found=sorted(found),checks=len(cand),
                         reads=inspected,composite_probes=primitive_calls,prep=prep,select=select,
                         verify=verify,cpu=cpu,wall=time.perf_counter_ns()-wall))
    tick=clock()
    final_size=len(pickle.dumps((g.nodes,roots,postings,topology,learned,context)))
    final_serial=clock()-tick
    return dict(seed=seed,n=n,arm=arm,build=build,index=index_time,initial_serial=serial,
                initial_bytes=saved,final_bytes=final_size,final_serial=final_serial,
                setup=total_build,acquisition=wrappers_cpu,acquisition_proposals=tries,rows=rows,
                total=total_build+sum(r['cpu'] for r in rows)+final_serial)

if __name__=='__main__':
    with gzip.open(HERE/'raw.gz','wt') as out:
        seeds=json.loads((HERE/'seeds.json').read_text())
        for seed in seeds:
            for n in (1000,10000):
                for arm in random.Random(seed+n).sample(['scan','topology','join','material'],4):
                    print(json.dumps(run(seed,n,arm)),file=out)
        for n in (100,100000):
            for arm in ('scan','join','material'):
                print(json.dumps(run(seeds[0],n,arm)),file=out)
