from navigation import build,delta,N
import networkx as nx
import time,random,json
with open('controls.jsonl','w') as out:
    for seed in range(8):
        g=build('learned',seed)
        rng=random.Random(seed)
        pairs=[rng.sample(range(N),2) for _ in range(64)]
        weights=[g[u][v]['cost'] for u,v in g.edges]
        rng.shuffle(weights)
        for e,w in zip(g.edges,weights):
            g.edges[e]['shuffle']=w
        for a,b in pairs:
            for mode in ('reverse','astar','bidirectional','shuffled','local'):
                start=time.process_time_ns()
                if mode=='reverse':
                    dist=nx.single_source_dijkstra_path_length(g.reverse(copy=False),b,weight='cost')
                    path=[a]
                    while path[-1]!=b:
                        u=path[-1]
                        path.append(min(g[u],key=lambda v:g[u][v]['cost']+dist[v]))
                elif mode=='astar':
                    path=nx.astar_path(g,a,b,heuristic=lambda u,v:abs(delta(u,v)),weight='cost')
                elif mode=='bidirectional':
                    path=nx.bidirectional_dijkstra(g,a,b,weight='cost')[1]
                else:
                    path=[a]
                    while path[-1]!=b:
                        u=path[-1]
                        path.append(min((v for v in g[u] if abs(delta(v,b))<abs(delta(u,b))),
                            key=lambda v:g[u][v]['shuffle' if mode=='shuffled' else 'cost']+abs(delta(v,b))))
                elapsed=time.process_time_ns()-start
                cost=nx.path_weight(g,path,'cost')
                if mode in ('reverse','astar','bidirectional'): assert cost==abs(delta(a,b))
                print(json.dumps([seed,a,b,mode,len(path)-1,cost,elapsed,cost==abs(delta(a,b))]),file=out)
