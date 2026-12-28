"""Quark Concept AutoResearch Cycle 53: Architectural Distillation, Integrity, Requirements & Capacity.

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle53
"""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction as F
import gc
import json
from pathlib import Path
from random import Random
from time import perf_counter
import tracemalloc

from concept.benchmarks import autoresearch_cycle52 as c52
from concept.benchmarks.autoresearch_cycle50 import _samples_1d
from concept.benchmarks.autoresearch_cycle51 import _goal_select
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
from concept.tokens.extraction import extract_specialist, merge_specialist
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.requirements import BehavioralPostingIndex, OrgStrategyStore, RequirementStore
from concept.tokens.unified_scheduler import UnifiedScheduler

X = E("VAR", ("x",))
ORIG_STREAM = [
    lambda x: x * x + 2 * x, lambda x: x * x - 2 * x, lambda x: (x + 1) ** 2, lambda x: x * x - 1,
    lambda x: x ** 3 + x, lambda x: 2 * x * x + 3, lambda x: x * x + 3 * x, lambda x: x * x - 3 * x + 1,
    lambda x: x ** 4 + x * x, lambda x: (x ** 3 + x) ** 2, lambda x: 3 * x + 1, lambda x: F(1, x + 2),
]


def run_integrity_audit() -> dict:
    """Reproduce and confirm elimination of Astra's pre-53 semantic, remapping, isolation & evidence defects."""
    incoming = ConsolidatingLearner(incremental=True)
    sq_tid = incoming.promote("square", E("MUL", (X, X)), ("x",), _samples_1d(lambda x: x * x)[5:])
    parent_tid = incoming.promote("plus", E("ADD", (E("CALL", (sq_tid, X)), 1)), ("x",), _samples_1d(lambda x: x * x + 1)[5:])

    # 1. Colliding ID with incompatible semantics (double vs square) -> parent MUST be blocked!
    base = ConsolidatingLearner(incremental=True)
    dbl_orig = base.promote("local", E("ADD", (X, X)), ("x",), _samples_1d(lambda x: x + x)[5:])
    m_collide = ConsolidatingLearner(incremental=True)
    m_collide.graph.lib.register(replace(base.graph.lib.tokens[dbl_orig], immutable_id=sq_tid))
    m_collide.graph.domains[sq_tid] = "number"
    m_collide.graph.record_acquisition(sq_tid)
    m_collide = ConsolidatingLearner.restore(m_collide.serialize(), incremental=True)
    merged_col, rep_col = merge_specialist(m_collide, incoming, policy="partial_safe")
    strict_col, rep_strict = merge_specialist(m_collide, incoming, policy="strict_atomic")

    # 2. Equivalent implementation under different ID -> `id_map` MUST rewrite `parent`'s CALL & execute to 37,65,101!
    m_equiv = ConsolidatingLearner(incremental=True)
    other_id = "tok:other-square"
    sq_base = base.promote("sq_other", E("MUL", (X, X)), ("x",), _samples_1d(lambda x: x * x)[5:])
    m_equiv.graph.lib.register(replace(base.graph.lib.tokens[sq_base], immutable_id=other_id))
    m_equiv.graph.domains[other_id] = "number"
    m_equiv.graph.record_acquisition(other_id)
    m_equiv = ConsolidatingLearner.restore(m_equiv.serialize(), incremental=True)
    merged_eq, rep_eq = merge_specialist(m_equiv, incoming)
    eq_outputs = [str(eval_math_expr(E("CALL", (parent_tid, X)), {"x": F(v)}, merged_eq.graph.lib)) for v in (6, 8, 10)]
    eq_deps = list(merged_eq.graph.lib.tokens[parent_tid].dependencies) if parent_tid in merged_eq.graph.lib.tokens else []

    # 3. Extraction deep-copy isolation (bidirectional!)
    spec_iso, _ = extract_specialist(incoming, [parent_tid], target_sources=["plus"], evidence_policy="evidence_complete")
    shared_before = spec_iso.graph.sources["plus"].validation[0][0] is incoming.graph.sources["plus"].validation[0][0]
    spec_iso.graph.sources["plus"].validation[0][0]["__mut__"] = 999
    master_clean = "__mut__" not in incoming.graph.sources["plus"].validation[0][0]

    # 4. Evidence-only vs executable-only explicit policy
    spec_exec, rep_exec = extract_specialist(incoming, [parent_tid], evidence_policy="executable_only")
    spec_tok_only, rep_tok = extract_specialist(incoming, [parent_tid], evidence_policy="evidence_complete")

    # 5. Episode-ID deduplication + NO premature support mutation inside try_replay()!
    org = OrgStrategyStore()
    obs = {
        "kind": "residual_join_req", "domain": "number", "arity": 1,
        "context_tag": "probe", "anchor": E("MUL", (X, X)).to_dict(), "op": "SUB", "side": 0,
    }
    s1 = org.commit_observation(obs, verified=True, episode_id="ep_001")
    s2 = org.commit_observation(obs, verified=True, episode_id="ep_001")  # duplicate!
    sup_after_dup = s2.support_count
    status_after_dup = s2.epistemic_status
    # Verify replay does NOT mutate support_count before commit_observation
    r_lr = ConsolidatingLearner(incremental=True)
    r_tid = r_lr.promote("r12", E("DIV", (1, E("ADD", (X, 12)))), ("x",), _samples_1d(lambda v: F(1, v + 12))[5:])
    r_bpi = BehavioralPostingIndex(coords=(-3, -1, 1))
    r_bpi.build(r_lr.graph.lib, r_lr.graph.domains)
    r_rows = _samples_1d(lambda v: v * v - F(1, v + 12))
    r_sc = UnifiedScheduler(r_lr.graph.lib, r_lr.graph.domains, memoize_calls=True)
    r_sc._memo = {}
    r_sc._cost_memo = {}
    rs = RequirementStore(revision=r_bpi.version)
    sup_before_replay = s2.support_count
    replay_expr, replay_s = org.try_replay(
        domain="number", arity=1, context_tag="probe", demos=r_rows[:5], var_name="x",
        lib=r_lr.graph.lib, domains=r_lr.graph.domains, posting_index=r_bpi,
        req_store=rs, work=Work(400, 100000), eval_fn=r_sc._eval_expr, cost_fn=lambda ex: 2,
    )
    no_premature_mut = (replay_expr is not None) and (replay_s.support_count == sup_before_replay)

    # 6. Full lifecycle: acquire -> restructure -> extract -> serialize -> restore -> learn -> recombine
    lc_master, _ = c52.build_master_intelligence()
    sq_id = next(t for t, tok in lc_master.graph.lib.tokens.items() if tok.template == E("MUL", (P("x", "number"), P("x", "number"))))
    lc_spec, _ = extract_specialist(lc_master, [sq_id], include_org=True, name="lc_spec")
    lc_rest = ConsolidatingLearner.restore(lc_spec.serialize(), incremental=True)
    new_tid = lc_rest.promote("lc_new", E("ADD", (E("CALL", (sq_id, X)), 11)), ("x",), _samples_1d(lambda v: v * v + 11)[5:])
    lc_recomb, lc_mrep = merge_specialist(lc_master, lc_rest, source_name="lc_spec")
    lc_ok = (
        lc_mrep["committed"]
        and new_tid in lc_recomb.graph.lib.tokens
        and eval_math_expr(E("CALL", (new_tid, F(5))), {}, lc_recomb.graph.lib) == F(36)
    )

    return {
        "collision_partial": {
            "status": rep_col["status"],
            "parent_blocked": parent_tid not in merged_col.graph.lib.tokens,
            "blocked_ids": rep_col["blocked_ids"],
        },
        "collision_strict_rejected": rep_strict["status"] == "rejected" and rep_strict["rolled_back"],
        "equivalent_remap": {
            "status": rep_eq["status"],
            "id_map": rep_eq["id_map"],
            "parent_remapped_deps": eq_deps,
            "outputs": eq_outputs,
            "exact_ok": eq_outputs == ["37", "65", "101"] and other_id in eq_deps,
        },
        "isolation": {"shared_before": shared_before, "master_clean_after_mut": master_clean},
        "evidence_policies": {
            "executable_only_deficit": rep_exec["evidence_deficit"],
            "executable_only_count": spec_exec.graph.lib.tokens[parent_tid].validation_count,
            "token_only_flagged_deficit": rep_tok["evidence_deficit"],
        },
        "evidence_dedup": {
            "support_after_dup_episode": sup_after_dup,
            "status_after_dup_episode": status_after_dup,
            "dedup_ok": sup_after_dup == 1 and status_after_dup == "hypothesis" and org.deduplicated_observations == 1,
            "no_premature_replay_mutation": no_premature_mut,
        },
        "full_lifecycle_ok": lc_ok,
    }


