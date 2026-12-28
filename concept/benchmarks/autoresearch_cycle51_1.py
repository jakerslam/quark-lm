"""Quark Concept AutoResearch Cycle 51.1: Persistent Requirement Resolution & Economical Organizational Intelligence.

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle51_1
"""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from concept.benchmarks.autoresearch_cycle47 import _build_noncommuting_lib
from concept.benchmarks.autoresearch_cycle50 import _samples_1d
from concept.benchmarks.autoresearch_cycle51 import _goal_select
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.requirements import (
    BehavioralPostingIndex,
    OrgStrategyStore,
    RequirementStore,
)
from concept.tokens.unified_scheduler import UnifiedScheduler


def _build_recip_lib(n: int, offset: int) -> tuple[ConsolidatingLearner, HierarchicalPropertyIndex, BehavioralPostingIndex, dict]:
    t0 = perf_counter()
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    for k in range(offset, offset + n):
        rows = _samples_1d(lambda v, k=k: Fraction(1, v + k))
        lr.promote(f"r_{k}", E("DIV", (1, E("ADD", (x, k)))), ("x",), rows[5:])
    pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)
    t1 = perf_counter()
    bpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
    bpi.build(lr.graph.lib, lr.graph.domains)
    t2 = perf_counter()
    return lr, pi, bpi, {
        "n": n,
        "offset": offset,
        "base_ms": round((t1 - t0) * 1000.0, 3),
        "bpi_build_ms": round((t2 - t1) * 1000.0, 3),
        "bpi_build_ops": bpi.build_ops,
        "bpi_build_calls": bpi.build_calls,
        "incremental_adds": bpi.incremental_adds,
    }


def run_activation_integrity_audit() -> dict:
    """Gate 2/5: Verify HO leakage is eliminated, hard exclude propagates, resumable HO reopens."""
    lr, _, ids = _build_noncommuting_lib()
    g = lr.graph
    x, f, h = P("arg_0", "number"), P("operation_0", "callable"), P("operation_1", "callable")
    tpl = E("ADD", (E("INVOKE", (f, E("INVOKE", (h, x)))), E("INVOKE", (h, E("INVOKE", (f, x))))))
    ho_tid = "tok:ho:recip"
    g.lib.register(CognitiveToken(ho_tid, g.intern(tpl), ("arg_0", "operation_0", "operation_1"),
                                  "cycle47_fixture", dependencies=(), epistemic_status="validated",
                                  validation_count=3))
    g.domains[ho_tid] = "number"
    pi = HierarchicalPropertyIndex(g.lib, g.domains)
    rows = _samples_1d(lambda v: (2 * v + 3) ** 2 + 2 * v * v + 3)

    probes = {}
    for label, inactive, resumable in [
        ("deact_template_no_expand", [ho_tid], False),
        ("deact_bindings_no_expand", ids, False),
        ("deact_both_no_expand", [ho_tid, *ids], False),
        ("deact_both_resumable_reopen", [ho_tid, *ids], True),
    ]:
        sc = UnifiedScheduler(g.lib, g.domains, use_higher_order=True, memoize_calls=True, property_index=pi)
        w = Work(400, 100000)
        expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=frozenset(inactive),
                           resumable_activation=resumable, expand_after_evals=40, expand_after_ops=20000)
        calls: list[str] = []
        ok = expr is not None and all(eval_math_expr(expr, e, g.lib, _on_call=calls.append) == y for e, y in rows[5:])
        probes[label] = {
            "ok": ok,
            "program": expr.pretty() if expr is not None else None,
            "executed": sorted(set(calls)),
            "expansions": m.activation_stats.get("expansions", 0),
            "ho_reopened": m.activation_stats.get("ho_reopened", 0),
            "frontier_delta_queued": m.activation_stats.get("frontier_delta_queued", 0),
            "frontier_delta_skipped_depth": m.activation_stats.get("frontier_delta_skipped_depth", 0),
            "stats_present": bool(m.activation_stats),
        }

    # Hard exclusion vs non-transitive dependency execution
    lr2 = ConsolidatingLearner(incremental=True)
    vx = E("VAR", ("x",))
    child = lr2.promote("child", E("MUL", (vx, vx)), ("x",), _samples_1d(lambda v: v * v)[5:])
    parent = lr2.promote("parent", E("ADD", (E("CALL", (child, vx)), 1)), ("x",), _samples_1d(lambda v: v * v + 1)[5:])
    pi2 = HierarchicalPropertyIndex(lr2.graph.lib, lr2.graph.domains)
    p_rows = _samples_1d(lambda v: v * v + 1)

    sc_hard = UnifiedScheduler(lr2.graph.lib, lr2.graph.domains, goal_directed_complement=True, property_index=pi2, memoize_calls=True)
    expr_h, m_h = sc_hard.solve(p_rows[:5], ("x",), work=Work(400, 100000), excluded=frozenset({child}))
    calls_h: list[str] = []
    if expr_h is not None:
        [eval_math_expr(expr_h, e, lr2.graph.lib, _on_call=calls_h.append) for e, _ in p_rows[5:]]

    sc_deact = UnifiedScheduler(lr2.graph.lib, lr2.graph.domains, goal_directed_complement=True, property_index=pi2, memoize_calls=True)
    w_d = Work(400, 100000)
    expr_d, m_d = sc_deact.solve(p_rows[:5], ("x",), work=w_d, deactivated=frozenset({child}))
    calls_d: list[str] = []
    ok_d = expr_d is not None and all(eval_math_expr(expr_d, e, lr2.graph.lib, _on_call=calls_d.append) == y for e, y in p_rows[5:])

    return {
        "ho_probes": probes,
        "all_ho_leaks_sealed": (
            not probes["deact_template_no_expand"]["ok"]
            and not probes["deact_bindings_no_expand"]["ok"]
            and not probes["deact_both_no_expand"]["ok"]
        ),
        "resumable_ho_reopened_ok": (
            probes["deact_both_resumable_reopen"]["ok"]
            and probes["deact_both_resumable_reopen"]["ho_reopened"] >= 1
        ),
        "hard_exclude_blocks_parent": parent not in calls_h,
        "search_deactivate_executes_dep": ok_d and parent in calls_d and child in calls_d and child not in w_d.retrieved_ids,
        "stats_present_on_all_exits": all(p["stats_present"] for p in probes.values()) and bool(m_h.activation_stats) and bool(m_d.activation_stats),
    }


