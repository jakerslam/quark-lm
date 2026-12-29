"""Experimental only. Candidate search has no task label or evaluation access."""

import json
from itertools import product, islice
from random import Random
from time import perf_counter_ns as now
from unittest.mock import patch
from concept.benchmarks.astra62.generations import E, r, Learner, draw, direct, attempt
from concept.benchmarks.astra62.autonomy import join
from concept.benchmarks.astra62.pressure import task
from concept.benchmarks.astra62.stream import symmetry2

SEEDS = range(63071, 63076)


def examples(s, k, names):
    if k in ("mixed", "named"):
        parts = []
        for p in range(3):
            rng = Random(f"{s}/{p}/{k}")
            rows = []
            counts = [0, 0]
            for _ in range(10000):
                n = 6 + p * 3
                env = {
                    name: draw(rng, n, rng.choice((0.09, 0.18, 0.32)))[1]
                    for name in names
                }
                a = env[names[0]]
                pair = join(a, a)
                path = (
                    join(a, env[names[1]])
                    if k == "named"
                    else join(pair, join({(j, i) for i, j in a}, a))
                )
                label = join(path, path) <= path
                if counts[label] < 6:
                    rows.append((set(map(str, range(n))), env, label))
                    counts[label] += 1
                if min(counts) == 6:
                    break
            assert min(counts) == 6
            parts.append(rows)
        return parts
    return [
        [(n, {names[0]: e}, v) for n, e, v in part]
        for part in (symmetry2(s) if k == "sym2" else task(s, k))
    ]


def candidates(lib, names, arm, blocked):
    x = E("REL", (names[0],))
    if arm in ("wide", "power"):
        for expr in direct(names[0], arm == "power"):
            yield expr, (), None
        return
    props = [
        t
        for t in r.rel_tokens_in_lib(lib.graph)
        if t.template.op == "SUBSET" and t.immutable_id not in blocked
    ]
    schemas = [t for t in props if t.template.args[1].op == "REL"]
    if arm == "grammar":
        for z in r._generic_rel_terms(names[0], 4, max_nodes=8):
            for t in schemas:
                yield r.subst_rel(t.template, t.param_names[0], z), (), t.immutable_id
        return
    operands = [(E("REL", (name,)), None) for name in names]
    for t in props:
        term = t.template.args[1]
        if term.op != "REL":
            operands.append((r.subst_rel(term, t.param_names[0], x), t.immutable_id))
    for (a, i), (b, j) in product(operands, repeat=2):
        z = E("COMP", (a, b))
        for t in schemas:
            yield (
                r.subst_rel(t.template, t.param_names[0], z),
                tuple(dict.fromkeys(q for q in (i, j) if q)),
                t.immutable_id,
            )


def search(lr, names, arm, train, blocked, shuffle, stats):
    stream = islice(candidates(lr, names, arm, blocked), 128)
    if shuffle:
        stream = list(stream)
        Random(shuffle).shuffle(stream)
        stats["generated"] = len(stream)
    # A false SUBSET needs a nonempty left side. Test a negative first.
    if arm == "screen":
        train = sorted(train, key=lambda row: (row[2], sum(map(len, row[1].values()))))
    for expr, ids, schema in stream:
        stats["examined"] += 1
        if not shuffle:
            stats["generated"] += 1
        if all(r.eval_rel_expr(expr, e, n) == v for n, e, v in train):
            return expr, ids, schema
    return None


def trial(blob, names, data, arm, blocked=(), shuffle=None):
    train, val, audit = data
    stats = dict(arm=arm, generated=0, examined=0, ops=0, accepted=False, correct=False)
    orig = r.eval_rel_expr

    def count(*args):
        stats["ops"] += 1
        return orig(*args)

    start = now()
    lr = (
        Learner.restore(blob)
        if arm not in ("power", "wide")
        else Learner(incremental=True)
    )
    a = now()
    with patch.object(r, "eval_rel_expr", count):
        hit = search(lr, names, arm, train, blocked, shuffle, stats)
    b = now()
    if hit:
        expr, parents, schema = hit
        stats.update(expr=expr.pretty(), operands=parents, schema=schema)
        if all(orig(expr, e, n) == v for n, e, v in val):
            stats["accepted"] = True
            if len(names) == 1:
                lr.resolve({})
                deps = tuple(dict.fromkeys((schema, *parents))) if schema else ()
                tid, created, _ = r._promote_rel_token(
                    lr, expr, names[0], sum(v for n, e, v in train), dependencies=deps
                )
                if created and deps:
                    lr.dep_ledger.record_logical_support(deps, tid)
                raw = lr.serialize()
                clone = Learner.restore(raw)
                expr = clone.graph.lib.tokens[tid].template
                stats.update(tid=tid, bytes=len(raw.encode()))
            stats["correct"] = all(orig(expr, e, n) == v for n, e, v in audit)
    stats.update(
        restore=a - start, search=b - a, verify_and_store=now() - b, total=now() - start
    )
    return stats


def run(s):
    rng = Random(s)
    blob = ""
    prep = []
    for k in (1, 2, 4, "origin", "sym"):
        blob, info = attempt(blob, task(s, k), str(rng.getrandbits(40)), "stock")
        prep.append(dict(info, task=k))
    rows = []
    for k in [3, 5, 7, "mixed", "named", "sym2", "destination", "origin"]:
        names = [str(rng.getrandbits(48)) for _ in range(2 if k == "named" else 1)]
        data = examples(s, k, names)
        for arm in ("pair", "screen", "wide", "power", "grammar"):
            row = trial(blob, names, data, arm)
            row.update(task=k, names=names)
            if arm == "pair":
                ids = row.get("operands", ())
                row["shuffle"] = trial(blob, names, data, arm, shuffle=s)
                masks = [(i,) for i in ids] + [ids]
                row["masks"] = [
                    dict(trial(blob, names, data, arm, m), removed=m) for m in masks
                ]
                derived = [
                    t.immutable_id
                    for t in r.rel_tokens_in_lib(Learner.restore(blob).graph)
                    if t.dependencies
                ]
                row["oracle"] = trial(blob, names, data, arm, set(derived) - set(ids))
                row["irrelevant"] = trial(blob, names, data, arm, derived)
            rows.append(row)
        if k == 3:
            # Retain the verified winner using only train and validation. Re-run independently.
            lr = Learner.restore(blob)
            st = dict(generated=0, examined=0)
            ans = search(lr, names, "pair", data[0], [], None, st)
            if ans and all(r.eval_rel_expr(ans[0], e, n) == v for n, e, v in data[1]):
                deps = (ans[2], *ans[1])
                tid, _, _ = r._promote_rel_token(
                    lr,
                    ans[0],
                    names[0],
                    sum(v for n, e, v in data[0]),
                    dependencies=deps,
                )
                lr.dep_ledger.record_logical_support(deps, tid)
                blob = lr.serialize()
    return dict(seed=s, acquisition=prep, rows=rows)


if __name__ == "__main__":
    print(json.dumps([run(s) for s in SEEDS]))
