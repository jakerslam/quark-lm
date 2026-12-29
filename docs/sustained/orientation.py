"""Paired control. Rewrite both sides of every inclusion by converse."""
import json
from run import base, b, E, r, training, label, step, graphs


def fixture(reverse):
    l = b.ConsolidatingLearner(incremental=True)
    l.dep_ledger = r.DependencyLedger()
    l.dep_ledger.attach_library(l.graph.lib)
    extra = [t.template for k, t in base().graph.lib.tokens.items() if k.startswith("tok:rel:")]
    for tid, expr in b._base_preds() + [("tok:c:y", extra[1]), ("tok:c:z", extra[2])]:
        if reverse:
            expr = r.canon_rel_expr(E("SUBSET", tuple(E("CONV", (a,)) for a in expr.args)))
        l.graph.lib.register(b.CognitiveToken(tid, expr, ("R",), "c76",
                                             epistemic_status="validated", validation_count=2))
        l.graph.domains[tid] = "relation"
        l.dep_ledger.register(tid, "valid")
    return l


def probe(reverse):
    l = fixture(reverse)
    initial = set(l.graph.lib.tokens)
    raw = l.serialize()
    audit = list(graphs(5, 512, 7601))
    rows = []
    for t in [('sym', 'dense'), ("rc_r", "r_rc"), ("y", "z"), ("union",)]:
        req = dict(synthesize_conjunction=True, max_proof_attempts=16,
                   max_internal_prover_calls=16, pos_graphs=[], neg_graphs=[])
        for ns, es in training():
            req['pos_graphs' if label(t, es) else 'neg_graphs'].append((ns, es))
        before = raw
        raw, row = step(before, 'full', req, t, audit, initial)
        _, control = step(before, 'base_only', req, t, audit, initial)
        assert control['expr'] == row['expr']
        row['learned_savings'] = control['exams']-row['exams']
        rows.append(row)
    return rows


if __name__ == '__main__':
    print(json.dumps([probe(False), probe(True)], indent=1))
