"""Post-lock direct executable witness recovery; separate cost from primary trials."""
import gzip,json,statistics,time
from run import library,graph_compile,D,PRIM_FWD_TABLES
from experiment import Graph
def main():
    recovered=0;times=[];by_size={}
    for line in gzip.open('docs/c101-independent/raw.gz','rt'):
        row=json.loads(line)
        if row['mode']!='graph-cache':continue
        lib=library(row['seed'],row['n'])
        authority,counts,_=graph_compile(lib)
        nodes,roots=authority;classes=sorted(counts)
        start=time.process_time_ns()
        g=Graph();g.nodes=nodes;g.intern={children:i for i,children in enumerate(nodes) if children is not None}
        # Build the optional class-to-root derived view. No target/role labels are used.
        maps=list(map(bytes,PRIM_FWD_TABLES))
        for left,right in nodes[8:]:
            maps.append(bytes(maps[right][x] for x in maps[left]))
        reps={}
        for a in roots:
            reps.setdefault(maps[a],a)
            for b in roots:
                ab=g.intern[a,b];reps.setdefault(maps[ab],ab)
                for c in roots:
                    abc=g.intern[ab,c];reps.setdefault(maps[abc],abc)
        assert set(reps)==set(counts)
        elapsed=time.process_time_ns()-start
        by_size.setdefault(row['n'],[]).append(elapsed/1e6)
        for q in row['rows']:
            if q['final_class'] is None:continue
            result=classes[q['final_class']]
            root=reps[result]
            assert list(g.execute(root,x) for x in D)==q['target']
            recovered+=1
    print('Direct original Graph.execute witness matches:',recovered)
    for n,t in sorted(by_size.items()):print('size',n,'post-lock median derived witness view build ms',round(statistics.median(t),3))
if __name__=='__main__':main()
