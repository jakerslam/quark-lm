"""Isolated substitution experiment. All clocks are nanoseconds."""

import json
import sys
import resource
import platform
import subprocess
from itertools import product
from dataclasses import replace
from unittest.mock import patch
from time import perf_counter_ns as clock
from random import Random
from .integrity import Learner
from .autonomy import r, E, SEEDS, selected, check, draw, label


def truth(e, k):
    if k == "sym":
        return all((v, u) in e for u, v in e)
    if isinstance(k, str):
        return label(e, k)

    def follow(a, b):
        idx = {}
        for u, v in b:
            idx.setdefault(u, set()).add(v)
        return {(u, w) for u, v in a for w in idx.get(v, ())}

    x = e
    for _ in range(k - 1):
        x = follow(x, e)
    return follow(x, x) <= x


def partition(s, k, p):
    rng = Random(f"{s}/{k}/{p}")
    rows = []
    if isinstance(k, int):
        for i, n in enumerate([2 * k - 1, 2 * k, max(1, 2 * k - 2), 2 * k + 1]):
            layers = [
                [
                    str(rng.getrandbits(50))
                    for _ in range(1 + int(p > 0 and rng.random() < 0.32 * p))
                ]
                for _ in range(n + 1)
            ]
            e = {x for a, b in zip(layers, layers[1:]) for x in product(a, b)}
            if k == 1 and i == 2:
                e.add((layers[0][0], layers[0][0]))
            rows.append((set(sum(layers, [])), e, truth(e, k)))
        if p:
            for i in range(6 * p):
                ns, e = draw(rng, 6 + 2 * p, rng.choice([0.08, 0.14, 0.25]))
                rows.append((ns, e, truth(e, k)))
    else:
        counts = [0, 0]
        while min(counts) < 4 + p:
            ns, e = draw(rng, 6 + p, 0.22)
            if k == "sym" and rng.random() < 0.5:
                e |= {(v, u) for u, v in e}
            v = truth(e, k)
            if counts[v] < 4 + p:
                rows.append((ns, e, v))
                counts[v] += 1
    return rows


def direct(role, powers):
    a = E("REL", (role,))
    for n in range(1, 17):
        for bits in [(0,) * n] if powers else product((0, 1), repeat=n):
            x = None
            for bit in bits:
                y = E("CONV", (a,)) if bit else a
                x = y if x is None else E("COMP", (x, y))
            for lhs in (E("COMP", (x, x)), E("CONV", (x,))):
                yield E("SUBSET", (lhs, x))


def solve(lr, train, role, arm, blocked, out, limit):
    pos, neg = ([[n, e] for n, e, v in train if v == b] for b in [True, False])
    original = r.rel_tokens_in_lib
    evaluate = r.eval_rel_expr
    terms = r._generic_rel_terms

    class Exhausted(Exception):
        pass

    def counted(*a):
        if out["ops"] >= limit:
            raise Exhausted
        out["ops"] += 1
        return evaluate(*a)

    def generate(*a, **kw):
        xs = terms(*a, **kw)
        out["terms"] += len(xs)
        return xs

    def view(graph, include_refuted=False):
        ts = original(graph, include_refuted=include_refuted)
        if include_refuted:
            return ts
        ts = [
            t for t in ts if t.template.op == "SUBSET" and t.immutable_id not in blocked
        ]
        out["scanned"] = len(ts)
        if arm == "stock":
            return ts
        if arm == "preserved":
            return [
                t for t in ts if not lr.dep_ledger.execution_edges.get(t.immutable_id)
            ]
        if arm == "bounded":
            # Rank using agreement on one training pair before expanding.
            ts.sort(
                key=lambda t: sum(
                    check(t, n, e) != v
                    for (n, e), v in [(pos[0], True), (neg[0], False)]
                )
            )
            ts = ts[:2]
        return [replace(t, dependencies=()) for t in ts]

    with (
        patch.object(r, "eval_rel_expr", counted),
        patch.object(r, "rel_tokens_in_lib", view),
        patch.object(r, "_generic_rel_terms", generate),
    ):
        try:
            if arm in ("power", "wide", "equal"):
                lr.resolve({})
                for i, x in enumerate(direct(role, arm == "power"), 1):
                    if i > 128:
                        break
                    out["terms"] += 1
                    if all(counted(x, {role: e}, n) == v for n, e, v in train):
                        tid, *_ = r._promote_rel_token(lr, x, role, len(pos))
                        return dict(status="direct", token_id=tid, exams=i)
                return dict(status="miss", exams=out["terms"])
            return lr.resolve(
                dict(pos_graphs=pos, neg_graphs=neg, input_rel_name=role, max_depth=2)
            )
        except Exhausted:
            return dict(status="cap", exams=None)


