"""Exploratory metric ring with executable directed shortcuts."""
import json, random, time, networkx as nx
from collections import Counter
N=64
def delta(i,j):
    return (j-i+N//2)%N-N//2

def build(mode, seed):
    rng=random.Random(seed)
    graph=nx.DiGraph()
    for i in range(N):
        for d in [-1,1]:
            graph.add_edge(i,(i+d)%N)
    pairs=[]
    if mode in ('learned','matched'):
        # Frequent complete requests, not the evaluation queries.
        samples=[(rng.randrange(N),rng.randrange(16)) for _ in range(600)]
        counts=Counter((a,(a+4+b)%N) for a,b in samples)
        pairs=[p for p,_ in counts.most_common(128)]
        if mode=='matched':
            for _ in range(2000):
                i,j=rng.sample(range(len(pairs)),2)
                a,b=pairs[i]
                c,d=pairs[j]
                if min(abs(delta(a,d)),abs(delta(c,b)))>1 and (a,d) not in pairs and (c,b) not in pairs:
                    pairs[i],pairs[j]=(a,d),(c,b)
    else:
        for i in range(N):
            pool=[j for j in range(N) if abs(delta(i,j))>1]
            if mode=='regular': targets=[(i+2)%N,(i-2)%N]
            if mode=='random': targets=rng.sample(pool,2)
            if mode=='modular': targets=rng.sample([j for j in pool if j//8==i//8],2)
            if mode=='small': targets=rng.sample(pool,2) if rng.random()<.2 else [(i+2)%N,(i-2)%N]
            if mode=='hierarchy': targets=sorted(pool,key=lambda j:(-(j%8==0),abs(delta(i,j))))[:2]
            pairs.extend((i,j) for j in targets)
    graph.add_edges_from(pairs)
    for i,j in graph.edges:
        graph[i][j]['cost']=abs(delta(i,j))
    return graph

def measure(mode,seed):
    graph=build(mode,seed)
    assert graph.size()==256
    distances=dict(nx.all_pairs_shortest_path_length(graph))
    weighted=dict(nx.all_pairs_dijkstra_path_length(graph,weight='cost'))
    paths=[distances[i][j] for i in graph for j in graph if i!=j]
    costs=[weighted[i][j] for i in graph for j in graph if i!=j]
    visits=Counter()
    records=[]
    rng=random.Random(seed+900)
    for _ in range(128):
        i,g=rng.sample(range(N),2)
        start=i
        value=rng.randrange(1000)
        old=value
        work=checks=steps=0
        tick=time.process_time_ns()
        while i!=g:
            visits[i]+=1
            checks+=len(graph[i])
            j=min(graph[i],key=lambda j:abs(delta(j,g)))
            d=delta(i,j)
            for _ in range(abs(d)):
                value=(value+(1 if d>0 else -1))%N
            work+=abs(d)
            steps+=1
            i=j
        cpu=time.process_time_ns()-tick
        assert value==(old+g-start)%N
        records.append([steps,work,checks,steps==distances[start][g],cpu])
    hub=max(graph,key=graph.in_degree)
    graph2=graph.copy()
    graph2.remove_node(hub)
    return dict(seed=seed,mode=mode,hops=sum(paths)/len(paths),diam90=sorted(paths)[int(.9*len(paths))],
                weighted=sum(costs)/len(costs),clustering=nx.average_clustering(graph),
                modularity=nx.community.modularity(graph,[set(range(i,i+8)) for i in range(0,N,8)]),
                degree=list(graph.degree()),density=nx.density(graph),reach=nx.is_strongly_connected(graph),
                hub_loss=1-sum(len(v)-1 for _,v in nx.all_pairs_shortest_path_length(graph2))/((N-1)*(N-2)),
                concentration=max(visits.values())/sum(visits.values()),records=records)

if __name__=='__main__':
    with open('navigation.jsonl','w') as out:
        for mode in ['regular','random','small','hierarchy','modular','learned','matched']:
            for seed in range(8):
                print(json.dumps(measure(mode,seed)),file=out)
