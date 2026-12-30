"""Bounded resumable BFS and a compiled subsequence as a search proposal."""
from navigation import build,N
import networkx as nx
import json,time,random

def walk(g,a,b,shortcut,cap,retain):
    queue=[a]
    parent={a:None}
    cursor=0
    peak=1
    for tick in range(1,cap+1):
        if not retain: cursor=0
        u=queue[cursor]
        cursor+=1
        for v in ([shortcut[u]] if u in shortcut else [])+list(g[u]):
            if v not in parent:
                parent[v]=u
                queue.append(v)
        peak=max(peak,len(queue)-cursor)
        if b in parent:
            route=[b]
            while route[-1]!=a:
                route.append(parent[route[-1]])
            return tick,peak,len(parent),route[::-1]
    return cap,peak,len(parent),[]

with open('recurrence.jsonl','w') as f:
    for seed in range(8):
        g=build('regular',seed)
        rng=random.Random(seed)
        for i in range(32):
            a=rng.randrange(N)
            b=(a+rng.randrange(8,18))%N
            old=nx.shortest_path(g,a,b)
            goal=(b+rng.randrange(1,10))%N
            reverse=dict(nx.single_target_shortest_path_length(g,goal))
            for mode,shortcut,cap in [('single',{},1),('fixed',{},16),('bfs',{},64),
                    ('reset',{},64),('chunk',{a:b},64),('random',{a:(a+32)%N},64)]:
                start=time.process_time_ns()
                ticks,peak,stored,path=walk(g,a,goal,shortcut,cap,mode!='reset')
                runtime=time.process_time_ns()-start
                expanded=[]
                for u,v in zip(path,path[1:]):
                    expanded+=nx.shortest_path(g,u,v)[1:]
                if path:
                    assert expanded[-1]==goal and nx.is_path(g,[a]+expanded)
                print(json.dumps([seed,i,mode,ticks,peak,stored,len(expanded),runtime,reverse[a],bool(path)]),file=f)
