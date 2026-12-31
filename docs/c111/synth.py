"""Cycle 111 — Autonomous Executable Concept Construction & Matched Synthesis Baselines.

Implements 4 equally privileged synthesis strategies over `ExecLibrary`:
1. `unrestricted_enum`: untyped bottom-up AST enumeration (no unit filtering, no OEG pruning)
2. `type_unit_directed`: filters by exact dimensional/type algebra (no OEG pruning)
3. `conv_oeg_synth`: strong conventional Observational-Equivalence Grammar bottom-up synthesizer
   (*Albarghouthi/Udupa/TRANSIT*-style, equally privileged with same primitives & prior library!)
4. `goal_req_guided`: Concept requirement-guided synthesis combining dimensional algebra,
   OEG deduplication, and `fold_add` collection-target lifting over existing verified concepts!

Honest disclosure: `goal_req_guided` IS classical type+OEG bottom-up program synthesis combined
with `ExecLibrary` unit checks and `fold_add` lifting — NOT a brand-new synthesis paradigm.
"""
from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import sympy as sp

from exec_lib import AUTH_STATUSES, ExecLibrary

# General SI dimensional algebra (symmetric product rules; ZERO task-specific entries!)
_UNIT_PROD: dict[frozenset[str], str] = {
    frozenset(("N", "m")): "N*m",
    frozenset(("A", "ohm")): "V",
    frozenset(("A", "V")): "W",
    frozenset(("rate", "qty")): "cap",
}


def mul_unit(u1: str, u2: str) -> str | None:
    if u1 == "1":
        return u2
    if u2 == "1":
        return u1
    if u1 == "bool" or u2 == "bool":
        return None
    if u1 == u2:
        return f"{u1}^2"
    return _UNIT_PROD.get(frozenset((u1, u2)))


def add_unit(u1: str, u2: str) -> str | None:
    if u1 == "bool" or u2 == "bool":
        return None
    if u1 == u2:
        return u1
    return None


@dataclass(frozen=True)
class ConstructionSpec:
    """Formal requirement for a missing executable capability (ZERO target AST or depth!)."""
    target_id: str
    generation: int
    inputs: tuple[Any, ...]               # ExecLibrary input bounds specs
    input_units: tuple[str, ...]
    output_type: str                      # "int" | "bool"
    output_unit: str
    spec_fn: Callable[..., Any]           # Oracle behavioral requirement evaluator (or observations)
    synth_cases: tuple[tuple[Any, ...], ...]    # Inputs visible to synthesis search
    verify_cases: tuple[tuple[Any, ...], ...]   # Held-out / exhaustive scope verification inputs!
    scope_complete: bool = True           # False for under-specified observational-only specs!
    is_collection_fold: bool = False      # Derived from presence of `vec[...]` inputs!
    provenance_note: str = ""


@dataclass
class SynthResult:
    target_id: str
    strategy: str
    status: str  # verified | hypothesis_unverified | failed_budget | rejected_negative
    record: dict[str, Any] | None
    candidates_generated: int
    candidates_evaluated: int
    primitive_evals: int
    cpu_ms: float
    depth_found: int = -1
    reused_concepts: list[str] = field(default_factory=list)
    alternatives_found: int = 0
    note: str = ""


