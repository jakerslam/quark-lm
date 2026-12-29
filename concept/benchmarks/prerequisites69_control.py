"""Fresh-process proof reload and a deliberately strong conventional baseline."""
import json
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns as now

from . import prerequisites69 as b

ROOT = Path("docs/prerequisites69")


def indexed(edges,n,plans,active):
    rows,cols,full = g = b.pack(edges,n)
    # Both arms have identical hand-optimized implementations of the seven
    # input predicates. Only the guarded arm runs an additional compiled test.
    blocked = plans[1] if plans and not plans[0](g) else ()
    found = []
    if 0 not in blocked and active[0] and not edges:
        found.append(0)
    if 1 not in blocked and active[1] and all(x==y for x,y in edges):
        found.append(1)
    if any(i not in blocked and active[i] for i in (2,3,4)):
        patterns = set(rows)
        if 3 not in blocked and active[3] and len(patterns)==1:
            found.append(3)
        patterns.discard(0)
        if 2 not in blocked and active[2] and len(patterns)<=1:
            found.append(2)
        if 4 not in blocked and active[4] and not patterns-{full}:
            found.append(4)
    if 5 not in blocked and active[5] and rows==cols:
        found.append(5)
    if 6 not in blocked and active[6] and all(x.bit_count()<=1 for x in rows):
        found.append(6)
    return tuple(sorted(found))


def run():
    start = now()
    learner = b.c.ConsolidatingLearner.restore((ROOT/"learner.json").read_text())
    lib = learner.graph.lib
    preds = [b.canon(lib.tokens[str(i)].template) for i in range(len(lib.tokens))]
    load = now()-start
    start = now()
    raw = (ROOT/"proofs.json").read_text()
    goal,covered = b.restore_rules(preds,raw)
    plan = b.compile_rows([goal])[0],covered
    recheck = now()-start
    assert preds == [b.canon(t.template) for t in b.library().graph.lib.tokens.values()]
    def active():
        return tuple(lib.authorized(str(i)) for i in range(len(preds)))
    def truth(e,n):
        return tuple(i for i,p in enumerate(preds) if lib.authorized(str(i)) and
                     b.eval_rel_expr(p,{"R":e},set(range(n))))
    # Acquired artifacts must never suppress an unproved rule.
    universe = b.graphs()
    variants = [None,plan]
    for i in range(len(covered)):
        rec = json.loads(raw)
        del rec["proofs"][i]
        remaining = b.restore_rules(preds,json.dumps(rec))[1]
        variants.append((plan[0],remaining))
    for e in universe:
        answer = truth(e,3)
        for v in variants:
            assert indexed(e,3,v,active()) == answer
    result = dict(restore_ms=load/1e6,check_ms=recheck/1e6,covered=sorted(covered),
                  exhaustive_checks=len(variants)*len(universe),runs=[])
    rng = Random(69708)
    n = 17
    for kind in ("sparse","dense","mixed","rich"):
        inputs = []
        for j in range(1024):
            a = {x for x in range(n) if rng.random()<.55}
            d = {x for x in range(n) if rng.random()<.35}
            shape = [set(),{(x,x) for x in a},set(b.product(a,d)),set(b.product(range(n),d)),
                     set(b.product(a,range(n))),{(x,(x+1)%n) for x in range(n)}][rng.randrange(6)]
            if kind=="rich" or (kind=="mixed" and rng.random()<.5):
                e = shape
            else:
                e = b.c._draw(rng,n,.4 if kind=="dense" else 1/n)[1]
            inputs.append(e)
        answers = [truth(e,n) for e in inputs]
        times = {"index":[],"proof":[]}
        arms = [("index",None),("proof",plan)]
        for rep in range(12):
            for key,p in arms[::1 if rep%2 else -1]:
                t = now()
                authorized = active()
                actual = [indexed(e,n,p,authorized) for e in inputs]
                times[key].append((now()-t)/1e6)
                assert answers == actual
        result["runs"].append(dict(kind=kind,bindings=len(inputs),times_ms=times,
            hits=sum(map(len,answers)), rejected=sum(not plan[0](b.pack(e,n)) for e in inputs),
            medians={k:median(v) for k,v in times.items()}))
    learner.dep_ledger.revise_on_contradiction("2")
    assert not lib.authorized("2")
    for e in universe:
        assert indexed(e,3,plan,active()) == truth(e,3)
    result["revocation_checks"] = len(universe)
    return result


if __name__ == "__main__":
    (ROOT/"control.json").write_text(json.dumps(run(),indent=2))
