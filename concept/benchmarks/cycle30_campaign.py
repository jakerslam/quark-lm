"""Matched Cycle 30 campaign and preregistered causal forks."""
from copy import deepcopy
from fractions import Fraction
import time

from concept.benchmarks.cycle30_tasks import workloads, stream, fingerprint, confirmation, confirmation_v2
from concept.benchmarks.cycle29_tasks import op
from concept.benchmarks.cycle28_families import printable
from concept.quantitative.engine import eval_math_expr, MathError
from concept.quantitative.lazy_search import Budget, search
from concept.tokens.autonomous_reasoner import AutonomousReasoner, digest
from concept.tokens.constructive_reasoner import Constructor, ConsolidatingLearner, Work, Exhausted
from concept.tokens.recursive_library import scope_math, encode, run_expression
from concept.tokens.anti_unify import ExprNode as E

LIMIT, PRIMITIVES = 1200, 100000
MODES = ("A_foundation", "B_cycle29", "C_decomposition", "D_analogy", "E_learning")


def lib_of(state):
    if isinstance(state, AutonomousReasoner): return state.graph.lib
    if isinstance(state, ConsolidatingLearner): return state.graph.lib
    return None


def depth(expr, lib, seen=frozenset()):
    if not isinstance(expr, E): return 0
    if expr.op == "CALL" and lib and expr.args[0] in lib.tokens:
        tid = expr.args[0]
        if tid in seen: return 0
        return 1 + max([depth(lib.tokens[tid].template, lib, seen | {tid}),
                        *(depth(a, lib, seen) for a in expr.args[1:])])
    return int(expr.op not in ("VAR","CONST","BOOL")) + max((depth(a,lib,seen) for a in expr.args), default=0)


def execute(expr, env, lib, domain, work=None, calls=None):
    if domain == "number":
        def charge(op, d):
            if work: work.operation(op,d)
        return eval_math_expr(expr, env, lib, _max_depth=64, _on_op=charge, _on_call=calls.append if calls is not None else None)
    trace = []
    result = run_expression(expr, env, lib, "logic", trace)
    if work:
        for kind, op in trace: work.operation("CALL" if kind == "CALL" else op)
    if calls is not None: calls.extend(v for k,v in trace if k == "CALL")
    return result


def solve(mode, state, task, demos, held, excluded=frozenset(), detailed=False):
    start = time.perf_counter()
    lib = lib_of(state)
    if mode == "A_foundation":
        b = Budget(candidates=LIMIT, primitives=PRIMITIVES)
        expr = search(demos, task.names, None, [], b, depth=4, bank_limit=24, schedule="flat")
        w = Work()
        w.constructed, w.evaluated = b.constructed, b.evaluated
        w.primitives, w.calls, w.inverse_ops = b.primitive_execs-b.inverse_execs, b.call_execs, b.inverse_execs
    elif mode == "B_cycle29":
        expr, b, _, _ = state.solve(demos, task.names, scope=task.name)
        w = Work()
        w.constructed, w.evaluated = b.constructed, b.evaluated
        w.primitives, w.calls, w.inverse_ops = b.primitive_execs-b.inverse_execs, b.call_execs, b.inverse_execs
        w.retrieved = b.descriptors
    else:
        if mode == "C_decomposition":
            planner = Constructor(forward=False, analogy=False)
        else:
            planner = Constructor(lib, state.graph.domains, index=state.index)
        expr, w = planner.solve(demos, task.names, task.domain, Work(LIMIT, PRIMITIVES), excluded)
    calls = []
    try:
        ok = expr is not None and all(execute(expr,e,lib,task.domain,w,calls) == y for e,y in held)
    except Exhausted:
        ok = False
        w.event(kind="unresolved", reason="validation_budget")
    result = {"correct": ok, "expression": encode(expr) if expr else None, "calls": calls,
              "depth": depth(expr, lib), "seconds": time.perf_counter()-start,
              "work": {k:v for k,v in w.snapshot().items() if k != "trace"}}
    if detailed: result["trace"] = w.trace
    return result, expr


