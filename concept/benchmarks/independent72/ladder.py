"""Engineered, observation-only ladder. Only the evaluator knows the target subsets."""
from collections import Counter, deque
from functools import reduce, lru_cache
from itertools import combinations, product
from operator import and_
from pathlib import Path
from random import Random
from time import process_time_ns as now
from unittest.mock import patch
import json
from .. import autoresearch_cycle72 as c
from concept.tokens import relations as r
from concept.tokens.recursive_library import decode

ROOT = Path("docs/independent72")
E = c.E
R = E("REL",("R",))
ARMS = ["direct","memo","graph","native","recent","shallow","no1","no2","no3"]


def atom(word):
    expr = None
    for symbol in reversed(word):
        x = R if symbol=="a" else E("CONV",(R,))
        expr = E("COMP",(x,expr)) if expr else x
    return expr


def rule(atoms):
    return r.canon_rel_expr(E("SUBSET",(R,reduce(lambda x,y:E("INTER",(x,y)),atoms))))


def draw(rng,n):
    ns = set(range(n))
    p = rng.random()
    return ns,{e for e in product(range(n),repeat=2) if rng.random()<p}


def matches(word,es):
    # Independent left fold for labels.
    cur = None
    for ch in word:
        edge = es if ch=="a" else c._conv(es)
        cur = edge if cur is None else c._join(cur,edge)
    return es <= cur


def fixtures():
    rng = Random(7293)
    graphs = c._all_3node_graphs()+[draw(rng,n) for n in [4,5,6] for _ in range(400)]
    pool = {}
    for k in range(2,6):
        for w in product("ab",repeat=k):
            m = sum(1<<i for i,(_,es) in enumerate(graphs) if matches(w,es))
            if m.bit_count()<len(graphs):
                pool.setdefault(m,"".join(w))
    used = set()
    for case in range(3):
        for _ in range(50000):
            s = rng.sample([m for m in pool if m not in used],5)
            m = reduce(and_,s)
            if all(reduce(and_,s[:i]+s[i+1:])!=m for i in range(5)):
                break
        else:
            raise RuntimeError("no independent family")
        used.update(s)
        s.sort(key=lambda x:atom(pool[x]).pretty(),reverse=True)
        local = Random(72950+case)
        decoys = local.sample([x for x in pool if x&m!=m and x not in used],3)
        vocab = s+decoys
        local.shuffle(vocab)
        ids = set(local.sample(range(len(graphs)),48))
        for k in range(2,6):
            target = reduce(and_,s[:k])
            for j,x in enumerate(vocab):
                missing = (reduce(and_,[y for y in s[:k] if y!=x]) & ~x)
                assert missing
                ids.add((missing & -missing).bit_length()-1)
        ids = sorted(ids)
        checks = [draw(local,n) for n in (7,8) for _ in range(32)]
        execution = [draw(local,9) for _ in range(24)]
        batches = []
        for k in range(2,6):
            labels = [bool(reduce(and_,s[:k])>>i&1) for i in ids]
            held = [(ns,e,all(matches(pool[x],e) for x in s[:k])) for ns,e in checks]
            batches.append((labels,held))
        yield [pool[x] for x in vocab],[graphs[i] for i in ids],batches,execution


def projection(p,g):
    """Conventional path search over SUBSET and INTER, producing checkable steps."""
    todo = deque([(p.args[1],[r.ProofStep("PREMISE",p)])])
    seen = set()
    while todo:
        x,steps = todo.popleft()
        if steps[-1].conclusion==g:
            return steps
        if x in seen or x.op!="INTER":
            continue
        seen.add(x)
        for side,y in zip("LR",x.args):
            edge = r.ProofStep("INTER_LE_"+side,E("SUBSET",(x,y)))
            hop = r.ProofStep("TRANS",E("SUBSET",(p.args[0],y)),(len(steps)-1,len(steps)))
            todo.append((y,steps+[edge,hop]))


class Implications:
    """BFS on predicate implications. Expand one projection at a time.
    Reuse earlier proved routes as edges. Every result must still be a valid proof.
    """
    def __init__(self,counts):
        self.counts = counts
        self.edges = {}

    def prove(self,p,g):
        todo = deque([(p,[r.ProofStep("PREMISE",p)])])
        seen = {p}
        while todo:
            node,path = todo.popleft()
            self.counts["expanded"] += 1
            if node == g:
                self.edges[p][g] = path
                return path
            if node not in self.edges:
                edges = self.edges[node] = {}
                x = node.args[1]
                if x.op=="INTER":
                    for y in x.args:
                        dst = E("SUBSET",(node.args[0],y))
                        pf = projection(node,dst)
                        assert r.verify_proof(node,dst,pf)[0]
                        edges[dst] = pf
            for dst,proof in self.edges[node].items():
                if dst in seen:
                    continue
                seen.add(dst)
                if len(proof)>3:
                    self.counts["shortcut"] += 1
                joined = proof if node==p else r.compose_implication_proof(p,node,dst,path,proof)
                assert joined
                todo.append((dst,joined))


