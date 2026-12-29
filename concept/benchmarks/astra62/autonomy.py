"""Independent labels, enumeration interventions and matched stress at 33f4e7c."""

import json
from itertools import product
from random import Random
from time import perf_counter_ns as now
from unittest.mock import patch
from pathlib import Path
from concept.benchmarks import autoresearch_cycle62 as original
from concept.tokens import relations as r
from .integrity import seed, E

SEEDS = range(121, 126)
FAMILIES = ("destination", "origin", "two")
REL = E("REL", ("R",))


def join(a, b):
    return {(x, z) for x, y in a for u, z in b if u == y}


def target(edges, kind):
    flip = {(v, u) for u, v in edges}
    if kind == "destination":
        return join(edges, flip)
    if kind == "origin":
        return join(flip, edges)
    if kind == "two":
        return join(edges, edges)
    raise ValueError(kind)


def label(edges, kind):
    x = target(edges, kind)
    return join(x, x) <= x


def cases(name):
    x = E("REL", (name,))
    y = E("CONV", (x,))
    return [E("COMP", p) for p in ((x, y), (y, x), (x, x))]


def draw(rng, n, p):
    ns = list(map(str, range(n)))
    return set(ns), {(u, v) for u, v in product(ns, repeat=2) if rng.random() < p}


def outside(s):
    rng = Random(s)
    for n in (4, 9, 17, 32):
        ns = set(map(str, range(n)))
        yield ns, {(str(i), str(i + 1)) for i in range(n - 1)}
        yield ns, {("0", v) for v in ns}
        for p in (0.04, 0.13, 0.4, 0.85):
            yield draw(rng, n, p)


def selected(lr, res):
    key = res.get("statement_id") or res.get("token_id")
    return lr.graph.lib.tokens.get(key)


def check(tok, ns, es):
    return r.eval_rel_expr(tok.template, {tok.param_names[0]: es}, ns)


def grammar():
    edges = list(product("012", repeat=2))
    graphs = [{edges[i] for i in range(9) if k >> i & 1} for k in range(512)]

    def word(e):
        if e.op == "REL":
            return "+"
        if e.op == "ID":
            return ""
        if e.op == "CONV":
            return word(e.args[0])[::-1].translate(str.maketrans("+-", "-+"))
        return "".join(map(word, e.args))

    stats = []
    for cap, depth in product((4, 5, 8), range(6)):
        terms = r._generic_rel_terms("R", depth, max_nodes=cap)
        words = {word(e): e for e in terms}
        signatures = {
            tuple(frozenset(r.eval_rel_expr(x, {"R": g}, set("012"))) for g in graphs)
            for x in words.values()
        }
        stats.append(
            dict(
                cap=cap,
                depth=depth,
                terms=len(terms),
                words=len(words),
                finite=len(signatures),
            )
        )
    return stats


def challenge(s, i, mode):
    lr, _ = seed()
    rng = Random(s)
    templates = cases("B")
    tr = original._family_graphs(
        templates[i], templates[:i] + templates[i + 1 :], rng, 6, 8, set()
    )
    for grp, lab in zip(tr, (True, False)):
        assert all(label(es, FAMILIES[i]) == lab for _, es in grp)
    role = "r" + str(rng.getrandbits(40))
    terms = r._generic_rel_terms

    def shuffled(name, *args, **kw):
        xs = terms(name, *args, **kw)
        if mode == "reverse":
            xs.reverse()
        if mode == "operators":
            order = rng.sample(["ID", "CONV", "REL", "COMP"], 4)
            xs.sort(key=lambda x: order.index(x.op))
        if mode == "shuffle":
            rng.shuffle(xs)
        if mode == "irrelevant":
            b = E("REL", (name,))
            xs[:0] = [E("INTER", (b, E("CONV", (b,)))), E("INTER", (b, E("ID", ())))]
        return xs

    if mode == "shuffle":
        for group in tr:
            rng.shuffle(group)
    if mode == "unfiltered":
        tr = ([], [])
        for _ in range(3000):
            ns, es = draw(rng, 6, 0.22)
            grp = tr[int(not label(es, FAMILIES[i]))]
            if len(grp) < 8:
                grp.append((ns, es))
            if min(map(len, tr)) == 8:
                break
    if mode == "ambiguous":
        tr = ([tr[0][0]], [tr[1][0]])
    if mode == "contradiction":
        tr[1].append(tr[0][0])
    if mode in ("prefix", "suffix"):
        cols = collision(s)
        tr = [
            head + tail if mode == "prefix" else tail + head
            for head, tail in zip(cols, tr)
        ]
        assert all(
            label(es, "origin") == lab
            for grp, lab in zip(tr, (True, False))
            for _, es in grp
        )
    if mode == "distract":
        for j in range(20):
            a = E("REL", (str(j),))
            r._promote_rel_token(lr, E("SUBSET", (E("CONV", (a,)), a)), str(j), 2)
    start = now()
    with patch.object(r, "_generic_rel_terms", shuffled):
        res = lr.resolve(
            dict(input_rel_name=role, pos_graphs=tr[0], neg_graphs=tr[1], max_depth=2)
        )
    ns_elapsed = now() - start
    tok = selected(lr, res)
    tests = list(outside(s))
    exact = bool(
        tok
        and all(check(tok, n, e) == v for g, v in zip(tr, (True, False)) for n, e in g)
    )
    scores = [
        (label(es, FAMILIES[i]), check(tok, ns, es) if tok else None)
        for ns, es in tests
    ]
    return dict(
        seed=s,
        family=FAMILIES[i],
        mode=mode,
        status=res["status"],
        expr=res.get("statement_expr", res.get("expr")),
        exact_fit=exact,
        syntax=res.get("construction_expr") == cases(role)[i].pretty(),
        outside=sum(a == b for a, b in scores),
        positive=sum(a for a, b in scores),
        n=len(scores),
        exams=res["exams"],
        ns=ns_elapsed,
    )


def collision(s):
    rng = Random(s)
    # Small loop-only positives and negatives with equal raw and derived signatures
    # would require opposing labels. Find collisions of two different candidate terms.
    pairs = ([], [])
    for _ in range(20000):
        ns, es = draw(rng, 5, 0.3)
        if target(es, "origin") == target(es, "destination"):
            g = pairs[int(not label(es, "destination"))]
            if len(g) < 2 and (ns, es) not in g:
                g.append((ns, es))
        if min(map(len, pairs)) == 2:
            break
    assert min(map(len, pairs)) == 2
    return pairs


def audit():
    def clean(x):
        return {k: v for k, v in x if k not in ("ms", "total_ms", "v32_bytes")}

    paths = ["docs/concept_autoresearch_cycle62.json", "docs/astra62/replay.json"]
    a, b = [json.loads(Path(x).read_text(), object_pairs_hook=clean) for x in paths]
    assert a == b
    modes = [
        "renamed",
        "operators",
        "reverse",
        "shuffle",
        "irrelevant",
        "distract",
        "unfiltered",
        "ambiguous",
        "contradiction",
    ]
    rows = [challenge(s, i, mode) for s, i, mode in product(SEEDS, range(3), modes)]
    rows.extend(challenge(s, 1, m) for s, m in product(SEEDS, ("prefix", "suffix")))
    return dict(replay_agreement=True, grammar=grammar(), trials=rows)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=1))
