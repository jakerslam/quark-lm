"""Compare data-derived and fixed inverse paths on untouched solver inputs."""

from collections import Counter
from time import perf_counter_ns as now
from random import Random
import json

from concept.benchmarks.autoresearch_cycle56 import (
    Store,
    Work,
    solve,
    workload,
    run_expression,
    mine,
    constrained,
    LEAVES,
    E,
)
from concept.tokens.constructive_reasoner import inverse
from concept.tokens.hierarchical import structural_shape_key


def proposals(mode, root, parts, demos, w, stats):
    goal = tuple(y for _, y in demos)
    if mode == "derived":
        yield from constrained([root], parts, demos, "number", w, stats, set())
        return
    for leaf in LEAVES[:2]:
        anchor = tuple(e[leaf.args[0]] for e, _ in demos)
        for op in ("ADD", "SUB", "MUL", "DIV"):
            if mode == "fixed" and op != "ADD":
                continue
            for side in (0, 1) if op in ("SUB", "DIV") else (1,):
                if mode in ("native", "fixed"):
                    w.inverse(len(demos))
                    req = inverse(op, goal, anchor, side, "number")
                    if not req:
                        continue
                for x in parts:
                    if mode in ("native", "fixed") and not all(
                        run_expression(x, e, None, on_op=w.operation) == y
                        for (e, _), y in zip(demos, req[0])
                    ):
                        continue
                    yield E(op, (x, leaf) if side else (leaf, x))


def attempt(mode, root, parts, task, cap=4500):
    start = now()
    domain, demos, validation, audit = task
    stats = Counter()
    w = Work(96, cap)
    answer = None
    from concept.tokens.constructive_reasoner import Exhausted

    try:
        for expr in proposals(mode, root, parts, demos, w, stats):
            w.charge()
            if all(
                run_expression(expr, e, None, on_op=w.operation) == y for e, y in demos
            ):
                answer = expr
                break
    except Exhausted:
        stats["exhausted"] += 1
    check = Work(1000, 100000)
    valid = bool(
        answer
        and all(
            run_expression(answer, e, None, on_op=check.operation) == y
            for e, y in validation
        )
    )
    learned = mine(answer, domain) if valid else None
    correct = valid and all(
        run_expression(answer, e, None, on_op=check.operation) == y for e, y in audit
    )
    return answer if valid else None, dict(
        stats,
        work=w.spent(),
        evals=w.evaluated,
        verification=check.spent(),
        ns=now() - start,
        correct=correct,
        procedure=learned[0].transform_expr.pretty() if learned else None,
        answer=answer.pretty() if answer else None,
    )


def run():
    rows = []
    for seed in range(71, 76):
        for idx in range(30):
            tasks = list(workload(seed, idx))
            if tasks[0][0] != "number":
                continue
            start = now()
            store = Store()
            roots = []
            for gen, (domain, demos, valid, audit) in enumerate(tasks[:2], 1):
                x = solve(store, "hier", domain, demos, Counter(), Random(0))
                if not x or not all(run_expression(x, e, None) == y for e, y in valid):
                    break
                store.extract_verified_intermediates(x, episode_id=str(gen))
                store.add_structure(x, episode_id=str(gen), is_intermediate=False)
                roots.append(x)
            row = dict(seed=seed, idx=idx, source_ns=now() - start)
            rows.append(row)
            if len(roots) != 2 or not mine(x, domain):
                continue
            first = mine(x, domain)[0].transform_expr
            row.update(
                source=x.pretty(),
                first=first.pretty(),
                arms={},
                verified=all(run_expression(x, e, None) == y for e, y in audit),
            )
            parts = [r.expr for r in store.records.values()]
            for mode in ("derived", "native", "generic", "fixed", "matched"):
                cap = row["arms"]["derived"]["work"] if mode == "matched" else 4500
                y, log = attempt(mode, x, parts, tasks[2], cap)
                row["arms"][mode] = log
                if y and log["procedure"]:
                    second = mine(y, domain)[0].transform_expr
                    log["distinct"] = structural_shape_key(
                        first
                    ) != structural_shape_key(second)
                    _, log["reuse"] = attempt("derived", y, parts + [y], tasks[3])
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
