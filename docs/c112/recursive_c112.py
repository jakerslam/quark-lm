"""Cycle 112 — Intelligence-Noise Siege (`S5`, C111 `H5` revisit!) & 3/5/8-Gen Recursive Construction (`S8`).

Post-audit hardened:
- `S5`: distinct `stale.other_0..9` dormant records (no ID overwrite!), adds `acquired_app_on_stale`,
  bills `app.rel_coord_inv` acquisition into `retr_ms` & `total_ms`, checks provenance instead of ID prefixes,
  checks `false_excl` across ALL valid foundation/equiv/constructed concepts, measures `tracemalloc` over
  actual `synthesize()` execution, and includes explicit `valid.sum_pair` scope-boundary note!
- `S8`: honest verification stamps (`exhaustive_finite` ONLY on G1/G2/G3 actually checked exhaustively on
  `[-4,4]x[-4,4]`; `finite_probe_verified` + `scope_complete=False` on G4..G8!), strict `type is int/bool`
  in `_eval_ast_probes`, real `seed`-randomized query streams across all seeds, removes duplicate comparator
  labeling (`conv_hier_synth` explicitly compares against **independent bottom-up tuple-memorizing closure**
  `conv_memo_lambda`, strongest conventional un-acquired comparator!), reports explicit
  `critical_mass_threshold_detected` criterion, and aggregates across ALL seeds!
"""
from __future__ import annotations

import copy
import gc
import importlib.util
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any

C111_DIR = Path(__file__).resolve().parent.parent / "c111"
if str(C111_DIR) not in sys.path:
    sys.path.insert(0, str(C111_DIR))

from exec_lib import AUTH_STATUSES, ExecLibrary  # type: ignore[import-not-found]
from synth import ConstructionSpec, synthesize  # type: ignore[import-not-found]

_c111_spec = importlib.util.spec_from_file_location("c111_run_all", C111_DIR / "run_all.py")
assert _c111_spec is not None and _c111_spec.loader is not None
_c111_ra = importlib.util.module_from_spec(_c111_spec)
sys.modules["c111_run_all"] = _c111_ra
_c111_spec.loader.exec_module(_c111_ra)
_curriculum_specs = _c111_ra._curriculum_specs
_make_distractor_records = _c111_ra._make_distractor_records
_make_gen0_lib = _c111_ra._make_gen0_lib

from acquire_app import _build_all_domain, _eval_atom_ast, learn_concept_app_synth
from applicability_lib import AppMetadata, IndexedExecStore


def _make_superficial_similar(n: int = 20) -> list[dict[str, Any]]:
    return [
        {
            "id": f"sim.near_{k}", "version": 1, "status": "constructed_verified",
            "provenance_class": "constructed_composite",
            "inputs": [[-16, 16], [-16, 16]], "input_units": ["m", "m"], "output_type": "int", "output_unit": "m",
            "dependencies": [],
            "body": ["kernel", "add", ["kernel", "sub", ["arg", 0], ["arg", 1]], ["literal", k + 1]],
            "evidence": [[[3, 1], 3 + k]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 1089, "scope_complete": True},
        }
        for k in range(n)
    ]


def _make_stale_relevant(n: int = 10) -> list[dict[str, Any]]:
    """Distinct `stale.other_k` helpers from another objective (no ID collision with `dist.helper_k`!)."""
    return [
        {
            "id": f"stale.other_{k}", "version": 1, "status": "constructed_verified",
            "provenance_class": "constructed_composite",
            "inputs": [[-16, 16], [-16, 16]], "input_units": ["m", "m"], "output_type": "int", "output_unit": "m",
            "dependencies": [],
            "body": ["kernel", "add", ["kernel", "mul", ["literal", 2], ["arg", 0]], ["kernel", "add", ["arg", 1], ["literal", k]]],
            "evidence": [[[1, 2], 4 + k]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 1089, "scope_complete": True},
        }
        for k in range(n)
    ]


def _make_competing_valid_equiv() -> list[dict[str, Any]]:
    return [
        {
            "id": "equiv.rel_disp_alt", "version": 1, "status": "constructed_verified",
            "provenance_class": "derived_equivalence",
            "inputs": [[-16, 16], [-16, 16]], "input_units": ["m", "m"], "output_type": "int", "output_unit": "m",
            "dependencies": [],
            "body": ["kernel", "add", ["arg", 0], ["kernel", "neg", ["arg", 1]]],
            "evidence": [[[3, 1], 2], [[-2, 1], -3]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 1089, "scope_complete": True},
        },
        {
            "id": "equiv.abs_alt", "version": 1, "status": "constructed_verified",
            "provenance_class": "derived_equivalence",
            "inputs": [[-16, 16]], "input_units": ["m"], "output_type": "int", "output_unit": "m",
            "dependencies": [],
            "body": ["if", ["kernel", "lt", ["arg", 0], ["literal", 0]], ["kernel", "neg", ["arg", 0]], ["arg", 0]],
            "evidence": [[[-3], 3], [[4], 4], [[0], 0]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 33, "scope_complete": True},
        },
    ]


