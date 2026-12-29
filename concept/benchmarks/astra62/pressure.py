"""Follow-up probes. Synthetic interference, live/restore parity and role transfer."""

import json
import resource
from time import perf_counter_ns as clock
from .generations import (
    partition,
    solve,
    attempt,
    check,
    selected,
    SEEDS,
    r,
    E,
    Learner,
)
from .integrity import seed, POS, NEG


def probe(lr, data, name="Z"):
    tr, val, test = data
    out = dict(ops=0, terms=0)
    result = solve(lr, tr, name, "stock", (), out, 1000000)
    t = selected(lr, result)
    return dict(
        out,
        status=result["status"],
        parent=result.get("token_id"),
        tid=result.get("statement_id"),
        valid=bool(t and all(check(t, n, e) == v for n, e, v in tr + val + test)),
    )


def task(s, k):
    return [partition(s, k, p) for p in range(3)]


def parity(s):
    lr, _ = seed()
    first = probe(lr, task(s, 2))
    key = first["tid"]
    clone = Learner.restore(lr.serialize())

    def deps(x):
        return [
            sorted(x.graph.lib.tokens[key].dependencies),
            sorted(x.dep_ledger.execution_edges[key]),
        ]

    a, b = deps(lr), deps(clone)
    return dict(
        seed=s,
        first=first,
        before=a,
        after=b,
        live=probe(lr, task(s, 4), "Q"),
        cold=probe(clone, task(s, 4), "Q"),
    )


def shifted(s):
    # Arithmetic < as pairs versus a graph closure versus no prior
    ns = set(range(5))
    pos = (ns, {(i, j) for i in ns for j in ns if i < j})
    neg = (ns, {(i, i + 1) for i in range(4)})
    out = {}
    for name, examples in [
        ("numbers", (pos, neg)),
        ("graph", (POS, NEG)),
        ("none", None),
    ]:
        lr = Learner(incremental=True)
        if examples:
            lr.resolve(dict(pos_graphs=[examples[0]], neg_graphs=[examples[1]]))
        out[name] = probe(lr, task(s, "destination"))
    return out


def pressure(s, count):
    data = task(s, 2)
    start = clock()
    lr, tid = seed()
    for j in range(count):
        role = f"z{s}_{j}"
        x = E("REL", (role,))
        # Same schema under distinct bound names; every third is a misleading longer inclusion.
        lhs = E("CONV", (x,)) if j % 3 else E("COMP", (x, E("COMP", (x, x))))
        r._promote_rel_token(lr, E("SUBSET", (lhs, x)), role, 1)
    a = clock()
    blob = lr.serialize()
    b = clock()
    copy = Learner.restore(blob)
    c = clock()
    cold = probe(copy, data)
    d = clock()
    warm = probe(lr, data)
    e = clock()
    lr.dep_ledger.revise_on_contradiction(tid)
    f = clock()
    return dict(
        seed=s,
        count=count,
        build=a - start,
        serialize=b - a,
        restore=c - b,
        cold=d - c,
        warm=e - d,
        revision=f - e,
        total=f - start,
        bytes=len(blob.encode()),
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        cold_result=cold,
        warm_result=warm,
        selected=warm["parent"] == tid,
        precision=1 / (count + 1),
    )


def topology(s):
    blob = ""
    rows = []
    for k in (1, 2, 4, 8, 16):
        blob, row = attempt(blob, task(s, k), str(k), "stock")
        rows.append(row)
    lr = Learner.restore(blob)
    leaf = rows[-1]["tid"]

    def closure(edges):
        todo = [leaf]
        seen = set()
        while todo:
            t = todo.pop()
            if t not in seen:
                seen.add(t)
                todo.extend(edges.get(t, ()))
        return sorted(seen)

    a = clock()
    cached = closure(lr.dep_ledger.execution_edges)
    b = clock()
    for _ in range(100):
        closure(lr.dep_ledger.execution_edges)
    c = clock()
    for _ in range(100):
        list(cached)
    d = clock()
    lr.dep_ledger.revise_on_contradiction(rows[0]["tid"])
    return dict(
        seed=s,
        ledger=cached,
        tokens=closure({i: t.dependencies for i, t in lr.graph.lib.tokens.items()}),
        build=b - a,
        on_demand100=c - b,
        copy100=d - c,
        after=lr.dep_ledger.items,
    )


def meaning():
    # Same observation, two worlds with incompatible intervention answers
    lr, tid = seed()
    t = lr.graph.lib.tokens[tid]
    x = E("REL", ("X",))
    y = E("REL", ("Y",))
    pairs = r.eval_rel_expr(
        E("COMP", (x, y)), {"X": {("a", "b")}, "Y": {("b", "c")}}, set("abc")
    )
    return dict(
        two_names=sorted(pairs),
        partial=check(t, *NEG),
        completed=check(t, *POS),
        empty=check(t, set("abc"), set()),
        open_world_query=Learner().resolve(dict(pos_graphs=[POS], neg_graphs=[])),
        worlds=[
            dict(edges=sorted(POS[1]), intervention_truth=v, output=check(t, *POS))
            for v in [True, False]
        ],
    )


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                meaning=meaning(),
                parity=[parity(s) for s in SEEDS],
                transfer=[shifted(s) for s in SEEDS],
                topology=[topology(s) for s in SEEDS],
                pressure=[pressure(s, n) for n in (0, 10, 100, 1000) for s in SEEDS],
            ),
            indent=1,
        )
    )
