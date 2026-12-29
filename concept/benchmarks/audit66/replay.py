"""Reproduce upstream timings and audit stop decisions outside the timer."""
import json
from random import Random
from .. import autoresearch_cycle66 as c
from .economics import oracle


def check(n):
    rng = Random(66500+n)
    words = [(1,2,1,-2),(1,-1,2,1),(2,1,-2,1),(1,1,2,2),
             (2,2,-1,-1),(1,-2,2,-1),(1,2,-1,2),(2,-1,1,-2)] * 3
    graphs = []
    for i in range(12):
        if i%2:
            first = c._draw(rng,n,.25)[1]
        else:
            a,b = [[x for x in range(n) if rng.random()<.5] for _ in range(2)]
            first = set() if i%4 else {(x,y) for x in a for y in b}
        graphs.append({1:first,2:c._draw(rng,n,.25)[1]})
    # The upstream arms do not actually return decisions. Count which words
    # would reach the end of their inner loops, with duplicate multiplicity.
    passes = {}
    for w in set(words):
        passes[w] = all(oracle(w,g) for g in graphs)
    completed = sum(passes[w] for w in words)
    lazy = sum(passes[w] and all(len({x for x,_ in g[w[0]]}) *
               len({y for _,y in g[w[0]]}) != len(g[w[0]]) for g in graphs) for w in words)
    return dict(n=n, primitive_completed=completed, lazy_completed=lazy,
                negative_matches=sum(not oracle(w,graphs[0]) for w in words))


if __name__ == "__main__":
    print(json.dumps([check(n) for n in (5,10,20,40,60)],indent=2))
