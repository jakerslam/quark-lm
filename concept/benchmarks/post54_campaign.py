"""Post-Cycle 54 Research Campaign: Recursive Intellectual Compounding & Acquired Reasoning.

Experimental ONLY — ZERO production code changes (baseline 844b591).
Run: python3 -m concept.benchmarks.post54_campaign
"""
from __future__ import annotations

from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import islice
import json
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter

from concept.benchmarks.autoresearch_cycle54 import (
    _demos_from_pts,
    _generic_var_first,
    _improved_generic,
    _search_with_seeds,
)
from concept.benchmarks.post53_credit import GRID, HELD, S, A, VERIFY, stream as credit_stream, tasks as credit_tasks
from concept.benchmarks.post53_generator_control import breadth, value
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import NUMBER, Work, Exhausted
from concept.tokens.hierarchical import (
    ContextualRelevanceStore,
    GoalConditionedActivator,
    HierarchicalStructureStore,
    context_key,
    infer_observable_context,
)


def _search_fixed_slots(seed_exprs: list[E], points, labels, limit: int, budget: int):
    """Same search helper as Cycle 54, also tracking whether any seed actually appeared in answer."""
    t0 = perf_counter()
    w = Work(limit, budget)
    answer = None
    try:
        for expr in islice(credit_stream(seed_exprs), limit):
            w.charge()
            if all(value(expr, p, w) == y for p, y in zip(points, labels)):
                answer = expr
                break
    except Exhausted:
        pass
    seed_keys = {e.pretty() for e in seed_exprs}
    used_seed = False
    if answer is not None:
        def _has(n):
            if not isinstance(n, E):
                return False
            if n.pretty() in seed_keys:
                return True
            return any(_has(ch) for ch in n.args)
        used_seed = _has(answer)
    return answer, {
        "evals": w.evaluated,
        "work": w.spent(),
        "ms": (perf_counter() - t0) * 1000.0,
        "program": answer.pretty() if answer else None,
        "used_seed": used_seed,
        "n_seeds": len(seed_exprs),
    }


