"""Run only against the unchanged pre-64 resolver. Times in ns."""

import json
from random import Random
from time import perf_counter_ns as now
from .. import pre64 as p


def parts(seed):
    rng = Random(seed)
    data = [(k, str(rng.getrandbits(42)), p.task(seed, k)) for k in p.SETS["chain"]]
    results = []
    for _ in range(4):
        raw = ""
        start = now()
        exp = p.Experiment("stock", False)
        rows = []
        for k, role, (tr, v, audit) in data:
            row = {"execute": 0, "promotion": 0}

            def timed(key, fn):
                def measured(*a, **kw):
                    t = now()
                    answer = fn(*a, **kw)
                    row[key] += now() - t
                    return answer

                return measured

            exp.resolve.__globals__.update(
                eval_rel_expr=timed("execute", exp.evaluate),
                _promote_rel_token=timed("promotion", p.r._promote_rel_token),
            )
            a = now()
            lr = p.Learner.restore(raw) if raw else p.Learner(incremental=True)
            b = now()
            exp.prepare(lr)
            result = exp.discover(lr, tr, role)
            c = now()
            tok = p.selected(lr, result)

            def check(t, grp):
                return all(
                    p.r.eval_rel_expr(t.template, {t.param_names[0]: e}, n) == v
                    for n, e, v in grp
                )

            assert check(tok, tr + v)
            d = now()
            raw = lr.serialize()
            fork = p.Learner.restore(raw)
            e = now()
            assert check(fork.graph.lib.tokens[tok.immutable_id], audit)
            f = now()
            fork.dep_ledger.revise_on_contradiction(tok.immutable_id)
            g = now()
            row.update(
                k=k,
                search=c - b - row["execute"] - row["promotion"],
                verify=d - c + f - e,
                persistence=b - a + e - d,
                revision=g - f,
            )
            rows.append(row)
        results.append(dict(seed=seed, total=now() - start, rows=rows))
    return results[1:]


if __name__ == "__main__":
    print(json.dumps([parts(s) for s in p.SEEDS]))