def run(case,arm):
    words,graphs,batches,execution = case
    start = now()
    lr = c.ConsolidatingLearner(incremental=True)
    lr.resolve({})
    atoms = list(map(atom,words))
    goals = [rule([x]) for x in atoms]
    sigs = [tuple(r.eval_rel_expr(g,{"R":e},ns) for ns,e in graphs) for g in goals]
    init = now()-start
    counts = Counter()
    original,splice = r.derive_implication_proof,r.compose_implication_proof
    graph = Implications(counts) if arm=="traversal" else None
    composed = set()
    def primitive(p,g):
        counts["search"] += 1
        if graph:
            pf = graph.prove(p,g)
        else:
            pf = projection(p,g) if arm=="graph" else original(p,g)
        counts["failed"] += int(not pf)
        return pf
    search = primitive if arm=="direct" else lru_cache(None)(primitive)
    def query(p,g):
        counts["requests"] += 1
        return search(p,g)
    premises = []
    def combine(p,mid,g,a,b):
        counts["splice_calls"] += 1
        ban = int(arm[-1]) if arm.startswith("no") else 0
        removed = 0 < ban <= len(premises) and mid == premises[ban-1]
        if removed or (arm=="shallow" and (mid,g) in composed):
            counts["blocked"] += 1
            return None
        pf = splice(p,mid,g,a,b)
        if pf:
            composed.add((p,g))
        return pf
    waves = []
    for i,(labels,held) in enumerate(batches,1):
        tid = str(i)
        t0 = now()
        chosen = next(ix for k in range(1,9) for ix in combinations(range(8),k)
                      if all(all(sigs[j][t] for j in ix)==y for t,y in enumerate(labels)))
        p = rule([atoms[j] for j in chosen])
        assert all(r.eval_rel_expr(p,{"R":e},ns)==y for ns,e,y in held)
        lr.graph.validate_tree(p,"relation",{"R"})
        lr.graph.lib.register(c.CognitiveToken(tid,p,("R",),"observations",
            epistemic_status="validated",validation_count=len(held)))
        lr.graph.domains[tid]="relation"
        lr.dep_ledger.register(tid,"valid")
        premises.append(p)
        t1 = now()
        prior = len(lr.dep_ledger.proof_certs)
        reverse = arm not in ("native","memo","graph","direct","traversal")
        if reverse:
            lr.dep_ledger.proof_certs.reverse()
        with (patch.object(r,"derive_implication_proof",query),
              patch.object(r,"compose_implication_proof",combine)):
            z = lr.resolve(dict(mode="discover_prerequisites",candidate_goals=goals,
                counterexample_graphs=graphs,min_group_size=1,
                use_retained_composition=arm not in ("direct","memo","graph","traversal")))
        if reverse:
            certs = lr.dep_ledger.proof_certs
            certs[:prior] = reversed(certs[:prior])
        t2 = now()
        lr = c.ConsolidatingLearner.restore(lr.serialize())
        t3 = now()
        answers = [lr.resolve(dict(target_var="R",target_edges=e,nodes=ns,env={}))["applicable"]
                   for ns,e in execution]
        t4 = now()
        certs = lr.dep_ledger.proof_certs
        pairs = sorted((d["premise_id"],goals.index(decode(d["goal"]))) for d in certs)
        assert len(pairs)==sum(range(2,i+2)) and all(d["status"]=="verified" for d in certs)
        waves.append(dict(tid=tid,chosen=chosen,links=z["composition_links"],pairs=pairs,
                          answers=answers,stages_ms=[(t1-t0)/1e6,(t2-t1)/1e6,(t3-t2)/1e6,(t4-t3)/1e6],
                          total_ms=(t4-start)/1e6,counts=dict(counts)))
    return dict(init_ms=init/1e6,waves=waves,arm=arm)


def main():
    for i,case in enumerate(fixtures()):
        words,_,_,execution = case
        ref = None
        for rep in range(3):
            j = (rep*3+i)%len(ARMS)
            for arm in ARMS[j:]+ARMS[:j]:
                row = run(case,arm)
                output = []
                history = {}
                for wave in row["waves"]:
                    t = wave["tid"]
                    history[t] = wave["chosen"]
                    truth = [[key for key,ix in history.items() if all(matches(words[k],es) for k in ix)]
                             for _,es in execution]
                    assert wave.pop("answers")==truth
                    output.append((wave["chosen"],wave["pairs"]))
                if ref is None:
                    ref = output
                assert output==ref
                print(json.dumps(dict(case=i,rep=rep,words=words,**row)),flush=True)


if __name__=="__main__":
    main()
