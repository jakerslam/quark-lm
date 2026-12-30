"""Finite version spaces. Integer ports are positions in each public alphabet."""
import itertools as it
import pickle
from collections import Counter
from time import process_time_ns as cpu

ATOMS = ('last','count','2','3','4','F','F3','L','L3')
GRID = tuple(it.product(range(3), range(3), ('&','|','^')))


def candidates(grid):
    if grid:
        return [(i,j,op) for i,j,op in GRID if i < j]
    return [(a,) for a in ATOMS] + list(it.combinations(ATOMS, 2))


def component(a, word):
    if a == 'last':
        return int(bool(word) and word[-1] == 1)
    if a == 'count':
        return word.count(1)
    if a.isdigit():
        return word.count(1) % int(a)
    buf = []
    for x in word:
        if x == 2:
            if buf:
                buf.pop(0 if a[0] == 'F' else -1)
        elif len(a) == 1 or len(buf) < 3:
            buf.append(x)
    return buf[0 if a[0] == 'F' else -1] + 1 if buf else 0


def evaluate(model, x, cache):
    if len(model) == 3:
        i,j,op = model
        n = len(x)
        def read(r,c,k):
            return x[(r+(k==2))%n][(c+(k==1))%n]
        def cell(r,c):
            a,b = read(r,c,i), read(r,c,j)
            return a & b if op=='&' else a | b if op=='|' else a ^ b
        return tuple(tuple(cell(r,c) for c in range(n)) for r in range(n))
    total = 0
    for a in model:
        key = a,x
        if key not in cache:
            cache[key] = component(a,x)
        total += cache[key]
    return total


def session(arm, jobs):
    start = cpu()
    prior, policy, memo = Counter(), Counter(), {}
    result = []
    for alphabet, menu, ask, audit in jobs:
        t = cpu()
        grid = len(alphabet)==2
        if arm == 'fresh':
            prior, policy, memo = Counter(), Counter(), {}
        live = candidates(grid)
        use = arm not in ('fresh','greedy','no_prior')
        weights = {m:1+sum(prior[a] for a in m) if use else 1 for m in live}
        prompts = list(menu)
        evidence = []
        calls = query = select = 0
        cache = memo.copy()
        initial = len(cache)
        while len(live)>1 and prompts and len(evidence)<8:
            tick = cpu()
            best = 0
            chosen = None
            # Replay successful separators only if still informative.
            replay = arm in ('full','no_prior','no_exec','irrelevant') and not grid
            order = sorted(prompts,key=lambda x:-policy[x]) if replay else prompts
            for x in order:
                groups = {}
                for m in live:
                    groups.setdefault(evaluate(m,x,cache),[]).append(m)
                calls += len(live)
                if len(groups)<2:
                    continue
                masses = [sum(weights[m] for m in g) for g in groups.values()]
                gain = sum(masses)**2-sum(p*p for p in masses)
                if arm=='priced':
                    gain /= 1000+len(x)*len(live)
                if gain>best:
                    best, chosen = gain, (x,groups)
                if replay and policy[x]:
                    break
            select += cpu()-tick
            if chosen is None:
                break
            x,groups = chosen
            tick = cpu()
            y = ask(x)
            query += cpu()-tick
            live = groups.get(y,[])
            evidence.append((x,y))
            prompts.remove(x)
        fit = cpu()
        model = live[0] if len(live)==1 else None
        if model:
            assert all(evaluate(model,x,{})==y for x,y in evidence)
        verified = cpu()
        predictions = [evaluate(model,x,{}) for x in audit] if model else []
        executed = cpu()
        if model and not grid:
            if arm == 'irrelevant':
                model_orig = model
                model = tuple(ATOMS[(ATOMS.index(k)+4)%len(ATOMS)] for k in model)
            prior.update(model)
            policy.update(tuple(reversed(x)) if arm=='irrelevant' else x for x,_ in evidence)
            if arm!='no_exec':
                memo.update({k:v for k,v in cache.items() if k[0] in model})
            if arm=='irrelevant':
                model = model_orig
        # No observations or conditional decisions reused as trusted facts.
        blob = pickle.dumps((prior,policy,memo))
        prior,policy,memo = pickle.loads(blob)
        result.append(dict(model=model,remaining=live,evidence=evidence,pred=predictions,
                           calls=calls,initial=initial,bytes=len(blob),select=select,
                           query=query,verify=verified-fit,execute=executed-verified,
                           upkeep=cpu()-executed,ns=cpu()-t))
    return result,cpu()-start