def attempt(blob, data, role, arm, blocked=(), limit=100000):
    tr, val, test = data
    start = clock()
    lr = Learner.restore(blob) if blob else Learner(incremental=True)
    out = dict(ops=0, terms=0, role=role)
    a = clock()
    res = solve(lr, tr, role, arm, blocked, out, limit)
    b = clock()
    t = selected(lr, res)
    out.update(
        status=res["status"],
        exams=res.get("exams"),
        parent=res.get("token_id") if res.get("statement_id") else None,
    )
    ok = bool(t and all(check(t, n, e) == v for n, e, v in tr + val))
    c = clock()
    if ok:
        # Do not retain unselected fallback hits. Rebuild with just the verified winner.
        ids = res.get("promoted_ids", [])
        if len(ids) > 1:
            lr = Learner.restore(blob) if blob else Learner(incremental=True)
            lr.resolve({})
            result = r._promote_rel_token(
                lr, t.template, t.param_names[0], sum(v for n, e, v in tr)
            )
            assert result[0] == t.immutable_id
    if ok:
        blob = lr.serialize()
        out.update(
            tid=t.immutable_id, deps=list(t.dependencies), expr=t.template.pretty()
        )
    d = clock()
    if ok:
        t = Learner.restore(blob).graph.lib.tokens[t.immutable_id]
    correct = ok and all(check(t, n, e) == v for n, e, v in test)
    end = clock()
    out.update(
        accepted=ok,
        correct=correct,
        bytes=len(blob.encode()),
        restore=a - start,
        resolve=b - a,
        validate=c - b,
        persist=d - c,
        audit=end - d,
        total=end - start,
    )
    return blob, out


def episode(s, mixed, order, arm, save=False):
    keys = (
        [1, 2, 4, 8, 16]
        if not mixed
        else ["origin", 5, 2, "sym", 8, 3, "destination", 4, 1]
    )
    data = {k: [partition(s, k, p) for p in range(3)] for k in keys}
    rng = Random(s)
    roles = {k: "z" + str(rng.getrandbits(45)) for k in keys}
    blob = ""
    rows = []
    start = clock()
    if order == "shuffle":
        rng.shuffle(keys)
    if order == "size":
        keys.sort(key=lambda k: sum(len(n) for n, e, v in data[k][0]))
    if order == "oracle":
        keys.sort(key=lambda k: k if isinstance(k, int) else 10)
    schedule = clock() - start
    while keys:
        if order == "policy":
            start = clock()
            attempts = [
                attempt(blob, [data[k][0], [], []], roles[k], arm) for k in keys
            ]
            i = min(
                range(len(keys)),
                key=lambda i: (not attempts[i][1]["accepted"], attempts[i][1]["ops"]),
            )
            new, row = attempt(blob, data[keys[i]], roles[keys[i]], arm)
            schedule += clock() - start - row["total"]
        else:
            i = 0
            k = keys[0]
            new, row = attempt(blob, data[k], roles[k], arm)
        k = keys.pop(i)
        row["task"] = k
        if arm == "all" and row["parent"]:
            par = row["parent"]
            others = [x["tid"] for x in rows if x.get("tid") and x["tid"] != par]
            for name, remove in [
                ("without", [par]),
                ("only", others),
                ("placebo", others[:1]),
            ]:
                _, q = attempt(blob, data[k], roles[k], arm, remove)
                row[name] = q
        if arm == "all":
            _, row["matched"] = attempt(
                "", data[k], roles[k], "equal", limit=row["ops"]
            )
        if arm not in ("fresh", "power", "wide"):
            blob = new
        rows.append(row)
    result = dict(
        seed=s, mixed=mixed, order=order, arm=arm, schedule=schedule, rows=rows
    )
    if save and blob:
        result["fresh_process"] = json.loads(
            subprocess.check_output(
                [sys.executable, "-m", __spec__.name, "restore"],
                input=json.dumps([s, blob, rows]).encode(),
            )
        )
    return result


def restore():
    s, blob, rows = json.load(sys.stdin)
    lr = Learner.restore(blob)
    return {
        row["task"]: all(
            check(lr.graph.lib.tokens[row["tid"]], n, e) == v
            for n, e, v in partition(s, row["task"], 2)
        )
        for row in rows
        if row.get("tid")
    }


def run():
    runs = []
    for s in SEEDS:
        for mixed in [False, True]:
            arms = ["preserved", "all", "stock", "fresh", "bounded", "wide", "power"]
            Random(s).shuffle(arms)
            for arm in arms:
                runs.append(episode(s, mixed, "fixed", arm, arm == "all"))
            if mixed:
                for order in ["size", "oracle", "policy", "shuffle"]:
                    runs.append(episode(s, True, order, "all"))
    return dict(
        platform=platform.platform(),
        version=sys.version,
        rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        runs=runs,
    )


if __name__ == "__main__":
    print(json.dumps(restore() if len(sys.argv) > 1 else run()))