def run_requirements_and_coordinates_audit() -> dict:
    """Meaningful multi-candidate intersection, waiting wake, coordinate sensitivity & bank-versioned dedup."""
    lr = ConsolidatingLearner(incremental=True)
    # Build 6 tokens with identical linear prefix/arity/domain? No — build 6 competing unary tokens where
    # 3 match the behavioral prefix at (-3,-1,1) (differing at x=3,7!), so prefix narrows 6 -> 3, then full check narrows 3 -> 1!
    xs_all = (-3, -1, 1, 3, 7, 9, 13)
    target_fn = lambda v: v * v
    # Construct 2 Lagrange/cubic distractors agreeing with x^2 at (-3, -1, 1) and differing at x=3!
    # d(x) = (x+3)(x+1)(x-1) vanishes at -3, -1, 1!
    def d(v): return (v + 3) * (v + 1) * (v - 1)
    d_expr = E("MUL", (E("ADD", (X, 3)), E("MUL", (E("ADD", (X, 1)), E("SUB", (X, 1))))))
    t_true = lr.promote("true_sq", E("MUL", (X, X)), ("x",), _samples_1d(target_fn, xs_all)[5:])
    t_d1 = lr.promote("dist_1", E("ADD", (E("MUL", (X, X)), d_expr)), ("x",), _samples_1d(lambda v: v * v + d(v), xs_all)[5:])
    t_d2 = lr.promote("dist_2", E("SUB", (E("MUL", (X, X)), d_expr)), ("x",), _samples_1d(lambda v: v * v - d(v), xs_all)[5:])
    off_tids = []
    for c in (1, 2, 3, 5, 7, 11):
        off_tids.append(lr.promote(f"off_{c}", E("ADD", (X, c)), ("x",), _samples_1d(lambda v, c=c: v + c, xs_all)[5:]))
    # Insert distractors BEFORE true_sq in posting index so stage-3 MUST inspect & reject competing prefix hits!
    bpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
    for tid in (t_d1, t_d2, t_true, *off_tids):
        bpi.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")

    rows = _samples_1d(target_fn, xs_all)
    rs = RequirementStore(revision=bpi.version)
    sc = UnifiedScheduler(lr.graph.lib, lr.graph.domains, memoize_calls=True)
    sc._memo = {}
    sc._cost_memo = {}
    found, req = rs.resolve(
        tuple(y for _, y in rows[:5]), domain="number", arity=1, envs=[e for e, _ in rows[:5]], var_name="x",
        lib=lr.graph.lib, domains=lr.graph.domains, posting_index=bpi, work=Work(400, 100000),
        eval_fn=sc._eval_expr, cost_fn=lambda ex: 2,
    )
    # Also test waiting requirement + wake_for_tokens() invalidating cached miss!
    w_req_found, w_req = rs.resolve(
        (F(999), F(999), F(999), F(999), F(999)), domain="number", arity=1,
        envs=[e for e, _ in rows[:5]], var_name="x", lib=lr.graph.lib, domains=lr.graph.domains,
        posting_index=bpi, work=Work(400, 100000), eval_fn=sc._eval_expr, cost_fn=lambda ex: 2,
    )
    rs.register_waiting(w_req, [{"branch": "test_waiter"}])
    woken = rs.wake_for_tokens([t_true], lr.graph.lib, lr.graph.domains)

    # Bank-versioned inverse dedup check: same inverse query MUST be allowed after bank_version increments!
    q_first = rs.record_inverse_query("SUB", (F(1),), (F(2),), 0, bank_version=3)
    q_dup = rs.record_inverse_query("SUB", (F(1),), (F(2),), 0, bank_version=3)
    q_after_growth = rs.record_inverse_query("SUB", (F(1),), (F(2),), 0, bank_version=4)

    # Coordinate paired intervention (reproduce Astra's 700 -> 17,660 -> 700!)
    master, _ = c52.build_master_intelligence()
    org_json = json.dumps(master.org_store.to_dict())
    r_lr = ConsolidatingLearner(incremental=True)
    for k in range(41, 73):
        r_lr.promote(f"r_{k}", E("DIV", (1, E("ADD", (X, k)))), ("x",), _samples_1d(lambda v, k=k: F(1, v + k))[5:])
    r_pi = HierarchicalPropertyIndex(r_lr.graph.lib, r_lr.graph.domains)
    coord_results = {}
    for label, xs, bcoords in [
        ("original_coords", (-3, -1, 1, 3, 7, 9, 13), (-3, -1, 1)),
        ("changed_coords_mismatched_idx", (-5, 0, 2, 5, 8, 11, 14), (-3, -1, 1)),
        ("changed_coords_aligned_idx", (-5, 0, 2, 5, 8, 11, 14), (-5, 0, 2)),
    ]:
        r_bpi = BehavioralPostingIndex(coords=bcoords)
        r_bpi.build(r_lr.graph.lib, r_lr.graph.domains)
        local_org = OrgStrategyStore.from_dict(json.loads(org_json))
        tot_ops = 0
        for fn in (
            lambda v, k: v * v - F(1, v + k), lambda v, k: v * v + F(1, v + k),
            lambda v, k: v * v + v, lambda v, k: F(1, v + k),
        ):
            for k in (41, 72):
                trows = _samples_1d(lambda v, fn=fn, k=k: fn(v, k), xs=xs)
                w = Work(400, 100000)
                tsc = UnifiedScheduler(
                    r_lr.graph.lib, r_lr.graph.domains, recent_reserve=0, diversity_activation=True,
                    residual_join=True, memoize_calls=True, goal_directed_complement=True,
                    property_index=r_pi, posting_index=r_bpi, direct_probe=True,
                    req_driven_retrieval=True, dedupe_inverse=True, org_store=local_org,
                )
                off = frozenset(set(r_pi.by_arity[1]) - set(_goal_select(r_pi, trows[:5])))
                expr, m = tsc.solve(trows[:5], ("x",), work=w, deactivated=off, resumable_activation=True)
                ok = expr is not None and all(eval_math_expr(expr, e, r_lr.graph.lib) == y for e, y in trows[5:])
                local_org.commit_observation(m.activation_stats.get("pending_org_observation"), verified=ok, ops_spent=w.spent())
                tot_ops += w.spent()
        coord_results[label] = {
            "ops": tot_ops,
            "applicability": r_bpi.applicability(xs[:3]),
        }

    return {
        "multi_candidate_intersection": {
            "found": bool(found),
            "intersection_trace": req.intersection_trace,
            "attempted_bindings": sorted(req.attempted_bindings),
            "candidates_inspected": len(req.attempted_bindings),
            "non_trivial_ok": len(req.attempted_bindings) == 3 and req.intersection_trace[1][1] == 3,
        },
        "waiting_wake": {"initially_none": w_req_found is None, "woken_count": len(woken), "ok": len(woken) == 1},
        "bank_versioned_inverse_dedup": {
            "first_allowed": q_first,
            "same_version_blocked": not q_dup,
            "after_bank_growth_allowed": q_after_growth,
        },
        "coordinate_intervention": coord_results,
    }


