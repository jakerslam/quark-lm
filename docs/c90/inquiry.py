"""Witness synthesis for explicit pairs. No teacher imports."""
from collections import deque
from itertools import groupby, product
import pickle
from time import process_time_ns as clock


def step(f, cap, state, action):
    q, count = state
    if f == 'register':
        count += action == 0
        return q, count % cap if cap else count
    if action == 2:
        q = q[1:]
    elif not cap or len(q) < cap:
        q += (action,)
    return q, count + (f == 'joint' and action == 1)


def output(state, f):
    q, n = state
    if f == "register": return n
    return (q[0]+1 if q else 0) + 3*n


def predict(f, cap, x):
    if f == 'grid':
        n = int(len(x)**.5)
        return tuple(v ^ x[(i+n)%len(x) if cap else i//n*n+(i+1)%n]
                     for i,v in enumerate(x))
    state = (),0
    for a in x:
        state = step(f,cap,state,a)
    return output(state, f)


def search(f,k,ports,budget):
    if f=='grid':
        for i,x in enumerate(product(ports,repeat=4),1):
            if predict(f,k,x)!=predict(f,0,x):
                return x,i
        return None,i
    root = (((),0),((),0))
    seen = {root}
    queue = deque([(root,())])
    work = 0
    while queue and work<budget:
        (left,right),x = queue.popleft()
        work += 1
        for a in ports:
            pair = step(f,k,left,a),step(f,0,right,a)
            if output(pair[0], f)!=output(pair[1], f):
                return x+(a,),work
            if pair not in seen:
                seen.add(pair)
                queue.append((pair,x+(a,)))
    return None,work


def fit(history,k):
    # Learn integer affine transformations of arbitrary run counts.
    if len(history)<2:
        return
    data = [(p,[(a,len(list(g))) for a,g in groupby(x)]) for p,x in history]
    p,r = data[0]
    q,s = data[-1]
    if p==q or any([a for a,_ in t]!=[a for a,_ in r] for _,t in data):
        return
    rule = []
    for i,(a,n) in enumerate(r):
        slope,rem = divmod(s[i][1]-n,q-p)
        b = n-slope*p
        if rem or any(t[i][1]!=slope*j+b for j,t in data):
            return
        rule.append((a,slope,b))
    return tuple(a for a,m,b in rule for _ in range(m*k+b)),rule


def run(arm,jobs):
    start = clock()
    memory = {}
    rows = []
    for f,k,alphabet,budget,initial,ask,audit in jobs:
        t = clock()
        ports = tuple(range(len(alphabet))) if len(alphabet)>1 else (2,)
        hist = memory.get(f,[])
        if arm=='fresh':
            hist = []
        if arm.startswith('drop'):
            j = int(arm[-1])
            hist = hist[:j]+hist[j+1:]
        if arm=='irrelevant':
            hist = [(p,tuple(reversed(x))) for p,x in hist]
        evidence = []
        query = 0
        def observe(x):
            nonlocal query
            tick = clock()
            y = ask(x)
            query += clock()-tick
            evidence.append((x,y))
            return y
        live = [k,0]
        for x in initial:
            y = observe(x)
            live = [c for c in live if predict(f,c,x)==y]
        tick = clock()
        attempts = []
        rule = None
        work = 0
        witness = None
        source = 'none'
        if len(live)==2:
            if arm in ('full','irrelevant','linear','linear_only') or arm.startswith('drop'):
                proposal = fit(hist[-2:] if arm.startswith('linear') else hist,k)
                if proposal:
                    x,rule = proposal
                    attempts.append(('fit',x))
            if arm not in ('linear_only','fresh','disabled'):
                attempts.extend(('old',x) for _,x in reversed(hist))
            for i,(how,x) in enumerate(attempts):
                if all(a in ports for a in x) and predict(f,k,x)!=predict(f,0,x):
                    source,witness = how,x
                    attempts = attempts[:i+1]
                    break
            if witness is None and arm!='replay':
                witness,work = search(f,k,ports,budget)
                source = 'search' if witness else 'none'
        generated = clock()
        if witness is not None:
            y = observe(witness)
            live = [c for c in live if predict(f,c,witness)==y]
        decision = clock()
        if not live:
            status = 'inadequate'
        elif len(live)==1:
            status = 'conditional'
        elif arm=='replay':
            status = 'ambiguous'
        else:
            status = 'budget' if work==budget else 'language'
        for c in live:
            assert all(predict(f,c,x)==y for x,y in evidence)
        checked = clock()
        pred = [predict(f,live[0],x) for x in audit] if len(live)==1 else []
        executed = clock()
        if witness and len(live)==1 and arm not in ('fresh','disabled'):
            memory.setdefault(f,[]).append((k,witness))
        blob = pickle.dumps(memory)
        assert len(blob)<=2**20
        memory = pickle.loads(blob)
        rows.append(dict(f=f,k=k,ports=alphabet,history=len(hist),attempts=attempts,
                         source=source,rule=rule,work=work,evidence=evidence,live=live,
                         status=status,pred=pred,query=query,generate=generated-tick,
                         verify=checked-decision,execute=executed-checked,
                         upkeep=clock()-executed,size=len(blob),ns=clock()-t))
    return rows,clock()-start