def run_requirement_and_intersection_audit() -> dict:
    """Gates 3/4/8: Progressive intersection trace, coordinate safety, and incremental indexing."""
    lr, pi, bpi, meta = _build_recip_lib(32, 41)
    # Also test incremental addition of one new token without full rebuild!
    x = E("VAR", ("x",))
    extra_rows = _samples_1d(lambda v: Fraction(1, v + 99))
    extra_tid = lr.promote("r_99", E("DIV", (1, E("ADD", (x, 99)))), ("x",), extra_rows[5:])
    prev_adds = bpi.incremental_adds
    added = bpi.add_token(extra_tid, lr.graph.lib.tokens[extra_tid], lr.graph.lib, "number")

    # 1. Matched-coordinate requirement resolution with progressive intersection trace
    rs = RequirementStore(revision=bpi.version)
    envs_same = [e for e, _ in extra_rows[:5]]
    wanted_same = tuple(y for _, y in extra_rows[:5])
    sc_helper = UnifiedScheduler(lr.graph.lib, lr.graph.domains, memoize_calls=True)
    sc_helper._memo = {}
    sc_helper._cost_memo = {}
    w1 = Work(400, 100000)
    found_same, req_same = rs.resolve(
        wanted_same, domain="number", arity=1, envs=envs_same, var_name="x",
        lib=lr.graph.lib, domains=lr.graph.domains, posting_index=bpi, work=w1,
        eval_fn=sc_helper._eval_expr, cost_fn=lambda ex: 2,
    )

    # 2. Mismatched-coordinate safety: MUST flag incompatible_coords when fallback off, recover when fallback on!
    shifted_rows = _samples_1d(lambda v: Fraction(1, v + 99), xs=(-2, 0, 2, 4, 8, 10, 12))
    envs_shift = [e for e, _ in shifted_rows[:5]]
    wanted_shift = tuple(y for _, y in shifted_rows[:5])
    w2 = Work(400, 100000)
    found_no_fb, req_no_fb = rs.resolve(
        wanted_shift, domain="number", arity=1, envs=envs_shift, var_name="x",
        lib=lr.graph.lib, domains=lr.graph.domains, posting_index=bpi, work=w2,
        eval_fn=sc_helper._eval_expr, cost_fn=lambda ex: 2, allow_coord_fallback=False,
    )
    w3 = Work(400, 100000)
    found_fb, req_fb = rs.resolve(
        wanted_shift, domain="number", arity=1, envs=envs_shift, var_name="x",
        lib=lr.graph.lib, domains=lr.graph.domains, posting_index=bpi, work=w3,
        eval_fn=sc_helper._eval_expr, cost_fn=lambda ex: 2, allow_coord_fallback=True,
    )

    # 3. Repeated request deduplication
    w4 = Work(400, 100000)
    found_dup, _ = rs.resolve(
        wanted_same, domain="number", arity=1, envs=envs_same, var_name="x",
        lib=lr.graph.lib, domains=lr.graph.domains, posting_index=bpi, work=w4,
        eval_fn=sc_helper._eval_expr, cost_fn=lambda ex: 2,
    )

    return {
        "index_meta": meta,
        "incremental_add_ok": added and (bpi.incremental_adds == prev_adds + 1),
        "matched_coord_hit": bool(found_same),
        "matched_trace": req_same.to_summary(),
        "mismatch_rejected_honestly": found_no_fb is None and req_no_fb.failure_reason == "incompatible_coords",
        "mismatch_fallback_recovered": bool(found_fb),
        "mismatch_fallback_ops": w3.spent(),
        "dedup_hit": bool(found_dup) and rs.requests_deduped >= 1,
        "store_summary": rs.summary(),
    }