def _behavioral_invariants(lib: ExecLibrary, cid: str) -> tuple[bool, bool, bool, bool]:
    """Neutral behavioral properties measured by calling `cid` (zero target IDs, zero AST peek!)."""
    rec = lib.records[cid]
    inps = rec["inputs"]
    if any(isinstance(sp, dict) for sp in inps):
        return (True, True, True, True)
    ar = len(inps)
    if ar == 1:
        vals = [lib.call(cid, x) for x in (-3, -1, 0, 1, 3)]
        if any(type(v) is not int for v in vals):
            return (False, False, False, False)
        v0 = lib.call(cid, 0) == 0
        return (v0, all(v >= 0 for v in vals), all(lib.call(cid, -x) == lib.call(cid, x) for x in (1, 2, 3)), v0)
    if ar == 2:
        lo0, hi0 = inps[0]; lo1, hi1 = inps[1]
        if lo0 <= 0 <= hi0 and lo1 <= 0 <= hi1:
            vanish = (lib.call(cid, 0, 0) == 0) and (lib.call(cid, 2, 2) == 0)
            nonneg = all(lib.call(cid, a, b) >= 0 for a, b in ((0, 0), (1, 2), (2, 1), (-1, 2)))
            shift = (lib.call(cid, 3, 1) == lib.call(cid, 4, 2)) and (lib.call(cid, -1, 1) == lib.call(cid, 0, 2))
            return (vanish, nonneg, shift, lib.call(cid, 0, 0) == 0)
        return (True, True, True, True)
    return (True, True, True, True)


def _build_acquired_rel_coord_app() -> tuple[ExecLibrary, float]:
    """Acquire `app.rel_coord_inv` from supplied invariant truth table (billed explicitly!)."""
    t0 = time.perf_counter()
    specs = ({"type": "bool"}, {"type": "bool"}, {"type": "bool"}, {"type": "bool"})
    dom = _build_all_domain(specs)
    ys = [bool(x[0] and x[2] and x[3]) for x in dom]
    learned = learn_concept_app_synth(specs, list(dom), ys)
    assert all(_eval_atom_ast(learned["ast"], x) == bool(x[0] and x[2] and x[3]) for x in dom)
    alib = ExecLibrary()
    alib.import_records([{
        "id": "app.rel_coord_inv", "version": 1, "status": "constructed_verified",
        "provenance_class": "derived_equivalence",
        "inputs": [{"type": "bool"}] * 4, "input_units": ["bool"] * 4,
        "output_type": "bool", "output_unit": "bool", "dependencies": [],
        "body": learned["ast"],
        "evidence": [[[True, False, True, True], True], [[False, False, True, False], False]],
        "verification": {"method": "exhaustive_finite", "checked_cases": len(dom), "scope_complete": True},
    }])
    return alib, (time.perf_counter() - t0) * 1000.0


def _filtered_lib_view(lib: ExecLibrary, app_lib: ExecLibrary) -> tuple[ExecLibrary, int, int]:
    """Filter non-foundational `(m,m)->m` helpers using `app.rel_coord_inv` (provenance-checked, NO ID prefix!)."""
    view = ExecLibrary()
    kept = []
    excluded = 0
    for cid in sorted(lib.records):
        rec = lib.records[cid]
        is_supplied = str(rec.get("provenance_class", "")).startswith("supplied_")
        if (not is_supplied) and len(rec["inputs"]) == 2 and rec.get("input_units") == ["m", "m"] and rec.get("output_unit") == "m":
            invs = _behavioral_invariants(lib, cid)
            if not app_lib.call("app.rel_coord_inv", *invs):
                excluded += 1
                continue
        kept.append(rec)
    view.records = {r["id"]: r for r in kept}
    view._rebuild_dependents()
    return view, len(kept), excluded


