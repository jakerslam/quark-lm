"""Explore one planner across four supplied task domains."""
from dataclasses import replace
import gzip
import json
import random
import pickle
from pathlib import Path
from time import process_time_ns, perf_counter_ns
from fixtures import arithmetic, delivery, temporal
from planner import Action, Problem, Search
from reference import replay, solve

HERE = Path(__file__).parent
ARMS = {
    'flat': dict(indexed=False, protect=False),
    'indexed': dict(indexed=True, protect=True),
    'no-prune': dict(indexed=True, protect=False),
    'astar': dict(indexed=False, protect=True, astar=True),
    'indexed-astar': dict(indexed=True, protect=True, astar=True),
    'astar-no-prune': dict(indexed=False, protect=False, astar=True),
}

def timed_run(problem, options, budget=None):
    start = process_time_ns()
    wall = perf_counter_ns()
    search = Search(problem, **options)
    prepared = process_time_ns()
    result = search.run(budget if budget is not None else 1_000_000)
    finished = process_time_ns()
    if result[0] == 'solved':
        assert replay(problem, result[2]) == result[1]
    verified = process_time_ns()
    model_bytes=len(pickle.dumps((problem,dict(search.index),search.unconditional,search.requirements)))
    serialized=process_time_ns()
    return dict(status=result[0], finish=result[1], plan=result[2],
                expansions=search.expansions, inspections=search.inspections,
                exclusions=search.exclusions, frontier_peak=search.peak,
                reached=len(search.best), setup_ns=prepared-start,
                search_ns=finished-prepared, replay_ns=verified-finished,
                model_bytes=model_bytes,serialization_ns=serialized-verified,wall_ns=perf_counter_ns()-wall)

def main():
    with gzip.open(HERE/'records.jsonl.gz', 'wt') as out:
        def record(**row):
            print(json.dumps(row), file=out)
        for family, make in [('delivery',lambda s:delivery(s,False)),
                             ('combined',lambda s:delivery(s,True)),
                             ('temporal',temporal),('arithmetic',arithmetic)]:
            for seed in range(10501,10541):
                grounding_start=process_time_ns()
                p=make(seed)
                grounding_ns=process_time_ns()-grounding_start
                tick=process_time_ns()
                truth=solve(p)
                oracle_ns=process_time_ns()-tick
                for arm in random.Random(seed).sample(list(ARMS),len(ARMS)):
                    r=timed_run(p,ARMS[arm])
                    assert (r['status'],r['finish'])==truth,(family,seed,arm,r,truth)
                    record(kind='primary', family=family, seed=seed, arm=arm, result=r, oracle_ns=oracle_ns,grounding_ns=grounding_ns)
                if family not in ('delivery','combined'):
                    continue
                if family=='combined':
                    # One replan is allowed, with the same total cap as continuation.
                    search=Search(p, **ARMS['no-prune'])
                    first=search.run(24)
                    resumed=search.run(72)
                    restart=timed_run(p,ARMS['no-prune'],72)
                    if resumed[0]=='solved':
                        assert replay(p,resumed[2])==truth[1]
                    record(kind='resume',family=family,seed=seed,first=first[0],resumed=resumed[0],
                           restart=restart['status'] if first[0]=='budget' else first[0],expansions=search.expansions,
                           restart_expansions=24+restart['expansions'] if first[0]=='budget' else search.expansions)
                checks={
                    'no-turn': replace(p,actions=tuple(a for a in p.actions if not a.name.startswith('turn'))),
                    'more-time':replace(p,deadline=p.deadline+8),
                }
                if truth[0]=='solved':
                    full=timed_run(p,ARMS['indexed'])
                    removed=next(a for a in full['plan'] if a.startswith('move'))
                    revised=replace(p,actions=tuple(a for a in p.actions if a.name!=removed))
                    try:
                        replay(revised,full['plan'])
                    except KeyError:
                        pass
                    else:
                        raise AssertionError('withdrawn action still verified')
                    checks['withdraw']=revised
                    # Restore the same verified operation to the ordinary action store.
                    restored=replace(revised,actions=revised.actions+tuple(a for a in p.actions if a.name==removed))
                    assert solve(restored)==truth
                    checks['restore']=restored
                for arm,variant in checks.items():
                    r=timed_run(variant,ARMS['indexed'])
                    assert (r['status'],r['finish'])==solve(variant)
                    record(kind='ablation',family=family,seed=seed,arm=arm,original=truth[0],result=r)
        probes=[
            ('unknown-goal',Problem((None,),((0,1),),3,())),
            ('unknown',Problem((None,0),((1,1),),3,(Action('operate',((0,1),),((1,1),)),))),
            ('disputed-goal',Problem((0,),((0,0),(0,1)),3,())),
            ('deadline',Problem((0,),((0,1),),1,(Action('late',(),((0,1),),2),))),
            ('early-window',Problem((0,),((0,1),),3,(Action('wait and act',(),((0,1),),1,2,3),))),
        ]
        for name,p in probes:
            truth=solve(p)
            for arm in ARMS:
                r=timed_run(p,ARMS[arm])
                assert (r['status'],r['finish'])==truth
                record(kind='safety',case=name,arm=arm,result=r)

if __name__=='__main__':
    main()
