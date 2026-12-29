"""Fixed-library probe for repeated unsuccessful proof attempts."""
import json
from unittest.mock import patch
from run import b, r, label, training, ms


def replay(restart):
    train = training()[:128]
    req = dict(pos_graphs=[], neg_graphs=[], synthesize_conjunction=True,
               promote=True, discover_after_promote=True,
               max_internal_prover_calls=16, max_proof_attempts=16)
    for ns, es in train:
        req['pos_graphs' if label(('sym', 'dense'), es) else 'neg_graphs'].append((ns, es))
    l = b._make_base_learner()
    original = r.derive_implication_proof
    history = []
    for _ in range(8):
        if restart:
            l = b.ConsolidatingLearner.restore(l.serialize())
        attempts = []

        def trace(p, g, **kw):
            proof = original(p, g, **kw)
            attempts.append([p.pretty(), g.pretty(), kw, bool(proof)])
            return proof

        with patch.object(r, 'derive_implication_proof', trace):
            start = ms()
            result = l.resolve(req)
            elapsed = ms()-start
        d = result['discovery']
        assert d['internal_prover_calls'] == len(attempts)
        history.append(dict(cpu=elapsed, status=result['promotion_status'],
                            new=d['verified_certs'], calls=attempts))
    return history


if __name__ == '__main__':
    print(json.dumps([replay(False), replay(True)], indent=1))