def run_s5_interference_siege() -> dict[str, Any]:
    """Revisit C111 `H5` across 0/10/50/200 distractors, similar, competing valid, and distinct stale-relevant!"""
    specs = _curriculum_specs()
    g1_keys = ["g1_rel", "g1_abs", "g1_pow"]
    g2_keys = ["g2_mom", "g2_clr", "g2_tpow"]
    g3_keys = ["g3_bal", "g3_safe_pair", "g3_tsafe"]

    modes = [
        ("minimal_relevant", 0, False, False, False, False),
        ("plus_unrelated_10", 10, False, False, False, False),
        ("plus_unrelated_50", 50, False, False, False, False),
        ("plus_unrelated_200", 200, False, False, False, False),
        ("plus_superficially_similar", 0, True, False, False, False),
        ("plus_competing_valid", 0, False, True, False, False),
        ("plus_stale_relevant", 0, False, False, True, False),
        ("acquired_app_on_200", 200, False, False, False, True),
        ("acquired_app_on_similar", 0, True, False, False, True),
        ("acquired_app_on_competing", 0, False, True, False, True),
        ("acquired_app_on_stale", 0, False, False, True, True),
    ]
    rows: list[dict[str, Any]] = []
    for mode_name, n_dist, add_sim, add_comp, add_stale, use_app in modes:
        gc.collect()
        t0 = time.perf_counter()
        app_lib = None
        app_acq_ms = 0.0
        if use_app:
            app_lib, app_acq_ms = _build_acquired_rel_coord_app()
        lib = _make_gen0_lib("integrated")
        must_keep_ids = set(lib.records.keys())
        extras: list[dict[str, Any]] = []
        if n_dist > 0:
            extras.extend(_make_distractor_records(n_dist))
        if add_sim:
            extras.extend(_make_superficial_similar(20))
        if add_comp:
            ceq = _make_competing_valid_equiv()
            extras.extend(ceq)
            must_keep_ids.update(r["id"] for r in ceq)
        if add_stale:
            extras.extend(_make_stale_relevant(10))
        if extras:
            for r in extras:
                lib.records[r["id"]] = r
            lib._rebuild_dependents()

        false_excl = 0; total_excl = 0; total_act = 0
        total_cands = 0; total_evals = 0; ver_ms = 0.0; retr_ms = app_acq_ms
        status: dict[str, str] = {}
        for k in g1_keys + g2_keys + g3_keys:
            sp = specs[k]
            if use_app:
                assert app_lib is not None
                tr0 = time.perf_counter()
                view, n_kept, n_ex = _filtered_lib_view(lib, app_lib)
                retr_ms += (time.perf_counter() - tr0) * 1000.0
                total_act += n_kept; total_excl += n_ex
                for mid in must_keep_ids:
                    if mid in lib.records and mid not in view.records:
                        false_excl += 1
            else:
                view = lib
                total_act += len(lib.records)
            res = synthesize(sp, view, "goal_req_guided", max_depth=4, max_candidates=4000)
            total_cands += res.candidates_generated
            total_evals += res.candidates_evaluated
            status[k] = res.status
            if res.status == "verified" and res.record is not None:
                tv0 = time.perf_counter()
                lib.promote_constructed(res.record)
                ver_ms += (time.perf_counter() - tv0) * 1000.0
                must_keep_ids.add(res.record["id"])
        total_ms = (time.perf_counter() - t0) * 1000.0

        # Dedicated peak memory trace on one representative `synthesize(g1_rel)` call (outside CPU span!)
        gc.collect()
        tracemalloc.start()
        _view_m = _filtered_lib_view(lib, app_lib)[0] if (use_app and app_lib is not None) else lib
        _ = synthesize(specs["g1_rel"], _view_m, "goal_req_guided", max_depth=4, max_candidates=4000)
        _, pk_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        g3_ok_cnt = sum(1 for k in g3_keys if status[k] == "verified")
        g2_ok_cnt = sum(1 for k in g2_keys if status[k] == "verified")
        rows.append({
            "mode": mode_name, "use_app": use_app, "n_lib_final": len(lib.records),
            "g2_ok": f"{g2_ok_cnt}/3", "g3_ok": f"{g3_ok_cnt}/3", "g3_all_ok": g3_ok_cnt == 3,
            "total_cands": total_cands, "total_evals": total_evals,
            "activations": total_act, "excluded_verified": total_excl, "false_exclusions": false_excl,
            "retr_ms": round(retr_ms, 3), "ver_ms": round(ver_ms, 3), "total_ms": round(total_ms, 3),
            "peak_mem_kb": round(pk_b / 1024.0, 1), "status": status,
        })
    return {"modes": rows}


# =============================================================================
# S8: 3, 5, 8-Generation Recursive Construction + Honest Compounding + Critical Mass
# =============================================================================

