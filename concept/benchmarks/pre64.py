"""Pre-64 isolated experiments. Run with python3 -m concept.benchmarks.pre64."""

import inspect
import json
import platform
import sys
import tracemalloc
from collections import Counter
from itertools import product, islice
from random import Random
from time import perf_counter_ns as clock
from types import FunctionType

from .astra62.generations import Learner, E, r, direct, selected
from .astra62.pressure import task

SEEDS = range(64021, 64026)
SETS = dict(
    chain=[1, 2, 4, 8, 16, 32], mixed=[1, "sym", "origin", "destination", 2, 3, 5]
)
MODES = "stock links shared template combined forward forward_shared wide wide_shared".split()

# Isolate changes to evaluation and binding. Preserve the production search and
# materialize only the winner before the existing promotion boundary.
src = inspect.getsource(r.resolve_requirement)
needle = "                c_tid, _, _ = _promote_rel_token("
assert src.count(needle) == 1
scope = vars(r).copy()
exec(
    src.replace(needle, "                stmt0 = materialize(stmt0)\n" + needle), scope
)
resolver = scope["resolve_requirement"]
scope = {}
exec(
    inspect.getsource(direct).replace("range(1, 17)", "range(1, 33)"),
    dict(E=E, product=product),
    scope,
)
primitive = scope["direct"]


def clone(fn, **changes):
    return FunctionType(
        fn.__code__, dict(fn.__globals__, **changes), fn.__name__, fn.__defaults__
    )


class Experiment:
    def __init__(self, mode, measure):
        self.mode = mode
        self.late = mode in ("template", "combined", "links")
        self.memo = mode in ("shared", "combined", "forward_shared", "wide_shared")
        self.stats = Counter() if measure else None
        self.resolve = clone(
            resolver,
            subst_rel=self.bind,
            eval_rel_expr=self.evaluate,
            materialize=self.expand,
        )
        self.raw = clone(r.eval_rel_expr, eval_rel_expr=self.visit)
        self.sub = clone(r.subst_rel, subst_rel=self.replace)

    def replace(self, expr, name, value):
        if self.stats is not None:
            self.stats["subst_visits"] += 1
            self.stats["rebuilt"] += expr.op != "REL"
            return self.sub(expr, name, value)
        return r.subst_rel(expr, name, value)

    def prepare(self, lr):
        self.tokens = lr.graph.lib.tokens
        self.index = {}
        self.links = {}
        if not self.late:
            return
        for tid, t in self.tokens.items():
            if t.template.op != "SUBSET" or not lr.graph.lib.authorized(tid):
                continue
            self.index[id(t.template)] = tid
            if self.mode == "links" and len(t.dependencies) == 2:
                p, c = t.dependencies
                if not all(lr.graph.lib.authorized(d) for d in (p, c)):
                    continue
                parent = self.tokens[p]
                term = self.tokens[c]
                if (
                    self.replace(parent.template, parent.param_names[0], term.template)
                    == t.template
                ):
                    self.links[tid] = (p, c)

    def bind(self, expr, name, value):
        if self.stats is not None:
            self.stats["bindings"] += 1
        if id(expr) in self.index:
            if self.stats is not None:
                self.stats["handles"] += 1
            return (self.index[id(expr)], name, value)
        return self.replace(expr, name, value)

    def expand(self, x):
        if not isinstance(x, tuple):
            return x
        tid, role, arg = x
        return self.replace(self.tokens[tid].template, role, arg)

    def evaluate(self, x, env, nodes):
        if self.stats is not None:
            self.stats["graph_tests"] += 1
        if not isinstance(x, tuple):
            return self.apply(x, env, nodes)
        tid, role, arg = x
        value = self.apply(arg, env, nodes)
        while tid in self.links:
            tid, c = self.links[tid]
            op = self.tokens[c]
            value = self.apply(op.template, {op.param_names[0]: value}, nodes)
            if self.stats is not None:
                self.stats["link_calls"] += 1
        prop = self.tokens[tid]
        return self.apply(prop.template, {prop.param_names[0]: value}, nodes)

    def apply(self, x, env, nodes):
        if self.stats is None and not self.memo:
            return r.eval_rel_expr(x, env, nodes)
        self.cache = {}
        return self.visit(x, env, nodes)

    def visit(self, x, env, nodes):
        repeat = x in self.cache
        if self.stats is not None:
            self.stats["lookups"] += 1
            self.stats["repeated"] += repeat
            self.stats["redundant_COMP"] += repeat and x.op == "COMP"
        if self.memo and repeat:
            return self.cache[x]
        answer = self.raw(x, env, nodes)
        self.cache[x] = answer
        if self.stats is not None:
            self.stats[x.op] += 1
            self.stats["executions"] += 1
            if x.op == "COMP":
                self.stats["join_output_pairs"] += len(answer)
        return answer

    def discover(self, lr, tr, role):
        pos, neg = ([(n, e) for n, e, b in tr if b == v] for v in [True, False])
        if self.mode.startswith(("wide", "forward")):
            lr.resolve({})
            for i, expr in enumerate(
                islice(primitive(role, self.mode.startswith("forward")), 128), 1
            ):
                if all(self.evaluate(expr, {role: e}, n) == v for n, e, v in tr):
                    tid, *_ = r._promote_rel_token(lr, expr, role, len(pos))
                    return dict(token_id=tid, exams=i)
            return dict(exams=i)
        return self.resolve(
            lr, dict(pos_graphs=pos, neg_graphs=neg, max_depth=2, input_rel_name=role)
        )


