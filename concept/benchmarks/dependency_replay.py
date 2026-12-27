"""Cycle 37 chain replay. Cache lifetime is one search, never validation."""
from collections import Counter
from fractions import Fraction
from functools import partial
import json
import signal
from time import perf_counter
from unittest.mock import patch

from concept.benchmarks.autoresearch_cycle36 import _make_chain, _verify_exec
from concept.quantitative.engine import eval_math_expr
from concept.tokens import unified_scheduler as scheduler
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work, Exhausted


class Cache(dict):
    hits = 0

    def __getitem__(self, key):
        self.hits += 1
        return super().__getitem__(key)


def chain(a, b, memoize, trace=False, recent=False):
    learner = ConsolidatingLearner()
    graph = learner.graph
    rows = []
    for i, (name, fn) in enumerate(_make_chain(a,b,32)):
        examples = [({"x": Fraction(x)}, Fraction(fn({"x": x}))) for x in range(-1,5)]
        work = Work(400, 100000)
        counts = Counter()
        cache = Cache()
        def observe(op, node, scope, depth):
            counts[op, node, tuple(sorted(scope.items())), depth] += 1
        solver = scheduler.UnifiedScheduler(graph.lib, graph.domains, index=learner.index,
                    acquisition_order=graph.acquisition_order, residual_join=True)
        select = solver._select_diverse_unary
        active = []
        def choose(items, limit=12):
            chosen = select(items, limit)
            if recent and rows:
                latest = rows[-1]["token"]
                chosen = sorted(items, key=lambda x: (x[0] != latest, x[1], x[0]))[:limit]
            if not active:
                active.extend(t for t,c in chosen)
            return chosen
        solver._select_diverse_unary = choose
        start = perf_counter()
        evaluate = partial(eval_math_expr, _memo=cache if memoize else None,
                           _observe=observe if trace and i == 14 else None)
        reason = "no_solution"
        phase = "search"
        signal.alarm(5)
        try:
            with patch.object(scheduler, "eval_math_expr", evaluate):
                try:
                    expr, _ = solver.solve(examples[:4], ("x",), "number", work)
                except Exhausted:
                    expr = None
                    reason = "budget"
            elapsed = perf_counter()-start
            phase = "verification"
            ok, calls = _verify_exec(expr, examples[4:], graph.lib, "number")
            phase = "promotion"
            token = learner.promote(f"f{a}_{b}_{name}",expr,("x",),examples[4:]) if ok else None
        except TimeoutError:
            rows.append(dict(stage=i,status="timeout_"+phase,spent=work.spent(),candidates=work.evaluated))
            break
        finally:
            signal.alarm(0)
        row = dict(stage=i, token=token, calls=calls, candidates=work.evaluated,
                   primitives=work.primitives, dispatches=work.calls, spent=work.spent(),
                   hits=cache.hits, entries=len(cache), search_seconds=elapsed,
                   total_seconds=perf_counter()-start, validation=dict(learner.costs),
                   status="registered" if token else "promotion_failed" if ok else reason,
                   active=active, retrieved=work.retrieved_ids, program=expr.pretty() if expr else None)
        if counts:
            row["operations"] = {op:dict(total=sum(n for k,n in counts.items() if k[0]==op),
                                         unique=sum(k[0]==op for k in counts))
                                 for op in sorted({k[0] for k in counts})}
            row["histogram"] = [[op, str(node), str(scope), depth, n]
                                for (op,node,scope,depth),n in counts.items()]
            row["top"] = [[str(k), n] for k,n in counts.most_common(5)]
        rows.append(row)
        if not token:
            break
    return dict(family=[a,b],memo=memoize,recent=recent,trace=trace,rows=rows)


if __name__ == "__main__":
    import sys
    def timeout(*args):
        raise TimeoutError
    signal.signal(signal.SIGALRM, timeout)
    results = []
    for recent, trace in ((False,False),(False,True),(True,False)):
        for a,b in ((2,3),(3,1),(2,1)):
            for memo in (False,True):
                result = chain(a,b,memo,trace,recent)
                results.append(result)
                last=result["rows"][-1]
                print(a,b,recent,memo,last["stage"],last["status"],file=sys.stderr,flush=True)
    print(json.dumps(results,indent=2))