def _eval_recip_arm(mode: str, org_json: str, *, reverse: bool = False) -> dict:
    lr = ConsolidatingLearner(incremental=True)
    for k in range(41, 73):
        lr.promote(f"r_{k}", E("DIV", (1, E("ADD", (X, k)))), ("x",), _samples_1d(lambda v, k=k: F(1, v + k))[5:])
    pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)
    bp = BehavioralPostingIndex(coords=(-3, -1, 1))
    bp.build(lr.graph.lib, lr.graph.domains)
    tasks = [
        (lambda v, f=f, k=k: f(v, k))
        for f in (
            lambda v, k: v * v - F(1, v + k), lambda v, k: v * v + F(1, v + k),
            lambda v, k: v * v + v, lambda v, k: F(1, v + k),
        )
        for k in (41, 72)
    ]
    if reverse:
        tasks.reverse()
    local_org = OrgStrategyStore.from_dict(json.loads(org_json)) if mode in ("frozen", "online", "ungated_org") else None
    tot_ops = 0
    tot_ok = 0
    for idx, fn in enumerate(tasks):
        if mode == "frozen":
            local_org = OrgStrategyStore.from_dict(json.loads(org_json))
        rows = _samples_1d(fn, xs=(-3, -1, 1, 3, 7, 9, 13))
        gated = mode in ("frozen", "online", "no_org")
        off = frozenset(set(pi.by_arity[1]) - set(_goal_select(pi, rows[:5]))) if gated else frozenset()
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            lr.graph.lib, lr.graph.domains, recent_reserve=0, diversity_activation=True,
            residual_join=True, memoize_calls=True, goal_directed_complement=True,
            property_index=pi, posting_index=bp if mode != "broad" else None,
            direct_probe=(mode != "broad"), req_driven_retrieval=(mode != "broad"),
            dedupe_inverse=(mode != "broad"), org_store=local_org,
        )
        expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=off, resumable_activation=gated)
        ok = expr is not None and all(eval_math_expr(expr, e, lr.graph.lib) == y for e, y in rows[5:])
        if local_org is not None and mode != "frozen":
            local_org.commit_observation(m.activation_stats.get("pending_org_observation"), verified=ok, ops_spent=w.spent(), episode_id=f"ev_{idx}")
        tot_ops += w.spent()
        tot_ok += int(ok)
    return {"verified": f"{tot_ok}/8", "ops": tot_ops}


