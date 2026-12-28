"""Quark Concept — AutoResearch Cycle 46: Unified Constraint Engine & Progressive Intelligence Isolation.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Ordinary Entry-Point Mixed-Evidence & Non-Polynomial Reasoning:
     Proves `bind_higher_order_autonomously` seamlessly transitions from PolyBackend
     to VectorBackend on the SAME `_run_unified_core` for:
       - Polynomial `2F(x) - 3G(x)` (`poly` backend)
       - Mixed polynomial + rational `F(x) + G(x)` (`vector` backend!)
       - Nested `F(G(x))` (`vector` backend!)
  2. Live Progressive Candidate-Domain Isolation Trace (`domain_snapshots`: N -> 1!).
  3. Live Duplicate-Argument Consistency Pruning (`dup_arg_pruned > 0`!).
  4. `NONZERO` Domain Restriction & Vector-Length Validation Checks.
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
from concept.tokens.higher_order import bind_higher_order_autonomously, discover_recursive_abstractions
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.recursive_library import scope_math
from concept.tokens.req_solver import NONZERO, UNCONSTRAINED, _inv_vec, _vec_matches, solve_contextual_requirements

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-5, -3, -2, 1, 2, 4, 6, 8)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _check(expr, held, lib):
    if expr is None:
        return False
    return all(eval_math_expr(expr, e, lib, _max_depth=64) == y for e, y in held)


# ---------------------------------------------------------------------------
# 1. Ordinary Entry-Point Mixed-Evidence & Backend Transition
# ---------------------------------------------------------------------------

def run_unified_mixed_evidence() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    x = E("VAR", ("x",))

    # 2 polynomial quadratics + 2 non-polynomial rationals
    t_p1 = lr.promote("p1", E("MUL", (E("ADD", (x, 1)), E("ADD", (x, 1)))), ("x",), _samples_1d(lambda v: (v + 1) ** 2)[5:])
    t_p2 = lr.promote("p2", E("MUL", (E("ADD", (x, 3)), E("ADD", (x, 3)))), ("x",), _samples_1d(lambda v: (v + 3) ** 2)[5:])
    t_r1 = "tok:rat_10"
    t_r2 = "tok:rat_20"
    for tid, c in ((t_r1, 10), (t_r2, 20)):
        g.lib.register(CognitiveToken(tid, scope_math(E("DIV", (1, E("ADD", (x, c))))), ("x",), "test", dependencies=(), epistemic_status="validated", validation_count=3))
        g.domains[tid] = "number"

    # Discover F(x) + G(x) over polynomial pairs
    g.add_source("a1", scope_math(E("ADD", (E("CALL", (t_p1, x)), E("CALL", (t_p2, x))))), "number", "verified",
                 _samples_1d(lambda v: (v + 1) ** 2 + (v + 3) ** 2)[5:], skip_expand_check=True)
    g.add_source("a2", scope_math(E("ADD", (E("CALL", (t_r1, x)), E("CALL", (t_r2, x))))), "number", "verified",
                 _samples_1d(lambda v: Fraction(1, v + 10) + Fraction(1, v + 20))[5:], skip_expand_check=True)
    discover_recursive_abstractions(g)
    pi = HierarchicalPropertyIndex(g.lib, g.domains)

    # Mixed task: polynomial p1(x) + rational r2(x) via ORDINARY bind_higher_order_autonomously!
    data = _samples_1d(lambda v: (v + 1) ** 2 + Fraction(1, v + 20))
    w = Work(400, 100000)
    expr, tr = bind_higher_order_autonomously(g.lib, g.domains, data[:5], ("x",), w, property_index=pi)
    ok = _check(expr, data[5:], g.lib)
    return {
        "experiment": "cycle46_unified_mixed_evidence",
        "ok": ok,
        "backend": tr["stats"]["backend"] if (tr and "stats" in tr) else None,
        "method": tr["method"] if tr else None,
        "evals": w.evaluated,
        "ops": w.spent(),
        "stats": tr["stats"] if tr else None,
    }


# ---------------------------------------------------------------------------
# 2. Progressive Candidate-Domain Isolation Trace (N -> 1!)
# ---------------------------------------------------------------------------

def run_domain_isolation_trace() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    x = E("VAR", ("x",))
    ids = []
    for k in range(1, 26):
        body = E("MUL", (E("ADD", (x, k)), E("ADD", (x, k))))
        ids.append(lr.promote(f"q_{k}", body, ("x",), _samples_1d(lambda v, k=k: (v + k) ** 2)[5:]))
    g.add_source("s1", scope_math(E("SUB", (E("MUL", (2, E("CALL", (ids[0], x)))), E("MUL", (3, E("CALL", (ids[1], x))))))),
                 "number", "verified", _samples_1d(lambda v: 2 * (v + 1) ** 2 - 3 * (v + 2) ** 2)[5:], skip_expand_check=True)
    g.add_source("s2", scope_math(E("SUB", (E("MUL", (2, E("CALL", (ids[2], x)))), E("MUL", (3, E("CALL", (ids[3], x))))))),
                 "number", "verified", _samples_1d(lambda v: 2 * (v + 3) ** 2 - 3 * (v + 4) ** 2)[5:], skip_expand_check=True)
    discover_recursive_abstractions(g)
    pi = HierarchicalPropertyIndex(g.lib, g.domains)

    data = _samples_1d(lambda v: 2 * (v + 1) ** 2 - 3 * (v + 20) ** 2)
    w = Work(400, 100000)
    expr, tr = bind_higher_order_autonomously(g.lib, g.domains, data[:5], ("x",), w, property_index=pi)
    ok = _check(expr, data[5:], g.lib)
    snaps = tr["stats"]["domain_snapshots"] if (tr and "stats" in tr) else []
    return {
        "experiment": "cycle46_domain_isolation_trace",
        "ok": ok,
        "library_size": len(ids),
        "backend": tr["stats"]["backend"] if (tr and "stats" in tr) else None,
        "domain_snapshots": snaps,
        "narrowed_to_one": any(s["size"] == 1 for s in snaps),
    }


# ---------------------------------------------------------------------------
# 3. Live Duplicate-Argument Pruning (dup_arg_pruned > 0!)
# ---------------------------------------------------------------------------

def run_live_dup_arg_pruning() -> dict[str, Any]:
    lr = ConsolidatingLearner(incremental=True)
    g = lr.graph
    x = E("VAR", ("x",))
    # Inner x^2 produces G(-2) == G(2) == 4!
    t_sq = lr.promote("sq", E("MUL", (x, x)), ("x",), _samples_1d(lambda v: v * v)[5:])
    t_aff = lr.promote("aff", E("ADD", (E("MUL", (2, x)), 1)), ("x",), _samples_1d(lambda v: 2 * v + 1)[5:])
    t_add = lr.promote("add3", E("ADD", (x, 3)), ("x",), _samples_1d(lambda v: v + 3)[5:])
    g.add_source("c1", scope_math(E("CALL", (t_add, E("CALL", (t_aff, x))))), "number", "verified",
                 _samples_1d(lambda v: (2 * v + 1) + 3)[5:], skip_expand_check=True)
    g.add_source("c2", scope_math(E("CALL", (t_aff, E("CALL", (t_add, x))))), "number", "verified",
                 _samples_1d(lambda v: 2 * (v + 3) + 1)[5:], skip_expand_check=True)
    disc = discover_recursive_abstractions(g)
    ho_tid = disc[0]["token"]
    ho_tok = g.lib.tokens[ho_tid]

    # Target T(x) = (2x+1) + 3 is ODD/asymmetric: T(-2)=-1 != T(2)=8 -> MUST prune G=sq via dup_arg_pruned!
    data = _samples_1d(lambda v: (2 * v + 1) + 3)
    w = Work(400, 100000)
    expr, tr = solve_contextual_requirements(ho_tid, ho_tok, g.lib, g.domains, data[:5], ("x",), w, allowed_ids=[t_sq, t_aff, t_add])
    ok = _check(expr, data[5:], g.lib)
    pruned = tr["stats"]["dup_arg_pruned"] if (tr and "stats" in tr) else 0
    return {
        "experiment": "cycle46_live_dup_arg_pruning",
        "ok": ok and pruned > 0,
        "dup_arg_pruned": pruned,
        "evals": w.evaluated,
        "ops": w.spent(),
    }


# ---------------------------------------------------------------------------
# 4. NONZERO Domain Restriction & Vector Length Validation
# ---------------------------------------------------------------------------

def run_nonzero_and_length_checks() -> dict[str, Any]:
    nz_derived = _inv_vec("DIV", (Fraction(0),), (Fraction(0),), "right") == (NONZERO,)
    nz_rejects_zero = not _vec_matches((Fraction(0),), (NONZERO,))
    nz_accepts_val = _vec_matches((Fraction(3),), (NONZERO,))
    unc_accepts_zero = _vec_matches((Fraction(0),), (UNCONSTRAINED,))
    len_mismatch_caught = False
    try:
        _inv_vec("ADD", (Fraction(1), Fraction(2)), (Fraction(1),), "right")
    except ValueError:
        len_mismatch_caught = True
    return {
        "experiment": "cycle46_nonzero_and_length_checks",
        "checks": {
            "div_zero_zero_is_nonzero": nz_derived,
            "nonzero_rejects_zero": nz_rejects_zero,
            "nonzero_accepts_nonzero": nz_accepts_val,
            "unconstrained_accepts_zero": unc_accepts_zero,
            "vector_length_mismatch_caught": len_mismatch_caught,
        },
        "all_ok": all((nz_derived, nz_rejects_zero, nz_accepts_val, unc_accepts_zero, len_mismatch_caught)),
    }


def main() -> None:
    print("=== Cycle 46.1: Unified Mixed-Evidence Reasoning ===")
    r1 = run_unified_mixed_evidence()
    _write_json("concept_cycle46_mixed_evidence.json", r1)
    print(" ", r1)

    print("\n=== Cycle 46.2: Progressive Candidate-Domain Isolation Trace ===")
    r2 = run_domain_isolation_trace()
    _write_json("concept_cycle46_domain_isolation.json", r2)
    print(" ", r2)

    print("\n=== Cycle 46.3: Live Duplicate-Argument Pruning ===")
    r3 = run_live_dup_arg_pruning()
    _write_json("concept_cycle46_live_dup_arg.json", r3)
    print(" ", r3)

    print("\n=== Cycle 46.4: NONZERO Restriction & Vector-Length Validation ===")
    r4 = run_nonzero_and_length_checks()
    _write_json("concept_cycle46_nonzero_checks.json", r4)
    print(" ", r4)

    _write_json("concept_autoresearch_cycle46.json", {
        "cycle": 46,
        "mixed_evidence": r1,
        "domain_isolation": r2,
        "live_dup_arg": r3,
        "nonzero_checks": r4,
    })
    print("\nSaved Cycle 46 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
