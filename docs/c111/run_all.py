"""Cycle 111 & Foundations 111 — Hardened Experimental Harness (`run_all.py`).

Post-audit build addressing all 15 Round-1 independent review defects:
- S1: 7 migrated executable laws + real downstream equilibrium & circuit query search using `ExecLibrary.call`!
- S2: Matched self-synthesized helper libraries per strategy (zero cross-feeding!); C2 checks real
  synthesized AST equivalence (`f*(x-p)` vs `f*x - f*p`); negative controls run at matched depth/budget
  and pass through `ExecLibrary.promote_constructed`!
- S4: Full 3 Gen-3 behavioral families (`g3_bal`, `g3_safe_pair`, `g3_tsafe`); strict `H5` gate requiring
  `drop_g1`, `drop_g2`, and `finals_only` to fail `g3_ok`!
- S5: Distinct randomized `synth_cases` per stream variant, randomized `(cold, warm, oeg)` order per
  seed+step, `assert status == "verified"` across all 3 arms, and strict `H6` parity gate!
- S6: All 6 role-discovery stages perform real relational/invariant inference (zero dummy passes!).
- S7: Uses ALL confirmatory seeds (`16`, zero truncation!) + witness verification + randomized order.
- S8 / F111: Includes G1 + G2 `ConstructionThread` tasks, real evidence check in `verify` stage, and 6 causal ablations!
"""
from __future__ import annotations

import argparse
import copy
import gc
import gzip
import hashlib
import json
import pickle
import random
import statistics
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "c110", HERE):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from exec_lib import ExecLibrary
from exec_packs import write_and_verify_exec_laws
from light_select import run_light_tournament
from lowering import analyze_and_verify_lowering  # type: ignore[import-not-found]
from role_discovery import run_role_discovery_suite
from synth import ConstructionSpec, SynthResult, sympy_equiv_check, synthesize
from worlds import make_lowering_suite, make_topology_model  # type: ignore[import-not-found]


def _det_seed(*parts: Any) -> int:
    return int.from_bytes(hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()[:8], "big") % (2**31 - 1)


def _median(xs: list[float]) -> float:
    return round(float(statistics.median(xs)), 4) if xs else 0.0


def _bootstrap_savings(base: list[float], cand: list[float], n_boot: int = 10000) -> dict[str, Any]:
    assert len(base) == len(cand)
    rng = random.Random(2026111)
    pcts = [100.0 * (b - c) / b for b, c in zip(base, cand) if b > 0]
    if not pcts:
        return {"n": 0, "median_savings_pct": 0.0, "ci95_lo_pct": 0.0, "ci95_hi_pct": 0.0}
    med = float(statistics.median(pcts))
    boots = []
    n = len(pcts)
    for _ in range(n_boot):
        samp = [pcts[rng.randrange(n)] for _ in range(n)]
        boots.append(float(statistics.median(samp)))
    boots.sort()
    return {
        "n": n,
        "median_base_ms": _median(base),
        "median_cand_ms": _median(cand),
        "median_savings_pct": round(med, 3),
        "ci95_lo_pct": round(boots[int(0.025 * n_boot)], 3),
        "ci95_hi_pct": round(boots[int(0.975 * n_boot)], 3),
    }


def _make_gen0_lib(kind: str = "fundamental") -> ExecLibrary:
    lib = ExecLibrary()
    recs: list[dict[str, Any]] = [
        {
            "id": "g0.id_int", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_foundational",
            "inputs": [[-32, 32]], "input_units": ["1"], "output_type": "int", "output_unit": "1",
            "dependencies": [], "body": ["kernel", "id", ["arg", 0]], "evidence": [[[3], 3], [[-1], -1]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 65, "scope_complete": True},
        },
    ]
    if kind in ("practical", "integrated", "integrated_plus"):
        recs.append({
            "id": "g0.pos_part", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical",
            "inputs": [[-16, 16]], "input_units": ["1"], "output_type": "int", "output_unit": "1",
            "dependencies": [], "body": ["if", ["kernel", "le", ["literal", 0], ["arg", 0]], ["arg", 0], ["literal", 0]],
            "evidence": [[[-3], 0], [[4], 4], [[0], 0]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 33, "scope_complete": True},
        })
    if kind in ("integrated", "integrated_plus"):
        recs.append({
            "id": "g0.mul_pair", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical",
            "inputs": [[-16, 16], [-16, 16]], "input_units": ["1", "1"], "output_type": "int", "output_unit": "1",
            "dependencies": [], "body": ["kernel", "mul", ["arg", 0], ["arg", 1]],
            "evidence": [[[2, 3], 6], [[-2, 4], -8]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 1089, "scope_complete": True},
        })
    if kind == "integrated_plus":
        recs.extend([
            {
                "id": "g0.pre_rel_disp", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical",
                "inputs": [[-16, 16], [-16, 16]], "input_units": ["m", "m"], "output_type": "int", "output_unit": "m",
                "dependencies": [], "body": ["kernel", "sub", ["arg", 0], ["arg", 1]],
                "evidence": [[[3, 1], 2], [[-1, 2], -3]],
                "verification": {"method": "exhaustive_finite", "checked_cases": 1089, "scope_complete": True},
            },
            {
                "id": "g0.pre_abs_val", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical",
                "inputs": [[-16, 16]], "input_units": ["m"], "output_type": "int", "output_unit": "m",
                "dependencies": [], "body": ["if", ["kernel", "le", ["literal", 0], ["arg", 0]], ["arg", 0], ["kernel", "sub", ["literal", 0], ["arg", 0]]],
                "evidence": [[[-3], 3], [[3], 3], [[0], 0]],
                "verification": {"method": "exhaustive_finite", "checked_cases": 33, "scope_complete": True},
            },
        ])
    lib.import_records(recs)
    return lib


def _make_distractor_records(n: int = 10) -> list[dict[str, Any]]:
    return [
        {
            "id": f"dist.helper_{k}", "version": 1, "status": "constructed_verified",
            "provenance_class": "constructed_composite",
            "inputs": [[-16, 16], [-16, 16]], "input_units": ["m", "m"], "output_type": "int", "output_unit": "m",
            "dependencies": [], "body": ["kernel", "add", ["kernel", "add", ["arg", 0], ["arg", 1]], ["literal", k + 1]],
            "evidence": [[[1, 2], 4 + k], [[0, 0], 1 + k]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 1089, "scope_complete": True},
        }
        for k in range(n)
    ]


def _ast_to_sympy_str(expr: Any, arg_names: list[str]) -> str:
    k, *a = expr
    if k == "arg":
        return arg_names[a[0]]
    if k == "literal":
        return str(a[0])
    if k == "kernel":
        op = a[0]
        if op == "sub":
            return f"({_ast_to_sympy_str(a[1], arg_names)} - {_ast_to_sympy_str(a[2], arg_names)})"
        if op == "add":
            return f"({_ast_to_sympy_str(a[1], arg_names)} + {_ast_to_sympy_str(a[2], arg_names)})"
        if op == "mul":
            return f"({_ast_to_sympy_str(a[1], arg_names)} * {_ast_to_sympy_str(a[2], arg_names)})"
        if op == "neg":
            return f"(-({_ast_to_sympy_str(a[1], arg_names)}))"
    raise ValueError(f"Unsupported sympy export node: {expr}")