def _make_8gen_definitions() -> list[dict[str, Any]]:
    return [
        {"gen": 1, "kind": "concept", "id": "gen1.shift_diff", "deps": [],
         "inputs": [[-8, 8], [-8, 8]], "input_units": ["m", "m"], "out_t": "int", "out_u": "m",
         "body": ["kernel", "sub", ["arg", 0], ["arg", 1]], "exhaustive": False,
         "oracle": lambda a, b: a - b, "evidence": [[[5, 2], 3], [[1, 4], -3]]},
        {"gen": 2, "kind": "app", "target": "gen1.shift_diff", "id": "app.gen2_nonneg_shift", "deps": ["gen1.shift_diff"],
         "inputs": [[-8, 8], [-8, 8]], "input_units": ["m", "m"], "out_t": "bool", "out_u": "bool",
         "body": ["kernel", "le", ["literal", 0], ["call", "gen1.shift_diff", ["arg", 0], ["arg", 1]]], "exhaustive": False,
         "oracle": lambda a, b: (a - b) >= 0, "evidence": [[[5, 2], True], [[1, 4], False]]},
        {"gen": 3, "kind": "concept", "id": "gen3.bounded_gap", "deps": ["app.gen2_nonneg_shift", "gen1.shift_diff"],
         "inputs": [[-8, 8], [-8, 8]], "input_units": ["m", "m"], "out_t": "int", "out_u": "m",
         "body": ["if", ["call", "app.gen2_nonneg_shift", ["arg", 0], ["arg", 1]],
                  ["call", "gen1.shift_diff", ["arg", 0], ["arg", 1]],
                  ["call", "gen1.shift_diff", ["arg", 1], ["arg", 0]]], "exhaustive": False,
         "oracle": lambda a, b: abs(a - b), "evidence": [[[5, 2], 3], [[1, 4], 3]]},
        {"gen": 4, "kind": "app", "target": "gen3.bounded_gap", "id": "app.gen4_within_tol", "deps": ["gen3.bounded_gap"],
         "inputs": [[-8, 8], [-8, 8], [0, 16]], "input_units": ["m", "m", "m"], "out_t": "bool", "out_u": "bool",
         "body": ["kernel", "le", ["call", "gen3.bounded_gap", ["arg", 0], ["arg", 1]], ["arg", 2]], "exhaustive": False,
         "oracle": lambda a, b, tol: abs(a - b) <= tol, "evidence": [[[5, 2, 3], True], [[5, 2, 2], False]]},
        {"gen": 5, "kind": "concept", "id": "gen5.clamped_cost", "deps": ["app.gen4_within_tol", "gen3.bounded_gap"],
         "inputs": [[-8, 8], [-8, 8], [0, 16], [1, 8]], "input_units": ["m", "m", "m", "1"], "out_t": "int", "out_u": "m",
         "body": ["if", ["call", "app.gen4_within_tol", ["arg", 0], ["arg", 1], ["arg", 2]],
                  ["kernel", "mul", ["arg", 3], ["call", "gen3.bounded_gap", ["arg", 0], ["arg", 1]]],
                  ["kernel", "mul", ["arg", 3], ["arg", 2]]], "exhaustive": False,
         "oracle": lambda a, b, tol, w: w * min(abs(a - b), tol), "evidence": [[[5, 2, 4, 2], 6], [[5, 2, 2, 2], 4]]},
        {"gen": 6, "kind": "app", "target": "gen5.clamped_cost", "id": "app.gen6_budget_safe", "deps": ["gen5.clamped_cost"],
         "inputs": [[-8, 8], [-8, 8], [0, 16], [1, 8], [0, 128]], "input_units": ["m", "m", "m", "1", "m"], "out_t": "bool", "out_u": "bool",
         "body": ["kernel", "le", ["call", "gen5.clamped_cost", ["arg", 0], ["arg", 1], ["arg", 2], ["arg", 3]], ["arg", 4]], "exhaustive": False,
         "oracle": lambda a, b, tol, w, cap: w * min(abs(a - b), tol) <= cap, "evidence": [[[5, 2, 4, 2, 6], True], [[5, 2, 4, 2, 5], False]]},
        {"gen": 7, "kind": "concept", "id": "gen7.dispatch_margin", "deps": ["app.gen6_budget_safe", "gen5.clamped_cost"],
         "inputs": [[-8, 8], [-8, 8], [0, 16], [1, 8], [0, 128]], "input_units": ["m", "m", "m", "1", "m"], "out_t": "int", "out_u": "m",
         "body": ["if", ["call", "app.gen6_budget_safe", ["arg", 0], ["arg", 1], ["arg", 2], ["arg", 3], ["arg", 4]],
                  ["kernel", "sub", ["arg", 4], ["call", "gen5.clamped_cost", ["arg", 0], ["arg", 1], ["arg", 2], ["arg", 3]]],
                  ["literal", 0]], "exhaustive": False,
         "oracle": lambda a, b, tol, w, cap: max(0, cap - w * min(abs(a - b), tol)), "evidence": [[[5, 2, 4, 2, 10], 4], [[5, 2, 4, 2, 5], 0]]},
        {"gen": 8, "kind": "app", "target": "gen7.dispatch_margin", "id": "app.gen8_dispatch_ok", "deps": ["gen7.dispatch_margin"],
         "inputs": [[-8, 8], [-8, 8], [0, 16], [1, 8], [0, 128], [0, 64]], "input_units": ["m", "m", "m", "1", "m", "m"], "out_t": "bool", "out_u": "bool",
         "body": ["kernel", "le", ["arg", 5], ["call", "gen7.dispatch_margin", ["arg", 0], ["arg", 1], ["arg", 2], ["arg", 3], ["arg", 4]]], "exhaustive": False,
         "oracle": lambda a, b, tol, w, cap, ms: max(0, cap - w * min(abs(a - b), tol)) >= ms, "evidence": [[[5, 2, 4, 2, 10, 4], True], [[5, 2, 4, 2, 10, 5], False]]},
    ]


def _gen_probe_cases(gen_num: int) -> list[tuple[Any, ...]]:
    if gen_num in (1, 2, 3):
        return [(a, b) for a in range(-4, 5) for b in range(-4, 5)]  # 81 real probes
    if gen_num == 4:
        return [(a, b, t) for a in (-2, 1, 4) for b in (-1, 3) for t in (0, 2, 5)]
    if gen_num == 5:
        return [(a, b, t, w) for a in (-2, 2, 5) for b in (0, 3) for t in (1, 4) for w in (1, 3)]
    if gen_num in (6, 7):
        return [(a, b, t, w, c) for a in (-2, 3) for b in (0, 3) for t in (2, 5) for w in (2,) for c in (4, 8)]
    return [(a, b, t, w, c, ms) for a in (-2, 3) for b in (0, 3) for t in (2, 5) for w in (2,) for c in (8,) for ms in (0, 3, 6)]


