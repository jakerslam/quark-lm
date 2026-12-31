"""Locked-seed, exploratory reproduction of Cycle 105's planned tests."""
from dataclasses import replace, asdict
from pathlib import Path
from time import process_time_ns, perf_counter_ns
import gzip
import json
import pickle
import random
import tracemalloc

from domain import FAMILIES, compile_case, generate, interaction, library_for
from planner import Search
from reference import replay, solve as explicit_time_search
from domain_oracle import oracle

HERE=Path(__file__).parent
CAP=5000
ARMS={
    'shared-indexed':dict(indexed=True,protect=True),
    'indexed-astar':dict(indexed=True,protect=True,astar=True),
    'flat-astar':dict(indexed=False,protect=True,astar=True),
    'unpruned-indexed':dict(indexed=True,protect=False),
}

def run_search(problem, arm):
    begin=process_time_ns()
    wall=perf_counter_ns()
    thread=Search(problem,**ARMS[arm])
    setup=process_time_ns()-begin
    start=process_time_ns()
    status,finish,plan=thread.run(CAP)
    cpu=process_time_ns()-start
    start=process_time_ns()
    if status=='solved':
        assert replay(problem,plan)==finish
    verify=process_time_ns()-start
    start=process_time_ns()
    blob=pickle.dumps((problem,dict(thread.index),thread.requirements))
    serialize=process_time_ns()-start
    start=process_time_ns()
    restored,index,restrictions=pickle.loads(blob)
    restore=process_time_ns()-start
    assert restored==problem and index==thread.index and restrictions==thread.requirements
    return dict(status=status,finish=finish,plan=plan,setup_ns=setup,search_ns=cpu,
                verify_ns=verify,serialize_ns=serialize,restore_ns=restore,
                wall_ns=perf_counter_ns()-wall,expanded=thread.expansions,inspected=thread.inspections,
                peak_frontier=thread.peak,model_bytes=len(blob),exclusions=thread.exclusions)

def pack_case(case):
    return case if isinstance(case,tuple) else asdict(case)

def main():
    seeds=json.loads((HERE/'seeds.json').read_text())
    with gzip.open(HERE/'raw.jsonl.gz','wt') as stream:
        def record(**data):
            print(json.dumps(data),file=stream)
        for family in FAMILIES:
            for seed in seeds[family]:
                case=generate(family,seed)
                start=process_time_ns()
                model=library_for(family)
                load=process_time_ns()-start
                begin=process_time_ns()
                problem=compile_case(case,model)
                ground=process_time_ns()-begin
                want=oracle(case)
                begin=process_time_ns()
                explicit=explicit_time_search(problem)
                time_layer_ns=process_time_ns()-begin
                assert want==explicit,(family,seed,want,explicit)
                results={}
                for arm in random.Random(seed).sample(list(ARMS),len(ARMS)):
                    got=run_search(problem,arm)
                    results[arm]=got
                    assert got['status']=='budget' or (got['status'],got['finish'])==want
                    record(kind='main',family=family,seed=seed,arm=arm,case=pack_case(case),
                           expected=want,load_ns=load,ground_ns=ground,time_layer_ns=time_layer_ns,result=got)
                if family=='resource' and results['shared-indexed']['status']=='solved':
                    previous=results['shared-indexed']['plan']
                    taken=int(next(name for name in previous if name.startswith('edge ')).split()[1])
                    start=process_time_ns()
                    changed=replace(case,edges=tuple(e for e in case.edges if e[0]!=taken))
                    revised=compile_case(changed,model)
                    edit_ns=process_time_ns()-start
                    start=process_time_ns()
                    try:
                        replay(revised,previous)
                    except KeyError:
                        pass
                    else:
                        raise AssertionError('stale witness accepted')
                    invalidation_ns=process_time_ns()-start
                    response=run_search(revised,'shared-indexed')
                    assert (response['status'],response['finish'])==oracle(changed)
                    assert compile_case(case,model)==problem
                    recovered=run_search(problem,'shared-indexed')
                    assert (recovered['status'],recovered['finish'])==want
                    record(kind='revision',seed=seed,edge=taken,old_plan=previous,
                           edit_ns=edit_ns,invalidate_ns=invalidation_ns,result=response,restored=recovered)
                if family=='unknown':
                    start=process_time_ns()
                    measured=replace(case,edges=tuple(
                        tuple(3 if field==3 and value is None else value for field,value in enumerate(edge))
                        for edge in case.edges))
                    revised=compile_case(measured,model)
                    edit_ns=process_time_ns()-start
                    result=run_search(revised,'shared-indexed')
                    assert (result['status'],result['finish'])==oracle(measured)
                    record(kind='observation',seed=seed,before=want[0],edit_ns=edit_ns,result=result)
        for seed in seeds['interaction']:
            case=interaction(seed)
            model=library_for('resource')
            for label,c,flags in (
                ('full',case,{}),
                ('no-turn',case,{'rotate':False}),
                ('no-refill',case,{'refill':False}),
                ('shorter-window',replace(case,horizon=case.horizon-1),{}),
            ):
                result=run_search(compile_case(c,model,**flags),'shared-indexed')
                want=oracle(c,**flags)
                assert (result['status'],result['finish'])==want
                record(kind='interaction',seed=seed,arm=label,case=pack_case(c),result=result)
        # Memory samples are deliberately separate. Measuring them in the main
        # timing loop would perturb every CPU observation.
        case=generate('resource',seeds['resource'][0])
        model=library_for('resource')
        problem=compile_case(case,model)
        for arm in ARMS:
            tracemalloc.start()
            run_search(problem,arm)
            _,peak=tracemalloc.get_traced_memory()
            tracemalloc.stop()
            record(kind='diagnostic-peak',family='resource',arm=arm,bytes=peak)

if __name__=='__main__':
    main()