# ---------------------------------------------------------------------------
# 1. Cycle 54 Wave 0 Confound Audit
# ---------------------------------------------------------------------------
def audit_cycle54_wave0() -> dict:
    """Isolate slot-displacement (1 seed vs 6 seeds) from genuine acquired intermediate reuse!"""
    waves = [
        [("w1_sq_s", lambda s, a: s * s), ("w1_cube_a", lambda s, a: a ** 3),
         ("w1_sq_a", lambda s, a: a * a), ("w1_prod", lambda s, a: s * a)],
        [("w2_s_m_a3", lambda s, a: s - a ** 3), ("w2_a3_m_a", lambda s, a: a ** 3 - a),
         ("w2_s_t_a3", lambda s, a: s * (a ** 3)), ("w2_2a2", lambda s, a: 2 * a * a)],
        [("w3_s2_p_3", lambda s, a: s * s + 3), ("w3_a3_p_3", lambda s, a: a ** 3 + 3),
         ("w3_sa_p_3", lambda s, a: s * a + 3), ("w3_lin_dist", lambda s, a: 2 * s - a)],
    ]
    modes = ("fresh_6_generic", "fresh_0_empty", "fresh_1_generic", "cum_between_waves_padded6", "cum_original_unpadded")
    out = {}
    for mode in modes:
        by_wave = {0: [0, 0], 1: [0, 0], 2: [0, 0]}  # [ok, work]
        used_seed_hits = 0
        for seed in (61, 62, 63):
            pts = Random(seed + 200).sample([(s, a) for s in range(-10, -2) for a in range(-4, 5)], 8)
            hstore = HierarchicalStructureStore()
            rstore = ContextualRelevanceStore()
            activator = GoalConditionedActivator(hstore, rstore)
            for wi, wave in enumerate(waves):
                pending = []
                for name, fn in wave:
                    labels = [fn(*p) for p in pts]
                    demos = _demos_from_pts(pts, fn)
                    if mode == "fresh_6_generic":
                        seeds = _generic_var_first(6)
                    elif mode == "fresh_0_empty":
                        seeds = []
                    elif mode == "fresh_1_generic":
                        seeds = _generic_var_first(1)
                    elif mode == "cum_between_waves_padded6":
                        if hstore.size() == 0:
                            seeds = _generic_var_first(6)
                        else:
                            act = activator.activate(demos, ("s", "a"), limit=6, mode="contextual_relational").selected
                            seen_k = {e.pretty() for e in act}
                            for g in _generic_var_first(12):
                                if len(act) >= 6:
                                    break
                                if g.pretty() not in seen_k:
                                    act.append(g)
                            seeds = act
                    else:
                        seeds = _generic_var_first(6) if hstore.size() == 0 else activator.activate(demos, ("s", "a"), limit=8, mode="contextual_relational").selected
                    expr, log = _search_fixed_slots(seeds, pts, labels, 128, 6000)
                    ok = expr is not None and all(value(expr, p, Work(100, 10000)) == fn(*p) for p in HELD)
                    by_wave[wi][0] += int(ok)
                    by_wave[wi][1] += log["work"]
                    if ok and log["used_seed"]:
                        used_seed_hits += 1
                    if ok and mode.startswith("cum_"):
                        pending.append((name, expr, demos))
                        if mode == "cum_original_unpadded":
                            hstore.add_structure(expr, domain="number", episode_id=f"{seed}_{name}", is_intermediate=True)
                            added = hstore.extract_verified_intermediates(expr, domain="number", episode_id=f"{seed}_{name}")
                            ck = context_key(infer_observable_context(demos, ("s", "a")))
                            for rec in added:
                                rstore.record_outcome(ck, rec.key, contributed=True, ops_saved=1, episode_id=f"{seed}_{name}")
                            rec_r = hstore.records.get(expr.pretty())
                            if rec_r:
                                rstore.record_outcome(ck, rec_r.key, contributed=True, ops_saved=1, episode_id=f"{seed}_{name}_r")
                if mode == "cum_between_waves_padded6":
                    for name, expr, demos in pending:
                        hstore.add_structure(expr, domain="number", episode_id=f"{seed}_{name}", is_intermediate=True)
                        added = hstore.extract_verified_intermediates(expr, domain="number", episode_id=f"{seed}_{name}")
                        ck = context_key(infer_observable_context(demos, ("s", "a")))
                        for rec in added:
                            rstore.record_outcome(ck, rec.key, contributed=True, ops_saved=1, episode_id=f"{seed}_{name}")
                        rec_r = hstore.records.get(expr.pretty())
                        if rec_r:
                            rstore.record_outcome(ck, rec_r.key, contributed=True, ops_saved=1, episode_id=f"{seed}_{name}_r")
        tot_ok = sum(v[0] for v in by_wave.values())
        tot_work = sum(v[1] for v in by_wave.values())
        out[mode] = {
            "total_ok": f"{tot_ok}/36",
            "total_work": tot_work,
            "disc_per_1k": round(1000.0 * tot_ok / max(1, tot_work), 3),
            "used_seed_hits": used_seed_hits,
            "by_wave": {str(k): {"ok": f"{v[0]}/12", "work": v[1]} for k, v in by_wave.items()},
        }
    return out