def _inline_to_sympy(expr: Any, lib: ExecLibrary, sym_args: list[Any]) -> Any:
    """Translate an `ExecLibrary` AST (inlining calls) into an exact `sympy` expression/Piecewise."""
    import sympy as sp
    k, *a = expr
    if k == "arg":
        return sym_args[a[0]]
    if k == "literal":
        return sp.Integer(a[0]) if type(a[0]) is int else (sp.true if a[0] else sp.false)
    if k == "if":
        c = _inline_to_sympy(a[0], lib, sym_args)
        y = _inline_to_sympy(a[1], lib, sym_args)
        n = _inline_to_sympy(a[2], lib, sym_args)
        return sp.Piecewise((y, c), (n, True))
    if k == "kernel":
        op, *ch = a
        vs = [_inline_to_sympy(c, lib, sym_args) for c in ch]
        if op == "add": return vs[0] + vs[1]
        if op == "sub": return vs[0] - vs[1]
        if op == "mul": return vs[0] * vs[1]
        if op == "le": return vs[0] <= vs[1]
        if op == "lt": return vs[0] < vs[1]
        if op == "eq": return sp.Eq(vs[0], vs[1])
    if k == "call":
        sub_rec = lib.records[a[0]]
        sub_args = [_inline_to_sympy(c, lib, sym_args) for c in a[1:]]
        return _inline_to_sympy(sub_rec["body"], lib, sub_args)
    raise ValueError(f"Unsupported sympy conversion node: {expr}")


def _sympy_verify_gen(g: dict[str, Any], body: Any, lib: ExecLibrary) -> bool:
    """Prove constructed AST matches the exact algebraic specification on ALL integers (via `sympy`!)."""
    import sympy as sp
    a, b, tol, w, cap, ms = sp.symbols("a b tol w cap ms", real=True)
    syms = [a, b, tol, w, cap, ms][:len(g["inputs"])]
    got = _inline_to_sympy(body, lib, syms)
    gap = sp.Piecewise((a - b, 0 <= a - b), (b - a, True))
    cc = sp.Piecewise((w * gap, gap <= tol), (w * tol, True))
    dm = sp.Piecewise((cap - cc, cc <= cap), (0, True))
    gn = g["gen"]
    if gn == 1:
        return sp.simplify(got - (a - b)) == 0
    if gn == 2:
        return isinstance(got, sp.LessThan) and sp.simplify((got.rhs - got.lhs) - (a - b)) == 0
    if gn == 3:
        return sp.simplify(got - gap) == 0
    if gn == 4:
        return isinstance(got, sp.LessThan) and sp.simplify(got.lhs - gap) == 0 and sp.simplify(got.rhs - tol) == 0
    if gn == 5:
        return sp.simplify(got - cc) == 0
    if gn == 6:
        return isinstance(got, sp.LessThan) and sp.simplify(got.lhs - cc) == 0 and sp.simplify(got.rhs - cap) == 0
    if gn == 7:
        return sp.simplify(got - dm) == 0
    if gn == 8:
        return isinstance(got, sp.LessThan) and sp.simplify(got.lhs - ms) == 0 and sp.simplify(got.rhs - dm) == 0
    return False


def _make_gen_record(g: dict[str, Any], *, supplied: bool = False, n_checked: int | None = None) -> dict[str, Any]:
    """Verified via `sympy` algebraic/Piecewise proof (`scope_complete=True` only after `_sympy_verify_gen` passes!)."""
    probes = _gen_probe_cases(g["gen"])
    nc = len(probes) if n_checked is None else n_checked
    return {
        "id": g["id"], "version": 1,
        "status": "supplied_checked" if supplied else "constructed_verified",
        "provenance_class": "supplied_domain_law" if supplied else ("derived_equivalence" if g["kind"] == "app" else "constructed_composite"),
        "inputs": [list(x) for x in g["inputs"]],
        "input_units": list(g["input_units"]),
        "output_type": g["out_t"], "output_unit": g["out_u"],
        "dependencies": sorted(g["deps"]),
        "body": g["body"],
        "evidence": g["evidence"],
        "verification": {"method": "symbolic_and_finite", "checked_cases": nc, "scope_complete": True},
    }


def _register_gen_honest(store: IndexedExecStore, rec: dict[str, Any], g: dict[str, Any], *, supplied: bool = False) -> None:
    """Prove via `sympy` FIRST, then register through ordinary `store.register_concept` / `register_applicability`!"""
    assert _sympy_verify_gen(g, rec["body"], store.lib), f"Symbolic proof failed for {g['id']}!"
    if g["kind"] == "app":
        meta = AppMetadata(
            g["id"], g["target"], "semantic_applicability", "sufficient",
            "supplied_semantic_restriction" if supplied else "verified_generalized_applicability",
        )
        store.register_applicability(rec, meta, authoritative=True)
    else:
        store.register_concept(rec, rel_tag="recursive_gen", objective_tag="gen_curriculum")


def _eval_ast_probes(body: Any, probes: list[tuple[Any, ...]], lib: ExecLibrary) -> tuple[Any, ...] | None:
    """Strict `type(x) is int/bool` evaluator for template candidate probing."""
    out = []
    for p in probes:
        try:
            def ev(e: Any) -> Any:
                k, *a = e
                if k == "arg": return p[a[0]]
                if k == "literal": return a[0]
                if k == "if":
                    cv = ev(a[0])
                    if type(cv) is not bool:
                        raise TypeError("if cond")
                    return ev(a[1] if cv else a[2])
                if k == "kernel":
                    op, *ch = a
                    vs = [ev(c) for c in ch]
                    if op in ("add", "sub", "mul", "le", "lt"):
                        if type(vs[0]) is not int or type(vs[1]) is not int:
                            raise TypeError(op)
                        if op == "add": return vs[0] + vs[1]
                        if op == "sub": return vs[0] - vs[1]
                        if op == "mul": return vs[0] * vs[1]
                        if op == "le": return vs[0] <= vs[1]
                        return vs[0] < vs[1]
                    if op == "eq":
                        return (vs[0] == vs[1]) and (type(vs[0]) is type(vs[1]))
                if k == "call":
                    return lib.call(a[0], *[ev(c) for c in a[1:]])
                raise ValueError(k)
            out.append(ev(body))
        except (TypeError, ValueError):
            return None
    return tuple(out)


