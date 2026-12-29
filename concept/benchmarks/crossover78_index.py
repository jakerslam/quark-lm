"""Existing index only. Synthetic same-scope competitors with and without shared factors."""

import json
import sys
from time import perf_counter as clock
from concept.benchmarks.crossover78 import OUT, E, R, atoms, c, rel, truth


def probe(size, guarded, mode="plain"):
    lr = c._make_learner(size)
    sym = atoms["sym"]
    if guarded:
        # Build a separate synthetic population, never edit validated tokens.
        expressions = [tok.template for tok in lr.graph.lib.tokens.values()]
        from concept.tokens.constructive_reasoner import ConsolidatingLearner

        lr = ConsolidatingLearner(incremental=True)
        lr.dep_ledger = rel.DependencyLedger()
        lr.dep_ledger.attach_library(lr.graph.lib)
        for i, expr in enumerate(expressions):
            if mode == "omit_empty" and expr.args[1].op == "EMPTY":
                continue
            rhs = E("INTER", (sym.args[1], expr.args[1]))
            c._add_custom_pred(lr, str(i), E("SUBSET", (R, rhs)))
    lib = lr.graph.lib
    start = clock()
    if mode == "discover":
        rel.discover_semantic_prerequisites(
            lr,
            counterexample_graphs=c._all_3node_graphs(),
            max_proof_attempts=128,
            proof_strategy="direct_only",
        )
    prep = (clock() - start) * 1000
    start = clock()
    idx = rel.get_cached_prereq_index(lr)
    build = (clock() - start) * 1000
    rows = []
    errors = []
    matches = set(lib.tokens)
    survivors = None
    for i, (nodes, edges) in enumerate(c._all_3node_graphs()):
        expected = sorted(
            k for k, t in lib.tokens.items() if truth(t.template, nodes, edges)
        )
        t = clock()
        ans = rel.query_prereq_index(
            rel.get_cached_prereq_index(lr),
            lib,
            edges,
            {},
            nodes,
            target_var="R",
            ledger=lr.dep_ledger,
            goal=sym,
        )
        indexed = (clock() - t) * 1e6
        t = clock()
        full = sorted(
            k
            for k, v in lib.tokens.items()
            if lib.authorized(k)
            and not lr.dep_ledger.scopes.get(k, "")
            and c.eval_rel_expr(v.template, {"R": edges}, nodes)
        )
        direct = (clock() - t) * 1e6
        if expected != ans["applicable"] or expected != full:
            errors.append(i)
        positive = truth(sym, nodes, edges) and truth(atoms["dense"], nodes, edges)
        if positive and edges and survivors is None:
            survivors = set(ans["applicable"])
        matches.intersection_update(
            expected if positive else set(lib.tokens) - set(expected)
        )
        rows.append(
            [
                len(edges),
                len(expected),
                len(ans["relevant"]),
                ans["leaf_checks"],
                ans["auth_checks"],
                ans["guard_checks"],
                ans["step_evals"],
                indexed,
                direct,
            ]
        )
    return dict(
        mode=mode,
        prep_ms=prep,
        certs=len(lr.dep_ledger.proof_certs),
        common=[x.pretty() for x in idx["common_guards"]],
        groups=len(idx["semantic_groups"]),
        exact=sorted(matches),
        kept=sorted(matches & survivors),
        survivors=len(survivors),
        size=len(lib.tokens),
        guarded=guarded,
        build_ms=build,
        errors=errors,
        rows=rows,
    )


if __name__ == "__main__":
    if "follow" in sys.argv:
        data = [
            probe(100, g, m)
            for g, m in [
                (False, "plain"),
                (False, "discover"),
                (True, "plain"),
                (True, "omit_empty"),
                (True, "discover"),
            ]
        ]
        (OUT / "follow.json").write_text(json.dumps(data))
        sys.exit()
    data = [probe(n, g) for n in [0, 10, 100, 200] for g in (False, True)]
    (OUT / "index.json").write_text(json.dumps(data))
