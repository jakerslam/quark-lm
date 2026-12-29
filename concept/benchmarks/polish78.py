"""Run by absolute path with PYTHONPATH=. PYTHONHASHSEED=0 in each checkout."""
import hashlib
import json
import subprocess
import time
import tracemalloc

from concept.benchmarks.autoresearch_cycle77 import _make_learner, _all_3node_graphs, E, eval_rel_expr
from concept.tokens.relations import _synthesize_conjunction_guided, discover_semantic_prerequisites


def run():
    graphs = _all_3node_graphs()
    x = E("REL", ("R",))
    preds = [E("SUBSET", (x, rhs)) for rhs in
             (E("CONV", (x,)), E("COMP", (x, x)), E("ID", ()))]
    labels = [[eval_rel_expr(p, {"R": es}, ns) for p in preds] for ns, es in graphs]
    result = {"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "pairs": [], "ms": {}}

    def measure(key, fn):
        start = time.perf_counter_ns()
        out = fn()
        result["ms"].setdefault(key, []).append((time.perf_counter_ns() - start) / 1e6)
        return out

    def record(reply):
        snapshot = measure("save", lr.serialize)
        result["pairs"].append([hashlib.sha256(s.encode()).hexdigest()
                                for s in (repr(reply), snapshot)])

    for mask in range(16):
        lr = _make_learner(12)
        lr.seconds = lr.index_seconds = 0.0
        for i in range(17):
            pos, neg = [], []
            for g, row in zip(graphs, labels):
                (pos if row[i % 3] and row[(i // 3) % 3] else neg).append(g)
            record(measure("solve", lambda: _synthesize_conjunction_guided(
                lr, pos[:4+i], neg[-12-i:], promote=bool(mask & 1),
                pos_prefilter=bool(mask & 2), use_implication_pruning=bool(mask & 4),
                dedup_canonical=bool(mask & 8))))
    lr = _make_learner(24)
    lr.seconds = lr.index_seconds = 0.0

    def discover():
        return discover_semantic_prerequisites(lr, counterexample_graphs=graphs,
                                               max_proof_attempts=4)
    for _ in range(4):
        record(measure("discover", discover))
    tracemalloc.start()
    discover()
    result["peak_discovery_bytes"] = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    lr = _make_learner()
    lr.seconds = lr.index_seconds = 0.0
    lr.dep_ledger.failed_proofs.extend(
        dict(premise_key=str(i), goal_key="x", scope="", max_steps=200, helper_count=0)
        for i in range(5000))
    for _ in range(3):
        record(measure("history", lambda: discover_semantic_prerequisites(
            lr, counterexample_graphs=graphs[:128], max_proof_attempts=32)))
    tracemalloc.start()
    discover_semantic_prerequisites(lr, counterexample_graphs=graphs[:128], max_proof_attempts=32)
    result["peak_history_bytes"] = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    print(json.dumps(result))


if __name__ == "__main__":
    run()