def run_org_and_crossover_tournament() -> dict:
    """Gates 9-14: Passive org acquisition, identity-independent transfer, persistence & n=2/8/32 crossover."""
    # Phase A: Passively acquire organizational strategy from 3 ordinary training episodes (k=12, 14, 16)
    tr_lr, tr_pi, tr_bpi, tr_meta = _build_recip_lib(6, 11)
    org = OrgStrategyStore()
    tr_records = []
    tr_ops = 0
    t_tr = perf_counter()
    for k in (12, 14, 16):
        rows = _samples_1d(lambda v, k=k: v * v - Fraction(1, v + k))
        all_ids = set(tr_pi.by_arity[1])
        deact = frozenset(all_ids - set(_goal_select(tr_pi, rows[:5])))
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            tr_lr.graph.lib, tr_lr.graph.domains, index=None, recent_reserve=0,
            diversity_activation=True, residual_join=True, memoize_calls=True,
            goal_directed_complement=True, property_index=tr_pi,
            posting_index=tr_bpi, req_driven_retrieval=True, dedupe_inverse=True,
            org_store=org,
        )
        expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=deact,
                           resumable_activation=True, expand_after_evals=80, expand_after_ops=20000)
        ok = expr is not None and all(eval_math_expr(expr, e, tr_lr.graph.lib) == y for e, y in rows[5:])
        org.commit_observation(m.activation_stats.get("pending_org_observation"), verified=ok, ops_spent=w.spent())
        tr_ops += w.spent()
        tr_records.append({"k": k, "ok": ok, "ops": w.spent(), "program": expr.pretty() if expr else None,
                           "trace": m.trace})
    tr_ms = round((perf_counter() - t_tr) * 1000.0, 3)

    # Verify persistence across JSON round-trip into an independent OrgStrategyStore!
    org_json = json.dumps(org.to_dict())
    org_restored = OrgStrategyStore.from_dict(json.loads(org_json))
    assert len(org_restored.strategies) == len(org.strategies)

    # Also confirm ID-bound anchor rejection
    id_bound_ok = org_restored.observe_verified_request(
        domain="number", arity=1, context_tag="t", anchor_expr=E("CALL", ("tok:bad", E("VAR", ("x",)))),
        op="SUB", side=0,
    ) is None

    # Phase B: Crossover & transfer tournament at n = 2, 8, 32 (disjoint k starting at 41, shifted coords on verify!)
    modes = ["A_all_active", "B_global_resumable", "C_req_driven", "D_passive_org", "E_direct_plus_req"]
    crossover = {}
    for n in (2, 8, 32):
        lr, pi, bpi, meta = _build_recip_lib(n, 41)
        all_ids = set(pi.by_arity[1])
        tasks = [
            ("same_sub", lambda v, k: v * v - Fraction(1, v + k)),
            ("changed_add", lambda v, k: v * v + Fraction(1, v + k)),
            ("easy_poly", lambda v, k: v * v + v),
            ("direct_recip", lambda v, k: Fraction(1, v + k)),
        ]
        by_mode = {}
        for mode in modes:
            total_ops = 0
            total_evals = 0
            total_ok = 0
            total_ms = 0.0
            task_logs = []
            # Use a fresh restored copy of the learned org store per size so arms don't cross-contaminate
            local_org = OrgStrategyStore.from_dict(json.loads(org_json)) if mode == "D_passive_org" else None
            for tname, fn in tasks:
                for k in (41, 40 + n):
                    rows = _samples_1d(lambda v, fn=fn, k=k: fn(v, k), xs=(-3, -1, 1, 3, 7, 9, 13))
                    deact = frozenset() if mode == "A_all_active" else frozenset(all_ids - set(_goal_select(pi, rows[:5])))
                    w = Work(400, 100000)
                    t0 = perf_counter()
                    sc = UnifiedScheduler(
                        lr.graph.lib, lr.graph.domains, index=None, recent_reserve=0,
                        diversity_activation=True, residual_join=True, memoize_calls=True,
                        goal_directed_complement=True, property_index=pi,
                        posting_index=bpi if mode in ("C_req_driven", "D_passive_org", "E_direct_plus_req") else None,
                        direct_probe=(mode == "E_direct_plus_req"),
                        req_driven_retrieval=(mode in ("C_req_driven", "D_passive_org", "E_direct_plus_req")),
                        dedupe_inverse=(mode in ("C_req_driven", "D_passive_org", "E_direct_plus_req")),
                        org_store=local_org,
                    )
                    expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=deact,
                                       resumable_activation=(mode != "A_all_active"),
                                       expand_after_evals=80, expand_after_ops=20000)
                    ok = expr is not None and all(eval_math_expr(expr, e, lr.graph.lib) == y for e, y in rows[5:])
                    if local_org is not None:
                        local_org.commit_observation(m.activation_stats.get("pending_org_observation"), verified=ok, ops_spent=w.spent())
                    ms = (perf_counter() - t0) * 1000.0
                    total_ops += w.spent()
                    total_evals += w.evaluated
                    total_ok += int(ok)
                    total_ms += ms
                    task_logs.append({"task": tname, "k": k, "ok": ok, "ops": w.spent(), "evals": w.evaluated,
                                      "hit_kind": m.trace[-1]["kind"] if m.trace else None})
            by_mode[mode] = {
                "verified": f"{total_ok}/8",
                "ops": total_ops,
                "evals": total_evals,
                "total_ms": round(total_ms, 3),
                "org_replay_hits": local_org.replay_hits if local_org else 0,
                "org_replay_misses": local_org.replay_misses if local_org else 0,
                "tasks": task_logs,
            }
        crossover[str(n)] = {"build": meta, "arms": by_mode}

    # Economics check (D_passive_org vs C_req_driven at n=32 + upfront training ops!)
    saved_n32 = crossover["32"]["arms"]["C_req_driven"]["ops"] - crossover["32"]["arms"]["D_passive_org"]["ops"]
    saved_vs_all_n32 = crossover["32"]["arms"]["A_all_active"]["ops"] - crossover["32"]["arms"]["D_passive_org"]["ops"]
    return {
        "training": {
            "episodes": tr_records,
            "total_ops": tr_ops,
            "total_ms": tr_ms,
            "index_meta": tr_meta,
            "strategies_learned": org.to_dict()["strategies"],
            "id_bound_rejected_ok": id_bound_ok,
            "persistence_roundtrip_ok": len(org_restored.strategies) == len(org.strategies),
        },
        "crossover": crossover,
        "economics": {
            "passive_acquisition_ops": tr_ops,
            "astra_exhaustive_calibration_ops_ref": 41760,
            "n32_ops_saved_org_vs_req": saved_n32,
            "n32_ops_saved_org_vs_all": saved_vs_all_n32,
            "note": "Passive extraction adds ZERO extra calibration solves; net lifetime advantage vs C_req_driven is measured honestly above.",
        },
    }


