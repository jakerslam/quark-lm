"""Matched execution arms. No production search policy changes."""

import json
import tracemalloc
from collections import Counter
from random import Random
from time import perf_counter_ns as now
from .. import pre64 as p
from ..pre64_balance import balance
from .tasks import SEEDS

MODES = [
    "stock",
    "shared",
    "links",
    "both",
    "primitive",
    "primitive_shared",
    "balanced",
    "balanced_shared",
    "balanced_prefix",
    "links_prefix",
]


class Trial(p.Experiment):
    def __init__(self, m, profile):
        self.name = m
        self.knowledge = m in ("stock", "shared", "links", "both", "links_prefix")
        self.sharing = m in (
            "both",
            "shared",
            "primitive_shared",
            "balanced_shared",
            "balanced_prefix",
            "links_prefix",
        )
        super().__init__(
            ("links" if m in ("links", "both", "links_prefix") else "stock")
            if self.knowledge
            else "forward",
            profile,
        )
        self.cost = Counter()
        self.resolve.__globals__["_promote_rel_token"] = self.promote

    def prepare(self, lr):
        self.bank = {}
        self.index = {}
        self.links = {}
        self.tokens = lr.graph.lib.tokens
        if self.late:
            for key, t in self.tokens.items():
                if t.template.op != "SUBSET" or not lr.graph.lib.authorized(key):
                    continue
                self.index[id(t.template)] = key
                path = p.r._checked_steps(lr, key, "")
                if len(path) > 1:
                    self.links[key] = t.dependencies

    def apply(self, x, env, nodes):
        if self.stats is not None:
            t = now()
        if self.name.endswith("prefix"):
            name, edges = next(iter(env.items()))
            memo = self.bank.setdefault(
                (id(nodes), name, id(edges)), (nodes, edges, {})
            )[2]
            ans = p.r._eval_rel(x, env, nodes, memo, self.stats)
        else:
            ans = p.r.eval_rel_expr(x, env, nodes, self.sharing, self.stats)
        if self.stats is not None:
            self.cost["execution"] += now() - t
        return ans

    def promote(self, *a, **kw):
        t = now()
        result = p.r._promote_rel_token(*a, **kw)
        self.cost["promotion"] += now() - t
        return result

    def discover(self, lr, tr, role):
        if self.knowledge:
            return super().discover(lr, tr, role)
        lr.resolve({})
        for i, x in enumerate(p.primitive(role, True), 1):
            if all(self.apply(x, {role: e}, n) == v for n, e, v in tr):
                if self.name.startswith("balanced"):
                    x = balance(x)
                tid, *_ = self.promote(lr, x, role, sum(v for n, e, v in tr))
                return dict(token_id=tid, exams=i)
        return dict(exams=i)


def chain(data, m, profile=False):
    start = now()
    exp = Trial(m, profile)
    rows = []
    raw = ""
    for k, role, (tr, v, test) in data:
        a = now()
        lr = p.Learner.restore(raw) if raw else p.Learner(incremental=True)
        exp.prepare(lr)
        b = now()
        res = exp.discover(lr, tr, role)
        c = now()
        tok = p.selected(lr, res)

        def check(token, rows):
            return all(
                p.r.eval_rel_expr(
                    token.template, {token.param_names[0]: e}, n, exp.sharing
                )
                == label
                for n, e, label in rows
            )

        assert tok and check(tok, tr + v)
        d = now()
        snap = lr.serialize()
        fork = p.Learner.restore(snap)
        e = now()
        assert check(fork.graph.lib.tokens[tok.immutable_id], test)
        f = now()
        fork.dep_ledger.revise_on_contradiction(tok.immutable_id)
        assert not fork.graph.lib.authorized(tok.immutable_id)
        g = now()
        if exp.knowledge:
            raw = snap
        rows.append(
            dict(
                task=k,
                tid=tok.immutable_id,
                exams=res["exams"],
                prepare=b - a,
                search=c - b,
                verify=d - c + f - e,
                storage=e - d,
                maintenance=g - f,
                bytes=len(snap),
            )
        )
    return dict(mode=m, total=now() - start, rows=rows, ops=exp.stats, cost=exp.cost)


def run(s):
    rng = Random(s)
    data = [(k, str(rng.getrandbits(42)), p.task(s, k)) for k in p.SETS["chain"]]
    modes = MODES.copy()
    trials = []
    for i in range(6):
        rng.shuffle(modes)
        for m in modes:
            result = chain(data, m)
            if i:
                trials.append(result)
    profiles = {}
    for m in modes:
        profiles[m] = chain(data, m, True)
        tracemalloc.start()
        chain(data, m)
        profiles[m]["peak"] = tracemalloc.get_traced_memory()[1]
        if m in (
            "links",
            "both",
            "shared",
            "links_prefix",
            "balanced",
            "balanced_shared",
            "balanced_prefix",
        ):
            assert [r["tid"] for r in profiles[m]["rows"][1:]] == [
                r["tid"]
                for r in next(t for t in trials if t["mode"] == "stock")["rows"][1:]
            ]
        tracemalloc.stop()
    return dict(seed=s, trials=trials, profiles=profiles)


if __name__ == "__main__":
    print(json.dumps([run(s) for s in SEEDS]))
