"""Exploratory matched shape control and closed-call specialization for Cycle 47."""
from dataclasses import replace
from itertools import combinations, count
import json
from random import Random
from time import perf_counter_ns as clock

from concept.benchmarks.autoresearch_cycle47 import (
    E, P, Work, Exhausted, UnifiedScheduler, HierarchicalPropertyIndex,
    _build_noncommuting_lib, _samples_1d, _check, eval_math_expr,
)
from concept.tokens.higher_order import discover_recursive_abstractions


def examples(f, g):
    return _samples_1d(lambda x: f(g(x)) + g(f(x)), (-3, -1, 1, 2, 4, 6, 8, 11, 13))


def discover():
    lr, fs, ids = _build_noncommuting_lib()
    x = E("VAR", ("x",))
    def nested(i, j):
        return E("CALL", (ids[i], E("CALL", (ids[j], x))))
    for i, j in SUPPORT:
        source = E("ADD", (nested(i, j), nested(j, i)))
        rows = examples(fs[ids[i]], fs[ids[j]])
        if not lr.promote(f"s{i}{j}", source, ("x",), rows[5:]):
            raise ValueError("source failed")
    start = clock()
    records = discover_recursive_abstractions(lr.graph)
    elapsed = clock() - start
    tokens = [lr.graph.lib.tokens[r["token"]] for r in records]
    tok, = [t for t in tokens if t.template.op == "ADD"]
    return tok, elapsed


SUPPORT = ((1, 3), (2, 4))


def split_slots(tok):
    slots = count()
    def visit(node):
        if isinstance(node, P) and node.param_type == "callable":
            return P(f"operation_{next(slots)}", "callable")
        if isinstance(node, E):
            return E(node.op, tuple(map(visit, node.args)))
        return node
    body = visit(tok.template)
    names = ("arg_0",) + tuple(f"operation_{i}" for i in range(next(slots)))
    return replace(tok, template=body, param_names=names, immutable_id="tok:ho:split",
                   provenance="experimental shape control")


def specialize(tok, expr):
    # Restricted to this validated, pure, unary fixture with a variable input.
    assert expr.op == "CALL" and expr.args[0] == tok.immutable_id
    env = dict(zip(tok.param_names, expr.args[1:], strict=True))
    def lower(n):
        if isinstance(n, P):
            return env[n.name]
        if n.op not in ("ADD", "INVOKE"):
            raise ValueError(n.op)
        return E("CALL" if n.op == "INVOKE" else n.op, tuple(map(lower, n.args)))
    return lower(tok.template)


def execution(tok, expr, lib, rows, rng):
    times = {"wrapper": [], "lowered": [], "compile": []}
    for trial in range(12):
        start = clock()
        for _ in range(50):
            body = specialize(tok, expr)
        if trial >= 2:
            times["compile"].append((clock() - start) / 50)
        arms = [("wrapper", expr), ("lowered", body)]
        rng.shuffle(arms)
        for label, program in arms:
            start = clock()
            for env, expected in rows:
                actual = eval_math_expr(program, env, lib, _max_depth=64)
                if actual != expected:
                    raise ValueError("execution mismatch")
            if trial >= 2:
                times[label].append((clock() - start) / len(rows))
    return dict(body=body.pretty(), ns=times)


def pair_probe(ids, lib, rows, tied):
    """Privileged shape diagnostic. Build the same ordered-pair bank in both arms."""
    w = Work(400, 100000)
    bank, reverse, memo = {}, {}, {}
    for a in ids:
        for b in ids:
            term = E("CALL", (a, E("CALL", (b, E("VAR", ("x",))))))
            w.charge()
            sig = tuple(eval_math_expr(term, env, lib, _on_op=w.operation, _memo=memo)
                        for env, _ in rows[:5])
            bank[a, b] = term, sig
            if not tied:
                reverse.setdefault(sig, term)
    for (a, b), (term, sig) in bank.items():
        w.inverse(len(sig))
        need = tuple(y - v for (_, y), v in zip(rows[:5], sig))
        if tied:
            other, values = bank[b, a]
            if values != need:
                continue
        else:
            other = reverse.get(need)
            if other is None:
                continue
        expr = E("ADD", (term, other))
        w.charge()
        if all(eval_math_expr(expr, env, lib, _on_op=w.operation, _memo=memo) == y
               for env, y in rows[:5]):
            return _check(expr, rows[5:], lib)[0], w.spent(), expr.pretty()
    return False, w.spent(), None


def run():
    rng = Random(48)
    samples = [discover() for _ in range(11)]
    token = samples[0][0]
    split = split_slots(token)
    lr, fs, ids = _build_noncommuting_lib()
    arms = {}
    for name, tok in (("none", None), ("shape", split), ("tied", token)):
        learner, _, _ = _build_noncommuting_lib()
        g = learner.graph
        if tok:
            g.lib.register(tok)
            g.domains[tok.immutable_id] = "number"
        learner.refresh()
        arms[name] = learner, HierarchicalPropertyIndex(g.lib, g.domains), tok
    result = dict(ids=ids, support=SUPPORT, discovery_ns=[s[1] for s in samples[1:]],
                  tied=token.template.pretty(), shape=split.template.pretty(), tasks={})
    for i, j in combinations(range(len(ids)), 2):
        if (i, j) in SUPPORT:
            continue
        rows = examples(fs[ids[i]], fs[ids[j]])
        records = result["tasks"][f"{i},{j}"] = {}
        for trial in range(6):
            order = list(arms)
            rng.shuffle(order)
            for name in order:
                learner, pi, tok = arms[name]
                g = learner.graph
                w = Work(400, 100000)
                start = clock()
                sc = UnifiedScheduler(g.lib, g.domains, index=learner.index,
                    recent_reserve=0, diversity_activation=True, residual_join=True,
                    memoize_calls=True, goal_directed_complement=True, retrieval_rounds=2,
                    use_higher_order=bool(tok), property_index=pi)
                try:
                    expr, _ = sc.solve(rows[:5], ("x",), work=w)
                except Exhausted:
                    expr = None
                ok, calls = _check(expr, rows[5:], g.lib)
                ns = clock() - start
                if trial == 0:
                    continue
                rec = records.setdefault(name, dict(ok=ok, calls=calls, ops=w.spent(),
                    evals=w.evaluated, used=bool(tok and tok.immutable_id in calls),
                    expr=expr.pretty() if expr else None, ns=[]))
                assert (ok, w.spent(), w.evaluated) == (rec["ok"], rec["ops"], rec["evals"])
                rec["ns"].append(ns)
                if trial == 5 and name == "tied" and ok and rec["used"]:
                    rec["execution"] = execution(tok, expr, g.lib, rows, rng)
        for trial in range(12):
            order = [True, False]
            rng.shuffle(order)
            for tied in order:
                start = clock()
                ok, ops, prog = pair_probe(ids, lr.graph.lib, rows, tied)
                ns = clock() - start
                if trial >= 2:
                    records.setdefault("pair_tied" if tied else "pair_free",
                                       dict(ok=ok, ops=ops, expr=prog, ns=[]))["ns"].append(ns)
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
