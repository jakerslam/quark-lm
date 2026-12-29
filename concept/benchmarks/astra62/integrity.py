"""Adversarial lifecycle checks on isolated learners. No production patches."""

from fractions import Fraction as F
from copy import deepcopy
from random import Random
import json
from threading import Event, Thread

from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner as Learner
from concept.tokens.relations import DependencyLedger, eval_rel_expr
from concept.quantitative.engine import eval_math_expr
from concept.benchmarks.relational_controls import transfer

POS = (set("abc"), {("a", "b"), ("b", "c"), ("a", "c")})
NEG = (set("abc"), {("a", "b"), ("b", "c")})


def seed():
    lr = Learner(incremental=True)
    ans = lr.resolve(dict(pos_graphs=[POS], neg_graphs=[NEG]))
    return lr, ans["token_id"]


def math():
    lr = Learner(incremental=True)

    def rows(vs):
        return [({"x": F(v)}, F(v * v)) for v in vs]

    a = lr.resolve(
        dict(demos=rows([2, 3, 5]), names=("x",), held=rows([4, 7]), identity="square")
    )["token_id"]
    b = lr.promote(
        "wrapper",
        E("ADD", (E("CALL", (a, E("VAR", ("x",)))), F(1))),
        ("x",),
        [({"x": F(i)}, F(i * i + 1)) for i in [2, 3]],
    )
    return lr, a, b


def call(lr, tid, **kw):
    return str(eval_math_expr(E("CALL", (tid, F(6))), {}, lr.graph.lib, **kw))


def numeric():
    lr, a, b = math()
    memo = {}
    out = {
        "dependency": a in lr.dep_ledger.execution_edges[b],
        "initial": call(lr, b, _memo=memo),
    }
    lr.dep_ledger.revise_on_contradiction(a)
    out.update(
        wrapper_ledger=lr.dep_ledger.items[b],
        uncached=call(lr, b),
        cached=call(lr, b, _memo=memo),
    )
    replay = {}
    out["archival"] = call(lr, b, _trusted=False, _memo=replay)
    out["trusted_after_archival"] = call(lr, b, _memo=replay)
    lib = lr.graph.lib
    lib.tokens[a].epistemic_status = "validated"
    out["direct_mutation"] = call(lr, a)
    out["restored"] = call(Learner.restore(lr.serialize()), a)
    replacement = deepcopy(lib.tokens[a])
    replacement.template = E("CONST", (17,))
    lib.register(replacement)
    out["replacement"] = call(lr, a)
    try:
        Learner.restore(lr.serialize())
        out["replacement_restore"] = "accepted"
    except Exception as exc:
        out["replacement_restore"] = str(exc)
    lib.register(CognitiveToken("unverified", E("CONST", (1,)), ("x",)))
    out["default_unverified"] = call(lr, "unverified")
    lr, a, b = math()
    lr.dep_ledger.items[a] = "contradicted"
    out["direct_ledger_write"] = call(lr, a)
    lr.dep_ledger.attach_library(lr.graph.lib)
    out["after_sync"] = call(lr, a)
    lr.dep_ledger.register(a)
    out["reregister"] = call(lr, a)
    lr, a, b = math()
    # Force a revision after authorization with a documented instrumentation hook.
    paused, go = Event(), Event()

    def observe(op, tid, scope, depth):
        if tid == a:
            paused.set()
            assert go.wait(5)

    def work():
        out["inflight"] = call(lr, a, _observe=observe)

    thread = Thread(target=work)
    thread.start()
    assert paused.wait(5)
    lr.dep_ledger.revise_on_contradiction(a)
    go.set()
    thread.join()
    out["after_revision"] = call(lr, a)
    lr, a, b = math()
    # Public direct promote before a ledger exists.
    fresh = Learner(incremental=True)
    tok = fresh.promote(
        "i", E("MUL", (E("VAR", ("x",)), F(2))), ("x",), [({"x": F(5)}, F(10))]
    )
    fresh.resolve({})
    out["late_ledger_has_token"] = tok in fresh.dep_ledger.items
    out["duplicate_identity"] = lr.resolve(
        dict(
            demos=[({"x": F(i)}, F(i * i)) for i in (2, 3, 4)],
            held=[({"x": F(7)}, F(49))],
            names=("x",),
            identity="wrapper",
        )
    )
    return out


