"""Final counterfactual. Reassociate COMP only at primitive promotion."""

from random import Random
import json
from unittest.mock import patch
from .pre64_followup import Reuse, verify, p


def balance(x):
    def terms(n):
        if n.op == "COMP":
            yield from terms(n.args[0])
            yield from terms(n.args[1])
        else:
            yield balance(n)

    def tree(seq):
        if len(seq) == 1:
            return seq[0]
        i = len(seq) // 2
        return p.E("COMP", (tree(seq[:i]), tree(seq[i:])))

    if x.op == "COMP":
        return tree(list(terms(x)))
    return p.E(x.op, tuple(balance(a) if isinstance(a, p.E) else a for a in x.args))


def rerun(s):
    rng = Random(s)
    data = [(k, str(rng.getrandbits(42)), p.task(s, k)) for k in p.SETS["chain"]]
    raw = p.r._promote_rel_token

    def promote(lr, expr, *args, **kwargs):
        return raw(lr, balance(expr), *args, **kwargs)

    modes = ["links", "forward_bank", "balanced"]
    trials = []
    for i in range(6):
        rng.shuffle(modes)
        for m in modes:
            for shared in rng.sample([True, False], 2):
                with patch.object(
                    p.r, "_promote_rel_token", promote if m == "balanced" else raw
                ):
                    arm = "forward_bank" if m == "balanced" else m
                    if shared:
                        row = verify(data, arm)
                    else:
                        with patch.object(p, "Experiment", Reuse):
                            row = p.run(data, arm)
                assert all(x["correct"] for x in row["rows"])
                if i:
                    trials.append(dict(row, mode=m, shared=shared))
    return dict(seed=s, trials=trials)


if __name__ == "__main__":
    print(json.dumps([rerun(s) for s in p.SEEDS]))
