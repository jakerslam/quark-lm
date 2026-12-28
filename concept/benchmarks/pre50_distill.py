"""Exploratory extraction probe. python3 -m concept.benchmarks.pre50_distill"""
from collections import defaultdict
import json
from random import Random
from time import perf_counter_ns as clock

from concept.benchmarks.autoresearch_cycle49 import (
    _solve_and_eval, _samples_1d, ConsolidatingLearner, eval_math_expr,
)


def blank():
    return ConsolidatingLearner(incremental=True)


def run():
    start = clock()
    parents = {}
    for i, fn in enumerate((lambda x: x*x+2*x, lambda x: x*x-2*x,
                            lambda x: (x+1)**2, lambda x: x*x-1)):
        rows = _samples_1d(fn)
        r = _solve_and_eval(blank(), rows[:5], rows[5:])
        assert r["ok"]
        parents[f"p{i}"] = r["expr"], rows[5:]
    learned = clock()
    evidence = defaultdict(dict)

    def visit(node, rows, parent):
        if node.op in ("VAR", "CONST"):
            return
        if node is not parents[parent][0]:
            evidence[node.pretty()][parent] = node, rows
        if node.op not in ("ADD", "SUB"):
            return
        for i, child in enumerate(node.args):
            residuals = []
            for env, y in rows:
                other = eval_math_expr(node.args[1-i], env, None)
                target = y-other if node.op == "ADD" else (other-y if i else y+other)
                if eval_math_expr(child, env, None) != target:
                    raise ValueError("inconsistent residual")
                residuals.append((env, target))
            visit(child, residuals, parent)

    for name, (expr, held) in parents.items():
        visit(expr, held, name)
    parts = {}
    sources = {}
    for key, support in sorted(evidence.items()):
        if len(support) >= 2:
            name = f"m{len(parts)}"
            parts[name] = next(iter(support.values()))
            sources[name] = list(support)
    extracted = clock()
    tasks = dict(quartic=lambda x: x**4, cubic=lambda x: x**3,
                 double_square=lambda x: 2*x*x, double_cube=lambda x: 2*x**3,
                 shifted_cube=lambda x: x**3+x, sum_powers=lambda x: x**4+x*x,
                 linear=lambda x: 3*x+1, rational=lambda x: 1/(x+2))
    out = dict(parents={n:e.pretty() for n,(e,_) in parents.items()},
               parts={n:e.pretty() for n,(e,_) in parts.items()}, sources=sources,
               acquisition_ns=learned-start, mining_ns=extracted-learned, arms={})
    variants = dict(empty={}, full=parents, parts=parts, both=parents | parts)
    for name in parts:
        variants["drop_"+name] = {k:v for k,v in parts.items() if k != name}
    # Exploratory follow-up. Choose among subsets without consulting test scores.
    t = clock()
    scores = {}
    for label, library in variants.items():
        if label in ("both", "full"):
            continue
        lr = blank()
        for n,(e,held) in library.items():
            lr.promote(n,e,("x",),held)
        probes = []
        for fn in (lambda x:x*x+x, lambda x:x*x+1, lambda x:x*x-x):
            rows = _samples_1d(fn, (-5,-3,1,3,6,11,15))
            r = _solve_and_eval(lr, rows[:5], rows[5:])
            probes.append([r["ok"],r["ops"]])
        scores[label] = probes
    out["chosen"] = min(scores, key=lambda k: (sum(not ok for ok,_ in scores[k]),
                                               sum(cost for _,cost in scores[k])))
    out["calibration"] = scores
    out["selection_ns"] = clock()-t
    rng = Random(50)
    for trial in range(4):
        order = list(variants)
        rng.shuffle(order)
        for label in order:
            t = clock()
            lr = blank()
            ids = {n:lr.promote(n,e,("x",),held) for n,(e,held) in variants[label].items()}
            assert all(ids.values())
            size = len(lr.serialize().encode())
            build = clock()-t
            arm = out["arms"].setdefault(label, dict(ids=ids, bytes=size, build_ns=[], tasks={}))
            arm["build_ns"].append(build)
            for name, fn in tasks.items():
                rows = _samples_1d(fn, (-4,-1,2,3,5,7,9,12))
                t = clock()
                r = _solve_and_eval(lr, rows[:5], rows[5:])
                elapsed = clock()-t
                record = arm["tasks"].setdefault(name, dict(ns=[], **{
                    k:r[k] for k in ("program","ok","ops","evals","calls","retrieved")}))
                assert r["program"] == record["program"]
                record["ns"].append(elapsed)
            t = clock()
            rows = _samples_1d(tasks["shifted_cube"], (-4,-1,2,3,5,7,9,12))
            r = _solve_and_eval(lr, rows[:5], rows[5:])
            tid = lr.promote("new",r["expr"],("x",),rows[5:]) if r["ok"] else None
            next_rows = _samples_1d(lambda x:(x**3+x)**2, (-6,-3,1,4,7,10,13,16))
            follow = _solve_and_eval(lr,next_rows[:5],next_rows[5:])
            elapsed = clock()-t
            arm.setdefault("chain",dict(promoted=tid, used=tid in follow["calls"],
                ok=follow["ok"], ops=r["ops"]+follow["ops"], program=follow["program"],
                ns=[]))["ns"].append(elapsed)
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
