"""Trace the original Cycle 37 fixture. Patches are scoped to single-process replay."""
import json
from unittest.mock import patch

from concept.benchmarks import autoresearch_cycle37 as campaign
from concept.tokens import unified_scheduler as scheduler

TARGET = "tok:rel_sq_aff"


def replay(index_slot, activation_slot):
    rows = []
    original = campaign._solve

    def trace(learner, *args, **kwargs):
        index = learner.index
        row = dict(size=len(learner.graph.lib.tokens), index_slot=index_slot, activation_slot=activation_slot,
                   fallback=list(index.other[1]), queued=0, popped=0, evaluated=0)
        retrieve = index.retrieve
        solve = scheduler.UnifiedScheduler.solve
        evaluate = scheduler.UnifiedScheduler._eval_expr
        push, pop = scheduler.heapq.heappush, scheduler.heapq.heappop

        def lookup(demos, arity, **options):
            found, info = retrieve(demos, arity, **options)
            if arity == 1:
                row["original_index"] = found.copy()
                if index_slot and index.other[1]:
                    found = list(dict.fromkeys([index.other[1][0], *found]))[:len(found)]
                row["index"] = found.copy()
            return found, info

        def search(sc, demos, names, domain, work, **options):
            result = solve(sc, demos, names, domain, work, **options)
            row["merged"] = work.retrieved_ids
            return result

        def rank(items, **options):
            ordered = sorted(items, **options)
            # The fixture is entirely unary. Intercept only its (id, cost) list.
            if not any(isinstance(x, tuple) and len(x) == 2 and x[0] in learner.graph.lib.tokens for x in ordered):
                return ordered
            row["cost_order"] = ordered.copy()
            if activation_slot:
                preferred = set(index.other[1][:1])
                ordered.sort(key=lambda pair: pair[0] not in preferred)
            row["activated"] = [tid for tid, _ in ordered[:12]]
            return ordered

        def relevant(item):
            return item[3] == "acquired_call" and item[4][0] == TARGET

        def enqueue(heap, item):
            row["queued"] += relevant(item)
            return push(heap, item)

        def dequeue(heap):
            item = pop(heap)
            row["popped"] += relevant(item)
            return item

        def execute(sc, expr, *args):
            row["evaluated"] += expr.op == "CALL" and expr.args[0] == TARGET
            return evaluate(sc, expr, *args)

        with patch.object(index, "retrieve", lookup), patch.object(scheduler, "sorted", rank, create=True), \
                patch.object(scheduler.heapq, "heappush", enqueue), patch.object(scheduler.heapq, "heappop", dequeue), \
                patch.object(scheduler.UnifiedScheduler, "solve", search), \
                patch.object(scheduler.UnifiedScheduler, "_eval_expr", execute):
            result = original(learner, *args, **kwargs)
        row.update({k: result[k] for k in ("evals", "ops", "solved", "calls")})
        row["program"] = result["expr"].pretty() if result["expr"] else None
        rows.append(row)
        return result

    with patch.object(campaign, "_solve", trace):
        campaign.run_library_scaling()
    return rows


if __name__ == "__main__":
    print(json.dumps([r for i in (False, True) for a in (False, True) for r in replay(i, a)], indent=2))
