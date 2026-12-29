"""Exploratory harness for shared necessary conditions, outside production."""
from itertools import product
import json
from random import Random
from statistics import median
from time import perf_counter_ns as now

from . import autoresearch_cycle66 as c
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.recursive_library import encode, decode
from concept.tokens.relations import (canon_rel_expr as canon, eval_rel_expr,
                                      _eval_rel, build_prereq_index, subst_rel)


R, ID, TOP, EMPTY = c._enumerate_generic_terms(max_size=1)


def library():
    def comp(a,b):
        return E("COMP",(a,b))
    inv = E("CONV",(R,))
    pairs = [(R,EMPTY), (R,ID), (comp(comp(R,TOP),R),R), (comp(TOP,R),R),
             (comp(R,TOP),R), (inv,R), (comp(inv,R),ID)]
    learner = c.ConsolidatingLearner(incremental=True)
    learner.resolve({})
    for i,pair in enumerate(pairs):
        t = str(i)
        learner.graph.lib.register(c.CognitiveToken(t,E("SUBSET",pair),("R",),
            provenance="audit fixture",epistemic_status="validated",validation_count=2))
        learner.graph.domains[t] = "relation"
        learner.dep_ledger.register(t)
    return learner


def graphs():
    pairs = list(product(range(3),repeat=2))
    return [{p for i,p in enumerate(pairs) if mask >> i & 1} for mask in range(512)]


def discover(premises):
    terms = c._enumerate_generic_terms(max_size=5)
    goals = {canon(E("SUBSET",(a,b))) for a,b in product(terms,(R,ID,EMPTY))}
    samples = graphs()
    def positives(expr):
        return {i for i,e in enumerate(samples) if eval_rel_expr(expr,{"R":e},set(range(3)))}
    masks = {p: positives(p) for p in premises}
    alternatives = []
    attempts = 0
    for goal in sorted(goals-set(premises),key=lambda x:x.pretty()):
        passed = positives(goal)
        if len(passed) in (0,len(samples)):
            continue
        eligible = [p for p in premises if masks[p] <= passed]
        if len(eligible)<2:
            continue
        proofs = []
        for p in eligible:
            attempts += 1
            pf = c.derive_implication_proof(p,goal)
            if pf and c.verify_proof(p,goal,pf)[0]:
                proofs.append([encode(p),[(s.rule,encode(s.conclusion),s.refs) for s in pf]])
        if len(proofs)>=2:
            alternatives.append((len(proofs)*(len(samples)-len(passed)), -c._ast_size(goal),
                                 goal.pretty(),goal,proofs))
    score,_,_,goal,proofs = max(alternatives,key=lambda x:x[:3])
    return dict(goal=encode(goal), proofs=proofs),dict(candidates=len(goals),attempts=attempts,
        groups=[dict(goal=x[2], score=x[0], size=len(x[-1])) for x in alternatives])


def restore_rules(premises,raw):
    rec = json.loads(raw)
    goal = decode(rec["goal"])
    covered = set()
    for p,steps in rec["proofs"]:
        pred = decode(p)
        pf = [c.ProofStep(op,decode(concl),tuple(refs)) for op,concl,refs in steps]
        if pred in premises and c.verify_proof(pred,goal,pf)[0]:
            covered.add(pred)
    return goal, frozenset(i for i,p in enumerate(premises) if p in covered)


def compile_rows(preds):
    # Compile a relation into a function returning a bit mask of destinations
    # for source i. Only fetch rows needed before the first counterexample.
    compiled = {}
    def row(expr):
        if expr in compiled:
            return compiled[expr]
        if expr.op == "REL":
            f = lambda g,i:g[0][i]
        elif expr.op == "ID":
            f = lambda g,i:1 << i
        elif expr.op == "TOP":
            f = lambda g,i:g[2]
        elif expr.op == "EMPTY":
            f = lambda g,i:0
        elif expr.op == "CONV" and expr.args[0] == R:
            f = lambda g,i:g[1][i]
        elif expr.op == "COMP":
            a,b = map(row,expr.args)
            def f(g,i):
                todo = a(g,i)
                result = 0
                while todo:
                    bit = todo & -todo
                    result |= b(g,bit.bit_length()-1)
                    if result == g[2]:
                        break
                    todo ^= bit
                return result
        else:
            raise ValueError(expr.pretty())
        compiled[expr] = f
        return f

    def subset(pred):
        lhs, rhs = map(row,pred.args)
        if pred.args[0].op == "COMP":
            a,b = map(row,pred.args[0].args)
            def check(g):
                for i in range(len(g[0])):
                    todo = a(g,i)
                    missing = ~rhs(g,i)
                    while todo:
                        bit = todo & -todo
                        if b(g,bit.bit_length()-1) & missing:
                            return False
                        todo ^= bit
                return True
        else:
            def check(g):
                return all(not (lhs(g,i) & ~rhs(g,i)) for i in range(len(g[0])))
        return check
    return list(map(subset,preds))


def pack(edges,n):
    forward, back = [0]*n, [0]*n
    for x,y in edges:
        forward[x] |= 1 << y
        back[y] |= 1 << x
    return forward, back, (1<<n)-1


