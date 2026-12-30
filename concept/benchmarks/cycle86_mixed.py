"""Astra's 54 predicates through the production discovery and selection API."""

import json
import random
import subprocess
import sys
import time

from concept.benchmarks import cycle86_reference as fixture
from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs
from concept.benchmarks.autoresearch_cycle79 import _add_rel

r = fixture.rel
OUT = "docs/cycle86/mixed.json"


def restore_worker():
    learner = fixture._make_learner().restore(sys.stdin.read())
    report = learner.resolve(
        dict(
            mode="discover_prerequisites",
            candidate_goals=[fixture.G],
            reflective_mode="learned",
            proof_strategy="direct_only",
            max_direct_steps=64,
            max_proof_attempts=54,
            max_internal_prover_calls=648,
        )
    )
    print(
        json.dumps(
            dict(
                report=report,
                supports=sum(
                    map(len, learner.dep_ledger.reflective_observations.values())
                ),
            )
        )
    )


def probe(seed, arm):
    learner = fixture._make_learner(40)
    for i in range(1, 6):
        _add_rel(learner, f"mix{i}", fixture.task(seed, i, False))
    graphs = _all_3node_graphs()
    expected = [
        sorted(
            tid
            for tid, tok in learner.graph.lib.tokens.items()
            if r.eval_rel_expr(tok.template, {"R": e}, n, shared=False)
        )
        for n, e in graphs
    ]
    start = time.process_time()
    wall = time.perf_counter()
    report = {}
    if arm == "rewrite":
        ids = sorted(learner.graph.lib.tokens)
        calls = 0
        for tid in ids:
            expr = r.canon_rel_expr(learner.graph.lib.tokens[tid].template)
            _, proof, used = fixture.solve(expr, fixture.G, "fallback", ())
            calls += used
            if proof:
                learner.dep_ledger.record_proof_cert(
                    tid, fixture.G, proof, r.verify_proof
                )
        report["internal_prover_calls"] = calls
    elif arm != "none":
        report = learner.resolve(
            dict(
                mode="discover_prerequisites",
                candidate_goals=[fixture.G],
                reflective_mode=arm,
                proof_strategy="direct_only",
                max_direct_steps=64,
                max_proof_attempts=54,
                max_internal_prover_calls=648,
            )
        )
    fresh = None
    serial_start = time.process_time()
    snapshot = learner.serialize()
    save = time.process_time() - serial_start
    restore_start = time.process_time()
    learner = learner.restore(snapshot)
    restored = time.process_time() - restore_start
    setup = time.process_time() - start
    setup_wall = time.perf_counter() - wall
    if arm == "learned" and seed == 8401:
        fresh = json.loads(
            subprocess.check_output(
                [sys.executable, "-m", "concept.benchmarks.cycle86_mixed", "restore"],
                input=snapshot,
                text=True,
            )
        )
    order = list(range(512))
    random.Random(seed).shuffle(order)
    stream = []
    cpu = wall = 0
    for j, i in enumerate(order * 4, 1):
        n, e = graphs[i]
        begin = time.process_time()
        real = time.perf_counter()
        result = learner.resolve(
            dict(
                mode="select_applicable",
                nodes=n,
                target_edges=e,
                env={},
                target_var="R",
            )
        )
        cpu += time.process_time() - begin
        wall += time.perf_counter() - real
        assert result["applicable"] == expected[i]
        stream.append(
            [
                cpu,
                wall,
                result["leaf_checks"],
                result["semantic_excluded_count"],
                len(expected[i]),
            ]
        )
    return dict(
        seed=seed,
        arm=arm,
        report=report,
        setup_cpu=setup,
        setup_wall=setup_wall,
        save_cpu=save,
        restore_cpu=restored,
        bytes=len(snapshot.encode()),
        fresh=fresh,
        certs=len(learner.dep_ledger.proof_certs),
        stream=stream,
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["restore"]:
        restore_worker()
    else:
        rows = []
        for seed in range(8401, 8406):
            order = ["none", "off", "learned", "native", "rewrite"]
            for arm in order[:: (-1) ** seed]:
                rows.append(probe(seed, arm))
                print(seed, arm, rows[-1]["certs"], flush=True)
        with open(OUT, "w") as f:
            json.dump(rows, f)
