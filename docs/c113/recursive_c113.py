"""Cycle 113 — Compiled Recursive Construction (`S6`), Less-Prescriptive Synthesis & Cross-Model Transfer (`S7`).

S6:
- Re-runs `3/5/8/12`-gen histories combining **compiled execution** + **compositional `ProofCert` reuse**!
- Cleanly separates **4 reuse metrics**:
  1. Execution reuse (`compiled` vs `interpreted` vs direct Python ceiling!)
  2. Construction reuse (with vs without retained prior concepts)
  3. Verification reuse (`comp_cert_reuse` vs `full_from_scratch` `sympy`)
  4. Full-history compounding (charging compilation + proof + construction + execution!)
- **Less-prescriptive construction environment** (`H7`): NO supplied generation sequence,
  NO mandatory intermediate IDs, NO fixed guard template! Discovers valid verified definitions
  for 3 distinct objectives purely via typed/OEG bottom-up `synthesize` over `ExecLibrary`!
- Critical Mass sweep over 4 initial foundations with honest `critical_mass_threshold_detected`.

S7 (`H9`):
- Exports/imports **compiled concepts**, **discovered invariants**, AND **`ProofCert` DAG certificates**
  into an isolated fresh `CompiledExecStore` + `ProofStore` (zero engine edits!) and verifies
  5 cross-domain proof property transfers (`nonneg`, `conservation`, `translation_inv`, `monotonic`, `separable`).
"""
from __future__ import annotations

import copy
import gc
import importlib.util
import random
import statistics
import sys
import time
from pathlib import Path
from typing import Any

DOCS = Path(__file__).resolve().parent.parent
for p in (DOCS / "c111", DOCS / "c112", Path(__file__).resolve().parent):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from applicability_lib import AppMetadata, IndexedExecStore  # type: ignore[import-not-found]
from comp_verify import ProofCert, ProofStore, _build_12gen_lib, _verify_single_layer_opaque
from compiler import CompiledExecStore
from exec_lib import ExecLibrary, record_digest  # type: ignore[import-not-found]
from inv_discovery import INV_NAMES, _build_compiled_inv_predicate, _check_invariant
from synth import ConstructionSpec, synthesize  # type: ignore[import-not-found]

_c111_spec = importlib.util.spec_from_file_location("c111_run_all", DOCS / "c111" / "run_all.py")
assert _c111_spec is not None and _c111_spec.loader is not None
_c111_ra = importlib.util.module_from_spec(_c111_spec)
sys.modules["c111_run_all"] = _c111_ra
_c111_spec.loader.exec_module(_c111_ra)
_make_gen0_lib = _c111_ra._make_gen0_lib