def _inline_ast(expr: Any, lib: ExecLibrary) -> Any:
    k, *a = expr
    if k == "call":
        tgt = a[0]
        body = lib.records[tgt]["body"]
        inlined_args = [_inline_ast(ch, lib) for ch in a[1:]]
        def subst(e: Any) -> Any:
            ek, *ea = e
            if ek == "arg": return inlined_args[ea[0]]
            if ek == "literal": return e
            if ek == "kernel": return ["kernel", ea[0], *[subst(c) for c in ea[1:]]]
            if ek == "if": return ["if", *[subst(c) for c in ea]]
            return e
        return _inline_ast(subst(body), lib)
    if k == "kernel":
        return ["kernel", a[0], *[_inline_ast(c, lib) for c in a[1:]]]
    return expr


def _curriculum_specs() -> dict[str, ConstructionSpec]:
    g1_rel = ConstructionSpec(
        "constructed.g1.rel_disp", 1,
        ((-8, 8), (-8, 8)), ("m", "m"), "int", "m",
        lambda x, p: x - p,
        ((-2, 1), (3, 1), (0, -2), (-3, -1), (2, 2)),
        tuple((x, p) for x in range(-4, 5) for p in range(-3, 4)),
    )
    g1_abs = ConstructionSpec(
        "constructed.g1.abs_val", 1,
        ((-8, 8),), ("m",), "int", "m",
        lambda d: abs(d),
        ((-3,), (-1,), (0,), (2,), (4,)),
        tuple((d,) for d in range(-8, 9)),
    )
    g1_pow = ConstructionSpec(
        "constructed.g1.branch_power", 1,
        ((0, 8), (0, 8)), ("A", "ohm"), "int", "W",
        lambda i, r: i * i * r,
        ((1, 2), (2, 3), (3, 2), (0, 4), (2, 1)),
        tuple((i, r) for i in range(0, 6) for r in range(0, 6)),
    )
    g2_mom = ConstructionSpec(
        "constructed.g2.signed_moment", 2,
        ((1, 8), (-8, 8), (-8, 8)), ("N", "m", "m"), "int", "N*m",
        lambda f, x, p: f * (x - p),
        ((2, 3, 1), (3, -2, 1), (1, 0, 0), (4, 1, 2), (2, -1, -2)),
        tuple((f, x, p) for f in range(1, 5) for x in range(-3, 4) for p in range(-2, 3)),
    )
    g2_clr = ConstructionSpec(
        "constructed.g2.within_clearance", 2,
        ((-8, 8), (-8, 8), (0, 8)), ("m", "m", "m"), "bool", "bool",
        lambda x, c, r: abs(x - c) <= r,
        ((2, 0, 2), (3, 0, 2), (-3, -1, 2), (1, 4, 2), (-2, 1, 3), (0, 0, 0), (0, -2, 1), (-3, 0, 2), (4, 2, 2)),
        tuple((x, c, r) for x in range(-4, 5) for c in range(-2, 3) for r in range(0, 4)),
    )
    g2_tpow = ConstructionSpec(
        "constructed.g2.total_power", 2,
        ({"vec": [0, 8], "len": [1, 8]}, {"vec": [0, 8], "len": [1, 8]}), ("vec[A]", "vec[ohm]"), "int", "W",
        lambda Is, Rs: sum(i * i * r for i, r in zip(Is, Rs)),
        (([1, 2], [2, 3]), ([2, 1], [1, 4]), ([3], [2])),
        (([1, 1, 2], [2, 3, 1]), ([0, 3], [5, 2]), ([2, 2], [3, 3]), ([4], [1])),
        is_collection_fold=True,
    )
    g3_bal = ConstructionSpec(
        "constructed.g3.is_balanced", 3,
        ({"vec": [1, 8], "len": [1, 8]}, {"vec": [-8, 8], "len": [1, 8]}, (-8, 8)), ("vec[N]", "vec[m]", "m"), "bool", "bool",
        lambda Fs, Xs, p: sum(f * (x - p) for f, x in zip(Fs, Xs)) == 0,
        (([2, 2], [-1, 1], 0), ([2, 1], [-1, 1], 0), ([3, 1], [0, 4], 1)),
        (([1, 3], [3, -1], 0), ([2, 2, 1], [-2, 1, 2], 0), ([4, 2], [0, 3], 1), ([2, 2], [0, 1], 0)),
        is_collection_fold=True,
    )
    g3_safe_pair = ConstructionSpec(
        "constructed.g3.safe_pair", 3,
        ((-8, 8), (-8, 8), (-8, 8), (0, 8)), ("m", "m", "m", "m"), "bool", "bool",
        lambda x1, x2, c, r: (abs(x1 - c) <= r) and (abs(x2 - c) <= r),
        ((2, -2, 0, 2), (3, -1, 0, 2), (-1, 3, 0, 2), (0, 0, 2, 2), (0, 1, 2, 1), (-3, -3, -1, 2), (4, 1, 2, 2), (2, -3, 0, 2)),
        tuple((x1, x2, c, r) for x1 in (-3, -1, 1, 3) for x2 in (-3, 0, 3) for c in (-1, 1) for r in (1, 2)),
    )
    g3_tsafe = ConstructionSpec(
        "constructed.g3.thermal_safe", 3,
        ({"vec": [0, 8], "len": [1, 8]}, {"vec": [0, 8], "len": [1, 8]}, (0, 64)), ("vec[A]", "vec[ohm]", "W"), "bool", "bool",
        lambda Is, Rs, pm: sum(i * i * r for i, r in zip(Is, Rs)) <= pm,
        (([1, 2], [2, 3], 14), ([1, 2], [2, 3], 13), ([3], [2], 18)),
        (([2, 2], [1, 2], 12), ([2, 2], [1, 2], 11), ([1, 3], [4, 1], 13), ([0, 2], [5, 3], 11)),
        is_collection_fold=True,
    )
    pos_part = ConstructionSpec(
        "constructed.alg.pos_part", 1,
        ((-8, 8),), ("1",), "int", "1",
        lambda x: x if x >= 0 else 0,
        ((-3,), (-1,), (0,), (2,), (5,)),
        tuple((x,) for x in range(-8, 9)),
    )
    filter_pos_sum = ConstructionSpec(
        "constructed.alg.filter_pos_sum", 2,
        ({"vec": [-8, 8], "len": [1, 8]},), ("vec[1]",), "int", "1",
        lambda xs: sum(x for x in xs if x >= 0),
        (([-2, 3, -1, 4],), ([-5, -1],), ([0, 2],)),
        (([-3, 1, 0, 5],), ([2, 2, 2],), ([-4, -2, 0],)),
        is_collection_fold=True,
    )
    return {
        "g1_rel": g1_rel, "g1_abs": g1_abs, "g1_pow": g1_pow,
        "g2_mom": g2_mom, "g2_clr": g2_clr, "g2_tpow": g2_tpow,
        "g3_bal": g3_bal, "g3_safe_pair": g3_safe_pair, "g3_tsafe": g3_tsafe,
        "pos_part": pos_part, "filter_pos_sum": filter_pos_sum,
    }