def samples(kind,n,count=256):
    rng = Random(691000+n)
    nodes = range(n)
    def draw():
        return {x for x in nodes if rng.random()<.45}
    for i in range(count):
        if kind=="rich":
            a,b = draw(),draw()
            yield [set(),{(x,x) for x in a},set(product(a,b)),set(product(nodes,b)),
                   set(product(a,nodes)),{(x,(x+1)%n) for x in nodes}][i%6]
        else:
            yield c._draw(rng,n,1/n if kind=="sparse" else .4)[1]


def native(learner):
    idx = build_prereq_index(learner.graph)
    lib = learner.graph.lib
    misses = extras = exact = 0
    for e in graphs():
        nodes = set(range(3))
        expected = {tid for tid,t in lib.tokens.items() if eval_rel_expr(t.template,{"R":e},nodes)}
        result = learner.resolve(dict(mode="select_applicable",target_var="R",target_edges=e,
                                      env={},nodes=nodes))
        got = set(result["applicable"])
        misses += len(expected-got)
        extras += len(got-expected)
        exact += got==expected
    return dict(included=idx["token_count"], exact=exact, missing=misses, extra=extras,
                guards=[p.pretty() for p in idx["common_guards"]])


def measure(lr, preds, goal, group, n, kind):
    sets = list(samples(kind,n))
    nodes = set(range(n))
    lib = lr.graph.lib
    def truth(edges):
        return tuple(i for i,p in enumerate(preds) if lib.authorized(str(i)) and
                     eval_rel_expr(p,{"R":edges},nodes))
    expected = [truth(e) for e in sets]
    fast = compile_rows(preds+[goal])
    all_ids = tuple(range(len(preds)))
    other = tuple(i for i in all_ids if i not in group)

    def run(mode,guarded):
        # All modes dispatch the same exact residual predicates, in the same order.
        result = []
        active = tuple(lib.authorized(str(i)) for i in all_ids)
        for edges in sets:
            if mode == "rows":
                g = pack(edges,n)
                ids = other if guarded and not fast[-1](g) else all_ids
                result.append(tuple(i for i in ids if active[i] and fast[i](g)))
            else:
                env, cache = {"R":edges}, {}
                ids = other if guarded and not _eval_rel(goal,env,nodes,cache,None) else all_ids
                result.append(tuple(i for i in ids if active[i] and _eval_rel(preds[i],env,nodes,cache,None)))
        return result

    arms = list(product(("rows","memo"), (False,True)))
    times = {m+str(int(g)):[] for m,g in arms}
    for rep in range(8):
        for m,g in arms[rep%4:]+arms[:rep%4]:
            start = now()
            out = run(m,g)
            times[m+str(int(g))].append((now()-start)/1e6)
            assert out == expected
    rejected = sum(not fast[-1](pack(e,n)) for e in sets)
    return dict(kind=kind,n=n,bindings=len(sets),rejected=rejected,
                hits=[sum(i in y for y in expected) for i in all_ids],times_ms=times,
                medians={k:median(v) for k,v in times.items()})


def run():
    learner = library()
    report = {"native":native(learner)}
    raw = learner.serialize()
    restored = c.ConsolidatingLearner.restore(raw)
    report["restored"] = native(restored)
    lib = restored.graph.lib
    preds = [canon(lib.tokens[str(i)].template) for i in range(len(lib.tokens))]
    assert len(set(preds)) == 7
    start = now()
    rec,info = discover(preds)
    setup = now()-start
    start = now()
    artifact = json.dumps(rec,sort_keys=True)
    write = now()-start
    start = now()
    goal,group = restore_rules(preds,artifact)
    restore = now()-start
    start = now()
    compile_rows(preds)
    baseline_build = now()-start
    start = now()
    compile_rows(preds+[goal])
    guarded_build = now()-start
    # Only the checked subset can still be skipped after losing a certificate.
    removed = json.loads(artifact)
    removed["proofs"].pop()
    _,partial = restore_rules(preds,json.dumps(removed))
    assert len(partial)==len(group)-1
    corrupted = json.loads(artifact)
    corrupted["proofs"][0][1][-1][0]="INVALID"
    _,damaged = restore_rules(preds,json.dumps(corrupted))
    assert len(damaged)==len(group)-1
    report.update(search=info,goal=goal.pretty(),premises=[p.pretty() for p in preds],
                  covered=sorted(group),missing_proof=sorted(partial),bad_proof=sorted(damaged),
                  discovery_ms=setup/1e6, encode_ms=write/1e6, recheck_ms=restore/1e6,
                  compiler_ms=[baseline_build/1e6,guarded_build/1e6],
                  archive_bytes=len(artifact), learner_bytes=len(raw))
    report["runs"] = [measure(restored,preds,goal,group,n,k)
                      for n,k in product((9,17),("sparse","dense","rich"))]
    return report,artifact,raw


if __name__ == "__main__":
    from pathlib import Path
    dest = Path("docs/prerequisites69")
    report,artifact,raw = run()
    (dest/"proofs.json").write_text(artifact)
    (dest/"learner.json").write_text(raw)
    (dest/"results.json").write_text(json.dumps(report,indent=2))
