"""Blinded activation and independent finite-domain operation checks."""

import json
from itertools import product
from random import Random
from .pre64 import E, r, Learner, Experiment, task, selected, SEEDS
from .astra62.autonomy import join


def operators():
    nodes = set("abc")
    arcs = list(product(sorted(nodes), repeat=2))
    graphs = [
        {pair for i, pair in enumerate(arcs) if bits & (1 << i)} for bits in range(512)
    ]
    x, y = E("REL", ("x",)), E("REL", ("y",))
    comp, inter, subset = [E(op, (x, y)) for op in ("COMP", "INTER", "SUBSET")]
    e = Experiment("shared", False)
    for a in graphs:
        assert r.eval_rel_expr(E("CONV", (x,)), {"x": a}, nodes) == {
            (j, i) for i, j in a
        }
        assert r.eval_rel_expr(E("ID", ()), {}, nodes) == {(i, i) for i in nodes}
        for b in graphs:
            env = {"x": a, "y": b}
            for expr, expected in (
                (comp, join(a, b)),
                (inter, a & b),
                (subset, not bool(a - b)),
            ):
                assert r.eval_rel_expr(expr, env, nodes) == expected
                assert e.apply(expr, env, nodes) == expected
    return dict(graphs=len(graphs), pairs=len(graphs) ** 2, checks=2 * 512 + 6 * 512**2)


def selection(seed):
    # Freeze the library, then ask both old and new questions.
    rng = Random(seed)
    lr = Learner(incremental=True)
    for k in (1, 2, 4, 8, 16):
        tr, v, hold = task(seed, k)
        ans = lr.resolve(
            dict(
                input_rel_name=str(rng.getrandbits(44)),
                pos_graphs=[(n, e) for n, e, y in tr if y],
                neg_graphs=[(n, e) for n, e, y in tr if not y],
                validation_graphs=v,
                max_depth=2,
            )
        )
        assert selected(lr, ans)
    blob = lr.serialize()
    out = []
    for k in (1, 2, 4, 8, 16, 32):
        tr, v, audit = task(seed + 500, k)
        role = str(rng.getrandbits(45))
        for arm in ["full", "first", "two", "last", "shuffle"]:
            fork = Learner.restore(blob)
            exp = Experiment("links", True)
            exp.prepare(fork)
            order = []

            def rank(items, key):
                ranked = sorted(items, key=key)
                if arm == "shuffle":
                    rng.shuffle(ranked)
                if arm == "last":
                    ranked = ranked[-1:]
                if arm in ("first", "shuffle"):
                    ranked = ranked[:1]
                if arm == "two":
                    ranked = ranked[:2]
                order.extend(t.immutable_id for t in ranked)
                return ranked

            exp.resolve.__globals__["sorted"] = lambda values, *args, **kw: (
                rank(values, **kw)
                if isinstance(values, list)
                and values
                and hasattr(values[0], "immutable_id")
                else sorted(values, *args, **kw)
            )
            result = exp.discover(fork, tr, role)
            t = selected(fork, result)
            ok = bool(
                t
                and all(
                    r.eval_rel_expr(t.template, {t.param_names[0]: edges}, n) == b
                    for n, edges, b in tr + v + audit
                )
            )
            out.append(
                dict(
                    seed=seed,
                    task=k,
                    arm=arm,
                    exposed=order,
                    selected=result.get("token_id"),
                    status=result["status"],
                    correct=ok,
                    exams=result["exams"],
                )
            )
    return out


def sizes(seed):
    lr = Learner(incremental=True)
    rng = Random(seed)
    rows = []
    for k in (1, 2, 4, 8, 16, 32):
        tr, v, audit = task(seed, k)
        role = str(rng.getrandbits(42))
        result = lr.resolve(
            dict(
                input_rel_name=role,
                pos_graphs=[(n, e) for n, e, y in tr if y],
                neg_graphs=[(n, e) for n, e, y in tr if not y],
                validation_graphs=v,
                max_depth=2,
            )
        )
        token = selected(lr, result)
        blob = lr.serialize()
        lr = Learner.restore(blob)
        ts = lr.graph.lib.tokens
        raw = {i: t.template.to_dict() for i, t in ts.items()}
        links = {
            i: (["apply", *t.dependencies] if t.dependencies else raw[i])
            for i, t in ts.items()
        }

        def unpack(i):
            if isinstance(links[i], dict):
                return E.from_dict(links[i])
            _, p, c = links[i]
            return r.subst_rel(unpack(p), ts[p].param_names[0], unpack(c))

        assert unpack(token.immutable_id) == token.template

        def size(x):
            return len(json.dumps(x, separators=(",", ":")).encode())

        rows.append(
            dict(
                seed=seed,
                k=k,
                expression_bytes=size(raw),
                linked_bytes=size(links),
                full_snapshot_bytes=len(blob.encode()),
            )
        )
    return rows


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                operators=operators(),
                selection=sum([selection(s) for s in SEEDS], []),
                sizes=sum([sizes(s) for s in SEEDS], []),
            )
        )
    )
