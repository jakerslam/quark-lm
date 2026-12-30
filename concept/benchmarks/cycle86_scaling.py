"""Independent Cycle 80 probe. Run with repository root on PYTHONPATH."""

import itertools as it
import json
import random
import sys
from collections import defaultdict
from statistics import median
from time import process_time, perf_counter
import tracemalloc
from unittest.mock import patch

from concept.benchmarks.autoresearch_cycle80 import (
    _add_rel,
    _make_learner,
    _all_3node_graphs,
)
from concept.tokens import relations as r

E = r.E
R = E("REL", ("R",))
T = E("TOP", ())
C = E("CONV", (R,))
canon = r.canon_rel_expr


def path(w):
    a = C if w[0] == "-" else R
    return a if len(w) == 1 else E("COMP", (a, path(w[1:])))


def atom(term):
    return canon(E("SUBSET", (R, term)))


def pair(a, b):
    return atom(E("INTER", (a.args[1], b.args[1])))


def panel(seed, n, count):
    rng = random.Random(seed)
    seen = set()
    edges = list(it.product(range(n), repeat=2))
    while len(seen) < count:
        p = rng.uniform(0.08, 0.65)
        es = frozenset(e for e in edges if rng.random() < p)
        if es not in seen:
            seen.add(es)
            yield set(range(n)), set(es)


def holds(a, g):
    return r.eval_rel_expr(a, {"R": g[1]}, g[0])


def req(a, graphs, k):
    pos = [g for g in graphs if holds(a, g)][:k]
    neg = [g for g in graphs if not holds(a, g)][:k]
    assert len(pos) == len(neg) == k
    return dict(
        synthesize_conjunction=True,
        pos_graphs=pos,
        neg_graphs=neg,
        use_witness_cache=False,
        max_arity=2,
    )


def ms():
    return process_time() * 1000


def diverse(n):
    graphs = _all_3node_graphs() + list(panel(80, 6, 1200))
    clauses = [
        atom(path("".join(w))) for k in range(2, 9) for w in it.product("+-", repeat=k)
    ]
    masks = [0] * len(clauses)
    for i, (ns, es) in enumerate(graphs):
        memo = {}
        row = [r._eval_rel(a, {"R": es}, ns, memo, None) for a in clauses]
        for j, ok in enumerate(row):
            if ok:
                masks[j] |= 1 << i
    pairs = list(it.combinations(range(len(masks)), 2))
    random.Random(810).shuffle(pairs)
    seen = set(masks)
    result = []
    for i, j in pairs:
        mask = masks[i] & masks[j]
        if mask not in seen:
            seen.add(mask)
            result.append((clauses[i], clauses[j]))
            if len(result) == n:
                break
    print(
        "clauses, distinct vectors, distinct pairs",
        len(clauses),
        len(set(masks)),
        len(result),
        file=sys.stderr,
    )
    return result


def structural(l, scope):
    # Identical retrieval machinery. Only the source of edges changes.
    edges = defaultdict(set)
    for tid, t in l.graph.lib.tokens.items():
        if not l.graph.lib.authorized(tid) or l.dep_ledger.scopes.get(tid, "") != scope:
            continue
        a = canon(t.template)
        if a.op == "SUBSET" and a.args[1].op == "INTER":
            edges[a].update(
                canon(E("SUBSET", (a.args[0], c)))
                for c in r._extract_conjuncts(a.args[1])
            )
    return edges


def view(l, query, source=None):
    l._rel_org_cache = {}
    start = ms()
    if source:
        with patch.object(r, "_extract_verified_implications", source):
            l.resolve(query)
    else:
        l.resolve(query)
    return l._rel_org_cache, ms() - start


def key(res):
    return res["status"], res["combined_expr"], res["conjunction"]


def compare(l, queries, views, reps=5):
    rows = {}
    for name, q in queries.items():
        # No screening or implication pruning in the independent exhaustive control.
        ref = l.resolve(
            dict(
                q,
                use_org_cache=False,
                use_implication_pruning=False,
                use_prereq_screening=False,
                derive_compound_bits=True,
            )
        )
        assert ref["combined_expr"], (name, ref)
        times = defaultdict(list)
        details = {}
        for i in range(reps):
            for k in (list(views) if i % 2 == 0 else list(views)[::-1]):
                l._rel_org_cache = views[k]
                start = ms()
                wall = perf_counter()
                res = l.resolve(q)
                details.setdefault(k, {}).setdefault("wall_ms", []).append(
                    (perf_counter() - wall) * 1000
                )
                times[k].append(ms() - start)
                assert res["org_cache_hit"] and key(res) == key(ref), (
                    name,
                    k,
                    key(res),
                    key(ref),
                )
                details[k].update(
                    {
                        f: res[f]
                        for f in (
                            "atoms_excluded_by_prereq",
                            "atoms_evaluated_on_pos",
                            "prereqs_evaluated",
                            "candidate_exams",
                        )
                    }
                )
                details[k]["ms"] = times[k]
        for k, v in views.items():
            l._rel_org_cache = v
            tracemalloc.start()
            l.resolve(q)
            details[k]["peak_bytes"] = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
        rows[name] = dict(
            answer=ref["combined_expr"],
            exhaustive=ref["atoms_evaluated_on_pos"],
            arms=details,
        )
        print(
            name,
            [
                (k, round(median(v["ms"]), 2), v["atoms_evaluated_on_pos"])
                for k, v in details.items()
            ],
            file=sys.stderr,
        )
    return rows


def insert(l, i, parts):
    a = pair(*parts)
    tid = f"tok:z:{i:06}"
    _add_rel(l, tid, a)
    assert r._record_construction_inherited_certs(l, tid, a, parts, "") == (2, 0)
    return tid, a


def probes(cases):
    queries = {
        "dense": req(atom(path("++")), _all_3node_graphs(), 12),
        "symmetric": req(atom(C), _all_3node_graphs(), 12),
        "mixed": req(pair(*cases[0]), list(panel(880, 5, 512)), 12),
    }
    # Deliberately permissive positive that satisfies all walk clauses.
    queries["broad"] = dict(
        queries["dense"],
        pos_graphs=[_all_3node_graphs()[-1]],
        neg_graphs=[_all_3node_graphs()[2]],
    )
    return queries


def scaling():
    cases = diverse(10000)
    l = _make_learner()
    queries = probes(cases)
    last = 0
    for n in sorted(set([100, 1000, len(cases)])):
        if n > len(cases):
            continue
        start = ms()
        for i in range(last, n):
            insert(l, i, cases[i])
        last = n
        setup = ms() - start
        start = ms()
        snapshot = l.serialize()
        save = ms() - start
        print("built", n, round(setup), file=sys.stderr)
        proof, cold = view(l, queries["dense"])
        syntax, struct = view(l, queries["dense"], structural)
        v = proof["", "R"][1]
        assert key(l.resolve(queries["dense"])) == key(
            l.resolve(dict(queries["dense"], use_org_cache=False))
        )
        results = compare(l, queries, {"proof": proof, "structural": syntax})
        print(
            json.dumps(
                dict(
                    n=n,
                    increment_ms=setup,
                    proof_cold=cold,
                    struct_cold=struct,
                    families=len(v["shared_prereqs"]),
                    save_ms=save,
                    snapshot_bytes=len(snapshot.encode()),
                    queries=results,
                )
            ),
            flush=True,
        )


if __name__ == "__main__":
    scaling()
