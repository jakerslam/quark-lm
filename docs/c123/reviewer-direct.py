"""Answer-only control sharing the canonical input validation, no recipe interpreter."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import median
from time import process_time_ns, perf_counter_ns
from random import Random
import sys,json,tracemalloc
from reviewer import ROOT, RUNTIME, cases, result

sys.path.insert(0,str(RUNTIME))
from formulation import catalog, solve, observations, observed, Unresolved
from model import load, decode, encode

ROLE_INPUTS={
    'mass.solutions':('net_force','acceleration'),
    'flow.required_rate':('target_change','duration','constant'),
    'power.solutions':('energy','duration','constant'),
    'motion.elapsed':('displacement','velocity','uniform'),
    'netflow.change':('in','out','duration','constant'),
    'plan.within_budget':('power_1','duration_1','steady_1','power_2','duration_2','steady_2','budget'),
}

def direct(query,registry):
    goal=query['objective']
    if goal not in ROLE_INPUTS:return 'unsupported'
    prefix=goal.split('.')[0]+'.'
    facts=observations(query,*registry)
    try:
        args=[decode(observed(facts,prefix+k)[2]) for k in ROLE_INPUTS[goal]]
    except Unresolved as e:
        return e.args[0]
    if prefix=='plan.':
        p,t,first,q,s,second,available=args
        if not first or not second or min(p,t,q,s)<0:return 'blocked'
        return p*t+q*s<=available
    if prefix=='netflow.':
        incoming,outgoing,duration,steady=args
        if not steady or min(incoming,outgoing,duration)<0:return 'blocked'
        return duration*incoming-duration*outgoing
    y,a=args[:2]
    if len(args)==3 and not args[-1]:return 'blocked'
    if prefix in ('power.','flow.') and min(y,a)<0:return 'blocked'
    strict=prefix=='mass.'
    if a==0:
        return (['domain','positive' if strict else 'nonnegative'] if y==0
                else ['empty'])
    if a*y<0 or (strict and y==0):return ['empty']
    return ['singleton',encode(Fraction(y,a))]

def audit_rows():
    for row in (ROOT/'measurements.jsonl').read_text().splitlines():
        arm,q,expected,actual,_=json.loads(row)
        if arm=='shared':
            assert expected==actual
            yield 'tournament',q,expected
    for group,row,q in cases():
        if group=='unseen':continue
        answer=row['reference']
        if answer=='outside':answer='blocked'
        if isinstance(answer,list) and answer[0]=='singleton':
            answer=['singleton',encode(Fraction(answer[1]))]
        yield 'reviewer',q,answer

def main():
    rows=list(audit_rows())
    assert len(rows)==228
    lib=load()
    registry=catalog(lib)
    arms={'conventional':lambda q:direct(q,registry),
          'operational':lambda q:result(solve(lib,q,registry))}
    def batch(key):
        return [arms[key](q) for _,q,_ in rows]
    def check(answers):
        for (source,q,ref),out in zip(rows,answers,strict=True):
            assert type(out)==type(ref) and out==ref,(q,out,ref)
    for key in arms:check(batch(key))
    out={'counts':dict(Counter(source for source,_,_ in rows)),
         'samples':{k:[] for k in arms},'peak_bytes':{}}
    rng=Random(123505)
    for _ in range(11):
        for key in rng.sample(list(arms),2):
            cpu=process_time_ns()
            wall=perf_counter_ns()
            answers=batch(key)
            elapsed=process_time_ns()-cpu,perf_counter_ns()-wall
            verify=process_time_ns()
            check(answers)
            out['samples'][key].append([*elapsed,process_time_ns()-verify])
            del answers
    for key in arms:
        tracemalloc.start()
        answers=batch(key)
        out['peak_bytes'][key]=tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        check(answers)
    out['median_ns']={key:list(map(median,zip(*samples))) for key,samples in out['samples'].items()}
    print(json.dumps(out,indent=2))

if __name__=='__main__':main()
