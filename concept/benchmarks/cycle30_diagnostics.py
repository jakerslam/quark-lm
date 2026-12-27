"""Cycle 30 baseline replication, mechanism ablations and bounded diagnostics."""
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import statistics
import time

from concept.benchmarks.cycle30_tasks import Task, workloads, stream, X, Y, op
from concept.benchmarks.cycle30_campaign import initial_states, solve, causal, storage
from concept.benchmarks.cycle28_cumulative import value
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.constructive_reasoner import Constructor, ConsolidatingLearner, Work
from concept.tokens.recursive_library import RecursiveLibrary, scope_math, encode, run_expression
from concept.tokens.canonical_storage import split, join, sizes
from concept.tokens.structural_transfer import Role, transfer
from concept.tokens.cognitive_inspector import CognitiveInspector

ROOT = Path(__file__).resolve().parents[2]


def baseline():
    from concept.benchmarks.cycle29_campaign import run
    old = json.loads((ROOT/"docs/concept_cycle29_tournament.json").read_text())
    new = run(lambda _: None)
    def summary(data):
        return [{"seed":s["seed"],"warm_equal":s["identical_recursive_warm_graphs"],
                 "checkpoint100":{m:{"verified":v["state"]["validated"],"level":v["state"]["max_level"],
                                     "frozen":v["frozen"]["solved"]}
                                 for m,v in s["checkpoints"]["100"].items()}}
                for s in data["seeds"]]
    expected, observed = summary(old), summary(new)
    return {"baseline":"a5ad706","expected":expected,"observed":observed,"matches":expected==observed,
            "method":"Full Cycle 29 campaign, comparing checkpoint 100 validated counts, depth and frozen accuracy."}


def storage_scaling():
    rows=[]
    for diversity in ("repeated","parameterized","mixed"):
        for volume in (10,30,100,300):
            g=RecursiveLibrary()
            naive={}
            t=time.perf_counter()
            for i in range(volume):
                k = 2 if diversity == "repeated" else i+2
                base = op("ADD", X, k)
                if diversity == "mixed" and i%3 == 1:
                    program=op("DIV",op("MUL",base,base),op("ADD",X,1))
                elif diversity == "mixed" and i%3 == 2:
                    program=op("ADD",op("MUL",base,X),op("MUL",X,X))
                else:
                    program=op("MUL",base,base)
                evidence=[({"x":x},value(program,{"x":x})) for x in (1,3,7)]
                body=scope_math(program)
                sid=f"source_{i}"
                g.add_source(sid,body,"number","synthetic_storage",evidence)
                naive[sid]={"body":encode(body),"domain":"number","provenance":"synthetic_storage",
                            "validation":encode(evidence)}
            before=sizes(g)
            events=g.factor(max_new=2)["promoted"]
            after=sizes(g)
            active,archive=split(g)
            restored=RecursiveLibrary.restore(json.dumps(join(active,archive)))
            checks=all(restored.execute(sid,{"x":11})==g.execute(sid,{"x":11}) for sid in g.sources)
            rows.append({"diversity":diversity,"volume":volume,"naive_bytes":len(
                json.dumps(naive,sort_keys=True,separators=(",",":")).encode()),
                "before":before,"after":after,"definitions":len(g.lib.tokens),"rewrites":events,
                "restored":checks,"seconds":time.perf_counter()-t})
    return rows


def logic_learning():
    p,q,r,s=(E("VAR",(n,)) for n in ("p","q","r","s"))
    base=E("AND",(E("OR",(p,q)),E("NOT",(r,))))
    first=Task("logic_initial",base,("p","q","r"),"logic")
    later=Task("logic_downstream",E("AND",(base,s)),("p","q","r","s"),"logic")
    rows=[]
    for seed in (3001,3002,3003):
        learner=ConsolidatingLearner()
        d,h=first.samples(seed)
        expr,w=learner.solve(d,first.names,"logic")
        valid=expr is not None and all(run_expression(expr,e,learner.graph.lib,"logic")==y for e,y in h)
        token=learner.promote(first.name,expr,first.names,h,"logic") if valid else None
        dd,hh=later.samples(seed+10)
        outcomes={}
        for label,excluded in (("learned",frozenset()),("ablated",frozenset([token]) if token else frozenset())):
            out,work=learner.solve(dd,later.names,"logic",excluded)
            calls=[]
            ok=out is not None and all(run_expression(out,e,learner.graph.lib,"logic",calls)==y for e,y in hh)
            outcomes[label]={"correct":ok,"expression":encode(out) if out else None,"trace":calls,
                             "work":work.snapshot()}
        rows.append({"seed":seed,"initial_valid":valid,"initial_expression":encode(expr) if expr else None,
                     "initial_work":w.snapshot(),"token":token,"outcomes":outcomes,
                     "costs":learner.costs})
    return rows


