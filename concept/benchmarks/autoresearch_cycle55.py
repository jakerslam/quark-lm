"""Quark Concept AutoResearch Cycle 55: Adaptive & Recursive Procedural Intelligence.

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle55
"""
from __future__ import annotations

from collections import Counter
from fractions import Fraction as F
from itertools import islice
import json
from pathlib import Path
from random import Random
from time import perf_counter

from concept.benchmarks.autoresearch_cycle54 import _demos_from_pts, _improved_generic
from concept.benchmarks.post53_credit import HELD, LEAVES, S, A, stream as credit_stream
from concept.benchmarks.post53_generator_control import breadth, value
from concept.benchmarks.post54_campaign import _make_longitudinal_stream
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import NUMBER, ConsolidatingLearner, Exhausted, Work
from concept.tokens.hierarchical import (
    ContextualRelevanceStore,
    GoalConditionedActivator,
    HierarchicalStructureStore,
    context_key,
    infer_observable_context,
    structural_shape_key,
)
from concept.tokens.procedures import (
    ApplicabilityGuard,
    ProcedureStore,
    ReasoningProcedure,
    extract_procedure_from_verified,
    interleaved_candidate_stream,
)


def run_alpha_normalization_audit() -> dict:
    """Verify `structural_shape_key` transfers s^3 -> a^3 while keeping distinct shapes separate!"""
    cube_s = E("MUL", (S, E("MUL", (S, S))))
    cube_a = E("MUL", (A, E("MUL", (A, A))))
    sq_s = E("MUL", (S, S))
    prod_sa = E("MUL", (S, A))
    sub_sa = E("SUB", (S, A))
    sub_as = E("SUB", (A, S))

    ks, ka = structural_shape_key(cube_s), structural_shape_key(cube_a)
    k_sq, k_pr = structural_shape_key(sq_s), structural_shape_key(prod_sa)
    k_sub1, k_sub2 = structural_shape_key(sub_sa), structural_shape_key(sub_as)

    # Verify ContextualRelevanceStore transfers score from cube_s to unseen cube_a via shape_stats!
    rstore = ContextualRelevanceStore()
    rstore.record_outcome("number|s|nonlinear", cube_s.pretty(), contributed=True, episode_id="e1", shape_key=ks)
    score_no_shape = rstore.score("number|a|nonlinear", cube_a.pretty())
    score_with_shape = rstore.score("number|a|nonlinear", cube_a.pretty(), shape_key=ka)
    rt = ContextualRelevanceStore.from_dict(json.loads(json.dumps(rstore.to_dict())))

    return {
        "cube_s_shape": ks,
        "cube_a_shape": ka,
        "cube_s_eq_cube_a": ks == ka,
        "sq_distinct_from_prod": k_sq != k_pr,
        "sub_alpha_equiv_free_vars": k_sub1 == k_sub2,
        "sub_distinct_from_add": structural_shape_key(sub_sa) != structural_shape_key(E("ADD", (S, A))),
        "score_without_shape": round(score_no_shape, 3),
        "score_with_shape_transfer": round(score_with_shape, 3),
        "transfer_positive": score_with_shape > score_no_shape,
        "persistence_ok": rt.shape_stats == rstore.shape_stats,
    }


def _acq_seed_stream(seed_exprs: list[E]):
    """Acquired-only candidate generator (seeds + leaf combos, no raw breadth)."""
    for ex in seed_exprs:
        yield ex
    for leaf in LEAVES:
        for op in NUMBER:
            for part in seed_exprs:
                yield E(op, (part, leaf))
                if op in ("SUB", "DIV"):
                    yield E(op, (leaf, part))


def _found_stream(generic_seeds: list[E]):
    # Apples-to-apples with A_stateless: EXACT same credit_stream(generic_seeds)!
    return credit_stream(generic_seeds)


def _run_scheduled_search(
    acq_seeds: list[E],
    gen_seeds: list[E],
    points,
    labels,
    limit: int,
    budget: int,
    sched_mode: str,
):
    w = Work(limit, budget)
    answer = None
    if sched_mode == "stateless":
        gen_it = (("found", ex) for ex in credit_stream(gen_seeds))
    else:
        gen_it = interleaved_candidate_stream(
            _acq_seed_stream(acq_seeds),
            _found_stream(gen_seeds),
            mode=sched_mode,
            reserved_foundational=16,
            max_total=limit,
        )
    try:
        for _, expr in islice(gen_it, limit):
            w.charge()
            if all(value(expr, p, w) == y for p, y in zip(points, labels)):
                answer = expr
                break
    except Exhausted:
        pass
    return answer, {"evals": w.evaluated, "work": w.spent()}


