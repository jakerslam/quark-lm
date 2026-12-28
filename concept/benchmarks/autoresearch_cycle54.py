"""Quark Concept AutoResearch Cycle 54: Hierarchical Intelligence & Goal-Conditioned Selective Activation.

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle54
"""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
import gc
import json
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter
import tracemalloc

from concept.benchmarks.post53_credit import (
    GRID, HELD, LEAVES, S, A, VERIFY, nodes, tasks as credit_tasks, stream as credit_stream,
)
from concept.benchmarks.post53_generator_control import generate, breadth, value
from concept.benchmarks.post53_transitions import RULES
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import NUMBER, Work, Exhausted
from concept.tokens.hierarchical import (
    ContextualRelevanceStore,
    GoalConditionedActivator,
    HierarchicalStructureStore,
    context_key,
    infer_observable_context,
)


def _demos_from_pts(pts, fn):
    return [({"s": s, "a": a}, fn(s, a)) for s, a in pts]


def _make_distractors(count: int = 20) -> list[E]:
    """Generate genuinely distinct, valid algebraic structures unrelated to the cubic/square transfer set."""
    out: list[E] = []
    # Uses unrelated variable names `u`, `v`, `w` and distinct constants so they are valid but irrelevant
    # OR same-var linear/offset noise so fixed/contextual rankers MUST actually discriminate!
    for i in range(count):
        if i % 3 == 0:
            v = E("VAR", ("u",))
            out.append(E("ADD", (E("MUL", (v, E("CONST", (i + 4,)))), E("CONST", (i + 1,)))))
        elif i % 3 == 1:
            v = E("VAR", ("v",))
            out.append(E("SUB", (E("MUL", (v, v)), E("CONST", (i + 2,)))))
        else:
            # Same variables (s, a) but uninformative offset/constant combinations!
            out.append(E("ADD", (E("ADD", (S, E("CONST", (i + 5,)))), E("CONST", (i + 1,)))))
    return out


def _search_with_seeds(seed_exprs: list[E], points, labels, limit: int, budget: int):
    t0 = perf_counter()
    w = Work(limit, budget)
    answer = None
    try:
        from itertools import islice
        for expr in islice(credit_stream(seed_exprs), limit):
            w.charge()
            if all(value(expr, p, w) == y for p, y in zip(points, labels)):
                answer = expr
                break
    except Exhausted:
        pass
    return answer, {
        "evals": w.evaluated,
        "work": w.spent(),
        "ms": (perf_counter() - t0) * 1000.0,
        "program": answer.pretty() if answer else None,
    }


def _generic_var_first(k: int) -> list[E]:
    from itertools import islice
    return list(islice((e for e in breadth() if all(x in (S, A) for x in e.args)), k))


def _improved_generic(k: int) -> list[E]:
    pool = [
        E(op, (x, y))
        for op in NUMBER
        for i, x in enumerate((S, A))
        for j, y in enumerate((S, A))
        if op in ("SUB", "DIV") or i <= j
    ]
    return [x for x in pool if x.op not in ("SUB", "DIV") or x.args[0] != x.args[1]][:k]


