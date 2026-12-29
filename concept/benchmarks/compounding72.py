"""Cold, paired curricula using Concept's property synthesizer and production resolver."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
from random import Random
from time import process_time_ns as cpu
from unittest.mock import patch

from . import autoresearch_cycle72 as base
from concept.tokens import relations as r
from concept.tokens.recursive_library import decode

ROOT = Path("docs/compounding72")


def corpus():
    graphs = base._all_3node_graphs()
    def signature(p):
        return sum(1 << i for i,(n,e) in enumerate(graphs)
                   if r.eval_rel_expr(p, {"R":e}, n))
    old = {signature(p) for _,p in base._seven_predicates()}
    x = base.E("REL",("R",))
    old.add(signature(base.E("SUBSET",(base.E("COMP",(x,x)),x))))
    pool = {}
    for p in r._enumerate_candidate_goals(max_size=7):
        bits = signature(p)
        if 0 < bits.bit_count() < len(graphs) and bits not in old:
            pool.setdefault(bits,p)
    keys = list(pool)
    Random(72831).shuffle(keys)
    curricula = {str(i//6): sorted(keys[i:i+6],key=int.bit_count,reverse=True)
                 for i in range(0,36,6)}
    @lru_cache(None)
    def chain(k):
        return [k]+max((chain(j) for j in keys if k != j and k&j == j),
                       key=len,default=[])
    ladder = max(map(chain,keys),key=len)
    ladder.insert(1,next(k for k in keys if k not in ladder))
    curricula["nested"] = ladder
    rng = Random(72832)
    def extra(n):
        ns = set(range(n))
        a,b = [{i for i in ns if rng.random()<.5} for _ in range(2)]
        p = rng.choice([.08,.18,.4,.8])
        es = {(x,y) for x in ns for y in ns if rng.random()<p}
        return ns, rng.choice([es,es,es,es | {(y,x) for x,y in es},
                               {(x,x) for x in a},{(x,y) for x in a for y in b}])
    def unique(ns,count):
        out = {}
        while len(out)<count:
            n,e = extra(rng.choice(ns))
            out[len(n),frozenset(e)] = n,e
        return list(out.values())
    valid,audit = unique([4,5],96),unique([6,7,8],192)
    def labels(p,gs):
        return [(n,e,r.eval_rel_expr(p,{"R":e},n)) for n,e in gs]
    def episode(k):
        pos,neg = [[g for i,g in enumerate(graphs) if bool(k>>i&1)==y] for y in (True,False)]
        return pos,neg,labels(pool[k],valid)
    return graphs,{name:[episode(k) for k in ks] for name,ks in curricula.items()}, {
        name:[labels(pool[k],audit) for k in ks] for name,ks in curricula.items()}


def acquire(lr,tid,episode):
    pos,neg,held = episode
    p,exams,_ = base.synthesize_property_generic(pos,neg,max_size=7)
    ok = p is not None and all(r.eval_rel_expr(p,{"R":e},n)==y for n,e,y in held)
    if ok:
        lr.graph.validate_tree(p,"relation",{"R"})
        lr.graph.lib.register(base.CognitiveToken(tid,p,("R",),"synthesized",
            epistemic_status="validated",validation_count=len(held)))
        lr.graph.domains[tid] = "relation"
        lr.dep_ledger.register(tid,"valid")
    return dict(tid=tid,expr=p.pretty() if p else None,accepted=ok,exams=exams)


def run(graphs,episodes,arm,*,wide=False,challenge=False):
    start = cpu()
    lr = base.ConsolidatingLearner(incremental=True)
    lr.resolve({})
    derive = lru_cache(None)(r.derive_implication_proof)
    # Immutable observation vectors, cache local to this arm and curriculum.
    binding = {id(e):(n,e) for n,e in graphs}
    original = r.eval_rel_expr
    @lru_cache(None)
    def value(p,k):
        n,e = binding[k]
        return original(p,{"R":e},n)
    def observe(p,env,n):
        return value(p,id(env["R"]))
    composed = set()
    splice = r.compose_implication_proof
    def shallow(p,mid,g,left,right):
        if (mid,g) in composed:
            return None
        result = splice(p,mid,g,left,right)
        if result:
            composed.add((p,g))
        return result

    options = {}
    if wide:
        options = dict(candidate_goals=r._enumerate_candidate_goals(max_size=7),
                       min_group_size=1 if challenge else 2)
    waves = []
    for j in range(1,len(episodes)):
        t0 = cpu()
        new = [acquire(lr,str(k),episodes[k]) for k in range(0 if j==1 else j,j+1)]
        t1 = cpu()
        if arm in ("recent","shallow"):
            nprev = len(lr.dep_ledger.proof_certs)
            lr.dep_ledger.proof_certs.reverse()
        with (patch.object(r,"derive_implication_proof",derive),
              patch.object(r,"eval_rel_expr",observe),
              patch.object(r,"compose_implication_proof",shallow if arm=="shallow" else splice)):
            info = lr.resolve(dict(mode="discover_prerequisites",counterexample_graphs=graphs,
                                   max_goals=123 if challenge else 6,max_proof_attempts=48,**options,
                                   use_retained_composition=arm!="primitive",discovery_only_deps=True))
        t2 = cpu()
        if arm in ("recent","shallow"):
            certs = lr.dep_ledger.proof_certs
            certs[:nprev] = reversed(certs[:nprev])
        saved = lr.serialize()
        lr = base.ConsolidatingLearner.restore(saved)
        t3 = cpu()
        waves.append(dict(wave=j, new=new,links=info["composition_links"],
                          attempts=info["proof_attempts"], proved=info["verified_certs"],
                          groups=len(info["groups_formed"]), cumulative_ms=(t3-start)/1e6,
                          stages_ms=[(t1-t0)/1e6,(t2-t1)/1e6,(t3-t2)/1e6],
                          proof_searches=derive.cache_info().misses,bytes=len(saved)))
    return waves,lr


def audit(waves,lr,held):
    ledger = lr.dep_ledger
    valid = {}
    for wave in waves:
        for entry in wave["new"]:
            if not entry["accepted"]:
                continue
            tid = entry["tid"]
            expr = lr.graph.lib.tokens[tid].template
            assert lr.graph.lib.authorized(tid)
            valid[tid] = all(r.eval_rel_expr(expr,{"R":e},n)==y for n,e,y in held[int(tid)])
            entry["audit"] = valid[tid]
    certs = ledger.proof_certs
    assert len(certs)==sum(w["proved"] for w in waves)
    offset = 0
    origins = {}
    goals = Counter()
    for w in waves:
        parents = {(l["member"],l["goal"]):l["helper"] for l in w["links"]}
        w["awards"] = []
        for c in certs[offset:offset+w["proved"]]:
            tid,g = c["premise_id"],decode(c["goal"])
            p = r.canon_rel_expr(lr.graph.lib.tokens[tid].template)
            steps = [r.ProofStep(s["rule"],decode(s["conclusion"]),tuple(s["refs"])) for s in c["steps"]]
            assert c["status"]=="verified" and p!=g and r.verify_proof(p,g,steps)[0]
            key = tid,g.pretty()
            assert key not in origins
            parent = parents.get(key)
            history = origins[parent,key[1]] if parent is not None else []
            origins[key] = history+[(w["wave"],tid)]
            if valid[tid]:
                assert all(not y or r.eval_rel_expr(g,{"R":e},n) for n,e,y in held[int(tid)])
                goals[key[1]] += 1
                w["awards"].append(dict(key=key,ancestry=origins[key]))
        offset += w["proved"]
        w["multi"] = sum(x>=2 for x in goals.values())
    return waves


def main():
    graphs,sets,held = corpus()
    for rep in range(3):
        for i,(name,episodes) in enumerate(sets.items()):
            for arm in (("primitive","recursive") if (rep+i)%2==0 else ("recursive","primitive")):
                waves,lr = run(graphs,episodes,arm)
                audit(waves,lr,held[name])
                print(json.dumps(dict(name=name,arm=arm,rep=rep,waves=waves)),flush=True)


if __name__=="__main__":
    main()
