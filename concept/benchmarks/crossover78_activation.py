"""Exploratory intervention: screen for a previously acquired composite using one positive."""

import json
from time import perf_counter as clock
from concept.benchmarks.crossover78 import c, rel, tasks, OUT, ConsolidatingLearner


def solve(lr, p, n, promote):
    return rel._synthesize_conjunction_guided(
        lr,
        p,
        n,
        promote=promote,
        use_implication_pruning=False,
        early_neg_reject=True,
        use_witness_cache=True,
    )


def measured(learn):
    lr = c._make_rich_learner(9)
    scalar = rel.eval_rel_expr
    calls = 0

    def count(*a, **kw):
        nonlocal calls
        calls += 1
        return scalar(*a, **kw)

    stream = tasks(0, 2000)[:16]
    rel.eval_rel_expr = count
    rows = []
    try:
        for name, p, n in stream:
            calls = 0
            result = solve(lr, p, n, learn)
            rows.append((name, calls, result["candidate_exams"]))
    finally:
        rel.eval_rel_expr = scalar
    return rows


def screen():
    lr = c._make_rich_learner(9)
    stream = tasks(0, 2000)
    _, p, n = stream[0]
    t = clock()
    tid = solve(lr, p, n, True)["promoted_token_id"]
    assert tid and lr.graph.lib.tokens[tid].provenance == "conj_synthesis"
    lr = ConsolidatingLearner.restore(lr.serialize())
    acquisition = (clock() - t) * 1000
    for key, token in c._make_learner(100).graph.lib.tokens.items():
        if key.startswith("tok:x:"):
            c._add_custom_pred(lr, key, token.template)
    rows = []
    for discover in (False, True):
        t = clock()
        if discover:
            rel.discover_semantic_prerequisites(
                lr,
                counterexample_graphs=c._all_3node_graphs(),
                max_proof_attempts=128,
                proof_strategy="direct_only",
            )
        idx = rel.get_cached_prereq_index(lr)
        setup = (clock() - t) * 1000
        lib = lr.graph.lib
        records = []
        for name, pos, neg in stream[1:]:
            if name != "sym dense":
                continue
            ns, es = pos[0]
            t = clock()
            result = rel.query_prereq_index(
                rel.get_cached_prereq_index(lr),
                lib,
                es,
                {},
                ns,
                target_var="R",
                ledger=lr.dep_ledger,
            )
            query = (clock() - t) * 1e6
            t = clock()
            full = sorted(
                k
                for k, v in lib.tokens.items()
                if lib.authorized(k)
                and not lr.dep_ledger.scopes.get(k)
                and c.eval_rel_expr(v.template, {"R": es}, ns)
            )
            direct = (clock() - t) * 1e6
            assert full == result["applicable"]
            records.append(
                [len(full), result["leaf_checks"], tid in full, query, direct]
            )
        rows.append(
            dict(setup_ms=setup, certs=len(lr.dep_ledger.proof_certs), records=records)
        )
    return dict(acquisition_ms=acquisition, size=len(lib.tokens), id=tid, rows=rows)


if __name__ == "__main__":
    (OUT / "activation.json").write_text(
        json.dumps(dict(control=measured(False), reuse=measured(True), screen=screen()))
    )
