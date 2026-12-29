"""Check transfer of synthesized implications and measure genuine collisions."""
from collections import defaultdict
from itertools import product
import json
from random import Random
from statistics import median
from time import perf_counter_ns as now

from .. import autoresearch_cycle66 as c
from concept.tokens.relations import subst_rel, eval_rel_expr, _eval_rel
from concept.tokens.anti_unify import ExprNode as E


def acquire():
    # Labels are independent oracles. No formula or property name enters synthesis.
    def transitive(e):
        return all((x,z) in e for x,y in e for u,z in e if u == y)
    labels = [lambda e: not e, lambda e: all(x == y for x,y in e),
              lambda e: all((x,v) in e for x,y in e for u,v in e),
              transitive, lambda e: all((y,x) in e for x,y in e)]
    pairs = list(product(range(3), repeat=2))
    graphs = [(set(range(3)), {p for j,p in enumerate(pairs) if i >> j & 1})
              for i in range(512)]
    props = []
    for oracle in labels:
        groups = [[g for g in graphs if oracle(g[1]) == y] for y in (True, False)]
        pred, _, _ = c.synthesize_property_generic(*groups)
        assert pred
        props.append(pred)
    links = []
    for p,q in product(props, repeat=2):
        if p == q:
            continue
        proof = c.derive_implication_proof(p,q)
        if proof and c.verify_proof(p,q,proof)[0]:
            links.append((p,q))
    return props, links


def requirements(goal, links):
    found = {goal}
    while True:
        more = {p for p,q in links if q in found} - found
        if not more:
            return found - {goal}
        found |= more


def path(word):
    terms = [E("REL", (x,)) for x in word]
    expr = terms[0]
    for t in terms[1:]:
        expr = E("COMP", (expr,t))
    return expr


def necessary(pred):
    # Generic intersection elimination, supplied by the experiment.
    left, right = pred.args
    if right.op == "INTER":
        return set().union(*(necessary(E("SUBSET", (left,t))) for t in right.args))
    return {pred}


def group_check(lib, ids, goal, links):
    start = now()
    common = requirements(goal, links)
    for tid in ids:
        common &= necessary(lib.tokens[tid].template)
    setup = (now()-start)/1e6
    rows = []
    for x in ({(0,1)}, {(0,0)}, set()):
        nodes = set(range(6))
        env = dict.fromkeys("abcd", {(0,0)})
        env["R"] = x
        before = now()
        rejected = any(not eval_rel_expr(p,env,nodes) for p in common)
        check = (now()-before)/1e6
        before = now()
        count = sum(eval_rel_expr(lib.tokens[t].template,env,nodes) for t in ids)
        scan = (now()-before)/1e6
        assert not rejected or not count
        rows.append(dict(edges=sorted(x), rejected=rejected, applicable=count,
                         predicate_ms=check, full_scan_ms=scan))
    return dict(common=sorted(p.pretty() for p in common), build_ms=setup, probes=rows)


