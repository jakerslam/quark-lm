"""Cycle 56 experimental adapter over Cycle 55 scheduling, stores and execution."""

from collections import Counter
from fractions import Fraction as F
from itertools import product, islice, chain
from random import Random
from time import perf_counter_ns as now
import json
import platform

from concept.tokens.constructive_reasoner import Work, Exhausted, apply
from concept.tokens.hierarchical import HierarchicalStructureStore as Store
from concept.tokens.procedures import (
    interleaved_candidate_stream,
    extract_procedure_from_verified,
)
from concept.tokens.recursive_library import run_expression
from concept.tokens.anti_unify import ExprNode as E
from concept.benchmarks.post53_credit import LEAVES, stream
from concept.benchmarks.autoresearch_cycle54 import _improved_generic

BOOL = [E("VAR", (i,)) for i in "uvwxy"]
ARMS = ("fresh", "double", "whole", "hier", "constraint", "generic")


def vocabulary(domain):
    if domain == "logic":
        return BOOL, ("AND", "OR")
    return LEAVES, ("ADD", "SUB", "MUL", "DIV")


def workload(seed, idx):
    rng = Random(seed * 1000 + idx)
    logic = idx % 5 == 0
    domain = "logic" if logic else "number"
    variables = list("uvwxy" if logic else "sa")
    coords = list(
        product((False, True), repeat=5) if logic else product(range(-9, 10), repeat=2)
    )
    rng.shuffle(coords)
    rows = [dict(zip(variables, p if logic else map(F, p))) for p in coords[:32]]
    # Independent oracle. Keep the hidden construction outside the solver.
    seen = {tuple(row[v] for row in rows) for v in variables}
    operand = rng.choice(variables)
    values = tuple(r[operand] for r in rows)
    for gen in range(4):
        for _ in range(500):
            op = rng.choice(("AND", "OR") if logic else ("ADD", "SUB", "MUL"))
            v = rng.choice(variables)
            flip = rng.randrange(2)
            out = tuple(
                apply(op, r[v], y) if flip else apply(op, y, r[v])
                for y, r in zip(values, rows)
            )
            if len(set(out[:10])) > 1 and out not in seen:
                break
        else:
            raise ValueError("degenerate trajectory")
        values = out
        seen.add(out)
        pairs = list(zip(rows, values))
        yield domain, pairs[:10], pairs[10:18], pairs[18:]


def combinations(parts, leaves, ops, rejected=None, stats=None):
    for leaf, op, x in product(leaves, ops, parts):
        if rejected is not None and (op, x, leaf) in rejected:
            stats["avoided"] += 1
        else:
            yield E(op, (x, leaf))
        if op in ("SUB", "DIV"):
            if rejected is not None and (op, leaf, x) in rejected:
                stats["avoided"] += 1
            else:
                yield E(op, (leaf, x))


def foundation(domain):
    if domain == "number":
        yield from stream(_improved_generic(8))
    else:
        yield from BOOL
        level = BOOL
        while True:
            next_level = []
            for expr in combinations(level, BOOL, ("AND", "OR")):
                yield expr
                next_level.append(expr)
            level = next_level


def mine(expr, domain):
    if domain != "number" or expr.op not in vocabulary(domain)[1]:
        return None
    # Preserve the full source context. A procedure's reconstruction operator alone
    # cannot encode two nested steps or the side of a subtraction.
    proc = extract_procedure_from_verified(expr, proc_id=expr.pretty())
    if proc is None:
        return None
    path = []
    x = expr
    for _ in range(2):
        if x.op not in vocabulary(domain)[1]:
            break
        choices = [i for i, arg in enumerate(x.args) if arg.op == "VAR"]
        if not choices or (path and len(choices) == 2):
            break
        i = choices[0]
        if path and x.args[1 - i].op not in vocabulary(domain)[1]:
            break
        path.append((x.op, i, x.args[i]))
        x = x.args[1 - i]
    return proc, path


def rebuild(path, hole):
    for op, side, v in reversed(path):
        hole = E(op, (hole, v) if side else (v, hole))
    return hole


def constrained(roots, parts, demos, domain, w, stats, rejected):
    # Shortlist before transforming goals. All misses leave fallback available.
    for root in roots[:4]:
        mined = mine(root, domain)
        if not mined:
            continue
        proc, path = mined
        stats["activated"] += 1
        required = []
        for env, y in demos:
            scope = dict(env, g=y)
            if not proc.guard.check(scope)[0]:
                stats["blocked"] += 1
                break
            target = run_expression(
                proc.transform_expr, scope, None, domain, on_op=w.operation
            )
            if not isinstance(target, F):
                break
            required.append(target)
        if len(required) != len(demos):
            continue
        for x in parts:
            if all(
                run_expression(x, e, None, domain, on_op=w.operation) == r
                for (e, _), r in zip(demos, required)
            ):
                stats["matched"] += 1
                yield rebuild(path, x)
            else:
                stats["filtered"] += 1
                if len(path) == 1 and path[0][0] in ("ADD", "SUB", "MUL"):
                    op, i, v = path[0]
                    rejected.add((op, x, v) if i else (op, v, x))


