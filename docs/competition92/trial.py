import random,json,heapq,time,pickle,sys
from collections import defaultdict
from statistics import median
clock=time.process_time_ns
def solve(edges,index,start,goal,mode):
    heap=[(0,start)]
    best={start:0}
    parent={}
    examined=activated=0
    while heap:
        cost,u=heapq.heappop(heap)
        if u==goal:
            path=[]
            while u!=start:
                u,i=parent[u]
                path.append(i)
            return cost,path,examined,activated,len(best)
        if best[u]!=cost: continue
        ids=index.get(u,())
        if mode=='scan': ids=range(len(edges))
        if mode=='top8': ids=sorted(ids,key=lambda i:edges[i][2])[:8]
        for i in ids:
            examined+=1
            a,b,w=edges[i]
            if mode=='reverse': a,b=b,a
            if a!=u: continue
            activated+=1
            if cost+w<best.get(b,float('inf')):
                best[b]=cost+w
                parent[b]=u,i
                heapq.heappush(heap,(cost+w,b))
    return None,[],examined,activated,len(best)

def trial(seed,n,k,d):
    rng=random.Random(seed)
    edges=[]
    routes=[]
    for _ in range(k):
        nodes=[0]+list(range(len(edges)+2,len(edges)+d+1))+[1]
        route=[(a,b,rng.randrange(1,101)) for a,b in zip(nodes,nodes[1:])]
        routes.append(route)
        edges.extend(route)
    while len(edges)<n:
        u=2*n+2*len(edges)
        edges.append((u,u+1,1))
    labels=list(range(4*n+2))
    rng.shuffle(labels)
    def rename(edge):
        a,b,w=edge
        return labels[a],labels[b],w
    edges=list(map(rename,edges))
    rng.shuffle(edges)
    tick=clock()
    front,back=defaultdict(list),defaultdict(list)
    for i,(a,b,w) in enumerate(edges):
        front[a].append(i)
        back[b].append(i)
    build=clock()-tick
    winner=min(routes,key=lambda p:sum(e[2] for e in p))
    optimum=sum(e[2] for e in winner)
    ids={edge:i for i,edge in enumerate(edges)}
    selected=defaultdict(list)
    for e in winner:
        a,b,w=rename(e)
        selected[a].append(ids[a,b,w])
    modes=['forward','reverse','oracle','top8']
    if n<=10000: modes.append('scan')
    rng.shuffle(modes)
    rows={}
    for mode in modes:
        times=[]
        for _ in range(1 if mode=='scan' else 5):
            tick=clock()
            wall=time.perf_counter_ns()
            cost,path,exam,act,states=solve(edges,{'oracle':selected,'reverse':back}.get(mode,front),
                    labels[int(mode=='reverse')],labels[int(mode!='reverse')],mode)
            times.append((clock()-tick,time.perf_counter_ns()-wall))
        v=labels[0]
        for i in path if mode=='reverse' else reversed(path):
            a,b,w=edges[i]
            assert a==v
            v=b
        assert v==labels[1] and sum(edges[i][2] for i in path)==cost
        assert mode=='top8' or cost==optimum
        rows[mode]=[cost,exam,act,states,times]
    tick=clock()
    a,b=labels[:2]
    edges.append((a,b,1))
    front[a].append(n)
    back[b].append(n)
    insertion=clock()-tick
    assert solve(edges,front,a,b,'forward')[0]==1
    tick=clock()
    front[a].pop()
    back[b].pop()
    edges.pop()
    deletion=clock()-tick
    assert solve(edges,front,a,b,'forward')[0]==optimum
    return dict(seed=seed,n=n,k=k,d=d,opt=optimum,rows=rows,build=build,insert=insertion,delete=deletion,bytes=len(pickle.dumps((front,back))))
if __name__=='__main__':
    for s in json.load(open('seeds.json')):
        for n,k,d in [(n,10,4) for n in [1000,10000,100000]]+[(100000,k,4) for k in [1,100,1000,10000]]+[(100000,100,d) for d in [2,8,32]]:
            print(json.dumps(trial(s,n,k,d)),flush=True)