def run():
    start = now()
    props, links = acquire()
    empty, core, rect, goal, sym = props
    # Remove the direct edge to isolate actual chaining.
    chain = [(p,q) for p,q in links if (p,q) != (empty,goal)]
    ablations = {}
    for mode, edges in [("all",links), ("no_direct",chain),
                        ("no_bridge",[(p,q) for p,q in chain if core not in (p,q)]),
                        ("no_symmetry",[(p,q) for p,q in chain if sym not in (p,q)]),
                        ("none",[])]:
        ablations[mode] = sorted(x.pretty() for x in requirements(goal,edges))
    learned = requirements(goal, chain)
    fit = now() - start
    assert empty in learned and core in learned
    data = dict(fit_ms=fit/1e6, formulas=[p.pretty() for p in props],
                edges=[(p.pretty(),q.pretty()) for p,q in links], ablations=ablations)
    words = list(product("abcd", repeat=6))
    Random(66677).shuffle(words)
    results = []
    for same in (False,True):
        passed = 0
        lr = c.ConsolidatingLearner(incremental=True)
        lr.resolve({})
        lib = lr.graph.lib
        op_index, exact = defaultdict(list), defaultdict(list)
        consequences = {}
        start = now()
        for i,w in enumerate(words):
            t = path(w)
            if same:
                # X subset (ID intersect t) entails X subset ID by intersection elimination.
                pred = E("SUBSET", (core.args[0], E("INTER", (core.args[1], t))))
                conclusion = goal
            else:
                pred = subst_rel(core, "R", t)
                conclusion = subst_rel(goal, "R", t)
            tid = str(i)
            names = tuple(sorted(set(w))) + (("R",) if same else ())
            # Exercise both truth values for each concrete premise before admission.
            nodes = set(range(13))
            yes = {x:{(0,0)} for x in names}
            no = {x:set() for x in names}
            if same:
                no["R"] = {(0,0)}
            else:
                for j, x in enumerate(w+w):
                    no[x].add((j,j+1))
            assert eval_rel_expr(pred, yes, nodes) and eval_rel_expr(conclusion, yes, nodes)
            assert not eval_rel_expr(pred, no, nodes)
            if not same:
                assert not eval_rel_expr(conclusion, no, nodes)
            passed += 1
            lib.register(c.CognitiveToken(tid, pred, names, provenance="audit:proved-schema",
                                          epistemic_status="validated",validation_count=2))
            lr.graph.domains[tid] = "relation"
            lr.dep_ledger.register(tid)
            consequences[tid] = conclusion
            op_index[conclusion.args[0].op].append(tid)
            exact[conclusion].append(tid)
            if i+1 not in (64,512,4096):
                continue
            build = now()-start
            rows = []
            for k in (0,(i+1)//2,i):
                target = words[k]
                query = goal if same else subst_rel(goal, "R", path(target))
                # One unique labeled length-6 walk. In the second test it returns to 0.
                env = {x:set() for x in "abcd"}
                for j,x in enumerate(target):
                    env[x].add((j,(j+1)%6 if same else j+1))
                if same:
                    env["R"] = {(0,0)}
                nodes = set(range(6 if same else 7))
                for mode in ("operator","exact","shared"):
                    durations = []
                    for _ in range(3):
                        t0 = now()
                        ids = op_index[query.args[0].op] if mode == "operator" else exact[query]
                        memo = {} if mode == "shared" else None
                        hits = []
                        for tid in ids:
                            if consequences[tid] != query or not lib.authorized(tid):
                                continue
                            pred = lib.tokens[tid].template
                            if _eval_rel(pred,env,nodes,{} if memo is None else memo,None):
                                hits.append(tid)
                        durations.append((now()-t0)/1e6)
                    assert hits == ([str(k)] if same else [])
                    rows.append((mode,len(ids),median(durations)))
            results.append(dict(same_goal=same,validated=passed,size=i+1,build_ms=build/1e6,
                                scanned={m:n for m,n,_ in rows},
                                median_ms={m:median(v for a,_,v in rows if a==m)
                                           for m in ("operator","exact","shared")}))
            if same and i == 4095:
                data["common_guard"] = group_check(lib, exact[goal], goal, chain)
                data["removed_guard"] = group_check(lib, exact[goal], goal, [])
            start = now()-build
    data["collisions"] = results
    # Evaluate all learned alternatives on unseen graphs, compare with exact semantic oracle.
    rng = Random(66678)
    counts = defaultdict(int)
    for n in (4,7,12):
        for i in range(100):
            nodes, e = c._draw(rng,n,rng.random())
            if i % 4 == 0:
                e = {(x,x) for x in nodes if rng.random() < .6}
            elif i % 4 == 1:
                e = set()
            elif i % 4 == 2:
                e = set(product(range(n//2),range(n//2,n)))
            applies = lambda p: eval_rel_expr(p, {"R":e}, nodes)
            found = any(applies(p) for p in learned)
            counts["certified"] += found
            counts["empty"] += applies(empty)
            counts["goal_true"] += applies(goal)
            counts["missed_rectangle"] += applies(rect) and not found
            counts["wrong"] += found and not applies(goal)
    data["transfer"] = dict(counts)
    # Diagnostic only, supplied reassociation of the synthesized left-associated term.
    (a,b), d = rect.args[0].args[0].args, rect.args[0].args[1]
    alt = E("SUBSET", (E("COMP", (a,E("COMP",(b,d)))), rect.args[1]))
    data["reassociated"] = {}
    for p in (rect,alt):
        pf = c.derive_implication_proof(p,goal)
        data["reassociated"][p.pretty()] = bool(pf and c.verify_proof(p,goal,pf)[0])
    return data


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
