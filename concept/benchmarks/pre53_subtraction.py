"""Exploratory pre-53 architectural controls. Run with python3 -m concept.benchmarks.pre53_subtraction."""
from dataclasses import replace
from fractions import Fraction
import json
from statistics import median
from time import perf_counter_ns

from concept.benchmarks.autoresearch_cycle52 import build_master_intelligence
from concept.benchmarks.autoresearch_cycle50 import _samples_1d
from concept.benchmarks.autoresearch_cycle51 import _goal_select
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
from concept.tokens.extraction import merge_specialist
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.requirements import BehavioralPostingIndex
from concept.tokens.unified_scheduler import UnifiedScheduler


def conflict():
    x = E("VAR", ("x",))
    master, specialist = (ConsolidatingLearner(incremental=True) for _ in range(2))
    rows = _samples_1d(lambda v:v*v)
    tid = specialist.promote("square", E("MUL",(x,x)), ("x",), rows[5:])
    parent = specialist.promote("parent", E("ADD",(E("CALL",(tid,x)),1)), ("x",),
                                _samples_1d(lambda v:v*v+1)[5:])
    master.promote("square", E("MUL",(x,x)), ("x",), rows[5:])
    # Simulate an incompatible incoming namespace revision with the same ID.
    tok = master.graph.lib.tokens[tid]
    master.graph.lib.tokens[tid] = replace(tok, template=E("ADD",(P("x","number"),P("x","number"))), dependencies=("prim:math.add",))
    merged, info = merge_specialist(master, specialist)
    vals = []
    for env,y in _samples_1d(lambda v:v*v+1)[5:]:
        got = eval_math_expr(E("CALL",(parent,x)),env,merged.graph.lib) if parent in merged.graph.lib.tokens else None
        vals.append(dict(x=str(env["x"]), expected=str(y), actual=str(got)))
    # A conservative transaction preflight rejects incompatible shared IDs.
    shared = master.graph.lib.tokens.keys() & specialist.graph.lib.tokens.keys()
    incompatible = [t for t in sorted(shared)
                    if master.graph.lib.tokens[t].template != specialist.graph.lib.tokens[t].template
                    or master.graph.lib.tokens[t].param_names != specialist.graph.lib.tokens[t].param_names
                    or master.graph.domains.get(t) != specialist.graph.domains.get(t)]
    return dict(preflight_rejects=bool(incompatible), incompatible=incompatible,
                committed=info["committed"], conflicts=info.get("conflicts_preserved"),
                parent_imported=parent in merged.graph.lib.tokens, values=vals,
                preserved=all(v["actual"] == v["expected"] for v in vals))


def evidence_and_storage():
    from concept.tokens.requirements import OrgStrategyStore
    from concept.tokens.canonical_storage import split, join, sizes
    from concept.tokens.recursive_library import RecursiveLibrary
    lr, _ = build_master_intelligence()
    active, archive = split(lr.graph)
    restored = join(active, archive)
    store = OrgStrategyStore()
    anchor = E("MUL",(E("VAR",("x",)),E("VAR",("x",))))
    observation = dict(kind="residual_join_req", domain="number", arity=1,
                       context_tag="probe", anchor=anchor.to_dict(), op="SUB", side=0)
    # The same verified observation is submitted twice, with no episode identity.
    for _ in range(2):
        strategy = store.commit_observation(observation, verified=True)
    return dict(storage=sizes(lr.graph), graph_roundtrip=restored == lr.graph.payload(),
                repeated_observation_support=strategy.support_count,
                repeated_observation_status=strategy.epistemic_status,
                unique_observations=1)


def tournament():
    x = E("VAR", ("x",))
    lr = ConsolidatingLearner(incremental=True)
    for k in range(41, 73):
        rows = _samples_1d(lambda v:Fraction(1,v+k))
        lr.promote(str(k), E("DIV",(1,E("ADD",(x,k)))), ("x",),rows[5:])
    g = lr.graph
    pi = HierarchicalPropertyIndex(g.lib,g.domains)
    bp = BehavioralPostingIndex(coords=(-3,-1,1))
    bp.build(g.lib,g.domains)
    tasks = [lambda v,k:v*v-Fraction(1,v+k),lambda v,k:v*v+Fraction(1,v+k),
             lambda v,k:v*v+v,lambda v,k:Fraction(1,v+k)]
    results = {}
    for mode in ("all","requirements","direct","full"):
        runs = []
        for trial in range(4):
            start = perf_counter_ns()
            records = []
            for fn in tasks:
                for k in (41,72):
                    rows = _samples_1d(lambda v:fn(v,k),xs=(-3,-1,1,3,7,9,13))
                    w = Work(400,100000)
                    active = mode != "all"
                    sc = UnifiedScheduler(g.lib,g.domains,recent_reserve=0,
                        diversity_activation=True,residual_join=True,memoize_calls=True,
                        goal_directed_complement=True,property_index=pi,
                        posting_index=bp if active else None,
                        direct_probe=mode in ("direct","full"),
                        req_driven_retrieval=active,dedupe_inverse=active,
                        org_store=lr.org_store if mode == "full" else None)
                    off = frozenset(set(pi.by_arity[1]) - set(_goal_select(pi,rows[:5]))) if active else frozenset()
                    expr, metrics = sc.solve(rows[:5],("x",),work=w,deactivated=off,
                                             resumable_activation=active)
                    ok = expr is not None and all(eval_math_expr(expr,e,g.lib)==y for e,y in rows[5:])
                    records.append(dict(ok=ok,ops=w.spent(),evals=w.evaluated,calls=w.calls))
            elapsed = perf_counter_ns()-start
            runs.append(dict(ns=elapsed,records=records))
        results[mode] = dict(verified=sum(r["ok"] for r in runs[-1]["records"]),
                             ops=sum(r["ops"] for r in runs[-1]["records"]),
                             median_ns=median(r["ns"] for r in runs[1:]), runs=runs[1:])
    return results


if __name__ == "__main__":
    print(json.dumps(dict(conflict=conflict(), evidence=evidence_and_storage(), subtraction=tournament()),indent=2))
