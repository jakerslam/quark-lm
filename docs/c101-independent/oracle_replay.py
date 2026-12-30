"""Post-lock interface and cache invalidation replay, no new timing claims."""
import gzip,json
from run import library, graph_compile, flat_compile,index,score,solve,D

def oracle(value):
    requests=[]
    class QueryOnly:
        __slots__=()
        def __getitem__(self,x):
            assert type(x) is int and 0<=x<16 and x not in requests
            requests.append(x)
            return value[x]
    return QueryOnly(),requests

def main():
    rows=[json.loads(line) for line in gzip.open('docs/c101-independent/raw.gz','rt') if '"mode": "graph-cache"' in line]
    verified=0
    for r in rows:
        lib=library(r['seed'],r['n'])
        _,counts,_=graph_compile(lib); classes=sorted(counts);posts=index(classes);cache={}
        for i,q in enumerate(r['rows']):
            target,reads=oracle(bytes(q['target']))
            x=solve(posts,classes,target,'graph-cache',cache,[],r['seed']^i)
            assert x['trace']==q['trace'] and reads==[p[0] for p in q['trace']]
            verified+=1
        # Replay a library growth event with cleared derived view and new goal;
        # never inherit cached integer masks across catalog revisions.
        if r['n']==8:
            new=library(r['seed'],9)
            assert new[:8]==lib
            _,newcounts,_=graph_compile(new)
            _,flatcounts,_=flat_compile(new)
            assert newcounts==flatcounts
            newclasses=sorted(newcounts);newposts=index(newclasses)
            added=sorted(set(newcounts)-set(counts))
            assert added
            target,reads=oracle(added[0]);updated=solve(newposts,newclasses,target,'graph-cache',{},[],r['seed'])
            assert updated['final_class']==newclasses.index(added[0])
    print('Query-only oracle replay',verified,'archived graph requests; 16 one-member catalog growth/rebuild checks.')
if __name__=='__main__':main()
