"""Exploratory exact synthesis and scoped preference. Independent of locked gates."""
from experiment import Graph,HERE,eval_seq,clock
from itertools import product
import json,random

def synth(graph,atoms,goal,limit):
    proposals=0
    for size in range(1,4):
        for terms in product(atoms,repeat=size):
            p=tuple(op for term in terms for op in graph.expand(term))
            proposals+=1
            if eval_seq(p)==goal:
                return p,proposals
            if proposals==limit:return None,proposals
    return None,proposals

for seed in json.loads((HERE/'seeds.json').read_text()):
    rng=random.Random(seed)
    source=[tuple(rng.randrange(8) for _ in range(3)) for _ in range(3)]
    g=Graph()
    native=list(range(8))
    acquired=[]
    acquisition=[]
    for goal in map(eval_seq,source):
        start=clock()
        p,count=synth(g,native,goal,600)
        assert p is not None
        acquired.append(g.encode(p))
        acquisition.append([p,count,clock()-start])
    tasks=[source[0]+(3,),source[1]+source[0],(7,)+source[0],tuple(reversed(source[1])),source[-1]+(0,)]
    rng.shuffle(tasks)
    for p in tasks:
        for arm,atoms in [('full',acquired+native),('drop-first',acquired[1:]+native),
                          ('recent',acquired[-1:]+native),('raw',native)]:
            start=clock()
            result,count=synth(g,atoms,eval_seq(p),600)
            assert result is None or eval_seq(result)==eval_seq(p)
            print(json.dumps(dict(seed=seed,task=p,arm=arm,program=result,proposals=count,
                                  cpu=clock()-start,training=acquisition)))
