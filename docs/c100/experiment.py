"""Executable DAG and derived postings. Python 3 standard library."""
import gzip,json,pickle,random,time,sys
from pathlib import Path
from collections import defaultdict
from itertools import pairwise
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/'c98'))
from substrate import PRIM_FWD_TABLES,eval_seq
clock=time.process_time_ns

def pairs(program):
    return set(pairwise(program))

class Graph:
    def __init__(self):
        # Leaf IDs are primitive IDs. All other IDs refer to ordered children.
        self.nodes=[None]*8
        self.roots={}
        self.intern={}

    def compose(self,left,right):
        children=left,right
        if children not in self.intern:
            self.intern[children]=len(self.nodes)
            self.nodes.append(children)
        return self.intern[children]

    def encode(self,program):
        if len(program)==1:
            return program[0]
        middle=len(program)//2
        return self.compose(self.encode(program[:middle]),self.encode(program[middle:]))

    def expand(self,node):
        if node<8:
            yield node
        else:
            for child in self.nodes[node]:
                yield from self.expand(child)

    def execute(self,node,value):
        if node<8:
            return PRIM_FWD_TABLES[node][value]
        left,right=self.nodes[node]
        return self.execute(right,self.execute(left,value))

class View:
    def __init__(self,decode,roots):
        self.fragments=defaultdict(set)
        self.outputs=defaultdict(set)
        for key in roots:
            self.edit(key,decode(key),True)

    def edit(self,key,program,add):
        for posting in [self.fragments[p] for p in sorted(pairs(program))]+[self.outputs[at_zero(program)]]:
            if add:posting.add(key)
            else:posting.remove(key)

def at_zero(program):
    value=0
    for op in program:
        value=PRIM_FWD_TABLES[op][value]
    return value

def fixture(seed,n,fixed):
    rng=random.Random(seed)
    programs=[]
    seen=set()
    while len(programs)<n:
        prefix=(6,7,7,6) if len(programs)<32 else ((6,7,7,6) if len(programs)%4==0 else (6,7)) if not fixed else ()
        # Fixed panel isolates the meaningful hub while library storage grows.
        p=prefix+tuple(rng.randrange(6) for _ in range(10-len(prefix)))
        if p not in seen:
            seen.add(p)
            programs.append(p)
    anchor=programs[31]
    rng.shuffle(programs)
    truth=eval_seq(anchor)
    req={(6,7),(7,6)}
    return programs,req,truth

def route(view,req,out,mode):
    lists=[view.fragments.get(p,set()) for p in sorted(req)]
    goal=view.outputs.get(out,set())
    inspected=0
    if mode=='hub':
        result=lists[0]
        inspected=len(result)
    elif mode=='overlap':
        votes=defaultdict(int)
        for posting in lists:
            for i in posting:
                votes[i]+=1
                inspected+=1
        return sorted(votes,key=lambda i:(-votes[i],i)),inspected
    elif mode=='output':
        result=goal
        inspected=len(goal)
    else:
        if mode=='joint':
            lists.append(goal)
        lists.sort(key=len)
        head,*rest=lists
        result=[]
        for i in head:
            for posting in rest:
                inspected+=1
                if i not in posting:break
            else:result.append(i)
        inspected+=len(head)
    return sorted(result),inspected

def verify_order(order,decode,req,truth):
    trace=[]
    for offset in range(0,len(order),16):
        for i in order[offset:offset+16]:
            p=decode(i)
            trace.append(i)
            if pairs(p)>=req and eval_seq(p)==truth:
                return i,trace
    return None,trace

def run(seed,n,fixed):
    programs,req,truth=fixture(seed,n,fixed)
    graph=Graph()
    start=clock()
    for i,p in enumerate(programs):graph.roots[i]=graph.encode(p)
    build=clock()-start
    decode=lambda i:tuple(graph.expand(graph.roots[i]))
    assert all(decode(i)==p for i,p in enumerate(programs))
    for i in range(0,n,max(1,n//32)):
        assert tuple(graph.execute(graph.roots[i],v) for v in range(16))==eval_seq(programs[i])
    for layout in random.Random(seed).sample(['graph','flat'],2):
        source=decode if layout=='graph' else programs.__getitem__
        begin=clock()
        view=View(source,range(n))
        index=clock()-begin
        begin=clock()
        blob=pickle.dumps((graph.nodes,graph.roots,view) if layout=='graph' else (programs,view))
        serial=clock()-begin
        rows={}
        for mode in random.Random(seed).sample(['hub','overlap','output','forward','joint'],5):
            times=[]
            for _ in range(5):
                start=clock()
                wall=time.perf_counter_ns()
                order,inspected=route(view,req,truth[0],mode)
                select=clock()-start
                hit,trace=verify_order(order,source,req,truth)
                total=clock()-start
                times.append([select,total,time.perf_counter_ns()-wall])
            assert hit is not None
            rows[mode]=dict(times=times,examined=inspected,eligible=len(order),trace=trace,hit=hit)
        # Timed edit followed by untimed reconstruction audit. Graph retirement is
        # logical root removal. Interned unreachable nodes may be reclaimed offline.
        start=clock()
        added=tuple(range(8))
        if layout=='graph':graph.roots[n]=graph.encode(added)
        view.edit(n,added,True)
        view.edit(n,added,False)
        if layout=='graph':del graph.roots[n]
        edit=clock()-start
        start=clock()
        copy=View(source,range(n))
        rebuild=clock()-start
        assert all(copy.fragments[f]==s for f,s in view.fragments.items())
        assert all(copy.outputs[v]==s for v,s in view.outputs.items())
        assert route(view,{(6,7),(5,7)},truth[0],'joint')[0]==[]
        yield dict(seed=seed,n=n,fixed=fixed,layout=layout,build=build if layout=='graph' else 0,
                   index=index,serial=serial,bytes=len(blob),edit=edit,rebuild=rebuild,rows=rows,
                   hub=len(view.fragments[6,7]),nodes=len(graph.nodes))

if __name__=='__main__':
    seeds=json.loads((HERE/'seeds.json').read_text())
    with gzip.open(HERE/'raw.gz','wt') as out:
        for seed in seeds:
            for n,fixed in [(100,True),(10000,True),(10000,False)]:
                for row in run(seed,n,fixed):
                    print(json.dumps(row),file=out)
        for row in run(seeds[0],100000,False):
            print(json.dumps(row),file=out)