# ---------------------------------------------------------------------------
# 2. Sustained Longitudinal Compounding (100 & 300 sequential problems x 3 seeds)
# ---------------------------------------------------------------------------
def _make_longitudinal_stream(length: int, seed: int):
    rng = Random(seed)
    base_feats = [
        lambda s, a: s * s,
        lambda s, a: a * a,
        lambda s, a: s * a,
        lambda s, a: s + a,
        lambda s, a: s - a,
        lambda s, a: a - s,
        lambda s, a: s ** 3,
        lambda s, a: a ** 3,
        lambda s, a: s * s * a,
        lambda s, a: s * a * a,
    ]
    ctx_fns = [
        lambda x, s, a: x + 1,
        lambda x, s, a: x + 2,
        lambda x, s, a: x + 3,
        lambda x, s, a: x - 1,
        lambda x, s, a: x - 2,
        lambda x, s, a: x - 3,
        lambda x, s, a: 2 * x,
        lambda x, s, a: 3 * x,
        lambda x, s, a: s + x,
        lambda x, s, a: s - x,
        lambda x, s, a: x + a,
        lambda x, s, a: x - a,
        lambda x, s, a: x * s,
        lambda x, s, a: x * a,
        lambda x, s, a: x * x,
    ]
    stream = []
    # Stage progression: early problems favor base features & simple shifts; later mix full depth & distractors
    for i in range(length):
        frac = i / max(1, length)
        if frac < 0.2:
            fi = rng.randrange(6)
            ci = rng.randrange(6)
        elif frac < 0.5:
            fi = rng.randrange(len(base_feats))
            ci = rng.randrange(12)
        else:
            fi = rng.randrange(len(base_feats))
            ci = rng.randrange(len(ctx_fns))
        fn = (lambda s, a, fi=fi, ci=ci: ctx_fns[ci](base_feats[fi](s, a), s, a))
        stream.append((f"p{i}_f{fi}_c{ci}", fn, fi, ci))
    return stream


def run_sustained_longitudinal(length: int = 100, seeds: tuple[int, ...] = (61, 62, 63)) -> dict:
    """Compare Conditions A-E across 100 or 300 sequential problems with full cost & quintile curve."""
    conds = ("A_stateless", "B_complete_only", "C_hierarchical", "D_contextual", "E_procedural")
    limit = 96
    budget = 4500
    k_cap = 8
    out = {}

    for cond in conds:
        q_ok = [0] * 5
        q_tot = [0] * 5
        q_work = [0] * 5
        tot_ok = tot_work = tot_evals = tot_maint_ops = 0
        tot_ms = 0.0
        for seed in seeds:
            stream = _make_longitudinal_stream(length, seed)
            pts = Random(seed + 900).sample([(s, a) for s in range(-10, -2) for a in range(-4, 5)], 8)
            hstore = HierarchicalStructureStore()
            rstore = ContextualRelevanceStore()
            proc_ops = Counter()  # E_procedural: tracks successful outer operator context -> prefer_ops!
            ctx_ops_map: dict[str, Counter] = defaultdict(Counter)
            activator = GoalConditionedActivator(hstore, rstore)
            t0 = perf_counter()
            for idx, (name, fn, fi, ci) in enumerate(stream):
                qi = min(4, int(5 * idx / length))
                labels = [fn(*p) for p in pts]
                demos = _demos_from_pts(pts, fn)
                ck = context_key(infer_observable_context(demos, ("s", "a")))
                if cond == "A_stateless" or hstore.size() == 0:
                    seeds_list = _improved_generic(k_cap)
                elif cond == "B_complete_only":
                    act = activator.activate(demos, ("s", "a"), limit=k_cap, mode="fixed")
                    seeds_list = act.selected
                elif cond == "C_hierarchical":
                    act = activator.activate(demos, ("s", "a"), limit=k_cap, mode="fixed")
                    seeds_list = act.selected
                elif cond == "D_contextual":
                    act = activator.activate(demos, ("s", "a"), limit=k_cap, mode="contextual")
                    seeds_list = act.selected
                else:
                    # E_procedural: learned context -> preferred outer operator guides activation + fills spare slots with improved_generic!
                    pref = tuple(op for op, _ in ctx_ops_map[ck].most_common(2))
                    act = activator.activate(demos, ("s", "a"), limit=k_cap, mode="contextual_relational", prefer_ops=pref)
                    seeds_list = act.selected
                    if len(seeds_list) < k_cap:
                        seen_s = {e.pretty() for e in seeds_list}
                        for g in _improved_generic(k_cap):
                            if len(seeds_list) >= k_cap:
                                break
                            if g.pretty() not in seen_s:
                                seeds_list.append(g)

                expr, log = _search_fixed_slots(seeds_list, pts, labels, limit, budget)
                ok = expr is not None and all(value(expr, p, Work(100, 10000)) == fn(*p) for p in HELD)
                tot_maint_ops += len(HELD)  # charge independent verification points honestly!
                q_ok[qi] += int(ok)
                q_tot[qi] += 1
                q_work[qi] += log["work"]
                tot_ok += int(ok)
                tot_work += log["work"]
                tot_evals += log["evals"]

                if ok and cond != "A_stateless":
                    # B retains complete solutions only; C/D/E also extract intermediate dependencies
                    hstore.add_structure(expr, domain="number", episode_id=f"{seed}_{idx}", is_intermediate=True)
                    if cond in ("C_hierarchical", "D_contextual", "E_procedural"):
                        added = hstore.extract_verified_intermediates(expr, domain="number", episode_id=f"{seed}_{idx}")
                        if cond in ("D_contextual", "E_procedural"):
                            for rec in added:
                                rstore.record_outcome(ck, rec.key, contributed=True, ops_saved=1, episode_id=f"{seed}_{idx}")
                            rec_r = hstore.records.get(expr.pretty())
                            if rec_r:
                                rstore.record_outcome(ck, rec_r.key, contributed=True, ops_saved=1, episode_id=f"{seed}_{idx}_r")
                    if cond == "E_procedural" and expr.op in NUMBER:
                        proc_ops[expr.op] += 1
                        ctx_ops_map[ck][expr.op] += 1
            tot_ms += (perf_counter() - t0) * 1000.0
        out[cond] = {
            "length": length,
            "seeds": len(seeds),
            "total_ok": f"{tot_ok}/{length * len(seeds)}",
            "accuracy": round(tot_ok / (length * len(seeds)), 4),
            "search_work": tot_work,
            "verify_ops": tot_maint_ops,
            "total_evals": tot_evals,
            "total_ms": round(tot_ms, 1),
            "disc_per_1k_work": round(1000.0 * tot_ok / max(1, tot_work), 3),
            "quintiles": [
                {"q": i + 1, "acc": round(q_ok[i] / max(1, q_tot[i]), 3), "ok": q_ok[i], "work": q_work[i]}
                for i in range(5)
            ],
        }
    return out


