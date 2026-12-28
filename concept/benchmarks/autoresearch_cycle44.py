"""Quark Concept — AutoResearch Cycle 44: Generalized Recursive Requirement Resolution.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Astra's Unresolved Failure (`2F(x) - 3G(x)`) resolved autonomously via
     generalized recursive requirement propagation (ZERO pattern-specific handler!).
  2. Held-Out Arbitrary Expression-Structure Generalization Suite:
     - 5F(x) + 7G(x) - 2
     - 3*(F(x) + G(x))
     - (F(x) - G(x)) / 2
     - F(x) + G(x) + H(x) (3 callables!)
     - F(x) - (G(x) + H(x)) (3 callables nested!)
  3. Partial, Ambiguous, Zero-Mul & Boolean Requirement Correctness.
  4. Matched Entry-Point Reproduction of Astra's pre44_routes.py.
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from typing import Any

from concept.benchmarks.pre44_routes import run as run_pre44_routes
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
from concept.tokens.higher_order import bind_higher_order_autonomously, discover_recursive_abstractions
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.recursive_library import scope_math
from concept.tokens.req_solver import propagate_bool_req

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


def _make_base_learner():
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    funcs = [lambda x, k=k: (x + k) ** 2 for k in (1, 2, 3, -1)]
    ids = []
    for i, f in enumerate(funcs):
        k = (1, 2, 3, -1)[i]
        body = E("MUL", (E("ADD", (E("VAR", ("x",)), k)), E("ADD", (E("VAR", ("x",)), k))))
        ids.append(lr.promote(f"base_{i}", body, ("x",), _samples_1d(f)[6:]))
    for k in range(20, 35):
        body = E("MUL", (E("ADD", (E("VAR", ("x",)), k)), E("ADD", (E("VAR", ("x",)), k))))
        lr.promote(f"dist_{k}", body, ("x",), _samples_1d(lambda x, k=k: (x + k) ** 2)[6:])
    return lr, funcs, ids


# ---------------------------------------------------------------------------
# 1. Astra's Unresolved Failure: 2F(x) - 3G(x)
# ---------------------------------------------------------------------------

def run_astra_2f_minus_3g() -> dict[str, Any]:
    lr, funcs, ids = _make_base_learner()
    g = lr.graph
    x = E("VAR", ("x",))
    for tag, l, r, i, j in (("s1", ids[0], ids[1], 0, 1), ("s2", ids[2], ids[3], 2, 3)):
        terms = (E("MUL", (2, E("CALL", (l, x)))), E("MUL", (3, E("CALL", (r, x)))))
        g.add_source(tag, scope_math(E("SUB", terms)), "number", "verified",
                     _samples_1d(lambda xv, i=i, j=j: 2 * funcs[i](xv) - 3 * funcs[j](xv))[6:],
                     skip_expand_check=True)
    disc = discover_recursive_abstractions(g)
    assert disc, "expected 2F-3G abstraction"
    pi = HierarchicalPropertyIndex(g.lib, g.domains)

    # Novel unseen pairing: (0, 3) -> 2*(x+1)^2 - 3*(x-1)^2
    data = _samples_1d(lambda xv: 2 * funcs[0](xv) - 3 * funcs[3](xv))
    w = Work(400, 100000)
    expr, tr = bind_higher_order_autonomously(g.lib, g.domains, data[:6], ("x",), w, property_index=pi)
    ok, calls = _check_expr(expr, data[6:], g.lib)
    return {
        "experiment": "cycle44_astra_2f_minus_3g",
        "template": disc[0]["template"],
        "ok": ok,
        "evals": w.evaluated,
        "ops": w.spent(),
        "retrieved": w.retrieved,
        "method": tr["method"] if tr else None,
        "stats": tr.get("stats") if tr else None,
        "propagation_trace": tr.get("propagation_trace") if tr else None,
    }


# ---------------------------------------------------------------------------
# 2. Held-Out Arbitrary Expression-Structure Generalization Suite
# ---------------------------------------------------------------------------

def run_held_out_structures() -> dict[str, Any]:
    x = E("VAR", ("x",))
    cases = [
        (
            "5F+7G-2",
            lambda a, b: E("SUB", (E("ADD", (E("MUL", (5, E("CALL", (a, x)))), E("MUL", (7, E("CALL", (b, x)))))), 2)),
            lambda f, g: (lambda xv: 5 * f(xv) + 7 * g(xv) - 2),
            2,
        ),
        (
            "3*(F+G)",
            lambda a, b: E("MUL", (3, E("ADD", (E("CALL", (a, x)), E("CALL", (b, x)))))),
            lambda f, g: (lambda xv: 3 * (f(xv) + g(xv))),
            2,
        ),
        (
            "(F-G)/2",
            lambda a, b: E("DIV", (E("SUB", (E("CALL", (a, x)), E("CALL", (b, x)))), 2)),
            lambda f, g: (lambda xv: Fraction(f(xv) - g(xv), 2)),
            2,
        ),
        (
            "F+G+H",
            lambda a, b, c: E("ADD", (E("ADD", (E("CALL", (a, x)), E("CALL", (b, x)))), E("CALL", (c, x)))),
            lambda f, g, h: (lambda xv: f(xv) + g(xv) + h(xv)),
            3,
        ),
        (
            "F-(G+H)",
            lambda a, b, c: E("SUB", (E("CALL", (a, x)), E("ADD", (E("CALL", (b, x)), E("CALL", (c, x)))))),
            lambda f, g, h: (lambda xv: f(xv) - (g(xv) + h(xv))),
            3,
        ),
    ]
    rows = []
    for label, mk_expr, mk_fn, arity in cases:
        lr, funcs, ids = _make_base_learner()
        g = lr.graph
        if arity == 2:
            g.add_source("s1", scope_math(mk_expr(ids[0], ids[1])), "number", "verified", _samples_1d(mk_fn(funcs[0], funcs[1]))[6:], skip_expand_check=True)
            g.add_source("s2", scope_math(mk_expr(ids[2], ids[3])), "number", "verified", _samples_1d(mk_fn(funcs[2], funcs[3]))[6:], skip_expand_check=True)
            test_fn = mk_fn(funcs[0], funcs[3])
        else:
            g.add_source("s1", scope_math(mk_expr(ids[0], ids[1], ids[2])), "number", "verified", _samples_1d(mk_fn(funcs[0], funcs[1], funcs[2]))[6:], skip_expand_check=True)
            g.add_source("s2", scope_math(mk_expr(ids[1], ids[2], ids[3])), "number", "verified", _samples_1d(mk_fn(funcs[1], funcs[2], funcs[3]))[6:], skip_expand_check=True)
            test_fn = mk_fn(funcs[0], funcs[2], funcs[3])
        disc = discover_recursive_abstractions(g)
        pi = HierarchicalPropertyIndex(g.lib, g.domains)
        data = _samples_1d(test_fn)
        w = Work(400, 100000)
        expr, tr = bind_higher_order_autonomously(g.lib, g.domains, data[:6], ("x",), w, property_index=pi)
        ok, _ = _check_expr(expr, data[6:], g.lib)
        rows.append({
            "structure": label,
            "discovered": bool(disc),
            "template": disc[0]["template"] if disc else None,
            "ok": ok,
            "evals": w.evaluated,
            "ops": w.spent(),
            "method": tr["method"] if tr else None,
            "propagations": tr["stats"]["propagations"] if (tr and "stats" in tr) else None,
            "anchor_trials": tr["stats"]["anchor_trials"] if (tr and "stats" in tr) else None,
        })
    return {
        "experiment": "cycle44_held_out_structures",
        "rows": rows,
        "all_ok": all(r["ok"] for r in rows),
    }


# ---------------------------------------------------------------------------
# 3. Partial, Ambiguous & Boolean Requirement Correctness
# ---------------------------------------------------------------------------

def run_requirement_semantics_tests() -> dict[str, Any]:
    checks = {
        "and_true_exact": propagate_bool_req("AND", True) == {"status": "exact", "required_left": True, "required_right": True},
        "and_false_ambiguous": propagate_bool_req("AND", False)["status"] == "ambiguous",
        "and_true_contradiction": propagate_bool_req("AND", True, known_left=False)["status"] == "contradiction",
        "or_false_exact": propagate_bool_req("OR", False) == {"status": "exact", "required_left": False, "required_right": False},
        "or_true_ambiguous": propagate_bool_req("OR", True)["status"] == "ambiguous",
        "or_false_contradiction": propagate_bool_req("OR", False, known_right=True)["status"] == "contradiction",
        "not_true": propagate_bool_req("NOT", True) == {"status": "exact", "required": False},
    }
    return {"experiment": "cycle44_requirement_semantics", "checks": checks, "all_ok": all(checks.values())}


def main() -> None:
    print("=== Cycle 44.1: Astra Unresolved Failure (2F(x) - 3G(x)) ===")
    r1 = run_astra_2f_minus_3g()
    _write_json("concept_cycle44_astra_2f_minus_3g.json", r1)
    print(f"  ok={r1['ok']} | evals={r1['evals']} | ops={r1['ops']} | ret={r1['retrieved']} | method={r1['method']} | stats={r1['stats']}")

    print("\n=== Cycle 44.2: Held-Out Arbitrary Expression Structures ===")
    r2 = run_held_out_structures()
    _write_json("concept_cycle44_held_out_structures.json", r2)
    for row in r2["rows"]:
        print(f"  {row['structure']:10s} | disc={str(row['discovered']):5s} | ok={str(row['ok']):5s} | ev={row['evals']} | ops={row['ops']:3d} | prop={row['propagations']} | anc={row['anchor_trials']} | {row['method']}")

    print("\n=== Cycle 44.3: Partial / Ambiguous / Boolean Requirement Semantics ===")
    r3 = run_requirement_semantics_tests()
    _write_json("concept_cycle44_req_semantics.json", r3)
    print("  all_ok=", r3["all_ok"], r3["checks"])

    print("\n=== Cycle 44.4: Matched Entry-Point Reproduction (Astra pre44_routes) ===")
    r4 = run_pre44_routes()
    _write_json("concept_cycle44_matched_routes.json", r4)
    for route, v in r4.items():
        print(f"  {route:15s} | ok={v['ok']} | ev={v['evaluated']} | spent={v['spent']:3d} | calls={v['calls']:2d} | ho={v['held_ho']}")

    _write_json("concept_autoresearch_cycle44.json", {
        "cycle": 44,
        "astra_2f_minus_3g": r1,
        "held_out_structures": r2,
        "req_semantics": r3,
        "matched_routes": r4,
    })
    print("\nSaved Cycle 44 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
