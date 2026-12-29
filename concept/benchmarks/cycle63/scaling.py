"""Synthetic role aliases. Snapshot-only index, rebuilt on each changed library."""

from time import perf_counter_ns as clock
from unittest.mock import patch
import json
import resource
from ..astra62.pressure import task, seed, Learner, E, r, probe
from .composition import SEEDS


def groups(lr):
    by = {}
    for t in r.rel_tokens_in_lib(lr.graph):
        if t.template.op != "SUBSET" or len(t.param_names) != 1:
            continue
        role = t.param_names[0]
        key = (
            lr.dep_ledger.scopes.get(t.immutable_id, ""),
            r.subst_rel(t.template, role, E("REL", ("_",))),
        )
        by.setdefault(key, []).append(t.immutable_id)
    return list(by.values())


def test(s, n, indexed):
    data = task(s, 2)
    start = clock()
    lr, root = seed()
    for i in range(n):
        name = f"z{s}_{i}"
        x = E("REL", (name,))
        left = E("CONV", (x,)) if i % 3 else E("COMP", (x, E("COMP", (x, x))))
        r._promote_rel_token(lr, E("SUBSET", (left, x)), name, 1)
    a = clock()
    raw = lr.serialize()
    b = clock()
    restored = Learner.restore(raw)
    c = clock()
    setup = []
    results = []
    original = r.rel_tokens_in_lib
    for current in (restored, lr):
        t = clock()
        buckets = groups(current) if indexed else []
        setup.append(clock() - t)

        def view(graph, include_refuted=False):
            if not indexed or include_refuted:
                return original(graph, include_refuted=include_refuted)
            return [graph.lib.tokens[ids[0]] for ids in buckets]

        t = clock()
        with patch.object(r, "rel_tokens_in_lib", view):
            info = probe(current, data)
        info.update(
            ns=clock() - t,
            recall=int(info["parent"] == root),
            precision=int(info["parent"] == root) / info["scanned"],
        )
        results.append(info)
    d = clock()
    lr.dep_ledger.revise_on_contradiction(root)
    e = clock()
    if indexed:
        groups(lr)
    f = clock()
    return dict(
        seed=s,
        n=n,
        indexed=indexed,
        acquire=a - start,
        serialize=b - a,
        restore=c - b,
        indexes=setup,
        cold=results[0],
        live=results[1],
        revision=e - d,
        rebuild=f - e,
        total=f - start,
        bytes=len(raw.encode()),
        rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            [
                test(s, n, b)
                for n in (0, 10, 100, 1000, 10000)
                for s in SEEDS
                for b in (False, True)
            ]
        )
    )
