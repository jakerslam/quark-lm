import sys,random,json,pickle,time,gzip
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'c98'))
from substrate import eval_seq
clock=time.process_time_ns
HERE=Path(__file__).parent

def fragments(p):return sorted(set(zip(p,p[1:])))
class Network:
    def __init__(self,programs,kind):
        self.kind=kind
        self.programs=dict(enumerate(programs))
        self.posts=defaultdict(set)
        self.parts={}
        self.nodes={}
        self.cache={}
        for i,p in self.programs.items():
            self.insert(i,p)
        if kind=='explicit':
            self.pairs={i:self.derive(i) for i in self.programs}
    def insert(self,i,p):
        self.programs[i]=p
        pairs=fragments(p)
        self.parts[i]=pairs
        for pair in pairs:self.posts[pair].add(i)
        if self.kind=='canonical':
            # Declared sequence DAG: sliding pair nodes are derived, never AST truth.
            for op in p:self.nodes.setdefault((op,),len(self.nodes))
            for pair in pairs:self.nodes.setdefault(pair,len(self.nodes))
            self.nodes.setdefault(p,len(self.nodes))
        self.cache.clear()
    def remove(self,i):
        for pair in self.parts.pop(i):
            self.posts[pair].remove(i)
            if not self.posts[pair]:del self.posts[pair]
        del self.programs[i]
        self.cache.clear()
    def derive(self,i):
        seen={i}
        out=[]
        for f in sorted(self.parts[i],key=lambda f:(len(self.posts[f]),f)):
            for j in sorted(self.posts[f]):
                if j not in seen:
                    out.append(j)
                    seen.add(j)
        return out
    def neighbors(self,i):
        if self.kind=='explicit':return self.pairs[i]
        if self.kind=='selective' and i in self.cache:return self.cache[i]
        out=self.derive(i)
        if self.kind=='selective':self.cache[i]=out
        return out
    def rebuild(self):
        if self.kind=='explicit':self.pairs={i:self.derive(i) for i in self.programs}

def catalog(r,n,d):
    seen=set()
    while len(seen)<n:seen.add(tuple(r.randrange(8) for _ in range(d)))
    return sorted(seen)

def trial(seed):
    r=random.Random(seed)
    programs=catalog(r,128,5)
    behaviors=[eval_seq(p) for p in programs]
    queries=[]
    for t in range(32):
        a=r.randrange(len(programs))
        possible=[j for j,p in enumerate(programs) if j!=a and set(fragments(p))&set(fragments(programs[a]))]
        b=r.choice(possible) if t%2==0 and possible else r.randrange(len(programs))
        queries.append((a,b))
    rows=[]
    reference=None
    kinds=['explicit','implicit','canonical','lazy','selective','inverted']
    r.shuffle(kinds)
    for kind in kinds:
        start=clock()
        network=Network(programs,kind)
        build=clock()-start
        tick=clock()
        blob=pickle.dumps(network)
        serialization=clock()-tick
        traces=[]
        selection=execution=0
        for a,b in queries:
            t=clock()
            ordered=network.neighbors(a)
            order=ordered+[i for i in range(128) if i!=a and i not in set(ordered)]
            # Anchor may share behavior with requested target, but it is excluded by protocol.
            selection+=clock()-t
            examined=[]
            t=clock()
            for j in order:
                examined.append(j)
                if eval_seq(programs[j])==behaviors[b]:break
            else:
                assert b==a
            execution+=clock()-t
            traces.append(examined)
        if reference is None:reference=traces
        assert traces==reference
        for i,p in enumerate(programs):
            expected=[]
            for f in sorted(fragments(p),key=lambda f:(sum(f in fragments(q) for q in programs),f)):
                expected.extend(j for j,q in enumerate(programs) if j!=i and f in fragments(q) and j not in expected)
            assert network.neighbors(i)==expected
        tick=clock()
        network.insert(128,tuple(range(5)))
        network.rebuild()
        assert network.neighbors(0)==network.derive(0)
        network.remove(128)
        network.rebuild()
        assert network.neighbors(0)==network.derive(0)
        mutation=clock()-tick
        rows.append(dict(seed=seed,kind=kind,build=build,serialization=serialization,selection=selection,
                         execution=execution,mutation=mutation,bytes=len(blob),
                         total=build+serialization+selection+execution+mutation,
                         traces=traces,proposals=sum(map(len,traces)),
                         pairs=sum(map(len,network.pairs.values())) if kind=='explicit' else 0,
                         behaviors=len(set(behaviors)),incidence=sum(map(len,network.posts.values()))))
    return rows

if __name__=='__main__':
    with gzip.open(HERE/'raw.gz','wt') as out:
        for s in json.loads((HERE/'seeds.json').read_text()):
            for row in trial(s):print(json.dumps(row),file=out)
