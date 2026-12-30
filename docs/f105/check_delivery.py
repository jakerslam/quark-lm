"""Direct domain oracle for the generated delivery tasks.

This reference consumes the raw random stream and reasons about one named
parcel, dimensions, position, and the two schedule flags. It never imports
the grounded actions, generic planner or time-layer action interpreter.
"""
import gzip
import json
from pathlib import Path
import random

HERE = Path(__file__).parent

def oracle(seed, schedule):
    rng = random.Random(seed)
    sizes = [[rng.choice(range(1,5)) for _ in range(2)] for _ in range(6)]
    gates = [rng.choice(range(1,5)) for _ in range(4)]
    travel = [rng.choice(range(1,4)) for _ in range(4)]
    parcel = rng.choice(range(6))
    limit = rng.choice(range(9,24))
    if schedule:
        prep_open = rng.choice(range(7))
        prep_close = rng.choice(range(8,14))
        cal_open = rng.choice(range(3,9))
        cal_close = rng.choice(range(12,20))
    reach = [set() for _ in range(limit + 1)]
    reach[1].add((0,0,False,False))
    for t in range(1,limit+1):
        for room,axis,ready,tested in reach[t]:
            if room==4:
                return 'solved',t
            if t<limit:
                reach[t+1].add((room,axis,ready,tested))
            turn=t+1+(room%2)
            if turn<=limit:
                reach[turn].add((room,1-axis,ready,tested))
            arrive=t+travel[room]
            can_move = not schedule or ((room!=2 or ready) and (room!=3 or tested))
            if can_move and sizes[parcel][axis]<=gates[room] and arrive<=limit:
                reach[arrive].add((room+1,axis,ready,tested))
            if schedule and t+2<=limit:
                if room==1 and not ready and prep_open<=t and t+2<=prep_close:
                    reach[t+2].add((room,axis,True,tested))
                if ready and not tested and cal_open<=t and t+2<=cal_close:
                    reach[t+2].add((room,axis,ready,True))
    return 'impossible',None

with gzip.open(HERE/'records.jsonl.gz','rt') as f:
    cases=[r for r in map(json.loads,f) if r['kind']=='primary' and r['arm']=='indexed'
           and r['family'] in ('delivery','combined')]
for r in cases:
    assert oracle(r['seed'],r['family']=='combined')==(r['result']['status'],r['result']['finish'])
print(f'{len(cases)} delivery and combined tasks matched a direct domain oracle.')