def _eval_ast_fast(expr: Any, vals: tuple[Any, ...], lib: ExecLibrary, eval_counter: list[int]) -> Any:
    eval_counter[0] += 1
    kind, *args = expr
    if kind == "arg":
        return vals[args[0]]
    if kind == "literal":
        return args[0]
    if kind == "if":
        c, y, n = args
        cv = _eval_ast_fast(c, vals, lib, eval_counter)
        if type(cv) is not bool:
            raise TypeError("if cond")
        return _eval_ast_fast(y if cv else n, vals, lib, eval_counter)
    if kind == "kernel":
        op, *ch = args
        if op == "add":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter); b = _eval_ast_fast(ch[1], vals, lib, eval_counter)
            if type(a) is not int or type(b) is not int: raise TypeError("add")
            return a + b
        if op == "sub":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter); b = _eval_ast_fast(ch[1], vals, lib, eval_counter)
            if type(a) is not int or type(b) is not int: raise TypeError("sub")
            return a - b
        if op == "mul":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter); b = _eval_ast_fast(ch[1], vals, lib, eval_counter)
            if type(a) is not int or type(b) is not int: raise TypeError("mul")
            return a * b
        if op == "le":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter); b = _eval_ast_fast(ch[1], vals, lib, eval_counter)
            if type(a) is not int or type(b) is not int: raise TypeError("le")
            return a <= b
        if op == "lt":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter); b = _eval_ast_fast(ch[1], vals, lib, eval_counter)
            if type(a) is not int or type(b) is not int: raise TypeError("lt")
            return a < b
        if op == "eq":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter); b = _eval_ast_fast(ch[1], vals, lib, eval_counter)
            return (a == b) and (type(a) is type(b))
        if op == "neq":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter); b = _eval_ast_fast(ch[1], vals, lib, eval_counter)
            return (a != b) or (type(a) is not type(b))
        if op == "id":
            return _eval_ast_fast(ch[0], vals, lib, eval_counter)
        if op == "and":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter); b = _eval_ast_fast(ch[1], vals, lib, eval_counter)
            if type(a) is not bool or type(b) is not bool: raise TypeError("and")
            return a and b
        if op == "or":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter); b = _eval_ast_fast(ch[1], vals, lib, eval_counter)
            if type(a) is not bool or type(b) is not bool: raise TypeError("or")
            return a or b
        if op == "not":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter)
            if type(a) is not bool: raise TypeError("not")
            return not a
        if op == "neg":
            a = _eval_ast_fast(ch[0], vals, lib, eval_counter)
            if type(a) is not int: raise TypeError("neg")
            return -a
    if kind == "call":
        tgt, *ch = args
        ops = [_eval_ast_fast(c, vals, lib, eval_counter) for c in ch]
        return lib.call(tgt, *ops)
    if kind == "fold_add":
        efn, ves, ses = args
        if not ves:
            raise ValueError("fold_add requires >=1 vector")
        vecs = [_eval_ast_fast(v, vals, lib, eval_counter) for v in ves]
        scas = [_eval_ast_fast(s, vals, lib, eval_counter) for s in ses]
        n = len(vecs[0])
        if any(len(v) != n for v in vecs[1:]):
            raise ValueError("fold_add unequal vector lengths")
        acc = 0
        for i in range(n):
            r = lib.call(efn, *([v[i] for v in vecs] + scas))
            if type(r) is not int:
                raise TypeError("fold_add requires strict int element return")
            acc += r
        return acc
    raise ValueError(f"Unsupported expr: {expr}")


def _collect_deps(expr: Any) -> list[str]:
    out: set[str] = set()
    def walk(e: Any) -> None:
        k, *a = e
        if k == "call":
            out.add(a[0])
            for ch in a[1:]:
                walk(ch)
        elif k == "fold_add":
            out.add(a[0])
            for ch in (*a[1], *a[2]):
                walk(ch)
        elif k in ("if", "kernel"):
            for ch in (a if k == "if" else a[1:]):
                walk(ch)
    walk(expr)
    return sorted(out)


def _ast_size(expr: Any) -> int:
    k, *a = expr
    if k in ("arg", "literal"):
        return 1
    if k == "if":
        return 1 + sum(_ast_size(c) for c in a)
    if k == "kernel":
        return 1 + sum(_ast_size(c) for c in a[1:])
    if k == "call":
        return 1 + sum(_ast_size(c) for c in a[1:])
    if k == "fold_add":
        return 2 + sum(_ast_size(c) for c in (*a[1], *a[2]))
    return 1


def _strip_vec_unit(u: str) -> str:
    return u[4:-1] if u.startswith("vec[") and u.endswith("]") else u


def _make_record(spec: ConstructionSpec, body: Any, checked_cases: int, status: str) -> dict[str, Any]:
    ev_in = spec.verify_cases[:4] if spec.verify_cases else spec.synth_cases[:4]
    ev = [[list(a), spec.spec_fn(*a)] for a in ev_in]
    return {
        "id": spec.target_id,
        "version": 1,
        "status": status,
        "provenance_class": "constructed_composite" if status == "constructed_verified" else "observational_hypothesis",
        "inputs": [dict(x) if isinstance(x, dict) else list(x) for x in spec.inputs],
        "input_units": list(spec.input_units),
        "output_type": spec.output_type,
        "output_unit": spec.output_unit,
        "dependencies": _collect_deps(body),
        "body": body,
        "evidence": ev,
        "verification": {
            "method": "exhaustive_finite" if spec.scope_complete else "observations_only",
            "checked_cases": checked_cases,
            "scope_complete": spec.scope_complete,
        },
    }