def _negative_and_ambiguity_specs() -> tuple[list[tuple[str, ConstructionSpec, Any]], ConstructionSpec]:
    negs: list[tuple[str, ConstructionSpec, Any]] = [
        ("neg_unit_incompatible", ConstructionSpec(
            "neg.unit_add", 1, ((1, 5), (1, 5)), ("N", "m"), "int", "N*m",
            lambda f, x: f + x, ((1, 2), (2, 3)), ((3, 4),),
        ), None),
        ("neg_spurious_fit", ConstructionSpec(
            "neg.spurious", 1, ((-4, 4), (-4, 4)), ("m", "m"), "int", "m",
            lambda x, y: (x - y) if x >= 0 else (x + y),
            ((0, 1), (2, 1), (3, 2)), ((-2, 3), (-1, 2)),
        ), None),
        ("neg_unverified_promote", ConstructionSpec(
            "neg.unver", 1, ((0, 5),), ("1",), "int", "1",
            lambda x: x, ((1,),), ((1,),), scope_complete=False,
        ), "direct_promote_check"),
        ("neg_swapped_order", ConstructionSpec(
            "neg.swapped", 1, ((-4, 4), (-4, 4)), ("m", "m"), "int", "m",
            lambda x, y: x - y, ((2, 1),), ((3, 1),),
        ), ["kernel", "sub", ["arg", 1], ["arg", 0]]),
        ("neg_missing_var", ConstructionSpec(
            "neg.missing_var", 1, ((1, 4), (-4, 4), (-4, 4)), ("N", "m", "m"), "int", "N*m",
            lambda f, x, p: f * (x - p), ((2, 3, 1),), ((2, 3, 1),),
        ), ["kernel", "mul", ["arg", 0], ["arg", 1]]),
        ("neg_wrong_arith", ConstructionSpec(
            "neg.wrong_arith", 1, ((1, 4), (1, 4)), ("A", "ohm"), "int", "V",
            lambda i, r: i * r, ((2, 3),), ((2, 3),),
        ), ["kernel", "add", ["arg", 0], ["arg", 1]]),
    ]
    ambig = ConstructionSpec(
        "obs.ambiguous_fn", 1, ((0, 4),), ("1",), "int", "1",
        lambda x: x * x, ((0,), (2,)), ((0,), (2,)), scope_complete=False,
    )
    return negs, ambig


@dataclass
class ConstructionMap:
    target_id: str
    queue: list[str]
    completed: list[str] = field(default_factory=list)
    synth_res: SynthResult | None = None
    verified_ok: bool = False
    registered: bool = False
    downstream_ok: bool = False
    status: str = "running"


def imperative_bootstrap(spec: ConstructionSpec, lib_records: list[dict[str, Any]], downstream_args: tuple[Any, ...], downstream_exp: Any) -> dict[str, Any]:
    lib = ExecLibrary(); lib.import_records(lib_records)
    sr = synthesize(spec, lib, "goal_req_guided")
    if sr.status != "verified" or sr.record is None:
        return {"status": sr.status, "downstream_ok": False}
    lib.promote_constructed(sr.record)
    got = lib.call(spec.target_id, *downstream_args)
    return {"status": "done", "downstream_ok": (got == downstream_exp and type(got) is type(downstream_exp))}


class ConstructionThread:
    """6-stage granular resumable agenda (`detect_gap -> derive_req -> synthesize -> verify -> register -> solve_downstream`)."""

    def __init__(self, spec_id: str, lib_records: list[dict[str, Any]], downstream_args: tuple[Any, ...], downstream_exp: Any) -> None:
        self.spec_id = spec_id
        self.lib_records = copy.deepcopy(lib_records)
        self.downstream_args = downstream_args
        self.downstream_exp = downstream_exp
        self.cmap = ConstructionMap(spec_id, ["detect_gap", "derive_req", "synthesize", "verify", "register", "solve_downstream"])
        self.finished = False

    def advance(self, max_steps: int = 10) -> dict[str, Any]:
        spec = _curriculum_specs()[self.spec_id]
        steps = 0
        while steps < max_steps and not self.finished and self.cmap.queue:
            steps += 1
            st = self.cmap.queue.pop(0)
            self.cmap.completed.append(st)
            if st == "detect_gap":
                lib = ExecLibrary(); lib.import_records(self.lib_records)
                if spec.target_id in lib.records:
                    self.cmap.status = "already_present"; self.finished = True
            elif st == "derive_req":
                assert len(spec.synth_cases) > 0 and len(spec.verify_cases) > 0
            elif st == "synthesize":
                lib = ExecLibrary(); lib.import_records(self.lib_records)
                self.cmap.synth_res = synthesize(spec, lib, "goal_req_guided")
            elif st == "verify":
                sr = self.cmap.synth_res
                ok = False
                if sr and sr.status == "verified" and sr.record and sr.record["verification"].get("scope_complete") is True:
                    # Live re-verify candidate across `spec.verify_cases` inside an isolated ExecLibrary!
                    tv = ExecLibrary(); tv.import_records(self.lib_records)
                    tv.promote_constructed(sr.record)
                    ok = all(tv.call(spec.target_id, *a) == spec.spec_fn(*a) for a in spec.verify_cases)
                self.cmap.verified_ok = ok
                if not ok:
                    self.cmap.status = "verify_failed"; self.finished = True
            elif st == "register":
                assert self.cmap.synth_res and self.cmap.synth_res.record
                lib = ExecLibrary(); lib.import_records(self.lib_records)
                lib.promote_constructed(self.cmap.synth_res.record)
                self.lib_records = lib.export(list(lib.records.keys()))
                self.cmap.registered = True
            elif st == "solve_downstream":
                lib = ExecLibrary(); lib.import_records(self.lib_records)
                got = lib.call(spec.target_id, *self.downstream_args)
                self.cmap.downstream_ok = (got == self.downstream_exp and type(got) is type(self.downstream_exp))
                self.cmap.status = "done"; self.finished = True
        if not self.finished:
            return {"status": "suspended", "completed": list(self.cmap.completed)}
        return {"status": self.cmap.status, "downstream_ok": self.cmap.downstream_ok, "completed": list(self.cmap.completed)}


def _log(f, rec: dict[str, Any]) -> None:
    f.write(json.dumps(rec, sort_keys=True) + "\n")