def initial_states(seed):
    start = time.perf_counter()
    warm = AutonomousReasoner()
    for i,t in enumerate(workloads()[0]):
        d,h = t.samples(seed*1000+i)
        warm.experience(t.name,d,h,t.names)
    warm.factor()
    from concept.tokens.structural_families import discover_families
    family_result=discover_families(warm.graph)
    warm.metrics["family_primitive_ops"]=family_result["costs"]["primitive_ops"]
    warm.metrics["family_calls"]=family_result["costs"]["calls"]
    warm.refresh()
    warm_seconds = time.perf_counter()-start
    warm.learn = False
    return {"A_foundation":None, "B_cycle29":warm, "C_decomposition":None,
            "D_analogy":ConsolidatingLearner(deepcopy(warm.graph)),
            "E_learning":ConsolidatingLearner(deepcopy(warm.graph))}, warm_seconds


def acquire(state, task, expr, held):
    if expr is None: return None
    return state.promote(task.name, expr, task.names, held, task.domain)


def causal(state, seed, challenges=None):
    rows = []
    for i,(level,first,second) in enumerate(challenges if challenges is not None else workloads()[3]):
        fork, control = deepcopy(state), deepcopy(state)
        before = set(fork.graph.lib.tokens)
        d,h = first.samples(seed*100+i)
        a, ae = solve("E_learning", fork, first, d,h)
        c, ce = solve("E_learning", control, first, d,h)
        t = time.perf_counter()
        cost_before = fork.costs["validation_primitive_ops"]
        token = acquire(fork, first, ae, h) if a["correct"] else None
        if token: fork.consolidate()
        maintenance = time.perf_counter()-t
        added = frozenset(set(fork.graph.lib.tokens)-before)
        dd,hh = second.samples(seed*100+i+50)
        outcomes = {}
        for label,st,excluded in (("control",control,frozenset()), ("promote",fork,frozenset()),
                                   ("ablated",fork,added)):
            out,_ = solve("E_learning",st,second,dd,hh,excluded,detailed=True)
            outcomes[label] = out
        p,ab,co = (outcomes[k] for k in ("promote","ablated","control"))
        linked = sorted(set(p["calls"]) & added & {token}) if token else []
        def cheaper(x,y):
            return x["correct"] and (not y["correct"] or x["work"]["evaluated"] < y["work"]["evaluated"]
                    or x["work"]["primitives"] < y["work"]["primitives"])
        contribution = bool(token and linked and cheaper(p,co) and cheaper(p,ab))
        if not a["correct"]: diagnosis = "initial_verification_or_search_failed"
        elif not token: diagnosis = "no_new_implementation"
        elif not linked and not (set(p["work"]["retrieved_ids"]) & added): diagnosis = "new_definition_not_retrieved"
        elif not linked: diagnosis = "retrieved_without_execution"
        elif not p["correct"]: diagnosis = "downstream_verification_failed"
        elif not cheaper(p,co): diagnosis = "no_measured_gain_over_control"
        elif not cheaper(p,ab): diagnosis = "no_measured_gain_over_ablation"
        else: diagnosis = "contribution"
        rows.append({"diagnosis":diagnosis,"level":level,"initial":first.name,"downstream":second.name,"initial_fork":a,
                     "initial_control":c,"promoted":token,"added":sorted(added),"executed_new":linked,
                     "maintenance_seconds":maintenance,
                     "promotion_validation_ops":fork.costs["validation_primitive_ops"]-cost_before,
                     "outcomes":outcomes,
                     "causal_contribution":contribution})
    return rows


