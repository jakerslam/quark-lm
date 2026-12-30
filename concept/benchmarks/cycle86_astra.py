"""Mixed ordering and application to verified group skipping."""

import json
from random import Random
from time import process_time as now
from concept.benchmarks.cycle86_reference import (
    OUT,
    task,
    G,
    rel,
    solve,
    _make_learner,
    effective,
)
from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs
from concept.benchmarks.autoresearch_cycle79 import _add_rel


def experiment(seed, arm):
    lr = _make_learner(40)
    for i in range(1, 6):
        _add_rel(lr, f"mix{i}", task(seed, i, False))
    ids = list(lr.graph.lib.tokens)
    Random(seed).shuffle(ids)
    before = now()
    trace = []
    # Ordinary mixed goals. No record identified by the evaluator as suitable.
    for k in ids:
        p = rel.canon_rel_expr(lr.graph.lib.tokens[k].template)
        if arm == "none":
            break
        ops, pf, calls = solve(p, G, arm, lr.dep_ledger.strategy_records)
        ok = bool(pf and lr.dep_ledger.record_proof_cert(k, G, pf, rel.verify_proof))
        if arm == "macro":
            ops = effective(p, ops)
        if (
            ok
            and ops
            and arm in ("signature", "macro", "learned")
            and not any(x["ops"] == ops for x in lr.dep_ledger.strategy_records)
        ):
            lr.dep_ledger.strategy_records.append(
                dict(
                    sig=str(rel.proof_strategy_signature(p, G)), ops=ops, succ=1, att=1
                )
            )
        trace.append([k, calls, ops, ok])
    lr = lr.restore(lr.serialize())
    index = rel.get_cached_prereq_index(lr)
    setup = now() - before
    measurements = []
    lib = lr.graph.lib
    for ns, es in _all_3node_graphs():
        ref = sorted(
            k
            for k, v in lib.tokens.items()
            if rel.eval_rel_expr(v.template, {"R": es}, ns, shared=False)
        )
        t = now()
        ans = rel.query_prereq_index(
            rel.get_cached_prereq_index(lr),
            lib,
            es,
            {},
            ns,
            target_var="R",
            ledger=lr.dep_ledger,
        )
        elapsed = now() - t
        assert ref == ans["applicable"]
        measurements.append(
            [ans["leaf_checks"], ans["semantic_excluded_count"], elapsed]
        )
    return dict(
        seed=seed,
        arm=arm,
        setup=setup,
        trace=trace,
        queries=measurements,
        certs=len(lr.dep_ledger.proof_certs),
        strategies=lr.dep_ledger.strategy_records,
    )


if __name__ == "__main__":
    data = [
        experiment(seed, arm)
        for seed in range(8401, 8406)
        for arm in ("none", "atomic", "rewrite", "signature")
    ]
    (OUT / "astra_reproduction.json").write_text(json.dumps(data))
    for name, arms in [
        ("fallback", ["fallback"]),
        ("mixed_controls", ["macro", "learned"]),
    ]:
        data = [experiment(seed, arm) for seed in range(8401, 8406) for arm in arms]
        (OUT / (name + ".json")).write_text(json.dumps(data))