def run_corrected_snowball_stream() -> dict:
    """Gate 15: Corrected SINGLE-SOLVE 3x4 stream (no duplicate solves!) with full inverse/prim breakdown."""
    batches = [
        [lambda x: x * x + 2 * x, lambda x: x * x - 2 * x, lambda x: (x + 1) ** 2, lambda x: x * x - 1],
        [lambda x: x ** 3 + x, lambda x: 2 * x * x + 3, lambda x: x * x + 3 * x, lambda x: x * x - 3 * x + 1],
        [lambda x: x ** 4 + x * x, lambda x: (x ** 3 + x) ** 2, lambda x: 3 * x + 1, lambda x: Fraction(1, x + 2)],
    ]
    arms = ["A_all_active", "B_global_resumable", "C_req_dedupe_inv", "D_direct_req_dedupe"]
    out = {}
    for arm in arms:
        t0 = perf_counter()
        lr = ConsolidatingLearner(incremental=True)
        pi = HierarchicalPropertyIndex()
        bpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
        block_ops, block_ok = [], []
        tot_prim = tot_inv = tot_sym = tot_held = tot_promo = tot_evals = tot_inv_dedup = 0
        for bi, batch in enumerate(batches):
            b_ops = 0
            b_ok = 0
            for ji, fn in enumerate(batch):
                rows = _samples_1d(fn)
                all_ids = set(pi.by_arity[1])
                use_sel = arm != "A_all_active"
                deact = frozenset(all_ids - set(_goal_select(pi, rows[:5]))) if use_sel else frozenset()
                w = Work(400, 100000)
                sc = UnifiedScheduler(
                    lr.graph.lib, lr.graph.domains, index=None, recent_reserve=0,
                    diversity_activation=True, residual_join=True, memoize_calls=True,
                    goal_directed_complement=bool(pi.by_arity[1]), property_index=pi,
                    posting_index=bpi if arm in ("C_req_dedupe_inv", "D_direct_req_dedupe") else None,
                    direct_probe=(arm == "D_direct_req_dedupe"),
                    req_driven_retrieval=(arm in ("C_req_dedupe_inv", "D_direct_req_dedupe")),
                    dedupe_inverse=(arm in ("C_req_dedupe_inv", "D_direct_req_dedupe")),
                )
                # SINGLE solve — pass verified expression directly to promote()!
                expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=deact,
                                   resumable_activation=use_sel,
                                   expand_after_evals=80, expand_after_ops=20000)
                hv = Work(400, 100000)
                ok = expr is not None and all(eval_math_expr(expr, e, lr.graph.lib, _on_op=hv.operation) == y for e, y in rows[5:])
                tot_held += hv.spent()
                before_p = lr.costs["validation_primitive_ops"]
                if ok:
                    b_ok += 1
                    tid = lr.promote(f"b{bi}_{ji}", expr, ("x",), rows[5:])
                    if tid and tid not in pi.by_arity[1]:
                        pi.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")
                        bpi.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")
                tot_promo += lr.costs["validation_primitive_ops"] - before_p
                b_ops += w.spent()
                tot_prim += w.primitives
                tot_inv += w.inverse_ops
                tot_sym += w.symbolic_steps
                tot_evals += w.evaluated
                tot_inv_dedup += (m.activation_stats.get("requirements") or {}).get("inverse_deduped", 0)
            block_ops.append(b_ops)
            block_ok.append(b_ok)
        ser_t = perf_counter()
        ser_bytes = len(lr.serialize().encode())
        ser_ms = round((perf_counter() - ser_t) * 1000.0, 2)
        out[arm] = {
            "verified": f"{sum(block_ok)}/12",
            "block_ok": block_ok,
            "block_ops": block_ops,
            "search_ops": sum(block_ops),
            "primitive_ops": tot_prim,
            "inverse_ops": tot_inv,
            "symbolic_ops": tot_sym,
            "held_ops": tot_held,
            "promo_ops": tot_promo,
            "total_evals": tot_evals,
            "inverse_deduped": tot_inv_dedup,
            "lifecycle_ms": round((perf_counter() - t0) * 1000.0, 2),
            "serialize_ms": ser_ms,
            "serialized_bytes": ser_bytes,
            "bpi_build_ops": bpi.build_ops,
        }
    return out