def revision():
    d = DependencyLedger()
    d.record_logical_support(["A"], "B")
    d.record_logical_support(["B"], "C")
    d.record_logical_support(["C"], "D")
    d.record_logical_support(["other"], "D")
    d.record_discovery("A", "discover")
    d.record_execution_dep("runtime", "A")
    d.record_logical_support(["A"], "independent")
    d.add_independent_evidence("independent", "verified")
    d.record_logical_support(["cycle2"], "cycle1")
    d.record_logical_support(["cycle1"], "cycle2")
    out = {"before": dict(d.items)}
    d.revise_on_contradiction("A")
    out["after"] = dict(d.items)
    d.add_independent_evidence("B", "")
    out["empty_evidence"] = dict(d.items)
    d.revise_on_contradiction("verified")
    out["withdraw_evidence"] = dict(d.items)
    d.record_logical_support(["A"], "late")
    out["late_before"] = d.items["late"]
    d.revalidate()
    out["late_after"] = d.items["late"]
    return out


def relational():
    lr, tid = seed()
    p, n = transfer(Random(801), 7, 10)
    req = dict(pos_graphs=p, neg_graphs=n, input_rel_name="B", max_depth=2)
    a = lr.resolve(req)
    cid = a["construction_id"]
    out = {"first": a}
    lr.dep_ledger.revise_on_contradiction(cid)
    out["replay_blocked_constructor"] = lr.resolve(req)
    lr, tid = seed()
    lr.resolve(dict(counterexample_graphs=[NEG]))
    lr.dep_ledger.revalidate(tid)
    out["revalidation"] = [
        lr.dep_ledger.items[tid],
        lr.graph.lib.tokens[tid].epistemic_status,
    ]
    out["raw_eval"] = eval_rel_expr(
        lr.graph.lib.tokens[tid].template, {"R": POS[1]}, POS[0]
    )
    lr, tid = seed()
    # Inject conflicting authority through a stale role alias, not an explicit conflict.
    renamed = ({"u", "v", "w"}, {("u", "v"), ("v", "w"), ("u", "w")})
    out["isomorphic_conflict"] = lr.resolve(
        dict(pos_graphs=[POS], neg_graphs=[renamed, NEG])
    )
    out["partial"] = lr.resolve(
        dict(pos_graphs=[POS], neg_graphs=[NEG, (set("abc"), set())])
    )
    lr2 = Learner(incremental=True)
    out["partial_fresh"] = lr2.resolve(
        dict(pos_graphs=[POS], neg_graphs=[NEG, (set("abc"), set())])
    )
    lr, tid = seed()
    a = lr.resolve(req)
    lr.dep_ledger.revise_on_contradiction(tid)
    before = set(lr.graph.lib.tokens)
    out["renamed_reacquisition"] = lr.resolve(
        dict(pos_graphs=[POS], neg_graphs=[NEG], input_rel_name="Z")
    )
    out["after_rename_new_tokens"] = len(set(lr.graph.lib.tokens) - before)
    lr, tid = seed()
    a = lr.resolve(req)
    lr.resolve(dict(counterexample_graphs=[NEG], input_rel_name="unrelated"))
    out["unscoped_revision"] = lr.graph.lib.tokens[tid].epistemic_status
    return out


if __name__ == "__main__":
    print(
        json.dumps(
            dict(numeric=numeric(), revision=revision(), relational=relational()),
            indent=1,
        )
    )
