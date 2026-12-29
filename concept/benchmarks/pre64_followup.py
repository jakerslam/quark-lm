"""Exploratory stronger null. Share intermediate sets across predicates on one graph."""

from random import Random
from unittest.mock import patch
import json
from . import pre64 as p


class Reuse(p.Experiment):
    def prepare(self, lr):
        super().prepare(lr)
        self.bank = {}

    def apply(self, x, env, nodes):
        if not self.mode.endswith("_bank"):
            return super().apply(x, env, nodes)
        # One solve, immutable training examples only. Keep graph objects alive.
        role, edges = next(iter(env.items()))
        self.cache = self.bank.setdefault(
            (role, id(edges), id(nodes)), (edges, nodes, {})
        )[2]
        if x.op == "SUBSET":
            return self.raw(x, env, nodes)
        return self.visit(x, env, nodes)

    def __init__(self, mode, measure):
        super().__init__(mode, measure)
        if mode.endswith("_bank"):
            self.memo = True


def verify(data, mode):
    # Alternate all arms to an identical graph-local evaluation backend for verification.
    # Leave search and snapshot code unchanged. Capture native recursion before patching.
    old = p.r.eval_rel_expr
    native = p.clone(old)
    native.__globals__["eval_rel_expr"] = native
    shared = p.Experiment("shared", False)

    class Fixed(Reuse):
        def apply(self, x, env, nodes):
            if self.mode.endswith("_bank") or self.memo:
                return super().apply(x, env, nodes)
            return native(x, env, nodes)

    with (
        patch.object(p, "Experiment", Fixed),
        patch.object(p.r, "eval_rel_expr", shared.apply),
    ):
        # visit must execute original production primitives, not the patched entry.
        def init(self, m, measure):
            with patch.object(p.r, "eval_rel_expr", old):
                Reuse.__init__(self, m, measure)

        Fixed.__init__ = init
        return p.run(data, mode)


def test(seed, kind):
    rng = Random(seed)
    data = [(k, str(rng.getrandbits(42)), p.task(seed, k)) for k in p.SETS[kind]]
    modes = [
        "links",
        "stock",
        "stock_bank",
        "forward_shared",
        "forward_bank",
        "wide_bank",
    ]
    results = []
    for i in range(6):
        rng.shuffle(modes)
        for m in modes:
            for alternate in rng.sample([False, True], 2):
                if alternate:
                    trial = verify(data, m)
                else:
                    with patch.object(p, "Experiment", Reuse):
                        trial = p.run(data, m)
                if i:
                    results.append(dict(trial, shared_verify=alternate))
    return dict(seed=seed, kind=kind, trials=results)


if __name__ == "__main__":
    ref = json.load(open("docs/pre64/trials.json"))
    runs = []

    def sig(t):
        return [
            (r.get("tid"), r["exams"], r["correct"], r["accepted"]) for r in t["rows"]
        ]

    for item in ref["runs"]:
        run = test(item["seed"], item["kind"])
        for trial in run["trials"]:
            base = trial["mode"].split("_")[0]
            assert sig(trial) == sig(item["traces"][base])
        runs.append(run)
    print(json.dumps(runs))