def run_cross_domain_check() -> dict:
    """Gate 17: Verify scheduler + exclusion + dedupe_inverse work on Boolean logic (no numeric assumption)."""
    lr = ConsolidatingLearner(incremental=True)
    a, b = E("VAR", ("a",)), E("VAR", ("b",))
    demos = [
        ({"a": False, "b": False}, True),
        ({"a": False, "b": True}, False),
        ({"a": True, "b": False}, False),
        ({"a": True, "b": True}, True),
    ]  # XNOR
    sc = UnifiedScheduler(lr.graph.lib, lr.graph.domains, residual_join=True, dedupe_inverse=True)
    w = Work(400, 100000)
    expr, m = sc.solve(demos, ("a", "b"), domain="logic", work=w)
    from concept.tokens.recursive_library import run_expression
    ok = expr is not None and all(run_expression(expr, e, lr.graph.lib, "logic") == y for e, y in demos)
    return {
        "logic_xnor_ok": ok,
        "program": expr.pretty() if expr else None,
        "ops": w.spent(),
        "evals": w.evaluated,
        "inverse_deduped": (m.activation_stats.get("requirements") or {}).get("inverse_deduped", 0),
        "stats_present": bool(m.activation_stats),
    }


def main() -> None:
    report = {
        "cycle": "51.1",
        "activation_integrity": run_activation_integrity_audit(),
        "requirements_and_intersection": run_requirement_and_intersection_audit(),
        "org_and_crossover": run_org_and_crossover_tournament(),
        "corrected_snowball": run_corrected_snowball_stream(),
        "cross_domain": run_cross_domain_check(),
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle51_1.json").write_text(json.dumps(report, indent=2) + "\n")
    (docs / "concept_cycle51_1_requirements.json").write_text(json.dumps(report["requirements_and_intersection"], indent=2) + "\n")
    (docs / "concept_cycle51_1_organization.json").write_text(json.dumps(report["org_and_crossover"], indent=2) + "\n")
    (docs / "concept_cycle51_1_snowball.json").write_text(json.dumps(report["corrected_snowball"], indent=2) + "\n")

    ai = report["activation_integrity"]
    print("=== ACTIVATION INTEGRITY ===")
    print(f"  all_ho_leaks_sealed={ai['all_ho_leaks_sealed']} | resumable_ho_reopened_ok={ai['resumable_ho_reopened_ok']}")
    print(f"  hard_exclude_blocks_parent={ai['hard_exclude_blocks_parent']} | deact_executes_dep={ai['search_deactivate_executes_dep']} | stats_all_exits={ai['stats_present_on_all_exits']}")

    ri = report["requirements_and_intersection"]
    print("=== REQUIREMENTS & INTERSECTION ===")
    print(f"  inc_add={ri['incremental_add_ok']} | hit={ri['matched_coord_hit']} | mismatch_safe={ri['mismatch_rejected_honestly']} | fallback_ok={ri['mismatch_fallback_recovered']} ({ri['mismatch_fallback_ops']} ops) | dedup={ri['dedup_hit']}")
    print(f"  trace={ri['matched_trace']['intersection_trace']}")

    oc = report["org_and_crossover"]
    print("=== ORG ACQUISITION ===")
    print(f"  passive_ops={oc['training']['total_ops']} (vs Astra 41760 calib) | ms={oc['training']['total_ms']} | id_reject={oc['training']['id_bound_rejected_ok']} | persist={oc['training']['persistence_roundtrip_ok']} | strats={len(oc['training']['strategies_learned'])}")
    print("=== CROSSOVER (n=2, 8, 32) ===")
    for n in ("2", "8", "32"):
        row = " | ".join(f"{m[0]}:{v['ops']}" for m, v in oc["crossover"][n]["arms"].items())
        print(f"  n={n:2s} | {row}")

    print("=== CORRECTED SNOWBALL (single solve!) ===")
    for arm, v in report["corrected_snowball"].items():
        print(f"  {arm:22s} | {v['verified']} | search={v['search_ops']:5d} (prim={v['primitive_ops']:4d}, inv={v['inverse_ops']:4d}, dedup={v['inverse_deduped']:3d}) | {v['lifecycle_ms']:5.2f} ms")

    cd = report["cross_domain"]
    print(f"=== CROSS DOMAIN === logic_xnor={cd['logic_xnor_ok']} ({cd['ops']} ops, inv_dedup={cd['inverse_deduped']})")


if __name__ == "__main__":
    main()