def _synthesize_collection(
    spec: ConstructionSpec,
    lib: ExecLibrary,
    strategy: str,
    max_candidates: int,
    t0: float,
) -> SynthResult:
    """Synthesize collection-level definitions using `fold_add` + existing scalar/vector concepts!"""
    vec_idxs = [i for i, inp in enumerate(spec.inputs) if isinstance(inp, dict) and "vec" in inp]
    sca_idxs = [i for i in range(len(spec.inputs)) if i not in vec_idxs]
    vec_units = [_strip_vec_unit(spec.input_units[i]) for i in vec_idxs]
    sca_units = [spec.input_units[i] for i in sca_idxs]
    target_sig = tuple(spec.spec_fn(*a) for a in spec.synth_cases)
    use_units = strategy in ("type_unit_directed", "goal_req_guided")

    cands_gen = 0
    cands_eval = 0
    ev_cnt = [0]
    found: list[tuple[int, Any]] = []

    # Candidate scalar/vector helper concepts currently authoritative in `lib`
    auth_ids = [k for k, r in sorted(lib.records.items()) if r.get("status") in AUTH_STATUSES]

    # 1. Direct vector-concept reuse (e.g. `g2.total_power(Is, Rs) <= Pmax`)
    for cid in auth_ids:
        rec = lib.records[cid]
        v_in = [i for i, inp in enumerate(rec["inputs"]) if isinstance(inp, dict) and "vec" in inp]
        if len(v_in) == len(vec_idxs) and len(rec["inputs"]) == len(vec_idxs):
            if use_units and any(rec.get("input_units", [None]*len(v_in))[j] != spec.input_units[vec_idxs[j]] for j in range(len(v_in))):
                continue
            call_e = ["call", cid, *[["arg", vi] for vi in vec_idxs]]
            # Direct return or binary comparison against scalar threshold arg (e.g. `<= Pmax`, `== 0`)
            exprs: list[Any] = []
            if rec.get("output_type") == spec.output_type:
                exprs.append(call_e)
            if rec.get("output_type") == "int" and spec.output_type == "bool":
                for op in ("eq", "le", "lt"):
                    exprs.append(["kernel", op, call_e, ["literal", 0]])
                    for si in sca_idxs:
                        if not use_units or spec.input_units[si] == rec.get("output_unit"):
                            exprs.append(["kernel", op, call_e, ["arg", si]])
            for e in exprs:
                if cands_gen >= max_candidates:
                    break
                cands_gen += 1
                try:
                    sig = tuple(_eval_ast_fast(e, a, lib, ev_cnt) for a in spec.synth_cases)
                    cands_eval += 1
                    if sig == target_sig and all(type(x) is type(y) for x, y in zip(sig, target_sig)):
                        found.append((_ast_size(e), e))
                except Exception:
                    continue

    # 2. `fold_add` over any matching element concept in `lib`!
    for cid in auth_ids:
        rec = lib.records[cid]
        if any(isinstance(inp, dict) and "vec" in inp for inp in rec["inputs"]):
            continue
        if len(rec["inputs"]) != len(vec_idxs) + len(sca_idxs):
            continue
        c_units = rec.get("input_units", [])
        if use_units and len(c_units) == len(rec["inputs"]):
            if tuple(c_units[:len(vec_idxs)]) != tuple(vec_units):
                continue
            if tuple(c_units[len(vec_idxs):]) != tuple(sca_units):
                continue
        fold_e = ["fold_add", cid, [["arg", i] for i in vec_idxs], [["arg", i] for i in sca_idxs]]
        exprs = []
        if spec.output_type == "int":
            if not use_units or rec.get("output_unit") == spec.output_unit:
                exprs.append(fold_e)
        else:
            for op in ("eq", "le", "lt"):
                exprs.append(["kernel", op, fold_e, ["literal", 0]])
                for si in sca_idxs:
                    if not use_units or spec.input_units[si] == rec.get("output_unit"):
                        exprs.append(["kernel", op, fold_e, ["arg", si]])
        for e in exprs:
            if cands_gen >= max_candidates:
                break
            cands_gen += 1
            try:
                sig = tuple(_eval_ast_fast(e, a, lib, ev_cnt) for a in spec.synth_cases)
                cands_eval += 1
                if sig == target_sig and all(type(x) is type(y) for x, y in zip(sig, target_sig)):
                    found.append((_ast_size(e), e))
            except Exception:
                continue

    # Also support `fold_add` dropping a trailing scalar threshold arg (e.g., `g3.thermal_safe(Is, Rs, Pmax)`)!
    if sca_idxs:
        for cid in auth_ids:
            rec = lib.records[cid]
            if any(isinstance(inp, dict) and "vec" in inp for inp in rec["inputs"]):
                continue
            if len(rec["inputs"]) != len(vec_idxs):
                continue
            c_units = rec.get("input_units", [])
            if use_units and len(c_units) == len(vec_idxs) and tuple(c_units) != tuple(vec_units):
                continue
            fold_e = ["fold_add", cid, [["arg", i] for i in vec_idxs], []]
            if spec.output_type == "bool":
                for op in ("le", "lt", "eq"):
                    for si in sca_idxs:
                        if use_units and spec.input_units[si] != rec.get("output_unit"):
                            continue
                        e = ["kernel", op, fold_e, ["arg", si]]
                        cands_gen += 1
                        try:
                            sig = tuple(_eval_ast_fast(e, a, lib, ev_cnt) for a in spec.synth_cases)
                            cands_eval += 1
                            if sig == target_sig and all(type(x) is type(y) for x, y in zip(sig, target_sig)):
                                found.append((_ast_size(e), e))
                        except Exception:
                            continue

    if not found:
        return SynthResult(spec.target_id, strategy, "failed_budget", None, cands_gen, cands_eval, ev_cnt[0], (time.perf_counter() - t0) * 1000.0)

    found.sort(key=lambda x: x[0])
    # Verify across ALL held-out / exhaustive `verify_cases`!
    verified_alts: list[tuple[int, Any]] = []
    for sz, expr in found:
        ok = True
        for a in spec.verify_cases:
            try:
                got = _eval_ast_fast(expr, a, lib, ev_cnt)
                exp = spec.spec_fn(*a)
                if got != exp or type(got) is not type(exp):
                    ok = False; break
            except Exception:
                ok = False; break
        if ok:
            verified_alts.append((sz, expr))
    if not verified_alts:
        return SynthResult(spec.target_id, strategy, "rejected_negative", None, cands_gen, cands_eval, ev_cnt[0], (time.perf_counter() - t0) * 1000.0, note="failed_heldout_verify")

    best_sz, best_expr = verified_alts[0]
    status = "constructed_verified" if spec.scope_complete else "hypothesis_unverified"
    rec_out = _make_record(spec, best_expr, len(spec.verify_cases), status)
    return SynthResult(
        spec.target_id, strategy, "verified" if spec.scope_complete else "hypothesis_unverified",
        rec_out, cands_gen, cands_eval, ev_cnt[0], (time.perf_counter() - t0) * 1000.0,
        depth_found=best_sz, reused_concepts=_collect_deps(best_expr), alternatives_found=len(verified_alts),
    )