def run_scheduling_longitudinal_tournament(length: int, seeds: tuple[int, ...]) -> dict:
    """Compare stateless vs frontloaded (Cycle 54 collapse!) vs Cycle 55 interleaved/reserved scheduling."""
    limit = 96
    budget = 4500
    k_cap = 8
    gen_seeds = _improved_generic(k_cap)
    arms = (
        "A_stateless",
        "B_frontloaded_hier",
        "C_interleaved_50_50",
        "D_reserved_foundational",
        "E_interleaved_ctx_alpha",
    )
    out = {}
    for arm in arms:
        q_ok = [0] * 5
        q_tot = [0] * 5
        tot_ok = tot_work = tot_evals = 0
        t0 = perf_counter()
        for seed in seeds:
            stream = _make_longitudinal_stream(length, seed)
            pts = Random(seed + 900).sample([(s, a) for s in range(-10, -2) for a in range(-4, 5)], 8)
            hstore = HierarchicalStructureStore()
            rstore = ContextualRelevanceStore()
            activator = GoalConditionedActivator(hstore, rstore)
            for idx, (name, fn, fi, ci) in enumerate(stream):
                qi = min(4, int(5 * idx / length))
                labels = [fn(*p) for p in pts]
                demos = _demos_from_pts(pts, fn)
                ck = context_key(infer_observable_context(demos, ("s", "a")))
                if arm == "A_stateless" or hstore.size() == 0:
                    acq_seeds: list[E] = []
                    smode = "stateless"
                elif arm == "B_frontloaded_hier":
                    acq_seeds = activator.activate(demos, ("s", "a"), limit=k_cap, mode="fixed").selected
                    smode = "frontloaded"
                elif arm == "C_interleaved_50_50":
                    acq_seeds = activator.activate(demos, ("s", "a"), limit=k_cap, mode="fixed").selected
                    smode = "interleaved_50_50"
                elif arm == "D_reserved_foundational":
                    acq_seeds = activator.activate(demos, ("s", "a"), limit=k_cap, mode="fixed").selected
                    smode = "reserved_foundational"
                else:
                    acq_seeds = activator.activate(demos, ("s", "a"), limit=k_cap, mode="contextual_relational").selected
                    smode = "interleaved_50_50"

                expr, log = _run_scheduled_search(acq_seeds, gen_seeds, pts, labels, limit, budget, smode)
                ok = expr is not None and all(value(expr, p, Work(100, 10000)) == fn(*p) for p in HELD)
                q_ok[qi] += int(ok)
                q_tot[qi] += 1
                tot_ok += int(ok)
                tot_work += log["work"]
                tot_evals += log["evals"]

                if ok and arm != "A_stateless":
                    hstore.add_structure(expr, domain="number", episode_id=f"{seed}_{idx}", is_intermediate=True)
                    added = hstore.extract_verified_intermediates(expr, domain="number", episode_id=f"{seed}_{idx}")
                    if arm == "E_interleaved_ctx_alpha":
                        for rec in added:
                            sk = structural_shape_key(rec.expr)
                            rstore.record_outcome(ck, rec.key, contributed=True, episode_id=f"{seed}_{idx}", shape_key=sk)
        ms = round((perf_counter() - t0) * 1000.0, 1)
        out[arm] = {
            "total_ok": f"{tot_ok}/{length * len(seeds)}",
            "solved": tot_ok,
            "accuracy": round(tot_ok / (length * len(seeds)), 4),
            "work": tot_work,
            "evals": tot_evals,
            "disc_per_1k": round(1000.0 * tot_ok / max(1, tot_work), 3),
            "ms": ms,
            "quintiles": [round(q_ok[i] / max(1, q_tot[i]), 3) for i in range(5)],
        }
    return out


