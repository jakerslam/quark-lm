"""Blind path-containment tournament. Run with PYTHONPATH set to repo root."""
import json
import random
import time
from collections import defaultdict
from itertools import combinations
from concept.tokens import relations as r
from concept.tokens.anti_unify import anti_unify, ParamVar

E, Step = r.E, r.ProofStep
now = time.process_time_ns


def sub(a, b):
    return E("SUBSET", (a, b))


def cases(seed, training):
    rng = random.Random(seed * 10 + training)
    seen = set()
    tasks = []
    for n in ([3] if training else [4, 6, 8]):
        for i in range(16 if training else 12):
            while True:
                sides = [rng.randrange(2) for _ in range(n)]
                names = rng.sample(range(10000000), 2*n+2)
                rels = [E("REL", (str(k),)) for k in names]
                pairs = []
                for j, side in enumerate(sides):
                    args = rels[2*j:2*j+2]
                    pairs.append((E("INTER", tuple(args)), args[side], str(side)))
                while len(pairs) > 1:
                    k = rng.randrange(len(pairs)-1)
                    a,b = pairs[k:k+2]
                    pairs[k:k+2] = [(E("COMP",(a[0],b[0])), E("COMP",(a[1],b[1])),
                                     "("+a[2]+b[2]+")")]
                src,dst,shape = pairs[0]
                if shape not in seen:
                    seen.add(shape)
                    break
            bad = not training and i%6 == 5
            if bad:
                # Replace a requested edge type with an independent empty relation.
                dst = r.subst_rel(dst, rels[sides[0]].args[0], rels[-1])
            p,g = sub(rels[-2],src), sub(rels[-2],dst)
            env = {x.args[0]: {(0,0)} for x in rels}
            env[rels[-1].args[0]] = set()
            assert r.eval_rel_expr(p,env,{0}) and r.eval_rel_expr(g,env,{0}) != bad
            tasks.append((p,g,bad,shape))
    rng.shuffle(tasks)
    return tasks


def slice_proof(pf, end):
    used = set()
    def visit(i):
        if i not in used:
            used.add(i)
            for j in pf[i].refs:
                visit(j)
    visit(end)
    ids = sorted(used)
    remap = {i:k for k,i in enumerate(ids)}
    return [Step(pf[i].rule,pf[i].conclusion,tuple(remap[j] for j in pf[i].refs)) for i in ids]


def compile_bank(proofs, system):
    groups = defaultdict(list)
    for pf in proofs:
        for i in range(1,len(pf)-1):
            frag = slice_proof(pf,i)
            if len(frag)<2 or any(s.rule=="PREMISE" for s in frag):
                continue
            code = tuple((s.rule,s.refs) for s in frag)
            groups[code].append(E("TRACE",tuple(s.conclusion for s in frag)))
    bank = {}
    for code, traces in groups.items():
        if system=="concept":
            forms = (anti_unify(a,b) for a,b in combinations(traces,2))
        else:
            # Alpha-normalized trace compiler. Abstract leaf symbols by first use.
            def abstract(t):
                slots = {}
                def walk(e):
                    if isinstance(e,E):
                        return E(e.op,tuple(map(walk,e.args)))
                    return slots.setdefault(e,ParamVar("slot"+str(len(slots))))
                return walk(t)
            forms = map(abstract,traces)
        for form in forms:
            key = form.args[-1]
            if set(form.variables()) <= set(key.variables()):
                bank[key] = (code,form)
    return bank


def solve(system, p, g, bank, raw=False):
    if raw:
        return r.derive_implication_proof(p,g,max_steps=160), []
    steps = [Step("PREMISE",p)]
    hits = []
    memo = {}
    def emit(rule,goal,refs=()):
        steps.append(Step(rule,goal,refs))
        return len(steps)-1
    def append(pf):
        off = len(steps)
        for s in pf:
            emit(s.rule,s.conclusion,tuple(j+off for j in s.refs))
        return len(steps)-1
    def prove(a,b):
        q = sub(a,b)
        if q in memo:
            return memo[q]
        idx = search(a,b,q)
        memo[q] = idx
        return idx
    def search(a,b,q):
        if a==b:
            return emit("REFL",q)
        for k,(pattern,(code,trace)) in enumerate(bank.items()):
            env = {}
            if r._rel_pattern_matches(pattern,q,env):
                frag = [Step(rule,c,refs) for (rule,refs),c in zip(code,trace.substitute(env).args)]
                if r.verify_proof(p,q,frag)[0]:
                    hits.append(k)
                    return append(frag)
        # Generic backward application of monotonicity, common to both adapters.
        if a.op==b.op and a.op in ("COMP","CONV"):
            ids = []
            for x,y in zip(a.args,b.args):
                j = prove(x,y)
                if j is None:
                    return None
                ids.append(j)
            return emit(a.op+"_MONO",q,tuple(ids))
        if system=="concept":
            pf = r.derive_implication_proof(p,q,max_steps=160)
            if pf:
                return append(pf)
        elif a.op=="INTER":
            for child,rule in zip(a.args,("INTER_LE_L","INTER_LE_R")):
                if child==b:
                    return emit(rule,q)
                j = prove(child,b)
                if j is not None:
                    return emit("TRANS",q,(emit(rule,sub(a,child)),j))
        return None
    j = prove(p.args[1],g.args[1])
    if j is None:
        return None, hits
    emit("TRANS",g,(0,j))
    return steps,hits


def train(system, tasks):
    start = now()
    proofs = []
    for p,g,_,_ in tasks:
        pf,_ = solve(system,p,g,{},raw=system=="concept")
        if pf:
            assert r.verify_proof(p,g,pf)[0]
            proofs.append(pf)
    bank = compile_bank(proofs,system)
    elapsed = (now()-start)/1e6
    assert elapsed <= 2000, elapsed
    return bank,elapsed,len(proofs)


def main():
    for seed in range(8701,8706):
        training = cases(seed,True)
        arms = {}
        for system in ("concept","macro"):
            bank,cost,count = train(system,training)
            print(json.dumps(dict(seed=seed,system=system,training=cost,solved=count,
                rules=[dict(pattern=k.pretty(),steps=[x[0] for x in code])
                       for k,(code,_) in bank.items()])),flush=True)
            arms[system] = (system,bank,False)
            arms[system+"-deleted"] = (system,{},False)
        arms["native"] = ("concept",{},True)
        test = cases(seed,False)
        rng = random.Random(seed)
        for cap in (2,20):
            for i,(p,g,bad,shape) in enumerate(test):
                order = list(arms)
                rng.shuffle(order)
                for arm in order:
                    system,bank,raw = arms[arm]
                    start = now()
                    pf,hits = solve(system,p,g,bank,raw)
                    valid = bool(pf and r.verify_proof(p,g,pf)[0])
                    elapsed = (now()-start)/1e6
                    assert not pf or valid
                    assert not (bad and valid)
                    print(json.dumps(dict(seed=seed,cap=cap,i=i,shape=shape,bad=bad,arm=arm,
                        ms=elapsed,verified=valid,on_time=elapsed<=cap,hits=hits,
                        steps=len(pf or []))),flush=True)


if __name__=="__main__":
    main()