# ---------------------------------------------------------------------------
# 3. Recursive Multi-Generation Hierarchical Composition (Gen 0 -> Gen 1 -> Gen 2 -> Gen 3)
# ---------------------------------------------------------------------------
def run_recursive_hierarchy() -> dict:
    """Test whether multi-generation acquired abstractions expand the effectively reachable reasoning space."""
    pts = [(-2, 3), (-1, 4), (1, 2), (2, 1), (3, 2), (4, 3), (2, 4), (3, 5)]
    # Gen 1 building blocks
    f_sq = E("MUL", (S, S))
    g_cu = E("MUL", (A, E("MUL", (A, A))))
    p_pr = E("MUL", (S, A))
    # Gen 2 compositions of Gen 1
    h_sum = E("ADD", (f_sq, g_cu))        # s^2 + a^3
    u_diff = E("SUB", (f_sq, E("MUL", (A, A))))  # s^2 - a^2
    w_cub = E("SUB", (g_cu, A))           # a^3 - a
    # Gen 3 target laws (VERY deep raw foundational ASTs!)
    gen3_targets = [
        ("h_sq", lambda s, a: (s * s + a ** 3) ** 2),
        ("2h_p_3", lambda s, a: 2 * (s * s + a ** 3) + 3),
        ("h_t_s", lambda s, a: (s * s + a ** 3) * s),
        ("h_m_a", lambda s, a: (s * s + a ** 3) - a),
        ("u_t_s", lambda s, a: (s * s - a * a) * s),
        ("w_sq", lambda s, a: (a ** 3 - a) ** 2),
        ("h_p_p", lambda s, a: (s * s + a ** 3) + s * a),
        ("w_t_h", lambda s, a: (a ** 3 - a) * (s * s + a ** 3)),
    ]
    banks = {
        "direct_foundational": [],
        "improved_generic": _improved_generic(6),
        "gen1_only": [f_sq, g_cu, p_pr],
        "gen2_multigen": [f_sq, g_cu, p_pr, h_sum, u_diff, w_cub],
    }
    # For gen2_multigen, also allow pairing TWO bank elements directly (composition of compositions!)
    def _stream_multigen(bank):
        yield from [S, A, E("CONST", (1,)), E("CONST", (2,)), E("CONST", (3,))]
        yield from bank
        for leaf, op, part in ((x, o, p) for x in [S, A, E("CONST", (1,)), E("CONST", (2,)), E("CONST", (3,))] for o in NUMBER for p in bank):
            yield E(op, (part, leaf))
            if op in ("SUB", "DIV"):
                yield E(op, (leaf, part))
        for op in NUMBER:
            for p1 in bank:
                for p2 in bank:
                    yield E(op, (p1, p2))
        yield from breadth()

    out = {}
    for bname, bank in banks.items():
        by_b = {}
        for limit in (64, 128):
            ok_cnt = 0
            tot_w = 0
            solved_names = []
            for tname, fn in gen3_targets:
                labels = [fn(*p) for p in pts]
                w = Work(limit, 8000)
                ans = None
                gen_it = _stream_multigen(bank) if bname == "gen2_multigen" else credit_stream(bank)
                try:
                    for ex in islice(gen_it, limit):
                        w.charge()
                        if all(value(ex, p, w) == y for p, y in zip(pts, labels)):
                            ans = ex
                            break
                except Exhausted:
                    pass
                ok = ans is not None and all(value(ans, p, Work(100, 10000)) == fn(*p) for p in HELD)
                if ok:
                    ok_cnt += 1
                    solved_names.append(tname)
                tot_w += w.spent()
            by_b[str(limit)] = {"ok": f"{ok_cnt}/{len(gen3_targets)}", "work": tot_w, "solved": solved_names}
        out[bname] = by_b
    return out