def grounded():
    learner=ConsolidatingLearner()
    demos=[({"x":x,"y":y},F(x*y)) for x,y in ((2,3),(4,5),(6,2),(3,7),(8,4),(5,9))]
    held=[({"x":x,"y":y},F(x*y)) for x,y in ((11,3),(7,12),(13,2))]
    expr,w=learner.solve(demos,("x","y"))
    token=learner.promote("unit_revenue",expr,("x","y"),held) if expr else None
    source_roles=[Role("x","amount",(0,0,0,0)),Role("y","unit_value",(0,0,0,1))]
    target_roles=[Role("volume","amount",(0,3,0,0)),Role("density","unit_value",(1,-3,0,0))]
    relation=E("MUL",(P("volume","number"),P("density","number")))
    observations=[({"volume":v,"density":F(d)},v*F(d)) for v,d in ((2,3),(5,2),(7,4))]
    if not token: return {"source_valid":False}
    result=transfer(token,learner.graph,source_roles,target_roles,relation,(1,0,0,0),observations)
    if "expression" in result: result["expression"] = encode(result["expression"])
    wrong_dimension=transfer(token,learner.graph,source_roles,target_roles,relation,(0,1,0,0),observations)
    wrong_roles=transfer(token,learner.graph,source_roles,
        [Role("volume","temperature",(0,3,0,0)),target_roles[1]],relation,(1,0,0,0),observations)
    wrong_evidence=transfer(token,learner.graph,source_roles,target_roles,relation,(1,0,0,0),
                            [(e,y+1) for e,y in observations])
    return {"source_valid":True,"source_expression":encode(expr),"source_token":token,
            "source_work":w.snapshot(),"verified_transfer":result,"wrong_dimensions":wrong_dimension,
            "wrong_roles":wrong_roles,"wrong_evidence":wrong_evidence,
            "semantic_mapping":"Role kinds, dimensions and target relation are supplied by domain adapters."}


def ablations():
    states,_=initial_states(3001)
    graph=states["D_analogy"].graph
    rows=[]
    for task in workloads()[2]:
        d,h=task.samples(3001)
        for label,forward,library in (("backward",False,False),("forward_backward",True,False),
                                      ("backward_library",False,True),("combined",True,True)):
            planner=Constructor(graph.lib if library else None,graph.domains if library else None,
                                forward=forward,analogy=library,index=states["D_analogy"].index if library else None)
            t=time.perf_counter()
            expr,w=planner.solve(d,task.names)
            correct=expr is not None and all(eval_math_expr(expr,e,graph.lib,_max_depth=64)==y for e,y in h)
            rows.append({"task":task.name,"mode":label,"correct":correct,"expression":encode(expr) if expr else None,
                         "work":w.snapshot(),"seconds":time.perf_counter()-t})
    return rows


def strategy():
    """Exploratory experience-based selection between two existing search directions."""
    def features(d,names):
        if len(names)!=1: return "multi"
        points=sorted(set((F(e[names[0]]),F(y)) for e,y in d))
        slopes={(b-a)/(v-u) for (u,a),(v,b) in zip(points,points[1:]) if u!=v}
        return "unary_linear" if len(slopes)==1 else "unary_other"
    def trial(task,seed,forward):
        d,h=task.samples(seed)
        t=time.perf_counter()
        expr,w=Constructor(forward=forward,analogy=False).solve(d,task.names)
        ok=expr is not None and all(eval_math_expr(expr,e,_max_depth=64)==y for e,y in h)
        return {"ok":ok,"cost":w.constructed+w.primitives/1000+(0 if ok else 2000),
                "seconds":time.perf_counter()-t,"work":w.snapshot()}
    observations=[]
    scores={}
    for i,t in enumerate(workloads()[1]):
        d,_=t.samples(7100+i)
        key=features(d,t.names)
        for forward in (False,True):
            out=trial(t,7100+i,forward)
            scores.setdefault((key,forward),[]).append(out["cost"])
            observations.append({"task":t.name,"context":key,"forward":forward,**out})
    policy={}
    for key in {k for k,_ in scores}:
        policy[key]=min((False,True),key=lambda f:statistics.mean(scores.get((key,f),[float("inf")])))
    tests=[]
    for seed in (3001,3002,3003):
        for i,t in enumerate(workloads()[2]):
            d,_=t.samples(seed*100+i)
            key=features(d,t.names)
            choice=policy.get(key,True)
            for label,forward in (("fixed_backward",False),("fixed_combined",True),("learned",choice)):
                tests.append({"seed":seed,"task":t.name,"mode":label,"forward":forward,**trial(t,seed*100+i,forward)})
    return {"policy":policy,"training":observations,"evaluation":tests,
            "note":"Exploratory paired strategy selection. Both training strategies are evaluated; include this cost."}