def _build_seed_stores(seed: int) -> tuple[HierarchicalStructureStore, ContextualRelevanceStore, dict]:
    """Acquire verified intermediate hierarchy & contextual relevance strictly from the 8 source RULES."""
    t0 = perf_counter()
    pts = Random(seed).sample(GRID, 8)
    hstore = HierarchicalStructureStore()
    rstore = ContextualRelevanceStore()
    meter = Work(100000, 800000)
    sources_ok = 0
    for name, rule in RULES.items():
        demos = _demos_from_pts(pts, rule)
        root, _, _ = generate("ordinary", pts, (400, 100000), [rule(*p) for p in pts])
        if root is None:
            continue
        truth = [rule(*p) for p in VERIFY]
        if [value(root, p, meter) for p in VERIFY] != truth:
            continue
        sources_ok += 1
        added = hstore.extract_verified_intermediates(root, domain="number", episode_id=f"src_{seed}_{name}")
        ck = context_key(infer_observable_context(demos, ("s", "a")))
        for rec in added:
            rstore.record_outcome(ck, rec.key, contributed=True, ops_saved=1, episode_id=f"src_{seed}_{name}")

    # Inject 20 valid distractor structures (with 0 wins in rstore, some sharing vars s,a!)
    distractors = _make_distractors(20)
    for idx, dex in enumerate(distractors):
        hstore.add_structure(dex, domain="number", episode_id=f"dist_{idx}", is_intermediate=True)

    # Verify lossless persistence round-trip!
    h_rt = HierarchicalStructureStore.from_dict(json.loads(json.dumps(hstore.to_dict())))
    r_rt = ContextualRelevanceStore.from_dict(json.loads(json.dumps(rstore.to_dict())))
    persist_ok = (
        h_rt.size() == hstore.size()
        and set(h_rt.records) == set(hstore.records)
        and all(h_rt.records[k].children == hstore.records[k].children for k in hstore.records)
        and set(r_rt.global_stats) == set(rstore.global_stats)
    )
    return h_rt, r_rt, {
        "sources_verified": sources_ok,
        "pool_size": h_rt.size(),
        "distractors_injected": len(distractors),
        "build_ops": meter.spent(),
        "build_ms": round((perf_counter() - t0) * 1000.0, 2),
        "persistence_roundtrip_ok": persist_ok,
    }


def run_hierarchical_tournament() -> dict:
    """Experiment 1: Conditions A-F + Oracle failure autopsy across 3 seeds x 54 tasks x budgets 64, 256."""
    suite = list(credit_tasks())
    totals: dict[str, dict[str, dict]] = {}
    autopsy: dict[str, Counter] = {"64": Counter(), "256": Counter()}
    meta_by_seed = {}
    k_limit = 8

    for seed in (61, 62, 63):
        hstore, rstore, meta = _build_seed_stores(seed)
        meta_by_seed[str(seed)] = meta
        activator = GoalConditionedActivator(hstore, rstore)
        all_inter = [r.expr for r in hstore.intermediates("number")]
        rng = Random(seed + 500)
        gen_a = _generic_var_first(k_limit)
        gen_b = _improved_generic(k_limit)
        pts = Random(seed + 100).sample([(s, a) for s in range(-14, -6) for a in range(-6, 7)], 8)

        for label, fn in suite:
            labels = [fn(*p) for p in pts]
            demos = _demos_from_pts(pts, fn)
            for limit in (64, 256):
                budget = limit * 3000 // 64
                lkey = str(limit)

                # Build activation working sets per condition
                act_d = activator.activate(demos, ("s", "a"), limit=k_limit, mode="fixed")
                act_e = activator.activate(demos, ("s", "a"), limit=k_limit, mode="contextual")
                act_f = activator.activate(demos, ("s", "a"), limit=k_limit, mode="contextual_relational")
                rand_c = rng.sample(all_inter, min(k_limit, len(all_inter)))

                arms = {
                    "A_generic_var_first": (gen_a, 0),
                    "B_improved_generic": (gen_b, 0),
                    "C_hier_random": (rand_c, len(all_inter)),
                    "D_hier_fixed_rel": (act_d.selected, act_d.candidates_scanned),
                    "E_hier_contextual": (act_e.selected, act_e.candidates_scanned),
                    "F_hier_ctx_relational": (act_f.selected, act_f.candidates_scanned),
                }
                row_ok = {}
                for aname, (seeds_list, scanned) in arms.items():
                    expr, log = _search_with_seeds(seeds_list, pts, labels, limit, budget)
                    ok = expr is not None and all(value(expr, p, Work(100, 10000)) == fn(*p) for p in HELD)
                    row_ok[aname] = ok
                    slot = totals.setdefault(lkey, {}).setdefault(aname, {"ok": 0, "total": 0, "work": 0, "evals": 0, "ms": 0.0, "scanned": 0})
                    slot["ok"] += int(ok)
                    slot["total"] += 1
                    slot["work"] += log["work"]
                    slot["evals"] += log["evals"]
                    slot["ms"] += log["ms"]
                    slot["scanned"] += scanned

                # Oracle diagnostic: if F missed, could ANY single intermediate from hstore solve it?
                if not row_ok["F_hier_ctx_relational"]:
                    oracle_hit = False
                    # Test only non-distractor verified intermediates (small set <= 12) for fast diagnosis
                    cand_real = [r.expr for r in hstore.intermediates("number") if r.vars.issubset({"s", "a"}) and r.support_count >= 1][:16]
                    for single in cand_real:
                        oe, _ = _search_with_seeds([single], pts, labels, limit, budget)
                        if oe is not None and all(value(oe, p, Work(100, 10000)) == fn(*p) for p in HELD):
                            oracle_hit = True
                            break
                    if oracle_hit:
                        autopsy[lkey]["ranking_or_activation_miss"] += 1
                    elif limit == 64:
                        autopsy[lkey]["budget_or_availability_gap"] += 1
                    else:
                        autopsy[lkey]["representation_or_depth_gap"] += 1

    # Round ms floats cleanly
    for lkey in totals:
        for aname in totals[lkey]:
            totals[lkey][aname]["ms"] = round(totals[lkey][aname]["ms"], 2)
    return {
        "seed_meta": meta_by_seed,
        "results": totals,
        "failure_autopsy_on_F": {k: dict(v) for k, v in autopsy.items()},
    }