# ---------------------------------------------------------------------------
# 4. Adaptive Reasoning Strategy Selection (Metaprocedural!)
# ---------------------------------------------------------------------------
def run_adaptive_strategy_selection() -> dict:
    """Learn context -> strategy usefulness strictly from observed verified outcomes, then test on held-out mix."""
    # Three distinct observable context types:
    #   linear (s*c + a), nonlinear_high (s^3 / a^3 / s^2+a^3), rational (1/(s+k))
    train_tasks = [
        ("lin", lambda s, a: 2 * s + 1, {"s": 1, "a": 0}),
        ("lin", lambda s, a: 3 * s - 2, {"s": 1, "a": 0}),
        ("high", lambda s, a: s - a ** 3, {"s": 1, "a": 1}),
        ("high", lambda s, a: a ** 3 - a, {"s": 0, "a": 1}),
        ("low", lambda s, a: s + a + 2, {"s": 1, "a": 1}),
        ("low", lambda s, a: s - a + 1, {"s": 1, "a": 1}),
    ]
    eval_tasks = [
        ("lin_e1", lambda s, a: 3 * s + 1),
        ("lin_e2", lambda s, a: 2 * s - 3),
        ("high_e1", lambda s, a: s + a ** 3),
        ("high_e2", lambda s, a: s * (a ** 3)),
        ("high_e3", lambda s, a: 2 * (a ** 3)),
        ("low_e1", lambda s, a: s + a - 1),
        ("low_e2", lambda s, a: s - a + 3),
        ("low_e3", lambda s, a: 2 * s - a),
    ]
    pts = [(-2, 3), (-1, 4), (1, 2), (2, 1), (3, 2), (4, 3), (2, 4), (3, 5)]
    hier_bank = [E("MUL", (A, E("MUL", (A, A)))), E("MUL", (S, S)), E("MUL", (A, A)), E("MUL", (S, A))]
    gen_bank = _improved_generic(6)
    strats = {
        "generic": gen_bank,
        "hierarchical": hier_bank,
        "empty_breadth": [],
    }
    # Learn strategy utility map: context_key -> strat_name -> [wins, total_work, tries]
    learned_table: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    train_work = 0
    for _, fn, _ in train_tasks:
        labels = [fn(*p) for p in pts]
        ck = context_key(infer_observable_context(_demos_from_pts(pts, fn), ("s", "a")))
        for sname, sbank in strats.items():
            expr, log = _search_fixed_slots(sbank, pts, labels, 64, 3000)
            ok = expr is not None and all(value(expr, p, Work(100, 10000)) == fn(*p) for p in HELD)
            slot = learned_table[ck][sname]
            slot[0] += int(ok)
            slot[1] += log["work"]
            slot[2] += 1
            train_work += log["work"]

    def _pick_learned(ck: str) -> str:
        tbl = learned_table.get(ck)
        if not tbl:
            return "generic"
        return max(tbl.keys(), key=lambda sn: (tbl[sn][0] / max(1, tbl[sn][2]), -tbl[sn][1]))

    # Evaluate on held-out eval_tasks
    rng = Random(54)
    policies = ("always_generic", "always_hierarchical", "always_empty", "random", "learned_selector", "oracle_diag")
    results = {}
    for pol in policies:
        ok_cnt = tot_w = 0
        picks = []
        for tname, fn in eval_tasks:
            labels = [fn(*p) for p in pts]
            ck = context_key(infer_observable_context(_demos_from_pts(pts, fn), ("s", "a")))
            if pol == "always_generic":
                choice = "generic"
            elif pol == "always_hierarchical":
                choice = "hierarchical"
            elif pol == "always_empty":
                choice = "empty_breadth"
            elif pol == "random":
                choice = rng.choice(list(strats))
            elif pol == "learned_selector":
                choice = _pick_learned(ck)
            else:
                # Oracle ceiling (diagnostic only!)
                best = None
                for sn, sb in strats.items():
                    ex, lg = _search_fixed_slots(sb, pts, labels, 64, 3000)
                    ok = ex is not None and all(value(ex, p, Work(100, 10000)) == fn(*p) for p in HELD)
                    cand = (int(ok), -lg["work"], sn, lg["work"])
                    if best is None or cand > best:
                        best = cand
                ok_cnt += best[0]
                tot_w += best[3]
                picks.append((tname, best[2]))
                continue
            expr, log = _search_fixed_slots(strats[choice], pts, labels, 64, 3000)
            ok = expr is not None and all(value(expr, p, Work(100, 10000)) == fn(*p) for p in HELD)
            ok_cnt += int(ok)
            tot_w += log["work"]
            picks.append((tname, choice))
        results[pol] = {"ok": f"{ok_cnt}/{len(eval_tasks)}", "work": tot_w, "picks": picks}
    return {
        "train_work": train_work,
        "learned_policy": {ck: _pick_learned(ck) for ck in sorted(learned_table)},
        "results": results,
    }


