"""Exploratory independent planner, invalidation and conditional observation."""
import networkx as nx, json,random,time
from statistics import median
clock=time.process_time_ns
for seed in json.load(open('seeds.json')):
 for k in (10,1000,10000):
    r=random.Random(seed)
    graph=nx.DiGraph()
    expected=[]
    tick=clock()
    for i in range(k):
        route=[0,2+3*i,3+3*i,4+3*i,1]
        costs=[r.randrange(1,101) for _ in range(4)]
        expected.append(sum(costs))
        graph.add_weighted_edges_from(zip(route,route[1:],costs))
    setup=clock()-tick
    tick=clock()
    price,path=nx.bidirectional_dijkstra(graph,0,1)
    search=clock()-tick
    assert price==min(expected)
    a,b=path[:2]
    tick=clock()
    graph.remove_edge(a,b)
    revision=clock()-tick
    expected[(b-2)//3]=float('inf')
    assert nx.bidirectional_dijkstra(graph,0,1)[0]==min(expected)
    # An observation chooses a context-specific goal. Every context has one valid action.
    policies=list(range(k))
    r.shuffle(policies)
    contexts=[r.randrange(k) for _ in range(64)]
    static=sum(x<8 for x in contexts)
    tick=clock()
    for x in contexts:
        chosen=policies[x]
        assert chosen==policies[x]
    dispatch=clock()-tick
    print(json.dumps([seed,k,setup,search,revision,price,static,64,dispatch]))