def inspector():
    states,_=initial_states(3001)
    state=states["E_learning"]
    task=workloads()[2][1]
    d,h=task.samples(3001)
    expr,w=state.solve(d,task.names)
    record=None
    timings={}
    if expr:
        ci=CognitiveInspector(state.graph)
        for detail in ("none","summary","full"):
            times=[]
            for _ in range(5):
                start=time.perf_counter()
                for j in range(40): record=ci.execute(expr,h[0][0],detail)
                times.append((time.perf_counter()-start)/40)
            timings[detail]={"median_seconds":statistics.median(times),"max_seconds":max(times)}
    from concept.tokens.constructive_inspector import inspect_search
    inspection = inspect_search(state.graph,d,task.names)
    return {"inspection":inspection,"objective":task.name,"observations":encode(d),"search":w.snapshot(),
            "expression":encode(expr) if expr else None,"execution":record,"timings":timings,
            "note":"Search events are recorded during construction. Execution is a separately recorded verification replay."}


def previous_marginal():
    old=json.loads((ROOT/"docs/concept_cycle29_tournament.json").read_text())
    rows=[]
    for s in old["seeds"]:
        for r in s["checkpoints"]["100"]["E_guided"]["marginal"]:
            f,c=r["downstream"]["fork"],r["downstream"]["control"]
            if not r["acquisition"]["correct"]: diagnosis="initial_discovery_or_validation_failed"
            elif not r["linked_new_tokens"]: diagnosis="no_new_linked_definition"
            elif not f["new_calls"]: diagnosis="new_definition_not_executed"
            elif not f["correct"]: diagnosis="downstream_verification_failed"
            elif c["correct"] and f["budget"]["evaluated"] >= c["budget"]["evaluated"]:
                diagnosis="no_candidate_saving_against_control"
            else: diagnosis="contribution"
            rows.append({"seed":s["seed"],"challenge":r["challenge"],"diagnosis":diagnosis,
                         "fork_correct":f["correct"],"control_correct":c["correct"],
                         "linked":r["linked_new_tokens"],"executed":f["new_calls"]})
    return rows


def construction_autopsy():
    from concept.quantitative.lazy_search import Budget, search
    from concept.benchmarks.cycle30_tasks import confirmation
    states,_=initial_states(3001)
    rows=[]
    for task in workloads()[2]+confirmation()[0]:
        d,h=task.samples(3001)
        witness=all(value(task.program,e)==y for e,y in d+h)
        normal,_=solve("D_analogy",states["D_analogy"],task,d,h,detailed=True)
        budget=Budget(candidates=1200,primitives=100000)
        oracle=search(d,task.names,None,[],budget,depth=4,bank_limit=24,schedule="flat",
                      accept=lambda expr:all(eval_math_expr(expr,e,_max_depth=64,
                                                    _on_op=budget.operation)==y for e,y in h))
        exact_budget=Budget(candidates=1200,primitives=100000)
        exact=search(d,task.names,None,[],exact_budget,depth=4,bank_limit=24,schedule="flat",
                     accept=lambda expr:expr==task.program)
        rows.append({"task":task.name,"witness":encode(task.program),"witness_valid":witness,
                     "primitive_vocabulary_suffices":True,"exact_flat_stream_reached":exact is not None,
                     "flat_oracle_ranked":oracle is not None,"oracle_budget":budget.snapshot(),
                     "combined":normal,"classification":("verified" if normal["correct"] else
                     "verification_failure" if normal["expression"] else "bounded_construction_unresolved")})
    return {"rows":rows,"note":"Oracle ranking only accepts generated candidates. Exact syntax is a lower bound on reachability. "
            "A supplied witness is a separate privileged upper bound. Unresolved construction does not prove ranking irrelevant."}


def run():
    return {"storage_scaling":storage_scaling(),"logic_learning":logic_learning(),
            "grounded_transfer":grounded(),"mechanism_ablations":ablations(),
            "strategy_learning":strategy(),"inspector":inspector(),"construction_autopsy":construction_autopsy(),
            "cycle29_marginal_autopsy":previous_marginal()}
