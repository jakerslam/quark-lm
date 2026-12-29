"""Source-only diversity intervention on the frozen Cycle 57 logic workload."""
import json
from collections import Counter
from random import Random
from time import perf_counter_ns
from unittest.mock import patch
from concept.benchmarks import autoresearch_cycle57 as c


def acquire(task, limit, dedup, stats):
    demos, valid, audit = task
    cache, seen = {}, set()
    def vector(x):
        if x not in cache:
            if x.op=='VAR':
                cache[x] = tuple(e[x.args[0]] for e,_ in demos)
            else:
                a,b = map(vector,x.args)
                assert x.op in ('AND','OR')
                if stats['ops']+len(a)>4500:
                    raise c.Exhausted()
                stats['ops'] += len(a)
                cache[x] = tuple((i and j) if x.op=='AND' else (i or j) for i,j in zip(a,b))
        return cache[x]

    target = tuple(y for _,y in demos)
    try:
        for _,x in c.interleaved_candidate_stream([],c.foundation('logic'),
                    mode='reserved_foundational',reserved_foundational=16,max_total=5000):
            stats['scanned'] += 1
            sig = vector(x)
            if dedup and sig in seen:
                continue
            seen.add(sig)
            stats['slots'] += 1
            if sig==target:
                return x
            if stats['slots']>=limit:
                break
    except c.Exhausted:
        stats['exhausted'] += 1
    finally:
        stats['unique'] += len(seen)


def trial(seed, arm, source, tests):
    log = Counter()
    original = c.solve
    def solve(store, mode, domain, demos, stats, rng):
        task = source[log['tasks']]
        log['tasks'] += 1
        if arm=='original':
            x = original(store,mode,domain,demos,stats,rng)
            log['ops'] += stats['work']
            log['slots'] += stats['evals']
        else:
            local = Counter()
            x = acquire(task, 384 if arm=='wide' else 96,arm=='diverse',local)
            log.update(local)
        if x and all(c.run_expression(x,e,None,domain)==y for e,y in task[1]+task[2]):
            log['audit'] += 1
        return x
    start = perf_counter_ns()
    with patch.object(c,'solve',solve):
        items,meta = c.acquire(source,'logic','contract',Random(seed))
    log['accepted'] = len(meta['solutions'])
    log['acquire_ns'] = perf_counter_ns()-start
    idx,anc,_ = c.prepare(items,[e for e,_ in source[0][0][:3]],'logic','contract')
    queries = [c.search(items,idx,anc,t,'logic','contract')[0] for t in tests]
    return dict(log,seed=seed,arm=arm,solutions=meta['solutions'],
                correct=[i for i,q in enumerate(queries) if q['correct']],
                used=[i for i,q in enumerate(queries) if q['correct'] and q['used']])


def run():
    results = []
    for seed in range(81,86):
        source,tests = c.workload(seed,'logic')
        rows = [trial(seed,a,source,tests) for a in ('original','cached','diverse','wide')]
        assert rows[0]['solutions']==rows[1]['solutions']
        results.extend(rows)
    return results


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