def run_scalability_benchmark() -> dict:
    """Experiment 2: Large-library scalability across N = 100, 1,000, 10,000, 100,000 valid structures."""
    scales = (100, 1000, 10000, 100000)
    out = {}
    # 4 target useful intermediates on vars (s, a) with ops MUL/ADD
    targets = [
        E("MUL", (A, A)),
        E("MUL", (A, E("MUL", (A, A)))),
        E("MUL", (S, S)),
        E("MUL", (S, E("MUL", (S, S)))),
    ]
    demos = _demos_from_pts([(-2, 3), (1, 2), (2, 4), (3, 1), (4, 5)], lambda s, a: s - a ** 3)
    target_keys = {t.pretty() for t in targets}

    for n in scales:
        hstore = HierarchicalStructureStore()
        rstore = ContextualRelevanceStore()
        ck = context_key(infer_observable_context(demos, ("s", "a")))
        t0 = perf_counter()
        # Insert real distinct algebraic structures across diverse variable signatures & ops
        for i in range(n - len(targets)):
            bucket = i % 20
            vname = f"x_{bucket}"
            op = ("ADD", "SUB", "MUL", "DIV")[i % 4]
            c1 = i + 10
            if bucket < 18:
                ex = E(op, (E("VAR", (vname,)), E("CONST", (c1,))))
            else:
                # 10% distractors actually share vars (s, a) so index must work harder!
                ex = E(op, (E("VAR", ("s" if i % 2 == 0 else "a",)), E("CONST", (c1,))))
            hstore.add_structure(ex, domain="number", is_intermediate=True)
        for t in targets:
            rec = hstore.add_structure(t, domain="number", is_intermediate=True)
            rstore.record_outcome(ck, rec.key, contributed=True, ops_saved=10, episode_id=f"tgt_{n}_{rec.key}")
        build_ms = round((perf_counter() - t0) * 1000.0, 2)

        activator = GoalConditionedActivator(hstore, rstore)
        # Warm indexed queries (median of 10)
        q_times = []
        last_res = None
        for _ in range(10):
            qt0 = perf_counter()
            last_res = activator.activate(
                demos, ("s", "a"), limit=8, mode="contextual",
                prefer_ops=("MUL",), scan_cap=256,
            )
            q_times.append((perf_counter() - qt0) * 1000.0)
        hits = len(set(last_res.selected_keys) & target_keys)
        recall = round(hits / len(targets), 3)
        precision = round(hits / max(1, len(last_res.selected_keys)), 3)

        # Linear scan baseline (measured at N <= 10,000)
        lin_ms = None
        if n <= 10000:
            lt0 = perf_counter()
            _ = [k for k, r in hstore.records.items() if r.vars.issubset({"s", "a"}) and "MUL" in r.ops]
            lin_ms = round((perf_counter() - lt0) * 1000.0, 4)

        out[str(n)] = {
            "total_structures": hstore.size(),
            "build_ms": build_ms,
            "query_median_ms": round(median(q_times), 4),
            "candidates_scanned": last_res.candidates_scanned,
            "scan_fraction": round(last_res.candidates_scanned / max(1, hstore.size()), 6),
            "recall": recall,
            "precision": precision,
            "linear_scan_ms": lin_ms,
        }
    return out