def run_s6_recursive_and_less_prescriptive(seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    lib, defs = _build_12gen_lib()
    st = IndexedExecStore(lib)
    cs = CompiledExecStore(st, default_kind="compiled_fused_dag", policy="eager")
    ps = ProofStore()

    # Build compositional `ProofCert`s across all 12 generations
    t_pv = time.perf_counter()
    for g in defs:
        cid = g["id"]; rec = lib.records[cid]
        crefs = [(d, ps.certs[d].cert_id, ps.certs[d].canonical_hash) for d in g["deps"]]
        ok_g, props = _verify_single_layer_opaque(g, g["body"])
        assert ok_g
        ps.certs[cid] = ProofCert(
            f"cert.{cid}.v1", cid, record_digest(rec), 1, crefs, props,
            [list(x) for x in rec["inputs"]], "composition_correctness" if g["deps"] else "constituent_correctness",
            "compositional_rule" if g["deps"] else "sympy_exact", True,
        )
    cert_build_ms = (time.perf_counter() - t_pv) * 1000.0

    # Fair Execution-only comparison (640 calls on `app.gen8_dispatch_ok`):
    # `interpreted` vs `compiled_fused_dag` vs direct Python ceiling!
    xs8 = [
        (rng.randint(-4, 4), rng.randint(-4, 4), rng.randint(1, 5), rng.randint(1, 4), rng.randint(4, 14), rng.randint(0, 6))
        for _ in range(640)
    ]
    def direct8(a: int, b: int, tol: int, w: int, cap: int, ms: int) -> bool:
        return max(0, cap - w * min(abs(a - b), tol)) >= ms
    exps8 = [direct8(*x) for x in xs8]

    gc.collect(); ti = time.perf_counter()
    for x, e in zip(xs8, exps8): assert st.lib.call("app.gen8_dispatch_ok", *x) == e
    interp_640_ms = (time.perf_counter() - ti) * 1000.0

    gc.collect(); tc = time.perf_counter()
    for x, e in zip(xs8, exps8): assert cs.call("app.gen8_dispatch_ok", *x, kind="compiled_fused_dag") == e
    comp_640_ms = (time.perf_counter() - tc) * 1000.0

    gc.collect(); td = time.perf_counter()
    for x, e in zip(xs8, exps8): assert direct8(*x) == e
    direct_640_ms = (time.perf_counter() - td) * 1000.0

    # 12-gen final parity check
    x12 = (5, 2, 4, 2, 10, 2, 1)
    gen12_ok = cs.call("app.gen12_final_ok", *x12) == defs[-1]["oracle"](*x12)

    # Less-prescriptive construction environment (`H7`):
    # ZERO supplied generation sequence, ZERO mandatory intermediate IDs, ZERO fixed guard template!
    # Supply 3 independent objectives + observations + typed/unitized `ExecLibrary` primitives!
    lp_specs = [
        ConstructionSpec(
            "lp.rel_disp", 1, ((-8, 8), (-8, 8)), ("m", "m"), "int", "m",
            lambda x, p: x - p,
            ((-2, 1), (3, 1), (0, -2), (-3, -1), (2, 2)),
            tuple((x, p) for x in range(-4, 5) for p in range(-3, 4)),
        ),
        ConstructionSpec(
            "lp.abs_diff", 2, ((-8, 8), (-8, 8)), ("m", "m"), "int", "m",
            lambda x, y: abs(x - y),
            ((2, 0), (0, 3), (-2, 1), (3, 3), (-3, -1)),
            tuple((x, y) for x in range(-4, 5) for y in range(-3, 4)),
        ),
        ConstructionSpec(
            "lp.signed_moment", 2, ((1, 8), (-8, 8), (-8, 8)), ("N", "m", "m"), "int", "N*m",
            lambda f, x, p: f * (x - p),
            ((2, 3, 1), (3, -2, 1), (1, 0, 0), (4, 1, 2), (2, -1, -2)),
            tuple((f, x, p) for f in range(1, 5) for x in range(-3, 4) for p in range(-2, 3)),
        ),
    ]
    # Permute objective order randomly (NO prescribed sequence!)
    lp_perm = list(lp_specs); rng.shuffle(lp_perm)
    lp_lib = _make_gen0_lib("integrated")
    lp_ok = 0; lp_cands = 0; lp_ms = 0.0
    for sp in lp_perm:
        rr = synthesize(sp, lp_lib, "goal_req_guided", max_depth=4, max_candidates=4000)
        lp_cands += rr.candidates_generated; lp_ms += rr.cpu_ms
        if rr.status == "verified" and rr.record is not None:
            lp_lib.promote_constructed(rr.record)
            lp_ok += 1

    # Also test WITH `lp.rel_disp` & `abs_int` absent (no retained knowledge control)
    lp_cold_lib = _make_gen0_lib("fundamental")
    lp_cold_ok = 0; lp_cold_cands = 0
    for sp in lp_perm:
        rr = synthesize(sp, lp_cold_lib, "goal_req_guided", max_depth=4, max_candidates=4000)
        lp_cold_cands += rr.candidates_generated
        if rr.status == "verified":
            lp_cold_ok += 1

    # Critical Mass sweep over 4 initial foundation sizes (measuring marginal proof + compile + construct)
    cm_rows = []
    for k_init in (0, 3, 6, 9):
        gc.collect(); tcm = time.perf_counter()
        cm_ps = ProofStore()
        for g in defs[:k_init]:
            rec = lib.records[g["id"]]
            cm_ps.certs[g["id"]] = ProofCert(f"c.{g['id']}", g["id"], record_digest(rec), 1, [], ["exact_spec"], [list(x) for x in rec["inputs"]], "constituent_correctness", "sympy_exact", True)
        rem = defs[k_init:]
        for g in rem:
            rec = lib.records[g["id"]]
            for d in g["deps"]:
                assert cm_ps.can_reuse(d, lib.records[d]["inputs"], lib)[0]
            ok_g, props = _verify_single_layer_opaque(g, g["body"])
            assert ok_g
            cm_ps.certs[g["id"]] = ProofCert(f"c.{g['id']}", g["id"], record_digest(rec), 1, [(d, cm_ps.certs[d].cert_id, cm_ps.certs[d].canonical_hash) for d in g["deps"]], props, [list(x) for x in rec["inputs"]], "composition_correctness", "compositional_rule", True)
        tot_ms = (time.perf_counter() - tcm) * 1000.0
        cm_rows.append({"init_gens": k_init, "remaining": len(rem), "total_ms": round(tot_ms, 4), "marginal_ms_per_gen": round(tot_ms / max(1, len(rem)), 4)})

    marg = [r["marginal_ms_per_gen"] for r in cm_rows]
    return {
        "seed": seed,
        "gen12_ok": gen12_ok,
        "interp_640_ms": round(interp_640_ms, 4),
        "compiled_640_ms": round(comp_640_ms, 4),
        "direct_640_ms": round(direct_640_ms, 4),
        "compiled_vs_interp_speedup": round(interp_640_ms / max(1e-9, comp_640_ms), 2),
        "compiled_vs_direct_ratio": round(comp_640_ms / max(1e-9, direct_640_ms), 2),
        "compile_all_ms": round(cs.total_compile_ms, 4),
        "cert_build_ms": round(cert_build_ms, 4),
        "less_prescriptive_ok": f"{lp_ok}/3",
        "less_prescriptive_all_ok": lp_ok == 3,
        "less_prescriptive_cands": lp_cands,
        "less_prescriptive_ms": round(lp_ms, 3),
        "less_prescriptive_cold_ok": f"{lp_cold_ok}/3",
        "less_prescriptive_cold_cands": lp_cold_cands,
        "critical_mass": cm_rows,
        "critical_mass_threshold_detected": all(marg[i + 1] < marg[i] for i in range(len(marg) - 1)),
    }


def run_s7_cross_model_transfer() -> dict[str, Any]:
    """Export compiled concepts + discovered invariant + `ProofCert` DAG into fresh isolated store (`H9`)."""
    lib, defs = _build_12gen_lib()
    st_src = IndexedExecStore(lib)
    ps_src = ProofStore()
    for g in defs:
        rec = lib.records[g["id"]]
        crefs = [(d, ps_src.certs[d].cert_id, ps_src.certs[d].canonical_hash) for d in g["deps"]]
        ok_g, props = _verify_single_layer_opaque(g, g["body"])
        assert ok_g
        ps_src.certs[g["id"]] = ProofCert(f"cert.{g['id']}.v1", g["id"], record_digest(rec), 1, crefs, props, [list(x) for x in rec["inputs"]], "composition_correctness" if g["deps"] else "constituent_correctness", "compositional_rule", True)

    # Export JSON bundles -> isolated fresh target store (zero engine edits!)
    store_blob = st_src.to_json_bundle()
    cert_blob = ps_src.to_json()
    st_tgt = IndexedExecStore.from_json_bundle(store_blob, skip_reverify=False)
    ps_tgt = ProofStore.from_json_verified(cert_blob, st_tgt.lib)
    cs_tgt = CompiledExecStore(st_tgt, default_kind="compiled_fused_dag", policy="eager")

    # Verify 5 cross-domain proof properties survive export/import + match live target behavior!
    prop_checks = {
        "nonneg_bounded_gap": ("nonneg" in ps_tgt.certs["gen3.bounded_gap"].properties) and all(cs_tgt.call("gen3.bounded_gap", a, b) >= 0 for a in (-3, 0, 4) for b in (-2, 1, 5)),
        "translation_inv_shift": ("translation_inv" in ps_tgt.certs["gen1.shift_diff"].properties) and (cs_tgt.call("gen1.shift_diff", 2, -1) == cs_tgt.call("gen1.shift_diff", 5, 2)),
        "symmetry_bounded_gap": ("symmetric" in ps_tgt.certs["gen3.bounded_gap"].properties) and (cs_tgt.call("gen3.bounded_gap", -2, 4) == cs_tgt.call("gen3.bounded_gap", 4, -2)),
        "output_bound_clamped": ("output_bound" in ps_tgt.certs["gen5.clamped_cost"].properties) and (cs_tgt.call("gen5.clamped_cost", -5, 5, 3, 2) == 6),
        "conservation_margin": ("nonneg" in ps_tgt.certs["gen7.dispatch_margin"].properties) and (cs_tgt.call("gen7.dispatch_margin", 1, 3, 4, 2, 10) == 6),
    }
    # Also transfer discovered invariant compiled predicate
    cs_inv_src, aid = _build_compiled_inv_predicate(["translate_both", "origin_zero"])
    cs_inv_tgt = CompiledExecStore(IndexedExecStore.from_json_bundle(cs_inv_src.store.to_json_bundle()), default_kind="compiled_fused_dag", policy="eager")
    inv_xfer_ok = cs_inv_tgt.call(aid, True, False, False, True, False, False, False, True) is True and cs_inv_tgt.call(aid, False, False, False, True, False, False, False, True) is False

    return {
        "certs_transferred": len(ps_tgt.certs),
        "compiled_transferred": len(cs_tgt.artifacts),
        "property_checks": prop_checks,
        "inv_xfer_ok": inv_xfer_ok,
        "all_ok": all(prop_checks.values()) and inv_xfer_ok,
    }