def scramble(x, rng, domain):
    leaves, ops = vocabulary(domain)
    if x.op not in ops:
        return rng.choice(leaves)
    return E(rng.choice(ops), tuple(scramble(t, rng, domain) for t in x.args))


def solve(store, arm, domain, demos, stats, rng, factor=1):
    start = now()
    w = Work(96 * factor, 4500 * factor)
    records = sorted(
        islice(store.records.values(), 32),
        key=lambda r: (-int(r.source_episodes[-1]), r.key),
    )[:8]
    parts = [r.expr for r in records]
    if arm == "generic":
        parts = [scramble(x, rng, domain) for x in parts]
    roots = [r.expr for r in records if not r.is_intermediate]
    stats["retrieved"] = len(parts)
    stats["retrieve_ns"] = now() - start
    rejected = set()
    acquired = chain(parts, combinations(parts, *vocabulary(domain), rejected, stats))
    generated = set()

    def counted(it):
        for x in it:
            stats["proposals"] += 1
            yield x

    def proposals():
        if arm == "constraint":
            for x in constrained(roots, parts, demos, domain, w, stats, rejected):
                generated.add(x)
                yield x
        yield from acquired

    it = interleaved_candidate_stream(
        counted(proposals()),
        counted(foundation(domain)),
        mode="reserved_foundational",
        reserved_foundational=16,
        max_total=w.limit,
    )
    expr = None
    try:
        for origin, x in it:
            w.charge()
            stats[origin] += 1
            if all(
                run_expression(x, e, None, domain, on_op=w.operation) == y
                for e, y in demos
            ):
                expr = x
                stats["via_requirement"] = int(x in generated and origin == "acq")
                break
    except Exhausted:
        stats["exhausted"] += 1
    stats.update(dict(work=w.spent(), evals=w.evaluated, search_ns=now() - start))
    return expr


def includes(x, part):
    return x == part or any(includes(y, part) for y in x.args if isinstance(y, E))


def episode(store, arm, task, seed, gen, previous, factor=1):
    start = now()
    domain, demos, validation, audit = task
    stats = Counter()
    expr = solve(store, arm, domain, demos, stats, Random(seed), factor)
    valid = False
    check = Work(100, 100000)
    t = now()
    if expr:
        valid = all(
            run_expression(expr, e, None, domain, on_op=check.operation) == y
            for e, y in validation
        )
    stats["validation_ns"] = now() - t
    t = now()
    retained = arm not in ("fresh", "double")
    if valid and retained and gen < 4:
        if arm != "whole":
            store.extract_verified_intermediates(
                expr, domain=domain, episode_id=str(gen)
            )
        store.add_structure(
            expr, domain=domain, episode_id=str(gen), is_intermediate=False
        )
    stats["promotion_ns"] = now() - t
    t = now()
    if retained:
        raw = json.dumps(store.to_dict())
        stats["bytes"] = len(raw.encode())
        stats["serialize_ns"] = now() - t
        t = now()
        store = Store.from_dict(json.loads(raw))
        stats["restore_ns"] = now() - t
        if valid and gen < 4:
            expr = store.records[expr.pretty()].expr
    t = now()
    correct = valid and all(
        run_expression(expr, e, None, domain, on_op=check.operation) == y
        for e, y in audit
    )
    stats["audit_ns"] = now() - t
    stats["verify_work"] = check.spent()
    stats["ns"] = now() - start
    return (
        store,
        expr if valid else None,
        dict(
            stats,
            correct=correct,
            valid=valid,
            reused=bool(previous and expr and includes(expr, previous)),
            expr=expr.pretty() if expr else None,
        ),
    )


def trajectory(seed, idx):
    tasks = list(workload(seed, idx))
    results = {}
    order = list(ARMS)
    Random(99 * seed + idx).shuffle(order)
    for arm in order:
        t = now()
        store, previous = Store(), None
        init = now() - t
        rows = []
        for gen, task in enumerate(tasks, 1):
            key = seed * 10000 + idx * 10 + gen
            if arm == "constraint" and previous:
                fork = Store()
                for r in store.records.values():
                    if not includes(r.expr, previous):
                        for source in r.source_episodes:
                            fork.add_structure(
                                r.expr,
                                domain=r.domain,
                                episode_id=source,
                                is_intermediate=r.is_intermediate,
                            )
                _, _, ablated = episode(fork, arm, task, key, gen, None)
            else:
                ablated = None
            store, previous, row = episode(
                store, arm, task, key, gen, previous, 2 if arm == "double" else 1
            )
            if gen == 1:
                row["ns"] += init
            if ablated:
                row["ablation"] = ablated
            rows.append(row)
        results[arm] = rows
    return dict(seed=seed, index=idx, domain=tasks[0][0], arms=results)


def run(n=30, seeds=range(71, 76)):
    return dict(
        python=platform.python_version(),
        platform=platform.platform(),
        trials=[trajectory(s, i) for s in seeds for i in range(n)],
    )


if __name__ == "__main__":
    print(json.dumps(run(), separators=(",", ":")))