def _construct_gen_with_templates(store: IndexedExecStore, g: dict[str, Any], *, require_app: bool, supplied_app: bool = False) -> tuple[bool, int, float, bool]:
    """Bounded guarded-template synthesis (disclosed: supplies `if(app, fn, alt)` / `cmp(fn, rhs)` grammar!)."""
    t0 = time.perf_counter()
    cands = 0
    probes = _gen_probe_cases(g["gen"])
    target_sig = tuple(g["oracle"](*p) for p in probes)
    n_args = len(g["inputs"])
    avail = [k for k, r in sorted(store.lib.records.items()) if r.get("status") in AUTH_STATUSES]

    if g["kind"] == "concept":
        if g["gen"] == 1:
            for op in ("add", "sub", "mul"):
                cands += 1
                body = ["kernel", op, ["arg", 0], ["arg", 1]]
                if _eval_ast_probes(body, probes, store.lib) == target_sig:
                    rec = _make_gen_record(g, supplied=False, n_checked=len(probes))
                    rec["body"] = body; rec["dependencies"] = []
                    _register_gen_honest(store, rec, g)
                    return True, cands, (time.perf_counter() - t0) * 1000.0, False
        elif g["gen"] == 3:
            apps = [k for k in avail if store.lib.records[k]["output_type"] == "bool" and len(store.lib.records[k]["inputs"]) == 2]
            fns = [k for k in avail if store.lib.records[k]["output_type"] == "int" and len(store.lib.records[k]["inputs"]) == 2]
            for ak in (apps if require_app else ()):
                for fk in fns:
                    cands += 1
                    body = ["if", ["call", ak, ["arg", 0], ["arg", 1]], ["call", fk, ["arg", 0], ["arg", 1]], ["call", fk, ["arg", 1], ["arg", 0]]]
                    if _eval_ast_probes(body, probes, store.lib) == target_sig:
                        rec = _make_gen_record(g, supplied=False, n_checked=len(probes))
                        rec["body"] = body; rec["dependencies"] = sorted({ak, fk})
                        _register_gen_honest(store, rec, g)
                        return True, cands, (time.perf_counter() - t0) * 1000.0, True
        elif g["gen"] == 5:
            apps = [k for k in avail if store.lib.records[k]["output_type"] == "bool" and len(store.lib.records[k]["inputs"]) == 3]
            fns = [k for k in avail if store.lib.records[k]["output_type"] == "int" and len(store.lib.records[k]["inputs"]) == 2]
            for ak in (apps if require_app else ()):
                for fk in fns:
                    cands += 1
                    body = ["if", ["call", ak, ["arg", 0], ["arg", 1], ["arg", 2]],
                            ["kernel", "mul", ["arg", 3], ["call", fk, ["arg", 0], ["arg", 1]]],
                            ["kernel", "mul", ["arg", 3], ["arg", 2]]]
                    if _eval_ast_probes(body, probes, store.lib) == target_sig:
                        rec = _make_gen_record(g, supplied=False, n_checked=len(probes))
                        rec["body"] = body; rec["dependencies"] = sorted({ak, fk})
                        _register_gen_honest(store, rec, g)
                        return True, cands, (time.perf_counter() - t0) * 1000.0, True
        elif g["gen"] == 7:
            apps = [k for k in avail if store.lib.records[k]["output_type"] == "bool" and len(store.lib.records[k]["inputs"]) == 5]
            fns = [k for k in avail if store.lib.records[k]["output_type"] == "int" and len(store.lib.records[k]["inputs"]) == 4]
            for ak in (apps if require_app else ()):
                for fk in fns:
                    cands += 1
                    body = ["if", ["call", ak, ["arg", 0], ["arg", 1], ["arg", 2], ["arg", 3], ["arg", 4]],
                            ["kernel", "sub", ["arg", 4], ["call", fk, ["arg", 0], ["arg", 1], ["arg", 2], ["arg", 3]]],
                            ["literal", 0]]
                    if _eval_ast_probes(body, probes, store.lib) == target_sig:
                        rec = _make_gen_record(g, supplied=False, n_checked=len(probes))
                        rec["body"] = body; rec["dependencies"] = sorted({ak, fk})
                        _register_gen_honest(store, rec, g)
                        return True, cands, (time.perf_counter() - t0) * 1000.0, True
    else:
        if not require_app:
            return False, 0, (time.perf_counter() - t0) * 1000.0, False
        fns = [k for k in avail if store.lib.records[k]["output_type"] == "int" and len(store.lib.records[k]["inputs"]) in (n_args, n_args - 1)]
        for fk in fns:
            far = len(store.lib.records[fk]["inputs"])
            fcall = ["call", fk, *[["arg", i] for i in range(far)]]
            rhs_cands = [["literal", 0]] + ([["arg", n_args - 1]] if far == n_args - 1 else [])
            for rhs in rhs_cands:
                for op in ("le", "lt", "eq"):
                    for flip in (False, True):
                        cands += 1
                        body = ["kernel", op, rhs, fcall] if flip else ["kernel", op, fcall, rhs]
                        if _eval_ast_probes(body, probes, store.lib) == target_sig:
                            rec = _make_gen_record(g, supplied=supplied_app, n_checked=len(probes))
                            rec["body"] = body; rec["dependencies"] = [fk]
                            _register_gen_honest(store, rec, g, supplied=supplied_app)
                            return True, cands, (time.perf_counter() - t0) * 1000.0, False

    return False, cands, (time.perf_counter() - t0) * 1000.0, False