def shape(expr):
    seen = set()
    keys = set()

    def walk(x):
        seen.add(id(x))
        keys.add(x)
        return 1 + sum(walk(a) for a in x.args if isinstance(a, E))

    return [walk(expr), len(seen), len(keys)]


def run(data, mode, measure=False):
    start = clock()
    exp = Experiment(mode, measure)
    blob = ""
    rows = []
    for k, role, (tr, val, audit) in data:
        t = clock()
        lr = Learner.restore(blob) if blob else Learner(incremental=True)
        if measure:
            exp.stats.clear()
        exp.prepare(lr)
        a = clock()
        res = exp.discover(lr, tr, role)
        b = clock()
        tok = selected(lr, res)

        def agrees(t, rows):
            return all(
                r.eval_rel_expr(t.template, {t.param_names[0]: e}, n) == v
                for n, e, v in rows
            )

        ok = bool(tok and agrees(tok, tr + val))
        row = dict(task=k, exams=res["exams"], accepted=ok, correct=False)
        if ok:
            raw = lr.serialize()
            fork = Learner.restore(raw)
            tid = tok.immutable_id
            restored = fork.graph.lib.tokens[tid]
            row.update(tid=tid, correct=agrees(restored, audit), size=len(raw.encode()))
            fork.dep_ledger.revise_on_contradiction(tid)
            assert not fork.graph.lib.authorized(tid)
            if not mode.startswith(("forward", "wide")):
                blob = raw
            if measure:
                row.update(
                    shape=shape(tok.template),
                    restored=shape(restored.template),
                    parents=tok.dependencies,
                )
        row.update(prepare=a - t, search=b - a, verify=clock() - b)
        if measure:
            row.update(ops=dict(exp.stats))
        rows.append(row)
    return dict(mode=mode, total=clock() - start, rows=rows)


def suite(seed, kind):
    rng = Random(seed)
    data = [(k, str(rng.getrandbits(42)), task(seed, k)) for k in SETS[kind]]
    if kind == "mixed":
        # No task information is passed to the resolver.
        assert len(data) == 7
    modes = MODES.copy()
    traces = {m: run(data, m, True) for m in modes}

    def signature(x):
        return [
            (r.get("tid"), r["exams"], r["accepted"], r["correct"]) for r in x["rows"]
        ]

    for m in modes:
        base = m.split("_")[0] if m.startswith(("forward", "wide")) else "stock"
        assert signature(traces[m]) == signature(traces[base]), (kind, m)
    trials = []
    for i in range(6):
        rng.shuffle(modes)
        for mode in modes:
            trial = run(data, mode)
            assert signature(trial) == signature(traces[mode])
            if i:
                trials.append(trial)
    for m in modes:
        tracemalloc.start()
        run(data, m)
        traces[m]["peak"] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
    return dict(seed=seed, kind=kind, traces=traces, trials=trials)


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                python=sys.version,
                platform=platform.platform(),
                runs=[suite(s, k) for s in SEEDS for k in SETS],
            )
        )
    )
