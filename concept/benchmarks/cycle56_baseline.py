"""Read-only Cycle 55 replay and independent correction."""

import json
from fractions import Fraction as F
from itertools import chain, product
from pathlib import Path
from time import perf_counter_ns as now
from unittest.mock import patch

from concept.benchmarks import autoresearch_cycle55 as old
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner as Learner


def profile(lazy):
    start = now()
    lr = Learner(incremental=True, lazy_index=lazy)
    x = E("VAR", ("x",))
    tid = None
    rows = []
    for i in range(1, 13):

        def truth(v):
            return v * v + sum(range(2, i + 1))

        body = E("MUL", (x, x)) if i == 1 else E("ADD", (E("CALL", (tid, x)), i))
        t = now()
        tid = lr.promote(
            str(i), body, ("x",), [({"x": F(v)}, F(truth(v))) for v in (2, 3, 5)]
        )
        assert tid
        promoted = now()
        raw = lr.serialize()
        serialized = now()
        restored = Learner.restore(raw, incremental=True)
        loaded = now()
        for lib in (lr.graph.lib, restored.graph.lib):
            for v in (-7, 0, 4):
                got = eval_math_expr(E("CALL", (tid, F(v))), {}, lib, _max_depth=64)
                assert isinstance(got, F) and got == truth(v)
        rows.append(
            dict(
                gen=i,
                tid=tid,
                bytes=len(raw.encode()),
                promote=promoted - t,
                serialize=serialized - promoted,
                restore=loaded - serialized,
                verify=now() - loaded,
            )
        )
    t = now()
    assert lr.ensure_index() is not None
    return dict(
        ns=now() - start,
        first_index_ns=now() - t,
        index_seconds=lr.index_seconds,
        rows=rows,
    )


def run():
    historical = json.loads(Path("docs/concept_autoresearch_cycle55.json").read_text())
    result = {}
    for length, seeds in ((100, (61, 62, 63)), (300, (61, 62))):
        key = f"longitudinal_{length * len(seeds)}"
        replay = old.run_scheduling_longitudinal_tournament(length, seeds)
        for arm, record in replay.items():
            for field, v in record.items():
                if field != "ms":
                    assert historical[key][arm][field] == v
        result[key] = replay

    def raw(a, b, **kw):
        return chain((("acq", e) for e in a), (("found", e) for e in b))

    with patch.object(old, "interleaved_candidate_stream", raw):
        result["raw_front"] = old.run_scheduling_longitudinal_tournament(300, (61, 62))[
            "B_frontloaded_hier"
        ]
    with patch.object(old, "_acq_seed_stream", lambda seeds: iter(())):
        result["dedup_only"] = old.run_scheduling_longitudinal_tournament(
            300, (61, 62)
        )["B_frontloaded_hier"]
    result["targets"] = {}
    for seed in (61, 62):
        stream = old._make_longitudinal_stream(300, seed)
        result["targets"][seed] = [
            len({(i, j) for _, _, i, j in stream}),
            len(
                {
                    tuple(fn(s, a) for s, a in product(range(-4, 5), repeat=2))
                    for _, fn, _, _ in stream
                }
            ),
        ]
    calls = []
    original = Learner.promote

    def capture(self, *args, **kw):
        tid = original(self, *args, **kw)
        calls.append(bool(tid))
        return tid

    with patch.object(Learner, "promote", capture):
        old.run_persistence_and_index_profile()
    result["legacy_promoted"] = calls
    result["corrected"] = [
        dict(eager=profile(False), lazy=profile(True)) for _ in range(3)
    ]
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