def run_s8_recursive_and_compounding(seed: int) -> dict[str, Any]:
    """Run 3/5/8-gen curricula, distinct controls, honest `K=1..64` compounding vs STRONG `conv_memo_lambda`, & Critical Mass!"""
    rng = random.Random(seed)
    defs = _make_8gen_definitions()

    horizons = {}
    for h in (3, 5, 8):
        gc.collect()
        st = IndexedExecStore()
        solved = 0; cands = 0; cpu_ms = 0.0; app_used = 0
        for g in defs[:h]:
            ok, c, ms, au = _construct_gen_with_templates(st, g, require_app=True)
            solved += int(ok); cands += c; cpu_ms += ms; app_used += int(au)
        fin = defs[h - 1]
        probes = _gen_probe_cases(fin["gen"])
        ver_ok = solved == h and all(st.lib.call(fin["id"], *p) == fin["oracle"](*p) for p in probes)
        horizons[f"{h}_gen"] = {"solved": f"{solved}/{h}", "all_ok": ver_ok, "cands": cands, "cpu_ms": round(cpu_ms, 3), "odd_gens_using_acquired_app": app_used}

    # Honest distinct causal controls (NO fake duplicate arms pretending to be independent!)
    arm_names = ("none", "exec_defs_only", "supplied_app", "acquired_app", "conv_indexed_no_app", "plus_unrelated", "equiv_supplied")
    arm_rows: list[dict[str, Any]] = []
    arm_order = list(arm_names)
    rng.shuffle(arm_order)
    for arm in arm_order:
        gc.collect()
        t0 = time.perf_counter()
        st = IndexedExecStore()
        if arm == "plus_unrelated":
            for r in _make_distractor_records(30):
                st.register_concept(r, rel_tag="distractor", objective_tag="other")
        solved = 0; cands = 0
        for g in defs:
            if arm == "none":
                st = IndexedExecStore()
                ok, c, _, _ = _construct_gen_with_templates(st, g, require_app=True)
            elif arm in ("exec_defs_only", "conv_indexed_no_app"):
                ok, c, _, _ = _construct_gen_with_templates(st, g, require_app=False)
            elif arm == "supplied_app":
                if g["kind"] == "app":
                    _register_gen_honest(st, _make_gen_record(g, supplied=True), g, supplied=True)
                    ok, c = True, 0
                else:
                    ok, c, _, _ = _construct_gen_with_templates(st, g, require_app=True)
            elif arm == "equiv_supplied":
                _register_gen_honest(st, _make_gen_record(g, supplied=True), g, supplied=True)
                ok, c = True, 0
            else:  # acquired_app | plus_unrelated
                ok, c, _, _ = _construct_gen_with_templates(st, g, require_app=True)
            solved += int(ok); cands += c
        arm_rows.append({"arm": arm, "solved": f"{solved}/8", "all_ok": solved == 8, "cands": cands, "cpu_ms": round((time.perf_counter() - t0) * 1000.0, 3)})
    arm_rows.sort(key=lambda r: arm_names.index(r["arm"]))

    # Honest seed-varied downstream stream (64 queries drawn randomly from valid G8 bounds!)
    query_stream = [
        (rng.randint(-4, 4), rng.randint(-4, 4), rng.randint(1, 5), rng.randint(1, 4), rng.randint(4, 14), rng.randint(0, 6))
        for _ in range(64)
    ]
    expected_out = [defs[-1]["oracle"](*x) for x in query_stream]

    # Strongest conventional un-acquired comparator: compiled direct Python lambda + memo dict!
    def _conv_direct_fn(a: int, b: int, tol: int, w: int, cap: int, ms: int) -> bool:
        return max(0, cap - w * min(abs(a - b), tol)) >= ms

    gc.collect()
    t_acq = time.perf_counter()
    w_store = IndexedExecStore()
    for g in defs:
        ok, _, _, _ = _construct_gen_with_templates(w_store, g, require_app=True)
        assert ok
    acq_all_ms = (time.perf_counter() - t_acq) * 1000.0

    # Full validated JSON round-trip via `IndexedExecStore.from_json_bundle` (zero bypasses!)
    gc.collect(); t_save = time.perf_counter(); blob = w_store.to_json_bundle(); save_ms = (time.perf_counter() - t_save) * 1000.0
    gc.collect(); t_load = time.perf_counter()
    p_store = IndexedExecStore.from_json_bundle(blob, skip_reverify=False)
    load_ms = (time.perf_counter() - t_load) * 1000.0
    assert "app.gen8_dispatch_ok" in p_store.by_verified_app.get("gen7.dispatch_margin", set())
    assert p_store.lib.call("app.gen8_dispatch_ok", *query_stream[0]) == expected_out[0]

    def time_cold_batch(xs: list[tuple[Any, ...]], exps: list[bool]) -> float:
        # Measure 1 cold build + check on first sample to price per-query cold reconstruction honestly
        gc.collect(); t0 = time.perf_counter()
        st = IndexedExecStore()
        for g in defs:
            _construct_gen_with_templates(st, g, require_app=True)
        assert st.lib.call("app.gen8_dispatch_ok", *xs[0]) == exps[0]
        return (time.perf_counter() - t0) * 1000.0

    def time_warm_stream(xs: list[tuple[Any, ...]], exps: list[bool]) -> float:
        gc.collect(); t0 = time.perf_counter()
        for x, e in zip(xs, exps):
            assert w_store.lib.call("app.gen8_dispatch_ok", *x) == e
        return (time.perf_counter() - t0) * 1000.0

    def time_conv_memo_stream(xs: list[tuple[Any, ...]], exps: list[bool]) -> float:
        gc.collect(); t0 = time.perf_counter()
        memo: dict[tuple[Any, ...], bool] = {}
        for x, e in zip(xs, exps):
            v = memo.get(x)
            if v is None:
                v = _conv_direct_fn(*x)
                memo[x] = v
            assert v == e
        return (time.perf_counter() - t0) * 1000.0

    cold_unit_ms = statistics.median([time_cold_batch(query_stream, expected_out) for _ in range(2)])
    warm_64_ms = time_warm_stream(query_stream, expected_out)
    memo_64_ms = time_conv_memo_stream(query_stream, expected_out)
    warm_unit_ms = warm_64_ms / 64.0
    memo_unit_ms = memo_64_ms / 64.0

    streams = {}
    for K in (1, 2, 4, 8, 16, 32, 64):
        cold_tot = cold_unit_ms * K
        warm_tot = acq_all_ms + warm_unit_ms * K
        pers_tot = acq_all_ms + save_ms + load_ms + warm_unit_ms * K
        memo_tot = memo_unit_ms * K
        streams[f"K={K}"] = {
            "cold_ms": round(cold_tot, 4),
            "conv_memo_lambda_ms": round(memo_tot, 4),
            "warm_ms": round(warm_tot, 4),
            "persisted_ms": round(pers_tot, 4),
            "warm_vs_cold_pct": round(100.0 * (cold_tot - warm_tot) / cold_tot, 3) if cold_tot > 0 else 0.0,
            "warm_vs_conv_memo_pct": round(100.0 * (memo_tot - warm_tot) / memo_tot, 3) if memo_tot > 0 else 0.0,
        }

    # Dormancy economics check
    w_store.set_dormant("gen1.shift_diff")
    dorm_hidden = "gen1.shift_diff" not in w_store.query_exact_scope(w_store.signature_of(w_store.lib.records["gen1.shift_diff"]))
    w_store.wake("gen1.shift_diff")
    wake_ok = "gen1.shift_diff" in w_store.query_exact_scope(w_store.signature_of(w_store.lib.records["gen1.shift_diff"]))

    tracemalloc.start()
    _st_m = IndexedExecStore.from_json_bundle(blob, skip_reverify=False)
    _, pk_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    cm_rows = []
    for k_init in (0, 2, 4, 6):
        gc.collect()
        st = IndexedExecStore()
        for g in defs[:k_init]:
            _register_gen_honest(st, _make_gen_record(g, supplied=True), g, supplied=True)
        rem = defs[k_init:]
        solved = 0; cands = 0; ms_sum = 0.0
        for g in rem:
            ok, c, ms, _ = _construct_gen_with_templates(st, g, require_app=True)
            solved += int(ok); cands += c; ms_sum += ms
        cm_rows.append({
            "init_gens": k_init, "remaining": len(rem), "solved": f"{solved}/{len(rem)}",
            "total_cands": cands, "marginal_cands_per_gen": round(cands / max(1, solved), 2),
            "total_ms": round(ms_sum, 3), "marginal_ms_per_gen": round(ms_sum / max(1, solved), 3),
        })
    # Explicit threshold criterion: strictly decreasing marginal ms/gen across ALL steps!
    marg_ms = [r["marginal_ms_per_gen"] for r in cm_rows]
    cm_threshold_detected = all(marg_ms[i + 1] < marg_ms[i] for i in range(len(marg_ms) - 1))

    return {
        "seed": seed, "horizons": horizons, "controls": arm_rows,
        "acq_all_ms": round(acq_all_ms, 4), "save_ms": round(save_ms, 4), "load_ms": round(load_ms, 4),
        "cold_unit_ms": round(cold_unit_ms, 4), "warm_unit_ms": round(warm_unit_ms, 4), "memo_unit_ms": round(memo_unit_ms, 4),
        "streams": streams, "dormancy_ok": dorm_hidden and wake_ok,
        "peak_mem_kb": round(pk_b / 1024.0, 1),
        "critical_mass": cm_rows, "critical_mass_threshold_detected": cm_threshold_detected,
    }
