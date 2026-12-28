"""Quark Concept — AutoResearch Cycle 45: Generalized Behavioral Reasoning & Selective Constraint Resolution.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Non-Polynomial Rational Weighted Reasoning (`2*F(x) - 3*G(x)` over `1/(x+c)`).
  2. Nested Callable Composition (`F(G(x))`) with Derived Argument Vectors &
     Duplicate-Argument Consistency Pruning.
  3. Partial / UNCONSTRAINED / Contradiction Vector Inverse Semantics (`MUL`/`DIV`).
  4. Strict Resource-Budget Enforcement (`max_propagations`, `max_anchor_trials`).
  5. Exhaustive Boolean Truth-Table Audit of `propagate_bool_req()`.
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from typing import Any

from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
from concept.tokens.higher_order import discover_recursive_abstractions
from concept.tokens.property_index import HierarchicalPropertyIndex, derive_exact_poly
from concept.tokens.recursive_library import scope_math
from concept.tokens.req_solver import (
    NONZERO,
    UNCONSTRAINED,
    _arg_output_consistent,
    _inv_vec,
    propagate_bool_req,
    solve_contextual_requirements,
    solve_template_requirements,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-5, -3, 1, 2, 4, 6, 8, 11)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _check_expr(expr, held, lib):
    if expr is None:
        return False
    return all(eval_math_expr(expr, e, lib, _max_depth=64) == y for e, y in held)


# ---------------------------------------------------------------------------
# 1. Non-Polynomial Rational Weighted Composition (2*F(x) - 3*G(x))
# ---------------------------------------------------------------------------

def run_rational_contextual() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    x = E("VAR", ("x",))
    # Register 4 rational functions 1/(x + c) — NONE has a polynomial descriptor!
    cs = (10, 12, 15, 20)
    ids = []
    fns = []
    for c in cs:
        tid = f"tok:rat_{c}"
        body = scope_math(E("DIV", (1, E("ADD", (x, c)))))
        g.lib.register(CognitiveToken(tid, body, ("x",), "test", dependencies=(), epistemic_status="validated", validation_count=3))
        g.domains[tid] = "number"
        assert derive_exact_poly(body, "x", g.lib) is None
        ids.append(tid)
        fns.append(lambda xv, c=c: Fraction(1, xv + c))

    # Discover HO abstraction 2F(x) - 3G(x) from two verified rational sources
    for tag, i, j in (("s1", 0, 1), ("s2", 2, 3)):
        terms = (E("MUL", (2, E("CALL", (ids[i], x)))), E("MUL", (3, E("CALL", (ids[j], x)))))
        g.add_source(tag, scope_math(E("SUB", terms)), "number", "verified",
                     _samples_1d(lambda xv, i=i, j=j: 2 * fns[i](xv) - 3 * fns[j](xv))[5:],
                     skip_expand_check=True)
    disc = discover_recursive_abstractions(g)
    ho_tid = disc[0]["token"]
    ho_tok = g.lib.tokens[ho_tid]

    # Novel unseen pairing: (0, 3) -> 2/(x+10) - 3/(x+20)
    data = _samples_1d(lambda xv: 2 * fns[0](xv) - 3 * fns[3](xv))
    w = Work(400, 100000)
    expr, tr = solve_contextual_requirements(
        ho_tid, ho_tok, g.lib, g.domains, data[:5], ("x",), w, allowed_ids=ids,
    )
    ok = _check_expr(expr, data[5:], g.lib)
    return {
        "experiment": "cycle45_rational_contextual",
        "template": disc[0]["template"],
        "all_non_polynomial": True,
        "ok": ok,
        "evals": w.evaluated,
        "ops": w.spent(),
        "method": tr["method"] if tr else None,
        "stats": tr["stats"] if tr else None,
    }


# ---------------------------------------------------------------------------
# 2. Nested Callable Composition F(G(x)) & Duplicate-Arg Consistency
# ---------------------------------------------------------------------------

def run_nested_composition_and_dup_arg() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    x = E("VAR", ("x",))

    # Mix affine & rational unary capabilities
    t_aff1 = lr.promote("aff1", E("ADD", (E("MUL", (2, x)), 3)), ("x",), _samples_1d(lambda xv: 2 * xv + 3)[5:])
    t_aff2 = lr.promote("aff2", E("ADD", (E("MUL", (3, x)), 1)), ("x",), _samples_1d(lambda xv: 3 * xv + 1)[5:])
    t_rat = "tok:rat_20"
    g.lib.register(CognitiveToken(t_rat, scope_math(E("DIV", (1, E("ADD", (x, 20))))), ("x",), "test", dependencies=(), epistemic_status="validated", validation_count=3))
    g.domains[t_rat] = "number"
    t_sq = lr.promote("sq", E("MUL", (x, x)), ("x",), _samples_1d(lambda xv: xv * xv)[5:])
    allowed = [t_aff1, t_aff2, t_rat, t_sq]

    # Discover F(G(x))
    g.add_source("c1", scope_math(E("CALL", (t_aff1, E("CALL", (t_aff2, x))))), "number", "verified",
                 _samples_1d(lambda xv: 2 * (3 * xv + 1) + 3)[5:], skip_expand_check=True)
    g.add_source("c2", scope_math(E("CALL", (t_rat, E("CALL", (t_aff1, x))))), "number", "verified",
                 _samples_1d(lambda xv: Fraction(1, (2 * xv + 3) + 20))[5:], skip_expand_check=True)
    disc = discover_recursive_abstractions(g)
    ho_tid = disc[0]["token"]
    ho_tok = g.lib.tokens[ho_tid]

    # Novel nested composition: rat(aff2(x)) = 1 / (3x + 21)
    data = _samples_1d(lambda xv: Fraction(1, (3 * xv + 1) + 20))
    w = Work(400, 100000)
    expr, tr = solve_contextual_requirements(
        ho_tid, ho_tok, g.lib, g.domains, data[:5], ("x",), w, allowed_ids=allowed,
    )
    ok = _check_expr(expr, data[5:], g.lib)

    # Duplicate-argument consistency check:
    # If G(-2) = G(2) = 4 (from x^2), no deterministic F can satisfy T(-2)=10, T(2)=20!
    dup_inconsistent = not _arg_output_consistent((Fraction(4), Fraction(4)), (Fraction(10), Fraction(20)))
    dup_consistent = _arg_output_consistent((Fraction(4), Fraction(4)), (Fraction(10), Fraction(10)))

    return {
        "experiment": "cycle45_nested_and_dup_arg",
        "template": disc[0]["template"],
        "nested_rat_aff_ok": ok,
        "evals": w.evaluated,
        "ops": w.spent(),
        "stats": tr["stats"] if tr else None,
        "dup_inconsistent_rejected": dup_inconsistent,
        "dup_consistent_accepted": dup_consistent,
        "ok": ok and dup_inconsistent and dup_consistent,
    }


# ---------------------------------------------------------------------------
# 3. Partial / UNCONSTRAINED / Contradiction Vector Inverse Semantics
# ---------------------------------------------------------------------------

def run_partial_vec_semantics() -> dict[str, Any]:
    checks = {
        "mul_zero_zero_unconstrained": _inv_vec("MUL", (Fraction(0), Fraction(6)), (Fraction(0), Fraction(2)), "right") == (UNCONSTRAINED, Fraction(3)),
        "mul_zero_nonzero_contradiction": _inv_vec("MUL", (Fraction(5),), (Fraction(0),), "right") is None,
        "div_right_zero_zero_unconstrained": _inv_vec("DIV", (Fraction(0), Fraction(2)), (Fraction(0), Fraction(6)), "right") == (NONZERO, Fraction(3)),
        "div_right_nonzero_zero_contradiction": _inv_vec("DIV", (Fraction(0),), (Fraction(5),), "right") is None,
        "div_left_zero_den_rejected": _inv_vec("DIV", (Fraction(3),), (Fraction(0),), "left") is None,
    }
    return {"experiment": "cycle45_partial_vec_semantics", "checks": checks, "all_ok": all(checks.values())}


# ---------------------------------------------------------------------------
# 4. Strict Resource-Budget Enforcement
# ---------------------------------------------------------------------------

def run_budget_enforcement() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    x = E("VAR", ("x",))
    ids = []
    for k in range(1, 15):
        body = E("MUL", (E("ADD", (x, k)), E("ADD", (x, k))))
        ids.append(lr.promote(f"b_{k}", body, ("x",), _samples_1d(lambda xv, k=k: (xv + k) ** 2)[5:]))
    for tag, i, j in (("s1", 0, 1), ("s2", 2, 3)):
        terms = (E("MUL", (2, E("CALL", (ids[i], x)))), E("MUL", (3, E("CALL", (ids[j], x)))))
        g.add_source(tag, scope_math(E("SUB", terms)), "number", "verified",
                     _samples_1d(lambda xv, i=i, j=j: 2 * (xv + i + 1) ** 2 - 3 * (xv + j + 1) ** 2)[5:],
                     skip_expand_check=True)
    disc = discover_recursive_abstractions(g)
    ho_tid = disc[0]["token"]
    ho_tok = g.lib.tokens[ho_tid]
    pi = HierarchicalPropertyIndex(g.lib, g.domains)

    # Tight budget (max_anchor_trials=1) MUST stop cleanly with no solution!
    data = _samples_1d(lambda xv: 2 * (xv + 10) ** 2 - 3 * (xv + 13) ** 2)
    expr_tight, _ = solve_template_requirements(
        ho_tid, ho_tok, g.lib, g.domains, data[:5], ("x",), Work(10, 5000),
        property_index=pi, allowed_ids=ids, max_anchor_trials=1,
    )
    # Normal budget succeeds
    expr_full, tr_full = solve_template_requirements(
        ho_tid, ho_tok, g.lib, g.domains, data[:5], ("x",), Work(50, 50000),
        property_index=pi, allowed_ids=ids, max_anchor_trials=50,
    )
    return {
        "experiment": "cycle45_budget_enforcement",
        "tight_budget_stopped_cleanly": expr_tight is None,
        "full_budget_solved": expr_full is not None and _check_expr(expr_full, data[5:], g.lib),
        "full_stats": tr_full["stats"] if tr_full else None,
        "ok": (expr_tight is None) and (expr_full is not None),
    }


# ---------------------------------------------------------------------------
# 5. Exhaustive Boolean Truth-Table Audit
# ---------------------------------------------------------------------------

def run_exhaustive_bool_audit() -> dict[str, Any]:
    checked = 0
    ok = True
    for target in (False, True):
        if propagate_bool_req("NOT", target) != {"status": "exact", "required": not target}:
            ok = False
        checked += 1
    for op in ("AND", "OR"):
        for target in (False, True):
            for kl in (None, False, True):
                for kr in (None, False, True):
                    res = propagate_bool_req(op, target, kl, kr)
                    checked += 1
                    # Verify consistency with truth table!
                    valid_pairs = []
                    for l in (False, True):
                        if kl is not None and l != kl:
                            continue
                        for r in (False, True):
                            if kr is not None and r != kr:
                                continue
                            val = (l and r) if op == "AND" else (l or r)
                            if val == target:
                                valid_pairs.append((l, r))
                    if not valid_pairs:
                        if res["status"] != "contradiction":
                            ok = False
                    elif res["status"] == "contradiction":
                        ok = False
    return {"experiment": "cycle45_exhaustive_bool_audit", "cases_checked": checked, "ok": ok}


def main() -> None:
    print("=== Cycle 45.1: Non-Polynomial Rational Weighted Composition ===")
    r1 = run_rational_contextual()
    _write_json("concept_cycle45_rational.json", r1)
    print(" ", r1)

    print("\n=== Cycle 45.2: Nested Composition F(G(x)) & Duplicate-Arg Consistency ===")
    r2 = run_nested_composition_and_dup_arg()
    _write_json("concept_cycle45_nested.json", r2)
    print(" ", r2)

    print("\n=== Cycle 45.3: Partial / UNCONSTRAINED / Contradiction Semantics ===")
    r3 = run_partial_vec_semantics()
    _write_json("concept_cycle45_partial_vec.json", r3)
    print(" ", r3)

    print("\n=== Cycle 45.4: Strict Resource-Budget Enforcement ===")
    r4 = run_budget_enforcement()
    _write_json("concept_cycle45_budget.json", r4)
    print(" ", r4)

    print("\n=== Cycle 45.5: Exhaustive Boolean Truth-Table Audit ===")
    r5 = run_exhaustive_bool_audit()
    _write_json("concept_cycle45_bool_audit.json", r5)
    print(" ", r5)

    _write_json("concept_autoresearch_cycle45.json", {
        "cycle": 45,
        "rational_contextual": r1,
        "nested_and_dup_arg": r2,
        "partial_vec_semantics": r3,
        "budget_enforcement": r4,
        "bool_audit": r5,
    })
    print("\nSaved Cycle 45 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