def run_org_and_subtraction_audit() -> dict:
    master, _ = c52.build_master_intelligence()
    org_json = json.dumps(master.org_store.to_dict())
    org_controls = {
        "broad": _eval_recip_arm("broad", org_json),
        "no_org": _eval_recip_arm("no_org", org_json),
        "frozen_org": _eval_recip_arm("frozen", org_json),
        "online_org": _eval_recip_arm("online", org_json),
        "online_org_reversed": _eval_recip_arm("online", org_json, reverse=True),
        "ungated_org": _eval_recip_arm("ungated_org", org_json),
    }
    # Original 12-task stream comparing broad vs gated vs ungated additive retrieval!
    stream_sub = {}
    for mode in ("broad", "cycle52_gated", "ungated_additive"):
        t0 = perf_counter()
        lr = ConsolidatingLearner(incremental=True)
        lr.org_store = OrgStrategyStore() if mode != "broad" else None
        pi = HierarchicalPropertyIndex()
        bp = BehavioralPostingIndex(coords=(-3, -1, 1))
        ops_list = []
        ok_cnt = 0
        for i, fn in enumerate(ORIG_STREAM):
            rows = _samples_1d(fn)
            gated = (mode == "cycle52_gated")
            off = frozenset(set(pi.by_arity[1]) - set(_goal_select(pi, rows[:5]))) if gated else frozenset()
            w = Work(400, 100000)
            sc = UnifiedScheduler(
                lr.graph.lib, lr.graph.domains, recent_reserve=0, diversity_activation=True,
                residual_join=True, memoize_calls=True, goal_directed_complement=bool(pi.by_arity[1]),
                property_index=pi, posting_index=bp if mode != "broad" else None,
                direct_probe=(mode != "broad"), req_driven_retrieval=(mode != "broad"),
                dedupe_inverse=(mode != "broad"), org_store=lr.org_store,
            )
            expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=off, resumable_activation=gated)
            ok = expr is not None and all(eval_math_expr(expr, e, lr.graph.lib) == y for e, y in rows[5:])
            if lr.org_store is not None:
                lr.org_store.commit_observation(m.activation_stats.get("pending_org_observation"), verified=ok, ops_spent=w.spent(), episode_id=f"s_{i}")
            if ok:
                ok_cnt += 1
                tid = lr.promote(f"s_{i}", expr, ("x",), rows[5:])
                if tid and tid not in pi.by_arity[1]:
                    pi.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")
                    bp.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")
            ops_list.append(w.spent())
        stream_sub[mode] = {
            "verified": f"{ok_cnt}/12",
            "search_ops": sum(ops_list),
            "lifecycle_ms": round((perf_counter() - t0) * 1000.0, 2),
        }
    return {"org_controls": org_controls, "stream_subtraction": stream_sub}


