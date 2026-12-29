"""Count public relational evaluations during ordinary discovery, outside timed runs."""
from unittest.mock import patch
import json
from run import base, schedule, training, label, b, r


def count():
    l = base()
    rows = []
    for kind, target in schedule(760)[:4]:
        l = b.ConsolidatingLearner.restore(l.serialize())
        obs = training()
        req = dict(pos_graphs=[], neg_graphs=[], promote=True, synthesize_conjunction=True,
                   discover_after_promote=True, max_proof_attempts=16, max_internal_prover_calls=16)
        for ns, es in obs:
            req['pos_graphs' if label(target, es) else 'neg_graphs'].append((ns, es))
        original = r.discover_semantic_prerequisites
        evaluate = r.eval_rel_expr
        calls = 0

        def counted(*args, **kw):
            nonlocal calls
            calls += 1
            return evaluate(*args, **kw)

        def observe(*args, **kw):
            with patch.object(r, 'eval_rel_expr', counted):
                return original(*args, **kw)

        with patch.object(r, 'discover_semantic_prerequisites', observe):
            d = l.resolve(req)['discovery']
        rows.append(dict(target=target, evaluations=calls, tokens=len(l.graph.lib.tokens),
                         proofs=d['verified_certs'], prover_calls=d['internal_prover_calls'],
                         skipped=d['skipped_known_failed']))
    return rows


if __name__ == '__main__':
    print(json.dumps(count(), indent=1))