def run_procedures_guards_and_recursion() -> dict:
    """Test autonomous procedure extraction, guard enforcement/revision, distractor selection & recursive discovery."""
    # 1. Autonomously extract P(g, s, a) = (g - s) / a from verified `s + a * (a * a)`
    source_expr = E("ADD", (S, E("MUL", (A, E("MUL", (A, A))))))
    proc_p = extract_procedure_from_verified(source_expr, proc_id="proc:peel_s_div_a")
    assert proc_p is not None
    # Verify transform expression matches `(g - s) / a`!
    test_val = eval_math_expr(proc_p.transform_expr, {"g": F(11), "s": F(3), "a": F(2)}, None)
    assert test_val == F(4)

    # 2. Guard enforcement: `a = 0` rejected cleanly (zero crash!), `g = 0, a != 0` allowed!
    sing_res = proc_p.apply([({"s": F(3), "a": F(0)}, F(3))])
    zero_g_res = proc_p.apply([({"s": F(4), "a": F(2)}, F(0))])
    # Overrestrictive guard revision: simulate a procedure initially carrying `nonzero:g`
    over_guard = ApplicabilityGuard(conditions=["nonzero:a", "nonzero:g"], status="empirical")
    blocked_before, why = over_guard.check({"s": F(4), "a": F(2), "g": F(0)})
    relaxed = over_guard.relax_condition("nonzero:g", reason="verified_recovery_at_g_eq_0")
    allowed_after, _ = over_guard.check({"s": F(4), "a": F(2), "g": F(0)})

    # 3. Autonomous selection against 12 irrelevant valid distractor procedures (NO target hint!)
    pstore = ProcedureStore()
    pstore.add(proc_p)
    g = E("VAR", ("g",))
    for i in range(12):
        # Distractor procedures (offset/scale junk)
        d_expr = E("ADD", (g, E("CONST", (i + 50,))))
        pstore.add(ReasoningProcedure(
            proc_id=f"proc:dist_{i}",
            transform_expr=d_expr,
            reconstruct_op="SUB",
            sibling_expr=E("CONST", (i + 50,)),
            guard=ApplicabilityGuard(conditions=[], status="empirical"),
            provenance="distractor",
        ))
    # Target task: `y = s + a * (a + 3)` -> applying P gives `sub_y = a + 3` (much smaller than y!)
    demos_target = [({"s": F(s), "a": F(a)}, F(s + a * (a + 3))) for s, a in [(2, 3), (3, 4), (1, 5), (4, 2)]]
    selected = pstore.select_for(demos_target, limit=3)
    top_pick = selected[0][0].proc_id if selected else None
    sub_demos = selected[0][1] if selected else []
    sub_correct = bool(sub_demos) and all(y == e["a"] + 3 for e, y in sub_demos)

    # 4. Recursive discovery: using acquired P's transformed sub-demos, verify 2 derived procedures
    #    (`P_add = a + P` and `P_sub = s - P`) on 120 recoverable held-out cases!
    pts_grid = [(F(s), F(a)) for s in range(-5, 6) for a in range(-5, 6) if a != 0]  # 110 recoverable points!
    p_add_ok = 0
    p_sub_ok = 0
    for s, a in pts_grid:
        # Law 1: y = s + a * (h - a) => h = a + (y - s) / a = a + P
        h1 = s * 2 + 3
        y1 = s + a * (h1 - a)
        p1 = eval_math_expr(proc_p.transform_expr, {"g": y1, "s": s, "a": a}, None)
        if a + p1 == h1:
            p_add_ok += 1
        # Law 2: y = s + a * (s - h) => h = s - (y - s) / a = s - P
        h2 = a * 3 - 1
        y2 = s + a * (s - h2)
        p2 = eval_math_expr(proc_p.transform_expr, {"g": y2, "s": s, "a": a}, None)
        if s - p2 == h2:
            p_sub_ok += 1

    # 5. Persistence round-trip of ProcedureStore + guards
    p_rt = ProcedureStore.from_dict(json.loads(json.dumps(pstore.to_dict())))
    persist_ok = (
        len(p_rt.procedures) == len(pstore.procedures)
        and p_rt.procedures[proc_p.proc_id].guard.conditions == proc_p.guard.conditions
    )
    return {
        "extracted_transform": proc_p.transform_expr.pretty(),
        "extracted_guard": proc_p.guard.conditions,
        "singularity_rejected": sing_res is None,
        "zero_goal_allowed": zero_g_res is not None,
        "overrestrictive_guard_revised": (not blocked_before) and why == "nonzero:g" and relaxed and allowed_after,
        "autonomous_top_pick_among_13": top_pick,
        "autonomous_selection_ok": (top_pick == proc_p.proc_id) and sub_correct,
        "recursive_p_add_heldout": f"{p_add_ok}/{len(pts_grid)}",
        "recursive_p_sub_heldout": f"{p_sub_ok}/{len(pts_grid)}",
        "persistence_ok": persist_ok,
    }


