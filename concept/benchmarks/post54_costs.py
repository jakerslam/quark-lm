"""Paired wall-clock measurements of the two distinct post54 workloads."""
import json
from itertools import product
from time import perf_counter_ns
from concept.benchmarks import post54_requirements as r


def run():
    bank, paths, source = r.sources()
    acquisition, programs = r.discover_operator(bank)
    table, setup = r.index(bank, None)
    goals = [(r.vector(r.build(path, base), r.PTS, None, r.Work(100,10000)),
              r.vector(r.build(path, base), r.HELD, None, r.Work(100,10000)))
             for path, base in product(r.PATHS, bank[-3:])]
    rows = []
    for rep in range(6):
        direction = (-1)**rep
        for arm in ['flat96','index'][::direction]:
            logs, answers = [], []
            start = perf_counter_ns()
            for goal, truth in goals:
                x, log, _ = r.search(table,None,goal,r.PATHS,12,arm=='flat96',
                                     cap=96 if arm=='flat96' else 48)
                logs.append(log)
                answers.append(x)
            elapsed = perf_counter_ns()-start
            correct = sum(x is not None and r.vector(x,r.HELD,None,r.Work(100,10000))==truth
                          for x,(_,truth) in zip(answers,goals))
            assert correct == 72
            if arm == ['flat96','index'][::direction][0]:
                reference = answers
            else:
                assert answers == reference
            rows.append(dict(rep=rep,arm=arm,total=elapsed,correct=correct,
                             **{k:sum(x[k] for x in logs) for k in ('candidates','work','branches')}))
        for arm in ['full','induced'][::direction]:
            runs = [r.chain(seed,arm,paths,programs=programs) for seed in (71,72,73)]
            assert all(len(run)==12 and all(x['correct'] for x in run) for run in runs)
            logs = sum(runs,[])
            rows.append(dict(rep=rep,arm=arm,total=sum(x['ns'] for x in logs),
                **{k:sum(x[k+'_ns'] for x in logs) for k in ('promote','save','restore','check')},
                **{k:sum(x[k]['ns'] for x in logs) for k in ('index','search')},
                **{k+'_'+m:sum(x[k][m] for x in logs) for k in ('index','search')
                   for m in ('calls','work')}, candidates=sum(x['search']['candidates'] for x in logs)))
    return dict(source_ns=source['ns'], discovery_ns=acquisition['ns'],setup=setup,rows=rows)


if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
