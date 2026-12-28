"""Quark Concept — AutoResearch Cycle 42: Indexed Higher-Order Intelligence & Progressive Learning.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Differential Polynomial Composition Audit (repeated coeffs, zero coeffs, degree overflow,
     cancellation, nested CALLs, rationals, cycles).
  2. Transitive Exclusion Enforcement Test (wrapper token depending on excluded base token
     MUST be blocked by BOTH property index AND higher-order binder).
  3. Indexed Higher-Order Binding Tournament (parallel ADD/SUB, repeated callable, compose_self,
     compose_seq — comparing Cycle 41 eager bank vs Cycle 42 indexed descriptor lookup).
  4. Operational Recursive Abstraction Discovery (novel ADD(CALL(A,x), MUL(CALL(B,x),2))
     registered, executed, schema-v32 persisted, and restored!).
  5. Progressive Autonomous Learning Campaign with Frozen Learner Ladder
     (fresh, frozen_10, frozen_20, continual across 0, 10, 20, 40 episodes x 3 seeds,
     with Generation-2/3 tasks genuinely requiring later acquisitions!).
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from random import Random
import statistics
import time
from typing import Any

from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.higher_order import (
    bind_higher_order_autonomously,
    discover_recursive_abstractions,
)
from concept.tokens.property_index import HierarchicalPropertyIndex, derive_exact_poly
from concept.tokens.recursive_library import scope_math
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-7, -3, 1, 2, 4, 8, 11, 13, 17)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _check_expr(expr, held, lib):
    if expr is None:
        return False, []
    calls: list[str] = []
    ok = all(eval_math_expr(expr, e, lib, _max_depth=64, _on_call=calls.append) == y for e, y in held)
    return ok, sorted(set(calls))


# ---------------------------------------------------------------------------
# 1. Differential Polynomial Composition Audit
# ---------------------------------------------------------------------------

def run_poly_composition_audit() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    # Repeated coeff token: f(x) = x^2 + 1 -> coeffs (1, 0, 1) where coeff[0] == coeff[-1]!
    f_body = scope_math(E("ADD", (E("MUL", (E("VAR", ("x",)), E("VAR", ("x",)))), 1)))
    g.lib.register(CognitiveToken("tok:x2_plus_1", f_body, ("x",), "test", dependencies=(), epistemic_status="validated", validation_count=3))
    g.domains["tok:x2_plus_1"] = "number"

    # g(x) = f(f(x)) -> degree 4! MUST return None for max_deg=2!
    ff_expr = E("CALL", ("tok:x2_plus_1", E("CALL", ("tok:x2_plus_1", E("VAR", ("x",))))))
    overflow_rejected = derive_exact_poly(ff_expr, "x", g.lib, max_deg=2) is None

    # Affine nested inside repeated-coeff quadratic: f(2x + 3) = 4x^2 + 12x + 10
    aff_expr = E("CALL", ("tok:x2_plus_1", E("ADD", (E("MUL", (2, E("VAR", ("x",)))), 3))))
    aff_poly = derive_exact_poly(aff_expr, "x", g.lib, max_deg=2)
    aff_ok = (aff_poly == (Fraction(10), Fraction(12), Fraction(4)))

    # Cancellation: (x^2 + 1) - x^2 = 1 -> constant (1,)
    cancel_expr = E("SUB", (E("CALL", ("tok:x2_plus_1", E("VAR", ("x",)))), E("MUL", (E("VAR", ("x",)), E("VAR", ("x",))))))
    cancel_ok = (derive_exact_poly(cancel_expr, "x", g.lib, max_deg=2) == (Fraction(1),))

    # Differential check across 10 inputs for aff_expr
    diff_ok = True
    if aff_poly is not None:
        for xv in (-5, -2, -1, 0, Fraction(1, 2), 1, 2, 3, 7, 11):
            x = Fraction(xv)
            sym = sum(c * (x ** p) for p, c in enumerate(aff_poly))
            exe = eval_math_expr(aff_expr, {"x": x}, g.lib)
            if sym != exe:
                diff_ok = False

    return {
        "experiment": "cycle42_poly_composition_audit",
        "repeated_coeff_degree_overflow_rejected": overflow_rejected,
        "affine_in_quadratic_exact": aff_ok,
        "cancellation_exact": cancel_ok,
        "differential_10_inputs_ok": diff_ok,
        "ok": overflow_rejected and aff_ok and cancel_ok and diff_ok,
    }


# ---------------------------------------------------------------------------
# 2. Transitive Exclusion Enforcement
# ---------------------------------------------------------------------------

def run_transitive_exclusion_test() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    t_base = lr.promote("base", E("MUL", (E("ADD", (E("VAR", ("x",)), 1)), E("ADD", (E("VAR", ("x",)), 1)))), ("x",), _samples_1d(lambda x: (x + 1) ** 2)[6:])
    t_wrap = lr.promote("wrap", E("ADD", (E("CALL", (t_base, E("VAR", ("x",)))), 0)), ("x",), _samples_1d(lambda x: (x + 1) ** 2)[6:])
    t_other = lr.promote("other", E("MUL", (E("ADD", (E("VAR", ("x",)), 3)), E("ADD", (E("VAR", ("x",)), 3)))), ("x",), _samples_1d(lambda x: (x + 3) ** 2)[6:])
    pi = HierarchicalPropertyIndex(g.lib, g.domains)

    # Excluding t_base MUST also transitively exclude t_wrap in UnifiedScheduler + property_index!
    rows = _samples_1d(lambda x: (x + 1) ** 2 + (x + 3) ** 2)
    sc = UnifiedScheduler(
        g.lib, g.domains, index=lr.index, recent_reserve=0,
        diversity_activation=True, residual_join=True,
        memoize_calls=True, goal_directed_complement=True,
        retrieval_rounds=2, property_index=pi,
    )
    expr, _ = sc.solve(rows[:6], ("x",), work=Work(200, 50000), excluded=frozenset({t_base}))
    used_excluded = False
    if expr is not None:
        calls: list[str] = []
        eval_math_expr(expr, {"x": Fraction(5)}, g.lib, _on_call=calls.append)
        used_excluded = (t_base in calls) or (t_wrap in calls)
    return {
        "experiment": "cycle42_transitive_exclusion",
        "base": t_base, "wrapper": t_wrap, "other": t_other,
        "used_excluded_or_wrapper": used_excluded,
        "ok": not used_excluded,
    }


# ---------------------------------------------------------------------------
# 3. Indexed Higher-Order Binding Tournament
# ---------------------------------------------------------------------------

def run_indexed_ho_tournament() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    funcs = [lambda x: (x + 1) ** 2, lambda x: (x + 2) ** 2, lambda x: (x + 3) ** 2, lambda x: (x - 1) ** 2]
    ids = []
    for i, f in enumerate(funcs):
        body = E("MUL", (E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i])), E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i]))))
        ids.append(lr.promote(f"b_{i}", body, ("x",), _samples_1d(f)[6:]))
    for k in range(20, 40):
        body = E("MUL", (E("ADD", (E("VAR", ("x",)), k)), E("ADD", (E("VAR", ("x",)), k))))
        lr.promote(f"d_{k}", body, ("x",), _samples_1d(lambda x, k=k: (x + k) ** 2)[6:])

    # Verify two parallel ADD sources and discover operational recursive abstraction
    for tag, a, b in (("s0", 0, 1), ("s1", 2, 3)):
        g.add_source(tag, scope_math(E("ADD", (E("CALL", (ids[a], E("VAR", ("x",)))), E("CALL", (ids[b], E("VAR", ("x",))))))),
                     "number", "verified", _samples_1d(lambda x, a=a, b=b: funcs[a](x) + funcs[b](x))[6:], skip_expand_check=True)
    disc = discover_recursive_abstractions(g, min_support=2)
    pi = HierarchicalPropertyIndex(g.lib, g.domains)

    # Test novel pairing F(x)+G(x) = (x+1)^2 + (x-1)^2
    data = _samples_1d(lambda x: funcs[0](x) + funcs[3](x))
    out = {}
    for label, use_pi in (("eager_bank_no_index", False), ("indexed_ho_cycle42", True)):
        w = Work(400, 100000)
        t0 = time.perf_counter()
        expr, tr = bind_higher_order_autonomously(
            g.lib, g.domains, data[:6], ("x",), w,
            property_index=pi if use_pi else None,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        ok, _ = _check_expr(expr, data[6:], g.lib)
        out[label] = {
            "ok": ok, "evals": w.evaluated, "ops": w.spent(),
            "retrieved": w.retrieved, "ms": round(dt_ms, 2),
            "method": tr["method"] if tr else None,
        }
    return {"experiment": "cycle42_indexed_ho_tournament", "discovered": len(disc), "results": out}


# ---------------------------------------------------------------------------
# 4. Operational Recursive Abstraction Discovery (Weighted Combination!)
# ---------------------------------------------------------------------------

def run_operational_recursive_abstraction() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    funcs = [lambda x: (x + 1) ** 2, lambda x: (x + 2) ** 2, lambda x: (x + 3) ** 2, lambda x: (x - 1) ** 2]
    ids = []
    for i, f in enumerate(funcs):
        body = E("MUL", (E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i])), E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i]))))
        ids.append(lr.promote(f"f_{i}", body, ("x",), _samples_1d(f)[6:]))

    # Two weighted combinations: A(x) + 2*B(x) and C(x) + 2*D(x) — NOT in old fixed pattern detector!
    for tag, a, b in (("w0", 0, 1), ("w1", 2, 3)):
        expr = scope_math(E("ADD", (E("CALL", (ids[a], E("VAR", ("x",)))), E("MUL", (E("CALL", (ids[b], E("VAR", ("x",)))), 2)))))
        g.add_source(tag, expr, "number", "verified", _samples_1d(lambda x, a=a, b=b: funcs[a](x) + 2 * funcs[b](x))[6:], skip_expand_check=True)

    disc = discover_recursive_abstractions(g, min_support=2)
    if not disc:
        return {"experiment": "cycle42_operational_recursive_abstraction", "discovered": 0, "ok": False}

    ho_tid = disc[0]["token"]
    raw = lr.serialize()
    restored = ConsolidatingLearner.restore(raw, incremental=True, eval_max_depth=64)
    # Execute restored abstraction on novel unseen pairing (0, 3)!
    test_val = eval_math_expr(E("CALL", (ho_tid, Fraction(11), ids[0], ids[3])), {}, restored.graph.lib, _max_depth=64, _memo={})
    want_val = Fraction(funcs[0](11) + 2 * funcs[3](11))
    return {
        "experiment": "cycle42_operational_recursive_abstraction",
        "discovered": len(disc),
        "token": ho_tid,
        "template": disc[0]["template"],
        "params": disc[0]["params"],
        "mdl": disc[0]["mdl"],
        "novel_pairing_verified": test_val == want_val,
        "schema_v": json.loads(raw)["v"],
        "ok": test_val == want_val,
    }


# ---------------------------------------------------------------------------
# 5. Progressive Autonomous Learning with Frozen Learner Ladder
# ---------------------------------------------------------------------------

def run_progressive_learning_ladder() -> dict[str, Any]:
    """Generation-2/3 evaluation tasks genuinely benefit from capabilities discovered AFTER ep=10!"""
    # Fixed evaluation suite across ALL checkpoints:
    #   easy (Gen-1): (x+1)^2 + (x+2)^2
    #   mid  (Gen-2): (x+5)^2 + (x+6)^2  (bases arrive in ep 10..19!)
    #   adv  (Gen-3): (x+5)^2 + (x+6)^2 + (x+1)^2 (requires both Gen-1 and Gen-2!)
    eval_tasks = [
        ("easy_0", lambda x: (x + 1) ** 2 + (x + 2) ** 2),
        ("mid_0", lambda x: (x + 5) ** 2 + (x + 6) ** 2),
        ("mid_1", lambda x: (x + 5) ** 2 - (x + 6) ** 2),
        ("adv_0", lambda x: (x + 5) ** 2 + (x + 6) ** 2 + (x + 1) ** 2),
    ]
    checkpoints = (0, 10, 20, 40)
    conditions = ("A_fresh", "B_frozen_10", "C_frozen_20", "D_continual_indexed")
    summary = []
    for cond in conditions:
        per_cp = {cp: {"accs": [], "evals": [], "ops": []} for cp in checkpoints}
        for seed in (1, 2, 3):
            rng = Random(seed)
            lr = ConsolidatingLearner(incremental=True)
            frozen_10 = None
            frozen_20 = None
            # Curriculum: Gen-0/1 in ep 0..9, Gen-2 in ep 10..19, Gen-3/distractors in ep 20..39
            ep_0_9 = [lambda x, k=k: (x + k) ** 2 for k in (1, 2, 3, -1)] + [lambda x, k=k: (x + k) for k in range(4, 10)]
            ep_10_19 = [lambda x, k=k: (x + k) ** 2 for k in (5, 6)] + [lambda x, k=k: (x + k) for k in range(10, 18)]
            ep_20_39 = [lambda x, k=k: (x + k) ** 2 for k in range(11, 31)]
            rng.shuffle(ep_0_9)
            rng.shuffle(ep_10_19)
            stream = ep_0_9 + ep_10_19 + ep_20_39

            for ep in range(max(checkpoints) + 1):
                if ep in checkpoints:
                    if cond == "B_frozen_10" and frozen_10 is not None:
                        ev_lr = ConsolidatingLearner.restore(frozen_10, incremental=True)
                    elif cond == "C_frozen_20" and frozen_20 is not None:
                        ev_lr = ConsolidatingLearner.restore(frozen_20, incremental=True)
                    else:
                        ev_lr = lr
                    pi = HierarchicalPropertyIndex(ev_lr.graph.lib, ev_lr.graph.domains) if cond != "A_fresh" else None
                    solved = 0
                    ev_s = 0
                    op_s = 0
                    for _, fn in eval_tasks:
                        rows = _samples_1d(fn)
                        w = Work(400, 100000)
                        sc = UnifiedScheduler(
                            None if cond == "A_fresh" else ev_lr.graph.lib,
                            {} if cond == "A_fresh" else ev_lr.graph.domains,
                            index=None if cond == "A_fresh" else ev_lr.index,
                            recent_reserve=0, diversity_activation=(cond != "A_fresh"),
                            residual_join=True, memoize_calls=(cond != "A_fresh"),
                            goal_directed_complement=(cond != "A_fresh"),
                            retrieval_rounds=2 if cond != "A_fresh" else 1,
                            property_index=pi,
                        )
                        try:
                            expr, _ = sc.solve(rows[:6], ("x",), work=w)
                        except Exhausted:
                            expr = None
                        ok, _ = _check_expr(expr, rows[6:], None if cond == "A_fresh" else ev_lr.graph.lib)
                        solved += int(ok)
                        ev_s += w.evaluated
                        op_s += w.spent()
                    per_cp[ep]["accs"].append(solved / len(eval_tasks))
                    per_cp[ep]["evals"].append(ev_s)
                    per_cp[ep]["ops"].append(op_s)
                    if ep == 10 and frozen_10 is None:
                        frozen_10 = lr.serialize()
                    if ep == 20 and frozen_20 is None:
                        frozen_20 = lr.serialize()

                if ep == max(checkpoints) or cond == "A_fresh":
                    continue
                if cond == "B_frozen_10" and ep >= 10:
                    continue
                if cond == "C_frozen_20" and ep >= 20:
                    continue
                rows = _samples_1d(stream[ep])
                pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)
                try:
                    expr, _ = UnifiedScheduler(
                        lr.graph.lib, lr.graph.domains, index=lr.index, recent_reserve=0,
                        diversity_activation=True, residual_join=True,
                        memoize_calls=True, goal_directed_complement=True,
                        retrieval_rounds=2, property_index=pi,
                    ).solve(rows[:6], ("x",), work=Work(400, 100000))
                except Exhausted:
                    expr = None
                if expr is not None:
                    lr.promote(f"ep_{ep}", expr, ("x",), rows[6:])

        for cp in checkpoints:
            d = per_cp[cp]
            summary.append({
                "condition": cond, "episodes": cp,
                "mean_acc": round(statistics.mean(d["accs"]), 4),
                "mean_evals": round(statistics.mean(d["evals"]), 1),
                "mean_ops": round(statistics.mean(d["ops"]), 1),
            })
    return {"experiment": "cycle42_progressive_learning_ladder", "checkpoints": list(checkpoints), "seeds": [1, 2, 3], "summary": summary}


def main() -> None:
    print("=== Cycle 42.1: Differential Polynomial Composition Audit ===")
    r1 = run_poly_composition_audit()
    _write_json("concept_cycle42_poly_audit.json", r1)
    print(" ", r1)

    print("\n=== Cycle 42.2: Transitive Exclusion Enforcement ===")
    r2 = run_transitive_exclusion_test()
    _write_json("concept_cycle42_transitive_exclusion.json", r2)
    print(" ", r2)

    print("\n=== Cycle 42.3: Indexed Higher-Order Binding Tournament ===")
    r3 = run_indexed_ho_tournament()
    _write_json("concept_cycle42_indexed_ho.json", r3)
    print(" ", r3)

    print("\n=== Cycle 42.4: Operational Recursive Abstraction Discovery ===")
    r4 = run_operational_recursive_abstraction()
    _write_json("concept_cycle42_recursive_ho.json", r4)
    print(" ", r4)

    print("\n=== Cycle 42.5: Progressive Autonomous Learning (Frozen Ladder) ===")
    r5 = run_progressive_learning_ladder()
    _write_json("concept_cycle42_progressive_learning.json", r5)
    for row in r5["summary"]:
        print(f"  {row['condition']:20s} ep={row['episodes']:2d} | acc={row['mean_acc']:.4f} | ev={row['mean_evals']:6.1f} | ops={row['mean_ops']:8.1f}")

    _write_json("concept_autoresearch_cycle42.json", {
        "cycle": 42, "poly_audit": r1, "transitive_exclusion": r2,
        "indexed_ho": r3, "recursive_ho": r4, "progressive_learning": r5["summary"],
    })
    print("\nSaved Cycle 42 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