# ---------------------------------------------------------------------------
# 5. Contextual Generalization (Exact key vs Variable-Renamed Structural Fallback)
# ---------------------------------------------------------------------------
def run_contextual_generalization() -> dict:
    """Test whether relevance learned on `s` transfers to renamed variable `a` via structural fallback."""
    hstore = HierarchicalStructureStore()
    rstore = ContextualRelevanceStore()
    demos_s = [({"s": v, "a": 1}, v ** 3) for v in (-2, -1, 1, 2, 3)]
    ck_s = context_key(infer_observable_context(demos_s, ("s", "a")))
    cube_s = hstore.add_structure(E("MUL", (S, E("MUL", (S, S)))), domain="number", is_intermediate=True)
    rstore.record_outcome(ck_s, cube_s.key, contributed=True, ops_saved=50, episode_id="tr_s")

    # Add same-shape cube on `a` (zero direct observations on `a`!)
    cube_a = hstore.add_structure(E("MUL", (A, E("MUL", (A, A)))), domain="number", is_intermediate=True)
    # Distractors on `a`
    for c in (1, 2, 3, 4, 5):
        hstore.add_structure(E("ADD", (A, E("CONST", (c,)))), domain="number", is_intermediate=True)
    demos_a = [({"s": 1, "a": v}, v ** 3) for v in (-2, -1, 1, 2, 3)]
    ck_a = context_key(infer_observable_context(demos_a, ("s", "a")))
    exact_score_a = rstore.score(ck_a, cube_a.key)
    # Compare with exact score on `s`
    exact_score_s = rstore.score(ck_s, cube_s.key)
    # Structural shape key (alpha-normalized variable-independent template: MUL(v0, MUL(v0, v0)))!
    from concept.tokens.recursive_library import canonical
    shape_s = canonical(cube_s.expr)[0].pretty()
    shape_a = canonical(cube_a.expr)[0].pretty()
    # Does alpha-normalization recover the transfer link?
    return {
        "ctx_s": ck_s,
        "ctx_a": ck_a,
        "exact_ctx_matches": ck_s == ck_a,
        "exact_score_s": round(exact_score_s, 3),
        "exact_score_a_without_alpha": round(exact_score_a, 3),
        "shape_key_s": shape_s,
        "shape_key_a": shape_a,
        "alpha_normalized_shape_transfer": shape_s == shape_a,
    }


