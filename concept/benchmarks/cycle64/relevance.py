"""Bounded priority replay. The scoring harness alone sees held labels and task IDs."""
from collections import Counter, defaultdict
from itertools import product, islice
import json
from random import Random
from time import perf_counter_ns as now
from unittest.mock import patch

from . import blind, tasks
from .blind import E, r, term
from .limits import Limit

ARMS = ('primitive','roles','all','learned_primitive','within','selected','inline')


def flip(w):
    return tuple(-i for i in reversed(w))


def canonical(w):
    return min(w,flip(w))


def variants(w):
    if max(map(abs,w)) == 1:
        return [canonical(w)]
    return sorted({canonical(w),canonical(tuple((3-abs(i))*(1 if i>0 else -1) for i in w))})


def stream(n, bank, cover=False):
    vocab = {}
    for j in range(1,n+1):
        for w,tid in [((1,),None), *bank]:
            v = tuple(j*i for i in w)
            for a in (v,flip(v)):
                vocab.setdefault(a,tid)
    seen = set()
    for depth in range(1,9):
        for tokens in product(sorted(vocab),repeat=depth):
            w = sum(tokens,())
            if cover and len(set(map(abs,w))) != n:
                continue
            if w in seen or flip(w) in seen:
                continue
            seen.add(w)
            ids = tuple(sorted({vocab[t] for t in tokens if vocab[t]}))
            for op in ('COMP','CONV'):
                yield op,w,ids


def schedule(n, bank, arm, policy):
    if arm=='all':
        yield from stream(n,bank)
        return
    if arm in ('primitive','roles'):
        yield from stream(n,[],arm=='roles')
        return
    base = stream(n,[])
    if arm=='within':
        base = list(islice(base,128))
        allowed = {(op,canonical(w)) for op,w,_ in base}
    chosen = set()
    ids = {w:i for w,i in bank}
    for op,w,needed in policy[n]:
        if arm=='within' and (op,w) not in allowed:
            continue
        if arm=='selected' and any(a not in ids for a in needed):
            continue
        chosen.add((op,w))
        yield op,w,tuple(ids[a] for a in needed) if arm=='selected' else ()
        if len(chosen)>=12:
            break
    for op,w,helpers in base:
        if (op,canonical(w)) not in chosen:
            yield op,w,helpers


def trial(lr,data,arm,policy=None,planner=None,screen=None,construction_limit=128):
    # Inject only candidate order. Cycle 64 handles validation, storage, restore and revocation.
    original = r._rel_operation
    visits = 0
    def meter(*args):
        nonlocal visits
        if visits>=2048:
            raise Limit
        visits += 1
        return original(*args)

    validated = False

    def mark_validated():
        nonlocal validated
        validated = True

    hit = {}
    def search(train,parents,mode,s,metrics,ops):
        names = sorted(train[0][1])
        caches = [{} for _ in train]
        candidates = (planner(train,arm,hit) if planner else schedule(len(names),parents,arm,policy))
        if screen is not None:
            candidates = screen(train, names, caches, arm, hit)
        for op,w,ids in islice(candidates,construction_limit):
            path = term(w,names)
            left = E(op,(path,path) if op=='COMP' else (path,))
            expr = E('SUBSET',(left,path))
            metrics['constructed'] += 1
            if all(r._eval_rel(expr,env,n,cache,None)==b
                   for (n,env,b),cache in zip(train,caches)):
                hit.update(op=op,word=w,helpers=ids)
                return expr,list(ids),()
    with patch.object(r,'_rel_operation',meter),patch.object(blind,'search',search):
        start = now()
        try:
            row = blind.run_one(lr if arm in ('all','selected') else None,None,data,arm,0,on_validated=mark_validated)
            result = dict(hit,accepted=row['accepted'],correct=row['correct'],count=row['constructed'])
        except Limit:
            result = dict(hit,limit=True,correct=False,accepted=validated)
        result.update(ops=visits,ns=now()-start)
        return result


def fit():
    scores = {'primitive':defaultdict(set),'combined':defaultdict(set)}
    requirements = {}
    cost = Counter()
    for seed in range(65001,65009):
        lr,_,setup = blind.acquire(seed)
        cost['bank'] += setup['ns']
        words = {tid:w for w,tid in blind.retrieve(lr,'all',())}
        for idx,(_,parts) in enumerate(tasks.make(seed)):
            for arm in ('primitive','all'):
                row = trial(lr,parts,arm)
                cost[arm] += row['ns']
                if not row['accepted']:
                    continue
                key = (row['op'],variants(row['word'])[0])
                need = tuple(sorted(words[t] for t in row['helpers']))
                if arm=='primitive':
                    scores['primitive'][key].add((seed,idx))
                scores['combined'][key].add((seed,idx))
                if key not in requirements or len(need)<len(requirements[key]):
                    requirements[key] = need
    policies = {}
    for arm,counts in scores.items():
        ordered = defaultdict(list)
        for op,w in sorted(counts,key=lambda k:(-len(counts[k]),len(k[1]),k)):
            if len(counts[op,w])>=2:
                for v in variants(w):
                    ordered[max(map(abs,w))].append((op,v,requirements[op,w]))
        policies[arm] = ordered
    return policies,cost


def novel(seed,policies):
    # Keep oracle information strictly inside the data generator.
    avoid = {variants(w)[0] for w in tasks.WORDS}
    avoid.update(variants(w)[0] for p in policies.values() for _,w,_ in p[2])
    rng = Random(seed+90000)
    words = []
    while len(words)<14:
        w = tuple(rng.choices((-2,-1,1,2),k=rng.randrange(3,6)))
        if len(set(map(abs,w)))<2 or w==flip(w) or variants(w)[0] in avoid:
            continue
        words.append(w)
        avoid.add(variants(w)[0])
    with patch.object(tasks,'WORDS',words):
        data = tasks.make(seed+90000)
    return data,words


def run(seed,kind,policies):
    data,words = novel(seed,policies) if kind=='novel' else (tasks.make(seed),tasks.WORDS)
    lr,_,setup = blind.acquire(seed)
    rows = []
    for i,(key,parts) in enumerate(data):
        order = list(ARMS)
        Random(seed+i).shuffle(order)
        arms = {}
        for arm in order:
            p = policies['primitive' if arm=='learned_primitive' else 'combined']
            arms[arm] = trial(lr,parts,arm,p)
        if key=='conflict':
            assert not any(a['accepted'] for a in arms.values())
        rows.append(dict(task=key,arms=arms))
    return dict(seed=seed,kind=kind,words=words,setup=setup['ns'],rows=rows)


if __name__=='__main__':
    policies,cost = fit()
    print(json.dumps(dict(policies=policies,cost=cost)),flush=True)
    for kind in ('historical','fresh','novel'):
        for seed in tasks.SEEDS if kind=='historical' else range(65101,65121):
            print(json.dumps(run(seed,kind,policies)),flush=True)
