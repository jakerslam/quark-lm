"""Fixed-library probe for repeated unsuccessful proof attempts."""
import json
from unittest.mock import patch
from run import b, r, label, training, ms


def replay(restart, force):
    train = training()[:128]
    req = dict(pos_graphs=[], neg_graphs=[], synthesize_conjunction=True,
               promote=True, discover_after_promote=True, force_discover_on_reuse=force,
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
        d = result.get("discovery", {})
        assert d.get("internal_prover_calls", 0) == len(attempts)
        history.append(dict(cpu=elapsed, status=result['promotion_status'],
                            new=d.get("verified_certs", 0), skipped=d.get("skipped_known_failed",0), proofs=len(l.dep_ledger.proof_certs), calls=attempts))
    return history


if __name__ == '__main__':
    print(json.dumps({f"{restart=},{force=}": replay(restart,force) for restart in (False,True) for force in (False,True)}, indent=1))