def run_capacity_to_breach() -> dict:
    """Mandatory Gate 19: Predeclared capacity-to-breach experiment across 6 progressive blocks (24 tasks)."""
    BREACH = {
        "max_block_ops": 10000,
        "min_block_verified": 3,
        "max_serialized_bytes": 32768,
        "max_peak_kib": 4096.0,
    }
    blocks = [
        # Block 0: quadratic variations
        [lambda x: x * x + 2 * x, lambda x: x * x - 2 * x, lambda x: (x + 1) ** 2, lambda x: x * x - 1],
        # Block 1: cubic + quadratics
        [lambda x: x ** 3 + x, lambda x: 2 * x * x + 3, lambda x: x * x + 3 * x, lambda x: x * x - 3 * x + 1],
        # Block 2: rational family (acquires reusable reciprocals)
        [lambda x: F(1, x + 2), lambda x: F(1, x + 5), lambda x: F(1, x + 7), lambda x: F(1, x + 11)],
        # Block 3: composed x^2 - 1/(x+k) (tests org transfer!)
        [lambda x: x * x - F(1, x + 2), lambda x: x * x - F(1, x + 5), lambda x: x * x - F(1, x + 7), lambda x: x * x - F(1, x + 11)],
        # Block 4: higher-degree + shifted rationals
        [lambda x: x ** 4 + x * x, lambda x: 3 * x + 1, lambda x: F(1, x + 13), lambda x: x * x + F(1, x + 2)],
        # Block 5: competing harder compositions
        [lambda x: (x ** 3 + x) ** 2, lambda x: x * x + F(1, x + 5), lambda x: x * x - F(1, x + 13), lambda x: 4 * x * x + x],
    ]
    conditions = ["A_broad", "B_cycle52_gated", "C_ungated_org_req", "D_ungated_org_factor"]
    results = {}
    for seed in (0, 1):
        rng = Random(100 + seed)
        for cond in conditions:
            gc.collect()
            tracemalloc.start()
            t0 = perf_counter()
            lr = ConsolidatingLearner(incremental=True)
            lr.org_store = OrgStrategyStore() if cond in ("B_cycle52_gated", "C_ungated_org_req", "D_ungated_org_factor") else None
            pi = HierarchicalPropertyIndex()
            bp = BehavioralPostingIndex(coords=(-3, -1, 1))
            first_breach = None
            block_stats = []
            ep_idx = 0
            for bi, raw_block in enumerate(blocks):
                block = list(raw_block)
                if seed == 1:
                    rng.shuffle(block)
                b_ops = 0
                b_ok = 0
                for fn in block:
                    rows = _samples_1d(fn)
                    gated = (cond == "B_cycle52_gated")
                    use_req = (cond != "A_broad")
                    off = frozenset(set(pi.by_arity[1]) - set(_goal_select(pi, rows[:5]))) if gated else frozenset()
                    w = Work(400, 100000)
                    sc = UnifiedScheduler(
                        lr.graph.lib, lr.graph.domains, recent_reserve=0, diversity_activation=True,
                        residual_join=True, memoize_calls=True, goal_directed_complement=bool(pi.by_arity[1]),
                        property_index=pi, posting_index=bp if use_req else None,
                        direct_probe=use_req, req_driven_retrieval=use_req,
                        dedupe_inverse=use_req, org_store=lr.org_store,
                    )
                    expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=off, resumable_activation=gated)
                    ok = expr is not None and all(eval_math_expr(expr, e, lr.graph.lib) == y for e, y in rows[5:])
                    if lr.org_store is not None:
                        lr.org_store.commit_observation(m.activation_stats.get("pending_org_observation"), verified=ok, ops_spent=w.spent(), episode_id=f"c_{seed}_{ep_idx}")
                    if ok:
                        b_ok += 1
                        tid = lr.promote(f"c_{bi}_{ep_idx}", expr, ("x",), rows[5:])
                        if tid and tid not in pi.by_arity[1]:
                            pi.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")
                            bp.add_token(tid, lr.graph.lib.tokens[tid], lr.graph.lib, "number")
                    b_ops += w.spent()
                    ep_idx += 1
                if cond == "D_ungated_org_factor" and bi == 2:
                    lr.consolidate()
                    pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)
                    bp = BehavioralPostingIndex(coords=(-3, -1, 1))
                    bp.build(lr.graph.lib, lr.graph.domains)
                cur_bytes = len(lr.serialize().encode("utf-8"))
                _, peak_bytes = tracemalloc.get_traced_memory()
                peak_kib = round(peak_bytes / 1024.0, 1)
                if first_breach is None:
                    if b_ok < BREACH["min_block_verified"]:
                        first_breach = {"block": bi, "episodes": (bi + 1) * 4, "reason": f"verified {b_ok}/4 < 3/4"}
                    elif b_ops > BREACH["max_block_ops"]:
                        first_breach = {"block": bi, "episodes": (bi + 1) * 4, "reason": f"block_ops {b_ops} > {BREACH['max_block_ops']}"}
                    elif cur_bytes > BREACH["max_serialized_bytes"]:
                        first_breach = {"block": bi, "episodes": (bi + 1) * 4, "reason": f"bytes {cur_bytes} > {BREACH['max_serialized_bytes']}"}
                    elif peak_kib > BREACH["max_peak_kib"]:
                        first_breach = {"block": bi, "episodes": (bi + 1) * 4, "reason": f"peak_kib {peak_kib} > {BREACH['max_peak_kib']}"}
                block_stats.append({"block": bi, "ok": b_ok, "ops": b_ops, "bytes": cur_bytes, "peak_kib": peak_kib})
            _, peak_final = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            results.setdefault(cond, []).append({
                "seed": seed,
                "total_ok": sum(b["ok"] for b in block_stats),
                "total_ops": sum(b["ops"] for b in block_stats),
                "final_bytes": block_stats[-1]["bytes"],
                "peak_kib": round(peak_final / 1024.0, 1),
                "lifecycle_ms": round((perf_counter() - t0) * 1000.0, 2),
                "first_breach": first_breach or {"block": None, "episodes": 24, "reason": "right_censored_no_breach"},
                "blocks": block_stats,
            })
    return {"breach_criteria": BREACH, "runs": results}