def run_longitudinal_compounding() -> dict:
    """Experiment 3: 3-wave sequential acquisition comparing Fresh vs Cumulative Hierarchical+Contextual."""
    waves = [
        # Wave 1: foundations
        [("w1_sq_s", lambda s, a: s * s), ("w1_cube_a", lambda s, a: a ** 3),
         ("w1_sq_a", lambda s, a: a * a), ("w1_prod", lambda s, a: s * a)],
        # Wave 2: compositions reusing Wave 1 intermediates
        [("w2_s_m_a3", lambda s, a: s - a ** 3), ("w2_a3_m_a", lambda s, a: a ** 3 - a),
         ("w2_s_t_a3", lambda s, a: s * (a ** 3)), ("w2_2a2", lambda s, a: 2 * a * a)],
        # Wave 3: harder compositions + unrelated distractor laws
        [("w3_s2_p_3", lambda s, a: s * s + 3), ("w3_a3_p_3", lambda s, a: a ** 3 + 3),
         ("w3_sa_p_3", lambda s, a: s * a + 3), ("w3_lin_dist", lambda s, a: 2 * s - a)],
    ]
    out = {}
    for arm in ("fresh", "cumulative_hier_ctx"):
        wave_rows = []
        tot_ok = tot_work = tot_evals = 0
        tot_ms = 0.0
        for seed in (61, 62, 63):
            pts = Random(seed + 200).sample([(s, a) for s in range(-10, -2) for a in range(-4, 5)], 8)
            hstore = HierarchicalStructureStore()
            rstore = ContextualRelevanceStore()
            activator = GoalConditionedActivator(hstore, rstore)
            for wi, wave in enumerate(waves):
                w_ok = w_work = w_evals = 0
                w_ms = 0.0
                for name, fn in wave:
                    labels = [fn(*p) for p in pts]
                    demos = _demos_from_pts(pts, fn)
                    if arm == "fresh" or hstore.size() == 0:
                        seeds_list = _generic_var_first(6)
                    else:
                        seeds_list = activator.activate(demos, ("s", "a"), limit=8, mode="contextual_relational").selected
                    expr, log = _search_with_seeds(seeds_list, pts, labels, 128, 6000)
                    ok = expr is not None and all(value(expr, p, Work(100, 10000)) == fn(*p) for p in HELD)
                    w_ok += int(ok)
                    w_work += log["work"]
                    w_evals += log["evals"]
                    w_ms += log["ms"]
                    if ok and arm == "cumulative_hier_ctx":
                        # Also retain verified root as reusable intermediate (e.g. a^3 -> s - a^3!)
                        hstore.add_structure(expr, domain="number", episode_id=f"{seed}_{name}", is_intermediate=True)
                        added = hstore.extract_verified_intermediates(expr, domain="number", episode_id=f"{seed}_{name}")
                        ck = context_key(infer_observable_context(demos, ("s", "a")))
                        for rec in added:
                            rstore.record_outcome(ck, rec.key, contributed=True, ops_saved=1, episode_id=f"{seed}_{name}")
                        rec_root = hstore.records.get(expr.pretty())
                        if rec_root is not None:
                            rstore.record_outcome(ck, rec_root.key, contributed=True, ops_saved=1, episode_id=f"{seed}_{name}_r")
                wave_rows.append({"seed": seed, "wave": wi, "ok": w_ok, "work": w_work, "evals": w_evals, "ms": round(w_ms, 2)})
                tot_ok += w_ok
                tot_work += w_work
                tot_evals += w_evals
                tot_ms += w_ms
        by_wave = {}
        for wi in (0, 1, 2):
            sub = [r for r in wave_rows if r["wave"] == wi]
            by_wave[str(wi)] = {
                "ok": f"{sum(r['ok'] for r in sub)}/{len(sub) * 4}",
                "work": sum(r["work"] for r in sub),
                "evals": sum(r["evals"] for r in sub),
                "ms": round(sum(r["ms"] for r in sub), 2),
            }
        out[arm] = {
            "total_ok": f"{tot_ok}/36",
            "total_work": tot_work,
            "total_evals": tot_evals,
            "total_ms": round(tot_ms, 2),
            "discoveries_per_1k_work": round(1000.0 * tot_ok / max(1, tot_work), 3),
            "by_wave": by_wave,
        }
    return out


