"""Exploratory controls separating role binding, feasibility and semantics."""

from itertools import product
import json
from random import Random
from unittest.mock import patch
from . import composition as c
from .composition import E, r, trial, examples, attempt, task, join


def words(names):
    atoms = [E("REL", (x,)) for x in names]
    atoms.extend([E("CONV", (a,)) for a in atoms])
    for k in range(1, 8):
        for seq in product(atoms, repeat=k):
            term = seq[0]
            for atom in seq[1:]:
                term = E("COMP", (term, atom))
            yield term


def control(lr, names, arm, blocked):
    for term in words(names):
        for lhs in [E("COMP", (term, term)), E("CONV", (term,))]:
            yield E("SUBSET", (lhs, term)), (), None


def conditioned(data, counts):
    # Both learned schema families here map the empty set to true.
    # A missing join witness on a negative precludes both before constructing COMP.
    def generate(lr, names, arm, blocked):
        props = [t for t in r.rel_tokens_in_lib(lr.graph) if t.template.op == "SUBSET"]
        schemas = [t for t in props if t.template.args[1].op == "REL"]
        x = E("REL", (names[0],))
        ops = [(E("REL", (name,)), None) for name in names] + [
            (r.subst_rel(t.template.args[1], t.param_names[0], x), t.immutable_id)
            for t in props
            if t.template.args[1].op != "REL"
        ]
        n, env, _ = next(row for row in data[0] if not row[2])
        limits = []
        for a, i in ops:
            es = r.eval_rel_expr(a, env, n)
            limits.append(({u for u, v in es}, {v for u, v in es}))
        for i, j in product(range(len(ops)), repeat=2):
            if limits[i][1].isdisjoint(limits[j][0]):
                counts["eliminated"] += len(schemas)
                continue
            a, u = ops[i]
            b, v = ops[j]
            z = E("COMP", (a, b))
            for t in schemas:
                yield (
                    r.subst_rel(t.template, t.param_names[0], z),
                    tuple(dict.fromkeys(x for x in [u, v] if x)),
                    t.immutable_id,
                )

    return generate


def repeat(s):
    rng = Random(s)
    blob = ""
    for k in (1, 2, 4, "origin", "sym"):
        blob, _ = attempt(blob, task(s, k), str(rng.getrandbits(40)), "stock")
    rows = []
    for k in (3, 5, "named", "mixed", "sym2", "origin", "destination"):
        names = [str(rng.getrandbits(48)) for _ in range(2 if k == "named" else 1)]
        data = examples(s, k, names)
        counts = {"eliminated": 0}
        a = trial(blob, names, data, "pair")
        with patch.object(c, "candidates", conditioned(data, counts)):
            b = trial(blob, names, data, "filter")
        with patch.object(c, "candidates", control):
            d = trial("", names, data, "wide")
        rows.append(dict(task=k, pair=a, filtered=b, words=d, **counts))
    return dict(seed=s, rows=rows)


def everyday():
    # Supplied observations encode job -> resource and resource -> release event.
    ns = set("abcdefg")
    names = ["r17", "r43"]
    demos = [
        (
            {"r43": {("a", "d"), ("b", "e")}, "r17": {("d", "f"), ("e", "g")}},
            {("a", "f"), ("b", "g")},
        ),
        ({"r43": {("a", "e"), ("c", "d")}, "r17": {("e", "g")}}, {("a", "g")}),
    ]
    from itertools import islice

    fits = [
        t
        for t in islice(words(names), 20)
        if all(r.eval_rel_expr(t, env, ns) == label for env, label in demos)
    ]
    assert len(fits) == 1
    env = {"r43": {("c", "d"), ("b", "d"), ("a", "e")}, "r17": {("d", "g")}}
    states = []
    for edges in [{("d", "g")}, {("d", "f")}, {("d", "f"), ("e", "g")}]:
        env["r17"] = edges
        result = r.eval_rel_expr(fits[0], env, ns)
        assert result == join(env["r43"], env["r17"])
        states.append(
            dict(
                inputs={k: sorted(v) for k, v in env.items()},
                derived=sorted(result),
                unbound_by_inspector=sorted(set("abc") - {u for u, v in result}),
            )
        )
    return dict(expression=fits[0].pretty(), states=states)


if __name__ == "__main__":
    print(
        json.dumps(
            dict(everyday=everyday(), runs=[repeat(s) for s in range(63101, 63106)])
        )
    )