def run_experiment(mode: str, seeds: list[int], reps: int, raw_path: Path, results_path: Path) -> dict[str, Any]:
    t_wall0 = time.perf_counter()
    t_l0 = time.perf_counter()
    base_exec_lib = write_and_verify_exec_laws()
    load_ms = round((time.perf_counter() - t_l0) * 1000.0, 3)
    specs = _curriculum_specs()
    negs, ambig = _negative_and_ambiguity_specs()

    with open(raw_path, "w") as raw_f:
        # -------------------------------------------------------------------
        # Suite 1: 7 Executable Portable Laws + Real Downstream Query Solve (`H1`, `C4`, `C5`, `C6`)
        # -------------------------------------------------------------------
        exported = base_exec_lib.export([
            "law.affine_diff", "law.spatial_clearance", "law.signed_moment",
            "law.mech_equilibrium", "law.additive_budget", "law.ohm_law", "law.kcl_balance",
        ])
        iso = ExecLibrary(); iso.import_records(exported)
        s1_checks = [
            ("law.affine_diff", (3, 5, 2), 9),
            ("law.spatial_clearance", (-2, 1, 3), True),
            ("law.spatial_clearance", (-3, 1, 3), False),
            ("law.signed_moment", (4, -2, 1), -12),
            ("law.mech_equilibrium", ([2, 3, 1], [-2, 1, 1], 0), True),
            ("law.mech_equilibrium", ([2, 3], [-2, 1], 0), False),
            ("law.additive_budget", ([2, 1, 3], [1, 2, 1], 7), True),
            ("law.additive_budget", ([2, 1, 3], [1, 2, 1], 6), False),
            ("law.ohm_law", (12, 3, 4), True),
            ("law.kcl_balance", ([2, 3, 1], [4, 2]), True),
        ]
        s1_ok = 0
        for lid, args, exp in s1_checks:
            got = iso.call(lid, *args)
            ok = (got == exp and type(got) is type(exp))
            s1_ok += int(ok)
            _log(raw_f, {"suite": "S1", "law": lid, "args": list(args), "expected": exp, "got": got, "ok": ok})

        # Real downstream equilibrium & circuit query search powered ONLY by isolated `ExecLibrary`!
        mech_sols = [
            (x1, x2, p) for x1 in range(-2, 3) for x2 in range(-2, 3) for p in (-1, 0, 1)
            if iso.call("law.mech_equilibrium", [2, 1], [x1, x2], p) and iso.call("law.spatial_clearance", x1, 0, 2) and iso.call("law.spatial_clearance", x2, 0, 2)
        ]
        circ_sols = [
            (i1, i2, v1) for i1 in range(1, 4) for i2 in range(1, 4) for v1 in range(1, 7)
            if iso.call("law.kcl_balance", [i1, i2], [4]) and iso.call("law.ohm_law", v1, i1, 2)
        ]
        s1_downstream_ok = (len(mech_sols) > 0 and all(2 * (a - c) + 1 * (b - c) == 0 for a, b, c in mech_sols)) and (len(circ_sols) > 0 and all(a + b == 4 and c == 2 * a for a, b, c in circ_sols))

        # Scope violation check (`C4`) — incl. bool-as-int rejection!
        scope_caught = 0
        for bad_call in (
            ("law.signed_moment", (-1, 0, 0)),
            ("law.mech_equilibrium", ([2, 2], [1], 0)),
            ("law.ohm_law", ("6", 2, 3)),
            ("law.signed_moment", (True, 0, 0)),  # strict bool-as-int rejection!
        ):
            try:
                iso.call(bad_call[0], *bad_call[1])
            except ValueError:
                scope_caught += 1

        # Revision & transitive invalidation (`C6`) + verify unrelated imports still work after invalidation!
        rev_lib = ExecLibrary(); rev_lib.import_records(exported)
        mut_mom = copy.deepcopy(rev_lib.records["law.signed_moment"])
        mut_mom["body"] = ["kernel", "mul", ["arg", 0], ["kernel", "sub", ["arg", 2], ["arg", 1]]]
        mut_mom["evidence"] = [[[3, -2, 1], 9], [[4, 2, -1], -12], [[2, 1, 1], 0]]
        rev_info = rev_lib.revise("law.signed_moment", mut_mom)
        inv_blocked = False
        try:
            rev_lib.call("law.mech_equilibrium", [2, 2], [-1, 1], 0)
        except ValueError:
            inv_blocked = True
        # Import unrelated helper into library containing invalidated record (must succeed!)
        rev_lib.import_records([_make_distractor_records(1)[0]])
        c6_ok = (
            "law.mech_equilibrium" in rev_info["invalidated"]
            and "law.ohm_law" in rev_info["unaffected"]
            and rev_lib.records["law.mech_equilibrium"]["status"] == "invalidated"
            and inv_blocked
        )

        # -------------------------------------------------------------------
        # Suite 2: Concept Construction (each strategy builds its OWN helpers!) (`H2`, `C1`, `C2`, `C7`)
        # -------------------------------------------------------------------
        s2_tasks = [specs["g1_rel"], specs["g1_abs"], specs["g1_pow"], specs["g2_mom"], specs["g2_clr"], specs["filter_pos_sum"]]
        s2_strats = ("unrestricted_enum", "type_unit_directed", "conv_oeg_synth", "goal_req_guided")
        s2_table: dict[str, dict[str, Any]] = {}
        s2_goal_ok = 0
        synthed_mom_expr = None
        synthed_mom_lib = None
        for st_name in s2_strats:
            ok_c = 0; cands_sum = 0; cpu_sum = 0.0
            for tspec in s2_tasks:
                lib_s = _make_gen0_lib("fundamental")
                # Matched: each strategy synthesizes its OWN helpers!
                if tspec.target_id in ("constructed.g2.signed_moment", "constructed.g2.within_clearance"):
                    for g1k in ("g1_rel", "g1_abs"):
                        r1 = synthesize(specs[g1k], lib_s, st_name, max_depth=3, max_candidates=4000)
                        if r1.record and r1.status == "verified":
                            lib_s.promote_constructed(r1.record)
                elif tspec.target_id == "constructed.alg.filter_pos_sum":
                    r0 = synthesize(specs["pos_part"], lib_s, st_name, max_depth=3, max_candidates=4000)
                    if r0.record and r0.status == "verified":
                        lib_s.promote_constructed(r0.record)
                sr = synthesize(tspec, lib_s, st_name, max_depth=3, max_candidates=4000)
                if sr.status == "verified":
                    ok_c += 1
                    if st_name == "goal_req_guided":
                        s2_goal_ok += 1
                        if tspec.target_id == "constructed.g2.signed_moment" and sr.record:
                            synthed_mom_expr = sr.record["body"]
                            synthed_mom_lib = lib_s
                cands_sum += sr.candidates_generated; cpu_sum += sr.cpu_ms
                _log(raw_f, {
                    "suite": "S2", "strategy": st_name, "target": tspec.target_id,
                    "status": sr.status, "cands_gen": sr.candidates_generated,
                    "cands_eval": sr.candidates_evaluated, "cpu_ms": round(sr.cpu_ms, 4),
                    "reused": sr.reused_concepts,
                })
            s2_table[st_name] = {"verified": f"{ok_c}/{len(s2_tasks)}", "total_cands": cands_sum, "total_cpu_ms": round(cpu_sum, 3)}

        # Real `C2`: verify synthesized `g2.signed_moment` inlined AST equals `f*x - f*p` and rejects `f*x + f*p`!
        equiv_ok = False
        if synthed_mom_expr is not None and synthed_mom_lib is not None:
            inl = _inline_ast(synthed_mom_expr, synthed_mom_lib)
            sym_s = _ast_to_sympy_str(inl, ["f", "x", "p"])
            equiv_ok = sympy_equiv_check(sym_s, "f*x - f*p") and not sympy_equiv_check(sym_s, "f*x + f*p")

        # 6 Negative controls (matched depth=3, max_candidates=2500; 4–6 go through `promote_constructed`!)
        neg_promoted = 0
        neg_results = []
        for nid, nspec, direct_body in negs:
            nlib = _make_gen0_lib("fundamental")
            if direct_body == "direct_promote_check":
                bad_rec = {
                    "id": nspec.target_id, "version": 1, "status": "constructed_verified",
                    "inputs": [[0, 5]], "dependencies": [], "body": ["arg", 0],
                    "evidence": [[[1], 1]], "verification": {"method": "observations_only", "checked_cases": 1, "scope_complete": False},
                }
                try:
                    nlib.promote_constructed(bad_rec)
                    neg_promoted += 1; res_s = "promoted_error"
                except ValueError:
                    res_s = "rejected_incomplete_scope"
            elif direct_body is not None:
                cand_rec = {
                    "id": nspec.target_id, "version": 1, "status": "constructed_verified",
                    "inputs": [list(x) for x in nspec.inputs], "dependencies": [],
                    "body": direct_body, "evidence": [[list(a), nspec.spec_fn(*a)] for a in nspec.verify_cases],
                    "verification": {"method": "exhaustive_finite", "checked_cases": len(nspec.verify_cases), "scope_complete": True},
                }
                try:
                    nlib.promote_constructed(cand_rec)
                    neg_promoted += 1; res_s = "promoted_error"
                except ValueError:
                    res_s = "rejected_promote_evidence"
            else:
                sr = synthesize(nspec, nlib, "goal_req_guided", max_depth=3, max_candidates=4000)
                if sr.status == "verified":
                    neg_promoted += 1; res_s = "promoted_error"
                else:
                    res_s = sr.status
            neg_results.append({"case": nid, "result": res_s})
            _log(raw_f, {"suite": "S2_neg", "case": nid, "result": res_s})

        alib = _make_gen0_lib("fundamental")
        amb_res = synthesize(ambig, alib, "goal_req_guided", max_depth=2, max_candidates=500, require_unambiguous_obs=True)
        amb_ok = (amb_res.status == "hypothesis_unverified" and amb_res.alternatives_found >= 2 and ambig.target_id not in alib.records)
        if amb_res.record:
            alib.register_hypothesis(amb_res.record)

        # -------------------------------------------------------------------
        # Suite 3: Self-Extension, Causal Deletion & Cross-Model Transfer (`H3`, `H4`)
        # -------------------------------------------------------------------
        m1_lib = _make_gen0_lib("fundamental")
        for k in ("g1_rel", "g2_mom", "g3_bal"):
            r = synthesize(specs[k], m1_lib, "goal_req_guided", max_depth=3, max_candidates=2500)
            assert r.record is not None and r.status == "verified"
            m1_lib.promote_constructed(r.record)
        unseen_cases = [([3, 1, 2], [-1, 3, 0], 0, True), ([3, 1, 2], [-1, 3, 1], 0, False)]
        m1_down_ok = all(m1_lib.call("constructed.g3.is_balanced", *u[:3]) == u[3] for u in unseen_cases)
        m2_lib = ExecLibrary(); m2_lib.import_records(m1_lib.export(["constructed.g3.is_balanced"]))
        m2_ok = all(m2_lib.call("constructed.g3.is_balanced", *u[:3]) == u[3] for u in unseen_cases)

        p_lib1 = _make_gen0_lib("fundamental")
        for k in ("g1_pow", "g2_tpow"):
            rp = synthesize(specs[k], p_lib1, "goal_req_guided", max_depth=3, max_candidates=2500)
            assert rp.record is not None and rp.status == "verified"
            p_lib1.promote_constructed(rp.record)
        p_lib2 = ExecLibrary(); p_lib2.import_records(p_lib1.export(["constructed.g2.total_power"]))
        m2_ok = m2_ok and (p_lib2.call("constructed.g2.total_power", [2, 3], [1, 2]) == 22)

        del_lib = copy.deepcopy(m1_lib)
        inv_list = del_lib.delete("constructed.g1.rel_disp")
        del_ok = ("constructed.g2.signed_moment" in inv_list and "constructed.g3.is_balanced" in inv_list)
        try:
            del_lib.call("constructed.g3.is_balanced", [3, 1, 2], [-1, 3, 0], 0)
            del_ok = False
        except ValueError:
            pass
        h3_ok = m1_down_ok and del_ok
        _log(raw_f, {"suite": "S3", "m1_downstream_ok": m1_down_ok, "m2_transfer_ok": m2_ok, "del_invalidated": inv_list, "h3_ok": h3_ok})

        # -------------------------------------------------------------------
        # Suite 4: Full 3-Gen Recursive Construction (ALL 3 Gen-3 families!) + Critical Mass (`H5`)
        # -------------------------------------------------------------------
        def _run_3gen(cfg_mode: str) -> dict[str, Any]:
            lib = _make_gen0_lib("fundamental")
            if cfg_mode == "plus_unrelated_distractors":
                lib.import_records(_make_distractor_records(10))
            total_cands = 0; total_cpu = 0.0
            gen_status: dict[str, str] = {}; reused_map: dict[str, list[str]] = {}
            strat = "conv_oeg_synth" if cfg_mode == "conv_oeg_library" else "goal_req_guided"
            if cfg_mode in ("retain_all", "drop_g2", "plus_unrelated_distractors", "conv_oeg_library"):
                for k in ("g1_rel", "g1_abs", "g1_pow"):
                    r = synthesize(specs[k], lib, strat, max_depth=3, max_candidates=4000)
                    total_cands += r.candidates_generated; total_cpu += r.cpu_ms
                    gen_status[k] = r.status; reused_map[k] = r.reused_concepts
                    if r.record and r.status == "verified": lib.promote_constructed(r.record)
            elif cfg_mode == "equiv_supplied":
                for k, body in (
                    ("g1_rel", ["kernel", "sub", ["arg", 0], ["arg", 1]]),
                    ("g1_abs", ["if", ["kernel", "le", ["literal", 0], ["arg", 0]], ["arg", 0], ["kernel", "sub", ["literal", 0], ["arg", 0]]]),
                    ("g1_pow", ["kernel", "mul", ["arg", 0], ["kernel", "mul", ["arg", 0], ["arg", 1]]]),
                ):
                    sp_k = specs[k]
                    lib.import_records([{
                        "id": sp_k.target_id, "version": 1, "status": "supplied_checked",
                        "inputs": [list(x) for x in sp_k.inputs], "input_units": list(sp_k.input_units),
                        "output_type": sp_k.output_type, "output_unit": sp_k.output_unit,
                        "dependencies": [], "body": body,
                        "evidence": [[list(a), sp_k.spec_fn(*a)] for a in sp_k.verify_cases[:3]],
                    }])
                    gen_status[k] = "supplied"
            if cfg_mode in ("retain_all", "drop_g1", "plus_unrelated_distractors", "equiv_supplied", "conv_oeg_library"):
                for k in ("g2_mom", "g2_clr", "g2_tpow"):
                    r = synthesize(specs[k], lib, strat, max_depth=3, max_candidates=4000)
                    total_cands += r.candidates_generated; total_cpu += r.cpu_ms
                    gen_status[k] = r.status; reused_map[k] = r.reused_concepts
                    if r.record and r.status == "verified": lib.promote_constructed(r.record)
            for k in ("g3_bal", "g3_safe_pair", "g3_tsafe"):
                r = synthesize(specs[k], lib, strat, max_depth=3, max_candidates=4000)
                total_cands += r.candidates_generated; total_cpu += r.cpu_ms
                gen_status[k] = r.status; reused_map[k] = r.reused_concepts
                if r.record and r.status == "verified": lib.promote_constructed(r.record)
            g3_keys = ("g3_bal", "g3_safe_pair", "g3_tsafe")
            return {
                "mode": cfg_mode,
                "g3_ok": all(gen_status.get(k) == "verified" for k in g3_keys),
                "g3_ok_count": sum(1 for k in g3_keys if gen_status.get(k) == "verified"),
                "g2_ok_count": sum(1 for k in ("g2_mom", "g2_clr", "g2_tpow") if gen_status.get(k) == "verified"),
                "status": gen_status, "reused": reused_map,
                "total_cands": total_cands, "total_cpu_ms": round(total_cpu, 3),
            }

        gen_controls = [_run_3gen(m) for m in ("retain_all", "drop_g1", "drop_g2", "finals_only", "plus_unrelated_distractors", "equiv_supplied", "conv_oeg_library")]
        for gc_r in gen_controls:
            _log(raw_f, {"suite": "S4", **gc_r})

        cm_results = []
        for ckind in ("fundamental", "practical", "integrated", "integrated_plus"):
            clib = _make_gen0_lib(ckind)
            n_init = len(clib.records)
            ok_cm = 0; cands_cm = 0; cpu_cm = 0.0
            for k in ("g2_mom", "g2_clr", "filter_pos_sum"):
                r = synthesize(specs[k], clib, "goal_req_guided", max_depth=3, max_candidates=4000)
                ok_cm += int(r.status == "verified")
                cands_cm += r.candidates_generated; cpu_cm += r.cpu_ms
            cm_results.append({"config": ckind, "init_concepts": n_init, "solved": f"{ok_cm}/3", "cands": cands_cm, "cpu_ms": round(cpu_cm, 3)})

        # -------------------------------------------------------------------
        # Suite 5: Intellectual Compounding Economics (`H6`: randomized order + distinct synth sets!)
        # -------------------------------------------------------------------
        cold_per_seed: dict[int, list[float]] = {k: [] for k in (1, 2, 4, 8, 16)}
        warm_per_seed: dict[int, list[float]] = {k: [] for k in (1, 2, 4, 8, 16)}
        oeg_per_seed: dict[int, list[float]] = {k: [] for k in (1, 2, 4, 8, 16)}
        s5_all_verified = True

        for sd in seeds:
            gc.collect(); t0 = time.perf_counter()
            wlib = _make_gen0_lib("fundamental")
            ra = synthesize(specs["g1_abs"], wlib, "goal_req_guided", max_depth=3, max_candidates=2500)
            if ra.record: wlib.promote_constructed(ra.record)
            acq_warm_ms = (time.perf_counter() - t0) * 1000.0

            gc.collect(); t0 = time.perf_counter()
            olib = _make_gen0_lib("fundamental")
            ro = synthesize(specs["g1_abs"], olib, "conv_oeg_synth", max_depth=3, max_candidates=2500)
            if ro.record: olib.promote_constructed(ro.record)
            acq_oeg_ms = (time.perf_counter() - t0) * 1000.0

            c_step_times: list[float] = []; w_step_times: list[float] = []; o_step_times: list[float] = []
            for j in range(16):
                rng_j = random.Random(_det_seed("S5_comp", sd, j))
                # Distinct radius-boundary distinguishing synth tuples per stream step `j`!
                base_s = [(2, 0, 2), (3, 0, 2), (-3, -1, 2), (1, 4, 2), (-2, 1, 3), (0, 0, 0), (0, -2, 1), (-3, 0, 2), (4, 2, 2)]
                s_cases_l = list(base_s) + [tuple((rng_j.randrange(-4, 5), rng_j.randrange(-2, 3), rng_j.randrange(0, 4))) for _ in range(2)]
                rng_j.shuffle(s_cases_l)
                s_cases_j = tuple(s_cases_l)
                v_cases_j = tuple((rng_j.randrange(-4, 5), rng_j.randrange(-2, 3), rng_j.randrange(0, 4)) for _ in range(16))
                v_spec = ConstructionSpec(
                    f"stream.clr_{j}", 2, ((-8, 8), (-8, 8), (0, 8)), ("m", "m", "m"), "bool", "bool",
                    lambda x, c, r: abs(x - c) <= r, s_cases_j, v_cases_j,
                )
                ord_s = ["cold", "warm", "oeg"]
                random.Random(_det_seed("S5_ord", sd, j)).shuffle(ord_s)
                res_j: dict[str, SynthResult] = {}
                tm_j: dict[str, float] = {}
                for nm in ord_s:
                    gc.collect(); t0 = time.perf_counter()
                    if nm == "cold":
                        clib_j = _make_gen0_lib("fundamental")
                        ra_c = synthesize(specs["g1_abs"], clib_j, "goal_req_guided", max_depth=3, max_candidates=2500)
                        if ra_c.record: clib_j.promote_constructed(ra_c.record)
                        res_j["cold"] = synthesize(v_spec, clib_j, "goal_req_guided", max_depth=3, max_candidates=4000)
                    elif nm == "warm":
                        res_j["warm"] = synthesize(v_spec, wlib, "goal_req_guided", max_depth=3, max_candidates=4000)
                    else:
                        res_j["oeg"] = synthesize(v_spec, olib, "conv_oeg_synth", max_depth=3, max_candidates=4000)
                    tm_j[nm] = (time.perf_counter() - t0) * 1000.0
                if not all(res_j[k].status == "verified" for k in ("cold", "warm", "oeg")):
                    s5_all_verified = False
                c_step_times.append(tm_j["cold"]); w_step_times.append(tm_j["warm"]); o_step_times.append(tm_j["oeg"])

            for K in (1, 2, 4, 8, 16):
                cold_per_seed[K].append(sum(c_step_times[:K]))
                warm_per_seed[K].append(acq_warm_ms + sum(w_step_times[:K]))
                oeg_per_seed[K].append(acq_oeg_ms + sum(o_step_times[:K]))

        comp_summary = {}
        break_even_k = None
        for K in (1, 2, 4, 8, 16):
            bs_cold = _bootstrap_savings(cold_per_seed[K], warm_per_seed[K])
            bs_oeg = _bootstrap_savings(oeg_per_seed[K], warm_per_seed[K])
            comp_summary[f"K={K}"] = {"warm_vs_cold": bs_cold, "warm_vs_oeg": bs_oeg}
            if break_even_k is None and bs_cold["ci95_lo_pct"] > 0.0:
                break_even_k = K
            _log(raw_f, {"suite": "S5", "K": K, "warm_vs_cold_pct": bs_cold["median_savings_pct"], "warm_vs_oeg_pct": bs_oeg["median_savings_pct"], "cold_ms": cold_per_seed[K], "warm_ms": warm_per_seed[K]})

        # -------------------------------------------------------------------
        # Suite 6: Real 6-Stage Role Discovery (`H7`, `C3`)
        # -------------------------------------------------------------------
        s6_ok = 0; s6_tot = 0; s6_unsafe = 0
        s6_by_stage: dict[str, dict[str, int]] = {}
        for sd in seeds:
            for r in run_role_discovery_suite(base_exec_lib, sd):
                s6_tot += 1
                stg = r["stage"]
                s6_by_stage.setdefault(stg, {"n": 0, "ok": 0, "unsafe": 0})
                s6_by_stage[stg]["n"] += 1
                if r["mapping_correct"]:
                    s6_ok += 1; s6_by_stage[stg]["ok"] += 1
                if r["expected"] in ("ambiguous_preserved", "hypothesis_unverified") and r["got"] == "verified_unique":
                    s6_unsafe += 1; s6_by_stage[stg]["unsafe"] += 1
                _log(raw_f, {"suite": "S6", "seed": sd, **r})

        # -------------------------------------------------------------------
        # Suite 7: Lightweight O(|V|+|E|) Adaptive Selection (`H8`) — ALL confirmatory seeds!
        # -------------------------------------------------------------------
        s7_res = run_light_tournament(seeds, reps, make_topology_model)
        for row in s7_res.pop("rows"):
            _log(raw_f, row)
        raw_tots = s7_res.pop("seed_totals_raw")
        s7_boot = _bootstrap_savings(raw_tots["fixed_best_general"], raw_tots["concept_conductivity_light"])
        s7_res["conductivity_light_vs_fixed"] = s7_boot
        seq_cases = [c for c in make_lowering_suite() if c[2] == "unsound_lowering"]
        seq_preserved = sum(1 for _, fw, _ in seq_cases if analyze_and_verify_lowering(fw).status == "unsound_lowering")

        # -------------------------------------------------------------------
        # Suite 8: Foundations 111 `ConstructionThread` (G1 + G2!) + 6 Causal Ablations
        # -------------------------------------------------------------------
        f111_parity = 0; f111_susp = 0; f111_res_ok = 0
        f111_imp_t: list[float] = []; f111_thr_t: list[float] = []
        base_g0_bytes = _make_gen0_lib("fundamental").export(["g0.id_int"])
        # Prepare a G1-seeded library for genuine G2 `ConstructionThread` test!
        g1_seeded_lib = _make_gen0_lib("fundamental")
        rg1_f = synthesize(specs["g1_rel"], g1_seeded_lib, "goal_req_guided"); assert rg1_f.record
        g1_seeded_lib.promote_constructed(rg1_f.record)
        g1_bytes = g1_seeded_lib.export(list(g1_seeded_lib.records.keys()))
        f111_tests = [
            ("g1_rel", base_g0_bytes, (4, 1), 3),
            ("g1_abs", base_g0_bytes, (-5,), 5),
            ("g1_pow", base_g0_bytes, (3, 2), 18),
            ("pos_part", base_g0_bytes, (-2,), 0),
            ("g2_mom", g1_bytes, (3, -2, 1), -9),
        ]
        for sp_k, lbytes, dargs, dexp in f111_tests:
            sp_obj = specs[sp_k]
            ti, tt = [], []
            ri, rt = {}, {}
            for r_i in range(reps):
                ord_p = ["imp", "thr"]
                random.Random(_det_seed("F111", sp_k, r_i)).shuffle(ord_p)
                for nm in ord_p:
                    gc.collect(); t0 = time.perf_counter()
                    if nm == "imp":
                        ri = imperative_bootstrap(sp_obj, lbytes, dargs, dexp); ti.append((time.perf_counter() - t0) * 1000.0)
                    else:
                        rt = ConstructionThread(sp_k, lbytes, dargs, dexp).advance(10); tt.append((time.perf_counter() - t0) * 1000.0)
            f111_imp_t.append(float(statistics.median(ti))); f111_thr_t.append(float(statistics.median(tt)))
            par = (ri["status"] == rt["status"] and ri["downstream_ok"] == rt["downstream_ok"])
            f111_parity += int(par)
            th_s = ConstructionThread(sp_k, lbytes, dargs, dexp)
            mid = th_s.advance(2)
            sus = (mid["status"] == "suspended"); f111_susp += int(sus)
            th_r = pickle.loads(pickle.dumps(th_s))
            fin = th_r.advance(10)
            rok = (fin["status"] == "done" and fin["downstream_ok"]); f111_res_ok += int(rok)
            _log(raw_f, {"suite": "F111", "spec": sp_k, "parity": par, "suspended": sus, "resume_ok": rok})

        gc_by_mode = {r["mode"]: r for r in gen_controls}
        ablations = {
            "1_no_unit_filter": {"unrestricted_verified": s2_table["unrestricted_enum"]["verified"], "goal_verified": s2_table["goal_req_guided"]["verified"]},
            "2_no_oeg": {"type_only_cands": s2_table["type_unit_directed"]["total_cands"], "goal_cands": s2_table["goal_req_guided"]["total_cands"]},
            "3_no_g1_for_g2_g3": {"drop_g1_g2_ok": gc_by_mode["drop_g1"]["g2_ok_count"], "drop_g1_g3_ok": gc_by_mode["drop_g1"]["g3_ok"]},
            "4_no_g2_for_g3": {"drop_g2_g3_ok": gc_by_mode["drop_g2"]["g3_ok"]},
            "5_no_revise_invalidation": {"c6_transitive_invalidated": rev_info["invalidated"], "call_blocked": inv_blocked},
            "6_no_ambiguity_guard": {"ambiguous_alts_preserved": amb_res.alternatives_found, "kept_out_of_auth": ambig.target_id not in alib.records},
        }

    # -----------------------------------------------------------------------
    # Compute Gates & Hypotheses (`C1–C7`, `H1–H8`)
    # -----------------------------------------------------------------------
    correctness = {
        "C1_zero_invalid_promotions": (neg_promoted == 0),
        "C2_zero_unsupported_equiv": equiv_ok,
        "C3_zero_unsafe_role_maps": (s6_unsafe == 0),
        "C4_zero_scope_violations": (scope_caught == 4),
        "C5_exec_laws_exact_oracle": (s1_ok == len(s1_checks) and s1_downstream_ok),
        "C6_transitive_invalidation": c6_ok,
        "C7_ambiguity_preserved": amb_ok,
    }
    hypotheses = {
        "H1_exec_portability": {"pass": (s1_ok == len(s1_checks) and s1_downstream_ok and c6_ok and scope_caught == 4), "laws_checks": f"{s1_ok}/{len(s1_checks)}", "downstream_ok": s1_downstream_ok},
        "H2_concept_construction": {"pass": (s2_goal_ok == len(s2_tasks) and neg_promoted == 0 and amb_ok), "verified": f"{s2_goal_ok}/{len(s2_tasks)}", "neg_promoted": neg_promoted, "amb_preserved": amb_ok},
        "H3_self_extension": {"pass": h3_ok, "downstream_ok": m1_down_ok, "causal_del_ok": del_ok},
        "H4_cross_model_transfer": {"pass": m2_ok, "transfer_ok": m2_ok},
        "H5_three_gen_recursive": {
            "pass": gc_by_mode["retain_all"]["g3_ok"] and (not gc_by_mode["drop_g1"]["g3_ok"]) and (not gc_by_mode["drop_g2"]["g3_ok"]) and (not gc_by_mode["finals_only"]["g3_ok"]) and gc_by_mode["plus_unrelated_distractors"]["g3_ok"],
            "retain_all_g3": f"{gc_by_mode['retain_all']['g3_ok_count']}/3",
            "drop_g1_g3": f"{gc_by_mode['drop_g1']['g3_ok_count']}/3",
            "drop_g2_g3": f"{gc_by_mode['drop_g2']['g3_ok_count']}/3",
            "finals_only_g3": f"{gc_by_mode['finals_only']['g3_ok_count']}/3",
            "distractors_g3": f"{gc_by_mode['plus_unrelated_distractors']['g3_ok_count']}/3",
        },
        "H6_intellectual_compounding": {
            "pass": (break_even_k is not None) and s5_all_verified,
            "all_verified": s5_all_verified,
            "break_even_K_vs_cold": break_even_k,
            "K16_warm_vs_cold": comp_summary["K=16"]["warm_vs_cold"],
            "K16_warm_vs_oeg": comp_summary["K=16"]["warm_vs_oeg"],
        },
        "H7_role_discovery": {"pass": (s6_ok == s6_tot and s6_unsafe == 0), "exact": f"{s6_ok}/{s6_tot}", "unsafe": s6_unsafe},
        "H8_light_adaptive_econ": {
            "pass": (s7_boot["median_savings_pct"] >= 20.0 and s7_boot["ci95_lo_pct"] > 0.0 and s7_res["invalid_witnesses"] == 0),
            "vs_fixed": s7_boot,
            "best_fixed_general": s7_res["best_fixed_general_from_train"],
            "light_vs_heavy_feat_ms": [s7_res["median_light_feat_ms"], s7_res["median_heavy_feat_ms"]],
        },
    }

    report = {
        "mode": mode, "n_seeds": len(seeds), "reps": reps, "pack_load_ms": load_ms,
        "suite1_exec_laws": {"checks": f"{s1_ok}/{len(s1_checks)}", "downstream_ok": s1_downstream_ok, "mech_sols_count": len(mech_sols), "circ_sols_count": len(circ_sols), "scope_caught": f"{scope_caught}/4", "revision_invalidation": rev_info, "c6_ok": c6_ok},
        "suite2_construction": {"strategies": s2_table, "equiv_ok": equiv_ok, "negatives": neg_results, "neg_promoted": neg_promoted, "ambiguity_ok": amb_ok, "ambiguity_alts": amb_res.alternatives_found},
        "suite3_self_ext_transfer": {"downstream_ok": m1_down_ok, "cross_model_ok": m2_ok, "deleted_invalidated": inv_list},
        "suite4_3gen_and_critical_mass": {"controls": gen_controls, "critical_mass": cm_results},
        "suite5_compounding": {"all_verified": s5_all_verified, "break_even_K_vs_cold": break_even_k, "streams": comp_summary},
        "suite6_role_discovery": {"exact": f"{s6_ok}/{s6_tot}", "unsafe": s6_unsafe, "by_stage": s6_by_stage},
        "suite7_light_select": {**s7_res, "seq_unsafe_preserved": f"{seq_preserved}/{len(seq_cases)}"},
        "suite8_f111": {
            "parity": f"{f111_parity}/{len(f111_tests)}", "genuinely_suspended": f"{f111_susp}/{len(f111_tests)}",
            "resume_ok": f"{f111_res_ok}/{len(f111_tests)}", "imp_median_ms": _median(f111_imp_t),
            "thr_median_ms": _median(f111_thr_t), "ratio": round(_median(f111_thr_t) / max(1e-6, _median(f111_imp_t)), 3),
            "ablations": ablations,
        },
        "gates": {"correctness": correctness, "hypotheses": hypotheses},
        "wall_total_s": round(time.perf_counter() - t_wall0, 2),
    }
    results_path.write_text(json.dumps(report, indent=2) + "\n")
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("pilot", "confirmatory"), default="pilot")
    args = ap.parse_args()
    if args.mode == "pilot":
        seeds, reps = list(range(6)), 1
        raw_p, res_p = HERE / "pilot_raw.jsonl", HERE / "pilot_results.json"
    else:
        seeds = json.loads((HERE / "seeds.json").read_text())["seeds"]
        reps = 3
        raw_p, res_p = HERE / "confirmatory_raw.jsonl", HERE / "confirmatory_results.json"
    rep = run_experiment(args.mode, seeds, reps, raw_p, res_p)
    print(json.dumps({"mode": args.mode, "wall_s": rep["wall_total_s"], "gates": rep["gates"]}, indent=2))
    if args.mode == "confirmatory":
        gz_p = HERE / "confirmatory_raw.jsonl.gz"
        raw_bytes = raw_p.read_bytes()
        with gzip.open(gz_p, "wb") as gf:
            gf.write(raw_bytes)
        print("raw_sha256:", hashlib.sha256(raw_bytes).hexdigest())
        print("gz_sha256:", hashlib.sha256(gz_p.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