def main() -> None:
    report = {
        "cycle": 53,
        "integrity": run_integrity_audit(),
        "requirements": run_requirements_and_coordinates_audit(),
        "organization_and_subtraction": run_org_and_subtraction_audit(),
        "capacity": run_capacity_to_breach(),
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle53.json").write_text(json.dumps(report, indent=2) + "\n")
    (docs / "concept_cycle53_integrity.json").write_text(json.dumps(report["integrity"], indent=2) + "\n")
    (docs / "concept_cycle53_requirements.json").write_text(json.dumps(report["requirements"], indent=2) + "\n")
    (docs / "concept_cycle53_organization.json").write_text(json.dumps(report["organization_and_subtraction"]["org_controls"], indent=2) + "\n")
    (docs / "concept_cycle53_subtraction.json").write_text(json.dumps(report["organization_and_subtraction"]["stream_subtraction"], indent=2) + "\n")
    (docs / "concept_cycle53_capacity.json").write_text(json.dumps(report["capacity"], indent=2) + "\n")

    ig = report["integrity"]
    print("=== INTEGRITY ===")
    print(f"  col_parent_blocked={ig['collision_partial']['parent_blocked']} | strict_reject={ig['collision_strict_rejected']} | equiv_remap={ig['equivalent_remap']['exact_ok']} ({ig['equivalent_remap']['outputs']})")
    print(f"  iso_clean={ig['isolation']['master_clean_after_mut']} | exec_deficit={ig['evidence_policies']['executable_only_deficit']} | ep_dedup={ig['evidence_dedup']['dedup_ok']} | no_premature={ig['evidence_dedup']['no_premature_replay_mutation']} | lifecycle={ig['full_lifecycle_ok']}")
    rq = report["requirements"]
    print("=== REQUIREMENTS & COORDS ===")
    print(f"  multi_cand={rq['multi_candidate_intersection']['non_trivial_ok']} trace={rq['multi_candidate_intersection']['intersection_trace']} inspected={rq['multi_candidate_intersection']['candidates_inspected']}")
    print(f"  waiting_wake={rq['waiting_wake']['ok']} | bank_ver_dedup={rq['bank_versioned_inverse_dedup']}")
    for k, v in rq["coordinate_intervention"].items():
        print(f"  {k:30s}: ops={v['ops']:5d} app={v['applicability']['status']}")
    osub = report["organization_and_subtraction"]
    print("=== ORG CONTROLS (n=32) ===")
    for k, v in osub["org_controls"].items():
        print(f"  {k:22s}: {v['verified']} ops={v['ops']}")
    print("=== STREAM SUBTRACTION (12 tasks) ===")
    for k, v in osub["stream_subtraction"].items():
        print(f"  {k:20s}: {v['verified']} ops={v['search_ops']} ({v['lifecycle_ms']} ms)")
    print("=== CAPACITY TO BREACH (24 tasks x 2 seeds) ===")
    for cond, runs in report["capacity"]["runs"].items():
        for r in runs:
            print(f"  {cond:22s} s={r['seed']} | {r['total_ok']}/24 | ops={r['total_ops']:5d} | {r['final_bytes']:5d} B | {r['peak_kib']:6.1f} KiB | breach={r['first_breach']}")


if __name__ == "__main__":
    main()
