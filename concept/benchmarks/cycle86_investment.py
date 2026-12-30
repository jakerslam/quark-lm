"""Ordinary selection stream exercises the existing cost trigger."""

import json
from time import process_time, perf_counter

from concept.benchmarks.cycle86_reference import task, _make_learner, rel
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs


def stream(seed, enabled, requests):
    learner = _make_learner()
    for level in range(1, 6):
        _add_rel(learner, f"mix{level}", task(seed, level, False), "stream")
    rows = []
    tail_cpu = 0
    for i, (nodes, edges) in enumerate(_all_3node_graphs()[:requests]):
        if i == 16:
            _add_rel(learner, "new", task(seed, 4, True), "stream")
        if i == 24:
            learner.dep_ledger.revise_on_contradiction("mix1")
        lib = learner.graph.lib
        expected = sorted(
            tid
            for tid, token in lib.tokens.items()
            if lib.authorized(tid)
            and learner.dep_ledger.scopes.get(tid) == "stream"
            and rel.eval_rel_expr(token.template, {"R": edges}, nodes, shared=False)
        )
        start = process_time()
        wall = perf_counter()
        answer = learner.resolve(
            dict(
                mode="select_applicable",
                scope="stream",
                nodes=nodes,
                target_edges=edges,
                target_var="R",
                env={},
                auto_discover_on_cost=enabled,
                reflective_mode="learned",
                include_rel_lhs=True,
                promote_discovered_goals=True,
            )
        )
        elapsed = process_time() - start
        tail_cpu += elapsed
        # Discovery may publish an independently verified new token after this selection.
        assert answer["applicable"] == expected
        rows.append(
            dict(
                cpu=elapsed,
                wall=perf_counter() - wall,
                discovery=answer.get("discovery"),
                leaves=answer["leaf_checks"],
                survivors=len(expected),
            )
        )
    start = process_time()
    snapshot = learner.serialize()
    learner = learner.restore(snapshot)
    return dict(
        seed=seed,
        enabled=enabled,
        rows=rows,
        cpu=tail_cpu + process_time() - start,
        bytes=len(snapshot),
        observations=len(learner.dep_ledger.reflective_observations.get("stream", ())),
        certs=len(learner.dep_ledger.proof_certs),
    )


if __name__ == "__main__":
    scenarios = [
        stream(seed, enable, n)
        for seed in range(8401, 8406)
        for n in (2, 32)
        for enable in (False, True)
    ]
    with open("docs/cycle86/investment.json", "w") as f:
        json.dump(scenarios, f)
