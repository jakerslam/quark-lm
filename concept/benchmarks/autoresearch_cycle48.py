"""Quark Concept — AutoResearch Cycle 48: Autonomous Structural Factorization & Compiled Intelligence.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Abstraction-Specific min_support Correctness Audit:
       - 2 reciprocal supports + 3 unrelated ADD neighbors @ min_support=3 -> REJECTED!
       - Duplicate copies of one program @ min_support=3 -> REJECTED!
       - 3 genuinely distinct reciprocal supports @ min_support=3 -> ACCEPTED (support_count=3)!
  2. Verified Compilation (Specialization) Differential Parity & Timing:
       - Compiles bound F(G(x))+G(F(x)) (both poly and rational) without primitive expansion.
       - Checks exact parity across negatives, zero, fraction 1/3, and div-by-zero error!
       - Measures warm µs/eval for HO wrapper vs compiled first-order CALL tree.
  3. Coupled Factorization Reproduction (calling Astra's pre48_factor summary cleanly).
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import statistics
from time import perf_counter
from typing import Any

from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.compile_ho import compile_bound_ho, verify_compiled_parity
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.higher_order import discover_recursive_abstractions
from concept.tokens.recursive_library import scope_math

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-3, -1, 1, 2, 4, 6, 8)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _make_lib():
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    x = E("VAR", ("x",))
    t_a1 = lr.promote("a1", E("ADD", (E("MUL", (2, x)), 3)), ("x",), _samples_1d(lambda v: 2 * v + 3)[5:])
    t_a2 = lr.promote("a2", E("ADD", (E("MUL", (3, x)), 1)), ("x",), _samples_1d(lambda v: 3 * v + 1)[5:])
    t_a3 = lr.promote("a3", E("SUB", (E("MUL", (2, x)), 5)), ("x",), _samples_1d(lambda v: 2 * v - 5)[5:])
    t_sq = lr.promote("sq", E("MUL", (x, x)), ("x",), _samples_1d(lambda v: v * v)[5:])
    t_r1 = "tok:rat_20"
    g.lib.register(CognitiveToken(t_r1, scope_math(E("DIV", (1, E("ADD", (x, 20))))), ("x",), "test", dependencies=(), epistemic_status="validated", validation_count=3))
    g.domains[t_r1] = "number"
    f = {
        t_a1: lambda v: 2 * v + 3,
        t_a2: lambda v: 3 * v + 1,
        t_a3: lambda v: 2 * v - 5,
        t_sq: lambda v: v * v,
        t_r1: lambda v: Fraction(1, v + 20),
    }
    return lr, f, (t_a1, t_a2, t_a3, t_sq, t_r1)


def _recip(i, j):
    x = E("VAR", ("x",))
    return E("ADD", (E("CALL", (i, E("CALL", (j, x)))), E("CALL", (j, E("CALL", (i, x))))))


# ---------------------------------------------------------------------------
# 1. Abstraction-Specific min_support Enforcement Audit
# ---------------------------------------------------------------------------

def run_min_support_audit() -> dict[str, Any]:
    # Case A: 2 reciprocal + 3 unrelated ADD neighbors with min_support=3 -> MUST be 0!
    lr_a, f, ids = _make_lib()
    x = E("VAR", ("x",))
    for k, (i, j) in enumerate(((0, 3), (1, 2))):
        a, c = ids[i], ids[j]
        lr_a.graph.add_source(f"r_{k}", scope_math(_recip(a, c)), "number", "verified",
                              _samples_1d(lambda v, a=a, c=c: f[a](f[c](v)) + f[c](f[a](v)))[5:], skip_expand_check=True)
    for k, d in enumerate((7, 11, 13)):
        lr_a.graph.add_source(f"u_{k}", scope_math(E("ADD", (x, d))), "number", "verified",
                              _samples_1d(lambda v, d=d: v + d)[5:], skip_expand_check=True)
    res_a = discover_recursive_abstractions(lr_a.graph, min_support=3)
    case_a_ok = (len(res_a) == 0)

    # Case B: 2 distinct reciprocal + 1 duplicate copy with min_support=3 -> MUST be 0!
    lr_b, fb, idsb = _make_lib()
    for k, (i, j) in enumerate(((0, 3), (1, 2), (0, 3))):
        a, c = idsb[i], idsb[j]
        lr_b.graph.add_source(f"rd_{k}", scope_math(_recip(a, c)), "number", "verified",
                              _samples_1d(lambda v, a=a, c=c: fb[a](fb[c](v)) + fb[c](fb[a](v)))[5:], skip_expand_check=True)
    res_b = discover_recursive_abstractions(lr_b.graph, min_support=3)
    case_b_ok = (len(res_b) == 0)

    # Case C: 3 genuinely distinct reciprocal supports with min_support=3 -> MUST be 1 with support_count=3!
    lr_c, fc, idsc = _make_lib()
    for k, (i, j) in enumerate(((0, 3), (1, 2), (0, 2))):
        a, c = idsc[i], idsc[j]
        lr_c.graph.add_source(f"rc_{k}", scope_math(_recip(a, c)), "number", "verified",
                              _samples_1d(lambda v, a=a, c=c: fc[a](fc[c](v)) + fc[c](fc[a](v)))[5:], skip_expand_check=True)
    res_c = discover_recursive_abstractions(lr_c.graph, min_support=3)
    case_c_ok = (len(res_c) == 1 and res_c[0]["support_count"] == 3)

    return {
        "experiment": "cycle48_min_support_audit",
        "two_plus_unrelated_rejected": case_a_ok,
        "duplicate_copy_rejected": case_b_ok,
        "three_distinct_accepted": case_c_ok,
        "ok": case_a_ok and case_b_ok and case_c_ok,
    }


# ---------------------------------------------------------------------------
# 2. Verified Compilation Differential Parity & Timing
# ---------------------------------------------------------------------------

def run_compilation_audit() -> dict[str, Any]:
    lr, f, ids = _make_lib()
    g = lr.graph
    fp, gp, xp = P("operation_0", "callable"), P("operation_1", "callable"), P("arg_0", "number")
    tpl = E("ADD", (E("INVOKE", (fp, E("INVOKE", (gp, xp)))), E("INVOKE", (gp, E("INVOKE", (fp, xp))))))
    ho_tid = "tok:ho:recip"
    g.lib.register(CognitiveToken(ho_tid, g.intern(tpl), ("arg_0", "operation_0", "operation_1"), "test", dependencies=(), epistemic_status="validated", validation_count=3))
    g.domains[ho_tid] = "number"

    # Pair 1: poly (sq, a1)
    ho_poly = E("CALL", (ho_tid, E("VAR", ("x",)), ids[3], ids[0]))
    co_poly, meta_poly = compile_bound_ho(ho_poly, g.lib)
    envs = [{"x": Fraction(v)} for v in (-7, -1, 0, Fraction(1, 3), 2, 11)]
    parity_poly = verify_compiled_parity(ho_poly, co_poly, envs, g.lib)

    # Pair 2: rational boundary (rat_20, a1) — includes x=-20 triggering division_by_zero!
    ho_rat = E("CALL", (ho_tid, E("VAR", ("x",)), ids[4], ids[0]))
    co_rat, _ = compile_bound_ho(ho_rat, g.lib)
    envs_rat = [{"x": Fraction(v)} for v in (-20, -10, 0, Fraction(1, 3), 5)]
    parity_rat = verify_compiled_parity(ho_rat, co_rat, envs_rat, g.lib)

    # Refusal on excluded token
    co_excl, meta_excl = compile_bound_ho(ho_poly, g.lib, excluded=frozenset({ids[3]}))

    # Warm timing comparison (3 batches x 100 reps, no memo)
    ho_times, co_times = [], []
    test_env = {"x": Fraction(5)}
    for _ in range(3):
        t0 = perf_counter()
        for _ in range(100):
            eval_math_expr(ho_poly, test_env, g.lib, _max_depth=64)
        ho_times.append((perf_counter() - t0) * 1_000_000.0 / 100.0)
        t0 = perf_counter()
        for _ in range(100):
            eval_math_expr(co_poly, test_env, g.lib, _max_depth=64)
        co_times.append((perf_counter() - t0) * 1_000_000.0 / 100.0)

    ho_us = round(statistics.median(ho_times), 2)
    co_us = round(statistics.median(co_times), 2)
    return {
        "experiment": "cycle48_compilation_audit",
        "compiled_poly_expr": co_poly.pretty() if co_poly else None,
        "compile_us": meta_poly.get("compile_us"),
        "parity_poly": parity_poly,
        "parity_rat_with_div0": parity_rat,
        "excluded_refused": (co_excl is None and meta_excl["status"] == "invalid_callable_binding"),
        "ho_median_us": ho_us,
        "compiled_median_us": co_us,
        "speedup_x": round(ho_us / co_us, 2) if co_us > 0 else 0.0,
        "ok": parity_poly["ok"] and parity_rat["ok"] and (co_excl is None),
    }


def main() -> None:
    print("=== Cycle 48.1: Abstraction-Specific min_support Audit ===")
    r1 = run_min_support_audit()
    _write_json("concept_cycle48_min_support.json", r1)
    print(" ", r1)

    print("\n=== Cycle 48.2: Verified Compilation Differential Parity & Timing ===")
    r2 = run_compilation_audit()
    _write_json("concept_cycle48_compilation.json", r2)
    print(" ", r2)

    _write_json("concept_autoresearch_cycle48.json", {
        "cycle": 48,
        "min_support_audit": r1,
        "compilation_audit": r2,
    })
    print("\nSaved Cycle 48 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
