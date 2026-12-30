"""Exact conventional postings versus production prerequisite selection."""

from collections import defaultdict
import json
import platform
import tracemalloc
from time import process_time, perf_counter

from concept.benchmarks.cycle86_scaling import diverse, insert, panel, r, _make_learner


def probe():
    cases = diverse(10000)
    graphs = list(panel(8605, 6, 24))
    graphs.extend([(set(range(6)), set()), (set(range(6)), {(0, 1)})])
    learner = _make_learner()
    prior = 0
    for n in (100, 1000, 10000):
        start = process_time()
        for i in range(prior, n):
            insert(learner, i, cases[i])
        acquisition = process_time() - start
        prior = n
        lib = learner.graph.lib
        start = process_time()
        names = sorted(lib.tokens)
        postings = defaultdict(int)
        for position, name in enumerate(names):
            predicate = r.canon_rel_expr(lib.tokens[name].template)
            for rhs in r._extract_conjuncts(predicate.args[1]):
                atom = r.E("SUBSET", (predicate.args[0], rhs))
                postings[atom] |= 1 << position
        conventional_setup = process_time() - start

        def indexed(nodes, edges):
            exclude = 0
            memo = {}
            for atom, members in postings.items():
                if not r._eval_rel(atom, {"R": edges}, nodes, memo, None):
                    exclude |= members
            remaining = ((1 << len(names)) - 1) ^ exclude
            result = []
            while remaining:
                flag = remaining & -remaining
                tid = names[flag.bit_length() - 1]
                if lib.authorized(tid) and not learner.dep_ledger.scopes.get(tid, ""):
                    result.append(tid)
                remaining ^= flag
            return result, len(postings)

        def production(nodes, edges):
            answer = learner.resolve(
                dict(
                    mode="select_applicable",
                    nodes=nodes,
                    target_edges=edges,
                    env={},
                    target_var="R",
                )
            )
            return answer["applicable"], answer["leaf_checks"]

        start = process_time()
        r.get_cached_prereq_index(learner)
        production_setup = process_time() - start
        records = []
        for j, (nodes, edges) in enumerate(graphs):
            expected = [
                tid
                for tid in names
                if r.eval_rel_expr(
                    lib.tokens[tid].template, {"R": edges}, nodes, shared=False
                )
            ]
            row = dict(graph=j, edges=len(edges), applicable=len(expected))
            methods = {"postings": indexed, "production": production}
            for repetition in range(3):
                for name in list(methods)[:: (-1) ** (repetition + j)]:
                    fn = methods[name]
                    start, wall = process_time(), perf_counter()
                    result, count = fn(nodes, edges)
                    elapsed = [process_time() - start, perf_counter() - wall, count]
                    assert result == expected, (n, j, name)
                    row.setdefault(name, []).append(elapsed)
            if j in (0, 24, 25):
                for name, fn in methods.items():
                    tracemalloc.start()
                    fn(nodes, edges)
                    row[name + "_peak_bytes"] = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
            records.append(row)
        print(
            json.dumps(
                dict(
                    n=n,
                    total=len(names),
                    clauses=len(postings),
                    acquisition=acquisition,
                    canonical=len(
                        {r.canon_rel_expr(t.template) for t in lib.tokens.values()}
                    ),
                    certs=len(learner.dep_ledger.proof_certs),
                    setup=[production_setup, conventional_setup],
                    rows=records,
                    python=platform.python_version(),
                )
            ),
            flush=True,
        )


if __name__ == "__main__":
    probe()
