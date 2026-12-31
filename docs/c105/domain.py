"""Supplied local relations for a held-out panel. Each grounder returns F105 facts."""
from dataclasses import dataclass
from pathlib import Path
import random
import sys

DOCS=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(DOCS/'f105'))
sys.path.insert(0,str(DOCS/'synthetic'))

from planner import Action, Problem
from library import load_model

FAMILIES=('branch','reconnect','resource','windows','unknown','equations')

@dataclass(frozen=True)
class Case:
    family: str
    objects: tuple
    allowed: tuple
    edges: tuple
    horizon: int
    fuel: int
    inspect: bool

def generate(family, seed):
    rng=random.Random(seed)
    if family=='equations':
        return rng.choice((rng.randrange(31),3*rng.randrange(4)+1)),rng.randrange(3,8),rng.randrange(3,7)
    # Fixed topology families held out from F105's one-way corridor.
    arcs=[(0,1),(0,2),(1,3),(2,3),(3,4),(4,5)]
    if family in ('reconnect','resource','windows'):
        arcs += [(1,2),(2,1),(2,4),(3,2),(1,4)]
    timed=family in ('resource','windows','unknown')
    fuel=rng.randrange(4,8) if family=='resource' else 0
    edges=[]
    for i,(a,b) in enumerate(arcs):
        width=None if family=='unknown' and (a,b)==(4,5) else rng.randrange(2,6)
        dt=rng.randrange(1,4)
        energy=rng.randrange(1,4) if fuel else 0
        release=rng.randrange(0,8) if timed else 0
        latest=rng.randrange(9,20) if timed and rng.random()<.45 else None
        edges.append((i,a,b,width,dt,energy,release,latest))
    catalog=tuple((rng.randrange(1,6),rng.randrange(1,6)) for _ in range(3))
    acceptable=tuple(sorted(rng.sample(range(3),rng.randrange(1,4))))
    return Case(family,catalog,acceptable,tuple(edges),rng.randrange(15,28) if fuel else rng.randrange(9,26),fuel,
                family in ('resource','windows'))

def compile_case(case, library, *, rotate=True, refill=True):
    if isinstance(case,tuple):
        target,limit,horizon=case
        acts=[]
        # Target-independent grounding for bindings, affine agreement and sums.
        for i in range(limit+1):
            acts.append(Action(f'bind x {i}',((0,-1),),((0,i),)))
        for i in range(8):
            acts.append(Action(f'bind y {i}',((1,-1),),((1,i),)))
        for x in range(limit+1):
            for y in range(8):
                bound=((0,x),(1,y))
                total=library.call('math.add',x,y)
                acts.append(Action(f'sum {x} {y}',bound,((3,total),)))
                if library.call('math.eq',library.call('math.affine',x),y):
                    acts.append(Action(f'check {x} {y}',bound,((2,1),)))
        return Problem((-1,-1,0,-1),((2,1),(3,target)),horizon,tuple(acts))
    # parcel, room, axis, fuel, inspected, delivered, known clearance
    acts=[Action(f'pick {i}',((0,-1),(1,0)),((0,i),))
          for i in range(len(case.objects))]
    if rotate:
        for i in (0,1):
            acts.append(Action(f'turn {i}',((2,i),),((2,1-i),),1))
    if case.fuel and refill:
        for e in range(case.fuel):
            acts.append(Action(f'refill {e}',((1,2),(3,e)),((3,case.fuel),),2))
    if case.inspect:
        for e in range(case.fuel+1):
            fee=2 if case.fuel else 0
            remainder=library.call('math.sub',e,fee) if fee else e
            if remainder>=0:
                acts.append(Action(f'inspect {e}',((1,3),(3,e),(4,0)),((3,remainder),(4,1)),2,3,18))
    for eid,u,v,w,duration,energy,first,last in case.edges:
        for i,(wide,deep) in enumerate(case.objects):
            for axis in (0,1):
                if w is not None and not library.call('spatial.fit',wide,deep,axis,w):
                    continue
                for e in range(case.fuel+1):
                    rest=library.call('math.sub',e,energy) if energy else e
                    if rest<0:
                        continue
                    pre=((1,u),(0,i),(2,axis),(3,e))
                    if w is None:
                        pre+=((6,1),)
                    acts.append(Action(f'edge {eid} {i} {axis} {e}',pre,((1,v),(3,rest)),duration,first,last))
    for i in case.allowed:
        acts.append(Action(f'deliver {i}',((1,5),(0,i)),((5,1),)))
    goal=((5,1),(4,1)) if case.inspect else ((5,1),)
    return Problem((-1,0,0,case.fuel,0,0,None if any(e[3] is None for e in case.edges) else 1),
                   goal,case.horizon,tuple(acts))

def library_for(family):
    return load_model('mathematics' if family=='equations' else
                      'integrated' if family=='resource' else 'spatial')


def interaction(seed):
    """Positive and ablative stress control with deliberately coupled laws."""
    rng=random.Random(seed)
    fuel=rng.randrange(5,8)
    wide=rng.randrange(4,7)
    narrow=rng.randrange(1,4)
    release=rng.randrange(8,11)
    # Two routes to the refill point, a forced inspected passage, then a merge.
    # The decoy route has the same width but leaves less clock slack.
    edges=((0,0,2,narrow,2,fuel-1,0,None),
           (1,0,1,narrow,2,fuel-2,0,None),
           (2,1,2,narrow,2,1,0,None),
           (3,2,3,narrow,1,1,release,None),
           (4,3,4,narrow,1,1,0,None),
           (5,4,5,narrow,1,1,0,None))
    size=(wide,narrow)
    decoys=tuple((rng.randrange(1,6),rng.randrange(1,6)) for _ in range(2))
    return Case('interaction',(size,*decoys),(0,),edges,release+6,fuel,True)
