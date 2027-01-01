"""Bounded committee experiment. Only queried labels enter elimination."""
from fractions import Fraction
from random import Random
from time import process_time_ns as clock
from autopsy import sample

def observations(x):
    a,b,c,q,start,end=x
    return a*b*c<=q*(end-start)

def committee(x):
    a,b,c,q,start,end=x
    return (abs(a-b)<=b, True, a*b*b<=q*(end-start), a*b*c<=q*end,
            Fraction(a*b*c,q)+start<=end, a*b*c<=q*(end-start) and q>0)

if __name__=="__main__":
    train=list(sample("reservoir-deadline",20,6))
    for mode in ("active","random"):
        counts=[];cpu=0;checks=0
        for seed in range(12):
            rng=Random(seed)
            pool=[(*x[:5],x[4]+rng.choice([0,1,3,7])) for x,_ in sample("reservoir-deadline",seed+900,48)]
            t=clock()
            live=[i for i in range(6) if all(committee(x)[i]==y for x,y in train)]
            n=0
            while pool and n<4:
                if mode=="random":index=rng.randrange(len(pool))
                else:
                    def score(x):
                        global checks
                        checks+=len(live)
                        votes=sum(committee(x)[i] for i in live)
                        return min(votes,len(live)-votes)
                    index=max(range(len(pool)),key=lambda i:score(pool[i]))
                x=pool.pop(index)
                y=observations(x)
                live=[i for i in live if committee(x)[i]==y]
                n+=1
            cpu+=clock()-t
            assert 4 in live and 5 in live
            counts.append([n,live])
        print(mode,"queries and surviving candidates",counts,"voting probes",checks,"CPU ns",cpu)