def storage(state):
    from concept.tokens.canonical_storage import sizes
    if isinstance(state, ConsolidatingLearner):
        import json
        s = sizes(state.graph)
        from concept.tokens.canonical_storage import split
        active, archive = split(state.graph)
        metadata = {"events":state.events,"seconds":state.seconds,"costs":state.costs,
                    "index_seconds":state.index_seconds}
        s["learner_metadata_bytes"] = len(json_bytes(metadata))
        s["complete_system_bytes"] = len(state.serialize().encode())
        s["validation_primitive_ops"] = state.costs["validation_primitive_ops"]
        s["validation_calls"] = state.costs["validation_calls"]
        return s
    if isinstance(state, AutonomousReasoner): return {"complete_bytes":len(state.save().encode())}
    return {"complete_bytes":0}


def json_bytes(x):
    import json
    return json.dumps(printable(x),sort_keys=True,separators=(",",":")).encode()


def run(progress=print, confirm=False):
    warm,pool,frozen,challenges = workloads()
    if confirm:
        frozen,challenges = confirmation_v2() if confirm == 2 else confirmation()
    results = []
    from concept.benchmarks.cycle28_novelty import equivalent
    overlap = {t.name:[p.name for p in warm+pool if equivalent(t.program,p.program) is not False]
               for t in frozen}
    for seed in ((3201,3202,3203) if confirm == 2 else (3101,3102,3103) if confirm else (3001,3002,3003)):
        states,warm_seconds = initial_states(seed)
        checkpoints, episodes = {}, {m:[] for m in MODES}
        totals = {m:{"seconds":(warm_seconds + (states[m].index_seconds if m in ("D_analogy","E_learning") else 0.))
                     if m in ("B_cycle29","D_analogy","E_learning") else 0.,
                     "promotion_seconds":0.,"consolidation_seconds":0.} for m in MODES}
        for i,task in enumerate(stream(seed)+[None]):
            if i in (0,10,30,100):
                progress(f"Cycle 30 seed {seed} checkpoint {i}")
                point = {}
                for mode in MODES:
                    state = states[mode]
                    rows = []
                    for j,t in enumerate(frozen):
                        d,h=t.samples(seed*1000+j)
                        out,_=solve(mode,state,t,d,h,detailed=True)
                        rows.append({"task":t.name,"partition_hash":digest([d,h]),**out})
                    point[mode] = {"totals":totals[mode].copy(),"storage":storage(state),
                                   "frozen":rows}
                point["causal"] = causal(states["E_learning"],seed+i,challenges)
                checkpoints[str(i)] = point
            if task is None: break
            d,h=task.samples(seed*2000+i)
            for mode,state in states.items():
                before = set(lib_of(state).tokens) if lib_of(state) else set()
                out,expr=solve(mode,state,task,d,h)
                totals[mode]["seconds"] += out["seconds"]
                promoted = None
                if mode == "E_learning" and out["correct"]:
                    t=time.perf_counter()
                    promoted=acquire(state,task,expr,h)
                    elapsed=time.perf_counter()-t
                    totals[mode]["promotion_seconds"] += elapsed
                    totals[mode]["seconds"] += elapsed
                    if promoted and len(state.events)%6 == 0:
                        t=time.perf_counter()
                        state.consolidate()
                        elapsed=time.perf_counter()-t
                        totals[mode]["consolidation_seconds"] += elapsed
                        totals[mode]["seconds"] += elapsed
                out["prior_calls"] = sorted(set(out["calls"]) & before)
                out["promoted"] = promoted
                episodes[mode].append({"task":task.name,"partition_hash":digest([d,h]),**out})
        results.append({"seed":seed,"warm_seconds":warm_seconds,"checkpoints":checkpoints,"episodes":episodes})
    return printable({"confirmation":confirm,"confirmation_hash":digest([[t.program.to_dict() for t in frozen], [(l,a.program.to_dict(),b.program.to_dict()) for l,a,b in challenges]]) if confirm else None,"workload_hash":fingerprint(),"frozen_overlap":overlap,"seeds":results,
                      "limits":{"candidates":LIMIT,"primitives":PRIMITIVES},
                      "notes":["Warm graph cost is charged to B/D/E; A/C have no learned warm graph.",
                               "D versus C changes forward anchors and library access. See diagnostic ablations.",
                               "Causal forks are discarded and excluded from ordinary learning time."]})