def main() -> None:
    report = {
        "cycle": "post-54-campaign",
        "wave0_audit": audit_cycle54_wave0(),
        "longitudinal_100": run_sustained_longitudinal(100, (61, 62, 63)),
        "longitudinal_300": run_sustained_longitudinal(300, (61, 62)),
        "recursive_hierarchy": run_recursive_hierarchy(),
        "adaptive_strategy": run_adaptive_strategy_selection(),
        "contextual_generalization": run_contextual_generalization(),
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_post54_campaign.json").write_text(json.dumps(report, indent=2) + "\n")

    print("=== 1. CYCLE 54 WAVE 0 CONFOUND AUDIT ===")
    for m, v in report["wave0_audit"].items():
        print(f"  {m:28s} | {v['total_ok']} | work={v['total_work']:5d} | disc/1k={v['disc_per_1k']:.3f} | used_seed={v['used_seed_hits']} | {v['by_wave']}")

    print("=== 2A. SUSTAINED LONGITUDINAL (100 tasks x 3 seeds = 300) ===")
    for c, v in report["longitudinal_100"].items():
        qs = " ".join(f"Q{q['q']}:{q['acc']:.2f}" for q in v["quintiles"])
        print(f"  {c:18s} | {v['total_ok']:7s} ({v['accuracy']:.3f}) | work={v['search_work']:6d} | disc/1k={v['disc_per_1k_work']:.3f} | {qs} | {v['total_ms']:.0f}ms")

    print("=== 2B. SUSTAINED LONGITUDINAL (300 tasks x 2 seeds = 600) ===")
    for c, v in report["longitudinal_300"].items():
        qs = " ".join(f"Q{q['q']}:{q['acc']:.2f}" for q in v["quintiles"])
        print(f"  {c:18s} | {v['total_ok']:7s} ({v['accuracy']:.3f}) | work={v['search_work']:6d} | disc/1k={v['disc_per_1k_work']:.3f} | {qs} | {v['total_ms']:.0f}ms")

    print("=== 3. RECURSIVE MULTI-GEN HIERARCHY (Gen 0 -> 1 -> 2 -> 3) ===")
    for bname, bs in report["recursive_hierarchy"].items():
        print(f"  {bname:22s} | 64: {bs['64']['ok']} ({bs['64']['work']} w) | 128: {bs['128']['ok']} ({bs['128']['work']} w) | {bs['128']['solved']}")

    print("=== 4. ADAPTIVE STRATEGY SELECTION (METAPROCEDURAL) ===")
    ad = report["adaptive_strategy"]
    print(f"  train_work={ad['train_work']} | learned_policy={ad['learned_policy']}")
    for pol, v in ad["results"].items():
        print(f"  {pol:22s} | {v['ok']} | work={v['work']}")

    print("=== 5. CONTEXTUAL GENERALIZATION ===")
    print(" ", report["contextual_generalization"])


if __name__ == "__main__":
    main()