def synthesize(
    spec: ConstructionSpec,
    lib: ExecLibrary,
    strategy: str = "goal_req_guided",
    *,
    max_depth: int = 4,
    max_candidates: int = 3500,
    require_unambiguous_obs: bool = False,
) -> SynthResult:
    """Synthesize a missing executable definition inside `ExecLibrary` (zero target leaks!)."""
    t0 = time.perf_counter()
    has_vec = any(isinstance(inp, dict) and "vec" in inp for inp in spec.inputs)
    if has_vec or spec.is_collection_fold:
        return _synthesize_collection(spec, lib, strategy, max_candidates, t0)

    use_units = strategy in ("type_unit_directed", "goal_req_guided")
    use_oeg = strategy in ("conv_oeg_synth", "goal_req_guided")
    target_sig = tuple(spec.spec_fn(*a) for a in spec.synth_cases)
    n_args = len(spec.inputs)

    # Helper concepts available in `lib` (authoritative ONLY!)
    auth_calls = []
    for cid, r in sorted(lib.records.items()):
        if r.get("status") not in AUTH_STATUSES:
            continue
        if any(isinstance(inp, dict) and "vec" in inp for inp in r["inputs"]):
            continue
        if len(r["inputs"]) <= n_args:
            auth_calls.append((cid, r))

    # Layers: list of `(expr, typ, unit, sig)`
    seen_sigs: set[tuple[Any, ...]] = set()
    cands_gen = 0
    cands_eval = 0
    ev_cnt = [0]
    layers: list[list[tuple[Any, str, str, tuple[Any, ...]]]] = []
    matching_sigs_all: list[tuple[int, Any]] = []

    def try_add(expr: Any, typ: str, unit: str, out_layer: list[Any], depth: int) -> bool:
        nonlocal cands_gen, cands_eval
        if cands_gen >= max_candidates:
            return False
        cands_gen += 1
        try:
            sig = tuple(_eval_ast_fast(expr, a, lib, ev_cnt) for a in spec.synth_cases)
        except Exception:
            return True
        cands_eval += 1
        # Check exact match on synth_cases!
        if typ == spec.output_type and (not use_units or unit == spec.output_unit):
            if sig == target_sig and all(type(x) is type(y) for x, y in zip(sig, target_sig)):
                matching_sigs_all.append((depth, expr))
        if use_oeg:
            skey = (typ, unit if use_units else "*", tuple((type(x).__name__, x) for x in sig))
            if skey in seen_sigs:
                return True
            seen_sigs.add(skey)
        out_layer.append((expr, typ, unit, sig))
        return True

    # Layer 0: args + literal 0 (emit single zero matching target/arg unit when unit-directed, avoiding duplicate bloat!)
    l0: list[Any] = []
    for i in range(n_args):
        is_bool = isinstance(spec.inputs[i], dict) and spec.inputs[i].get("type") == "bool"
        try_add(["arg", i], "bool" if is_bool else "int", spec.input_units[i], l0, 0)
    z_unit = spec.input_units[0] if (spec.input_units and spec.output_type == "int") else (spec.input_units[0] if spec.input_units else "1")
    try_add(["literal", 0], "int", z_unit, l0, 0)
    layers.append(l0)

    def _finish_if_found(cur_depth: int) -> SynthResult | None:
        if not matching_sigs_all:
            return None
        # Check held-out / exhaustive `verify_cases`
        verified: list[tuple[int, Any]] = []
        for dp, ex in matching_sigs_all:
            ok = True
            for a in spec.verify_cases:
                try:
                    got = _eval_ast_fast(ex, a, lib, ev_cnt)
                    exp = spec.spec_fn(*a)
                    if got != exp or type(got) is not type(exp):
                        ok = False; break
                except Exception:
                    ok = False; break
            if ok:
                verified.append((dp, ex))
        if not verified:
            return SynthResult(
                spec.target_id, strategy, "rejected_negative", None,
                cands_gen, cands_eval, ev_cnt[0], (time.perf_counter() - t0) * 1000.0,
                note="matched_synth_but_failed_heldout_verify",
            )
        if not spec.scope_complete or (require_unambiguous_obs and len(verified) > 1):
            rec_h = _make_record(spec, verified[0][1], len(spec.verify_cases), "hypothesis_unverified")
            return SynthResult(
                spec.target_id, strategy, "hypothesis_unverified", rec_h,
                cands_gen, cands_eval, ev_cnt[0], (time.perf_counter() - t0) * 1000.0,
                depth_found=cur_depth, reused_concepts=_collect_deps(verified[0][1]),
                alternatives_found=len(verified), note="underspecified_or_ambiguous_observations",
            )
        verified.sort(key=lambda t: (_ast_size(t[1]), t[0]))
        best_dp, best_ex = verified[0]
        rec_v = _make_record(spec, best_ex, len(spec.verify_cases), "constructed_verified")
        return SynthResult(
            spec.target_id, strategy, "verified", rec_v,
            cands_gen, cands_eval, ev_cnt[0], (time.perf_counter() - t0) * 1000.0,
            depth_found=best_dp, reused_concepts=_collect_deps(best_ex), alternatives_found=len(verified),
        )

    res0 = _finish_if_found(0)
    if res0 is not None:
        return res0

    # Bottom-up expansion layers 1..max_depth
    for depth in range(1, max_depth + 1):
        pool_prev = [x for ly in layers for x in ly]
        new_layer: list[Any] = []
        last_layer = layers[-1]

        # 1. Calls to existing authoritative concepts (prior reuse!)
        for cid, r in auth_calls:
            ar = len(r["inputs"])
            c_in_u = r.get("input_units", ["1"] * ar)
            c_out_t = r.get("output_type", "int")
            c_out_u = r.get("output_unit", "1")
            slot_cands: list[list[Any]] = []
            feasible = True
            for j in range(ar):
                sc_all = [x for x in pool_prev if (not use_units or x[2] == c_in_u[j]) and x[1] == ("bool" if isinstance(r["inputs"][j], dict) and r["inputs"][j].get("type") == "bool" else "int")]
                if not sc_all:
                    feasible = False; break
                # Keep newest-layer entries + base entries (never starve Layer 1/2!)
                sc_new = [x for x in sc_all if x in last_layer]
                sc_old = [x for x in sc_all if x not in last_layer]
                slot_cands.append((sc_new[:8] + sc_old[:8])[:16])
            if not feasible:
                continue
            for combo in itertools.product(*slot_cands):
                # Require at least one arg from previous layer when depth > 1
                if depth > 1 and not any(c in last_layer for c in combo):
                    continue
                if not try_add(["call", cid, *[c[0] for c in combo]], c_out_t, c_out_u, new_layer, depth):
                    break

        ints_new = [x for x in last_layer if x[1] == "int"]
        ints_old = [x for x in pool_prev if x[1] == "int" and x not in last_layer]
        ints_prev = ints_new[:14] + ints_old[:14]
        bools_all = [x for x in pool_prev if x[1] == "bool"]
        bools_nonconst = [x for x in bools_all if len(set(x[3])) > 1]
        bools_new = [x for x in bools_nonconst if x in last_layer]
        bools_old = [x for x in bools_nonconst if x not in last_layer]
        bools_prev = (bools_new + bools_old)[:32]

        # 2. Combine existing non-constant booleans first when target is bool (general type-directed ordering!)
        if spec.output_type == "bool" and bools_prev:
            for a in bools_prev:
                for b in bools_prev:
                    if cands_gen >= max_candidates:
                        break
                    if a[0] == b[0]:
                        continue
                    if depth > 1 and (a not in last_layer and b not in last_layer):
                        continue
                    try_add(["kernel", "and", a[0], b[0]], "bool", "bool", new_layer, depth)

        # 3. Binary arithmetic & comparison kernels
        emit_int_ops = not (depth == max_depth and spec.output_type == "bool")
        for a in ints_prev:
            for b in ints_prev:
                if cands_gen >= max_candidates:
                    break
                if depth > 1 and (a not in last_layer and b not in last_layer):
                    continue
                if emit_int_ops:
                    au = add_unit(a[2], b[2]) if use_units else a[2]
                    if au is not None:
                        try_add(["kernel", "add", a[0], b[0]], "int", au, new_layer, depth)
                        try_add(["kernel", "sub", a[0], b[0]], "int", au, new_layer, depth)
                    mu = mul_unit(a[2], b[2]) if use_units else a[2]
                    if mu is not None:
                        try_add(["kernel", "mul", a[0], b[0]], "int", mu, new_layer, depth)
                # comparisons (same unit)
                if not use_units or a[2] == b[2]:
                    try_add(["kernel", "le", a[0], b[0]], "bool", "bool", new_layer, depth)
                    try_add(["kernel", "eq", a[0], b[0]], "bool", "bool", new_layer, depth)
        # 3b. Boolean binary kernels (when not already run above)
        if spec.output_type != "bool":
            for a in bools_prev:
                for b in bools_prev:
                    if cands_gen >= max_candidates:
                        break
                    if a[0] == b[0]:
                        continue
                    if depth > 1 and (a not in last_layer and b not in last_layer):
                        continue
                    try_add(["kernel", "and", a[0], b[0]], "bool", "bool", new_layer, depth)

        # 4. Conditionals `if(cond, yes, no)` (skip if final depth only seeks `bool`!)
        if depth >= 2 and bools_prev and ints_prev and emit_int_ops:
            conds = bools_prev[:6]
            brs = [x for x in pool_prev if x[1] == "int"][:6]
            for c in conds:
                for y in brs:
                    for n in brs:
                        if cands_gen >= max_candidates:
                            break
                        if y[0] == n[0]:
                            continue
                        if use_units and y[2] != n[2]:
                            continue
                        if not (c in last_layer or y in last_layer or n in last_layer):
                            continue
                        try_add(["if", c[0], y[0], n[0]], "int", y[2], new_layer, depth)

        layers.append(new_layer)
        res_d = _finish_if_found(depth)
        if res_d is not None:
            return res_d
        if cands_gen >= max_candidates:
            break

    return SynthResult(
        spec.target_id, strategy, "failed_budget", None,
        cands_gen, cands_eval, ev_cnt[0], (time.perf_counter() - t0) * 1000.0,
        note="exhausted_depth_or_candidate_budget",
    )


def sympy_equiv_check(expr1_str: str, expr2_str: str) -> bool:
    """Independent symbolic equivalence verification for multiple valid constructions."""
    return sp.simplify(sp.sympify(expr1_str) - sp.sympify(expr2_str)) == 0