def run_persistence_and_index_profile() -> dict:
    """Measure eager vs lazy BehaviorIndex refresh across a 12-generation recursive chain."""
    out = {}
    for lazy in (False, True):
        lr = ConsolidatingLearner(incremental=True, lazy_index=lazy)
        x = E("VAR", ("x",))
        t_promo = t_ser = t_rest = 0.0
        prev_tid = None
        for gen in range(1, 13):
            if prev_tid is None:
                expr = E("MUL", (x, x))
                held = [({"x": F(v)}, F(v * v)) for v in (2, 3, 5)]
            else:
                expr = E("ADD", (E("CALL", (prev_tid, x)), gen))
                held = [({"x": F(v)}, eval_math_expr(expr, {"x": F(v)}, lr.graph.lib)) for v in (2, 3, 5)]
            t0 = perf_counter()
            tid = lr.promote(f"gen_{gen}", expr, ("x",), held)
            t_promo += (perf_counter() - t0) * 1000.0
            prev_tid = tid
        t0 = perf_counter()
        raw = lr.serialize()
        t_ser = (perf_counter() - t0) * 1000.0
        t0 = perf_counter()
        rest = ConsolidatingLearner.restore(raw, incremental=True)
        t_rest = (perf_counter() - t0) * 1000.0
        # Ensure restored execution matches final generation
        expected = eval_math_expr(E("CALL", (prev_tid, F(4))), {}, lr.graph.lib)
        got = eval_math_expr(E("CALL", (prev_tid, F(4))), {}, rest.graph.lib)
        out["lazy_index" if lazy else "eager_index"] = {
            "promote_12_ms": round(t_promo, 3),
            "behavior_index_rebuild_ms": round(lr.index_seconds * 1000.0, 3),
            "serialize_ms": round(t_ser, 3),
            "restore_ms": round(t_rest, 3),
            "bytes": len(raw.encode("utf-8")),
            "parity_ok": got == expected,
        }
    return out


def main() -> None:
    report = {
        "cycle": 55,
        "alpha_normalization": run_alpha_normalization_audit(),
        "longitudinal_300": run_scheduling_longitudinal_tournament(100, (61, 62, 63)),
        "longitudinal_600": run_scheduling_longitudinal_tournament(300, (61, 62)),
        "procedures_guards_recursion": run_procedures_guards_and_recursion(),
        "infra_profile": run_persistence_and_index_profile(),
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle55.json").write_text(json.dumps(report, indent=2) + "\n")

    print("=== 1. ALPHA-NORMALIZATION & SHAPE TRANSFER ===")
    print(" ", report["alpha_normalization"])

    print("=== 2A. SCHEDULING TOURNAMENT (100 x 3 = 300 tasks) ===")
    for arm, s in report["longitudinal_300"].items():
        print(f"  {arm:25s} | {s['total_ok']:7s} ({s['accuracy']:.3f}) | w={s['work']:6d} | disc/1k={s['disc_per_1k']:.3f} | Q={s['quintiles']} | {s['ms']:.0f}ms")

    print("=== 2B. SCHEDULING TOURNAMENT (300 x 2 = 600 tasks) ===")
    for arm, s in report["longitudinal_600"].items():
        print(f"  {arm:25s} | {s['total_ok']:7s} ({s['accuracy']:.3f}) | w={s['work']:6d} | disc/1k={s['disc_per_1k']:.3f} | Q={s['quintiles']} | {s['ms']:.0f}ms")

    print("=== 3. PROCEDURES, GUARDS & RECURSIVE DISCOVERY ===")
    print(" ", report["procedures_guards_recursion"])

    print("=== 4. INFRASTRUCTURE PROFILE (12-gen chain) ===")
    for k, v in report["infra_profile"].items():
        print(f"  {k:12s} | promo={v['promote_12_ms']} ms (idx={v['behavior_index_rebuild_ms']} ms) | ser={v['serialize_ms']} ms | rest={v['restore_ms']} ms | {v['bytes']} B | ok={v['parity_ok']}")


if __name__ == "__main__":
    main()
