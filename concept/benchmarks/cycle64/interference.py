"""Cycle 63 pressure fixtures with Cycle 64 operation accounting."""

from collections import Counter
from time import perf_counter_ns as now
from unittest.mock import patch
import json
from ..cycle63 import scaling
from ..cycle63.transfer import everyday
from ..astra62.pressure import r, E, selected


def probe(lr, data):
    tr, val, held = data
    pos, neg = ([(n, e) for n, e, b in tr if b == v] for v in (True, False))
    orig = r.eval_rel_expr
    records = Counter()

    class Budget(Exception):
        pass

    def measured(x, env, nodes):
        v = orig(x, env, nodes, True, records)
        if sum(records.values()) - records["hits"] > 1_000_000:
            raise Budget
        return v

    exposed = len(r.rel_tokens_in_lib(lr.graph))
    start = now()
    try:
        with patch.object(r, "eval_rel_expr", measured):
            result = lr.resolve(
                dict(
                    pos_graphs=pos,
                    neg_graphs=neg,
                    max_depth=2,
                    input_rel_name="Z",
                    validation_graphs=val,
                )
            )
    except Budget:
        result = {"status": "cap"}
    token = selected(lr, result)
    correct = bool(
        token
        and all(
            orig(token.template, {token.param_names[0]: e}, n, False) == b
            for n, e, b in held
        )
    )
    return dict(
        scanned=exposed,
        parent=result.get("token_id"),
        valid=correct,
        status=result["status"],
        visits=records,
        elapsed=now() - start,
    )


def run():
    orig = r._promote_rel_token

    def diverse(lr, expr, name, *args, **kwargs):
        if name.startswith("z"):
            j = int(name.split("_")[-1])
            atom = E("REL", (name,))
            lhs = atom
            for bit in format(j + 1, "b"):
                lhs = E("COMP", (lhs, atom if bit == "1" else E("CONV", (atom,))))
            expr = E("SUBSET", (lhs, atom))
        return orig(lr, expr, name, *args, **kwargs)

    results = []
    with patch.object(scaling, "probe", probe):
        for varied in [False, True]:
            with patch.object(r, "_promote_rel_token", diverse if varied else orig):
                for count in [10, 100, 1000] if varied else [0, 10, 100, 1000, 10000]:
                    for s in [64171, 64172] if count >= 1000 else range(64171, 64176):
                        for grouped in (False, True):
                            results.append(
                                dict(scaling.test(s, count, grouped), diverse=varied)
                            )
    return dict(pressure=results, everyday=everyday())


if __name__ == "__main__":
    print(json.dumps(run()))