def run_cross_domain_logic_check() -> dict:
    """Experiment 5: Verify `HierarchicalStructureStore` extracts & persists Boolean logic intermediates."""
    a, b = E("VAR", ("a",)), E("VAR", ("b",))
    xor_expr = E("AND", (E("OR", (a, b)), E("NOT", (E("AND", (a, b)),))))
    hstore = HierarchicalStructureStore()
    added = hstore.extract_verified_intermediates(xor_expr, domain="logic", episode_id="logic_xor_1")
    rt = HierarchicalStructureStore.from_dict(json.loads(json.dumps(hstore.to_dict())))
    keys = sorted(rt.records)
    return {
        "extracted_count": len(added),
        "keys": keys,
        "roundtrip_ok": rt.size() == hstore.size() and len(keys) >= 2,
    }


def main() -> None:
    report = {
        "cycle": 54,
        "hierarchical_tournament": run_hierarchical_tournament(),
        "scalability": run_scalability_benchmark(),
        "longitudinal_compounding": run_longitudinal_compounding(),
        "cross_domain_logic": run_cross_domain_logic_check(),
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle54.json").write_text(json.dumps(report, indent=2) + "\n")
    (docs / "concept_cycle54_scalability.json").write_text(json.dumps(report["scalability"], indent=2) + "\n")
    (docs / "concept_cycle54_compounding.json").write_text(json.dumps(report["longitudinal_compounding"], indent=2) + "\n")

    ht = report["hierarchical_tournament"]
    print("=== HIERARCHICAL TOURNAMENT (3 seeds x 54 = 162 tasks) ===")
    for lkey in ("64", "256"):
        print(f"  -- budget={lkey} --")
        for aname, s in ht["results"][lkey].items():
            print(f"    {aname:24s} | {s['ok']:3d}/{s['total']} | work={s['work']:6d} | evals={s['evals']:5d} | scan={s['scanned']:4d} | {s['ms']:6.1f} ms")
    print(f"  autopsy_on_F={ht['failure_autopsy_on_F']}")

    print("=== SCALABILITY (N = 100 .. 100,000 valid structures) ===")
    for n, s in report["scalability"].items():
        print(f"  N={n:6s} | scan={s['candidates_scanned']:3d} ({s['scan_fraction']*100:6.3f}%) | q={s['query_median_ms']:6.4f} ms | lin={s['linear_scan_ms']} ms | recall={s['recall']} | prec={s['precision']} | build={s['build_ms']} ms")

    print("=== LONGITUDINAL COMPOUNDING (3 seeds x 3 waves = 36 tasks) ===")
    for arm, s in report["longitudinal_compounding"].items():
        print(f"  {arm:22s} | {s['total_ok']} | work={s['total_work']:6d} | disc/1k={s['discoveries_per_1k_work']} | waves={s['by_wave']}")

    print(f"=== CROSS DOMAIN LOGIC === {report['cross_domain_logic']}")


if __name__ == "__main__":
    main()
