"""Replay the Cycle 36 chains with only the registration depth changed."""
import json
from fractions import Fraction
from unittest.mock import patch

from concept.benchmarks.autoresearch_cycle36 import _make_chain, _solve
from concept.tokens import constructive_reasoner as learner, unified_scheduler as scheduler
from concept.tokens.anti_unify import ExprNode as E
from concept.quantitative import bottom_up_synth as synth
from concept.quantitative.engine import eval_math_expr


def replay(a, b, join, legacy):
    state = learner.ConsolidatingLearner()
    stages = []
    previous = None
    push = scheduler.heapq.heappush

    def register(*args, **kwargs):
        if legacy:
            kwargs["max_depth"] = 10
        row["registration_limit"] = kwargs["max_depth"]
        row["status"] = synth.validate_and_register_token(*args, **kwargs)
        return row["status"]

    def evaluate(expr, env, lib, **kwargs):
        result = eval_math_expr(expr, env, lib, **kwargs)
        if hasattr(result, "reason"):
            row["error"] = result.reason
            row["same_call_at_64"] = str(eval_math_expr(expr, env, lib, _max_depth=64))
        return result

    pop = scheduler.heapq.heappop

    def dequeue(heap):
        item = pop(heap)
        if witness and item[3] == "primitive":
            op, terms = item[4]
            if E(op, tuple(t.expr for t in terms)) == witness:
                row["witness_popped"] = True
        return item

    def enqueue(heap, item):
        if witness and item[3] == "primitive":
            op, terms = item[4]
            if E(op, tuple(t.expr for t in terms)) == witness:
                row["witness_queued"] = True
        return push(heap, item)

    for i, (name, fn) in enumerate(_make_chain(a, b, 8)):
        row = {"stage": name}
        stages.append(row)
        examples = [({"x": Fraction(x)}, Fraction(fn({"x": x}))) for x in range(-1, 5)]
        witness = None
        if i == 4 and previous:
            arg = E("CALL", (previous, E("VAR", ("x",))))
            witness = E("MUL", (arg, arg))
            row["witness_queued"] = row["witness_popped"] = False
            row["witness_verified"] = all(eval_math_expr(witness, e, state.graph.lib,
                                                         _max_depth=64) == y for e, y in examples)
        with patch.object(scheduler.heapq, "heappush", enqueue), patch.object(scheduler.heapq, "heappop", dequeue):
            r = _solve(state, examples[:4], examples[4:], ("x",), residual_join=join)
        row.update({k: r[k] for k in ("solved", "evals", "ops", "calls")})
        if not r["solved"]:
            break
        row["program"] = r["expr"].pretty()
        with patch.object(learner, "validate_and_register_token", register),                 patch.object(synth, "eval_math_expr", evaluate):
            previous = state.promote(f"f{a}_{b}_{name}", r["expr"], ("x",), examples[4:])
        row["token"] = previous
        if previous:
            call = E("CALL", (previous, E("VAR", ("x",))))
            row["extra_checks"] = all(eval_math_expr(call, {"x": x}, state.graph.lib,
                                                     _max_depth=64) == fn({"x": x})
                                      for x in (-7, Fraction(1, 2), 11))
    return dict(family=[a,b], residual=join, legacy=legacy, stages=stages, validation=state.costs)


if __name__ == "__main__":
    print(json.dumps([replay(a,b,j,l) for j in (False,True) for l in (True,False)
                      for a,b in ((2,3),(3,1),(2,1))], indent=2))
