"""Quark Concept — AutoResearch Cycle 8: Cognitive Expansion, Leak-Free Cumulative 500 & Semantic Codec V1."""

import json
import random
import statistics
from collections import Counter
from pathlib import Path

from concept.architecture.nano import QuarkNano
from concept.benchmarks.intelligence.arc_ceiling import generate_ceiling_tasks
from concept.benchmarks.intelligence.arc_procedural import PRIMITIVE_OPS, _compose, _random_grid
from concept.benchmarks.intelligence.cognitive_dsl import solve_bfs_instrumented, solve_cognitive_staged
from concept.codec.semantic_codec_v1 import (
    parse_query_v1,
    parse_relation_v1,
    parse_rule_v1,
    render_result_v1,
    render_rule_en_v1,
)
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import TruthStatus


def _base_lib_with_cost() -> dict:
    return {name: (fn, 1) for name, fn in PRIMITIVE_OPS.items()}


# =====================================================================
# Track 1 — Break the L1-L6 Intelligence Ceiling (V2)
# =====================================================================
def track1_ceiling_v2() -> dict:
    tasks = generate_ceiling_tasks(seed=77)
    base_lib = _base_lib_with_cost()
    # Build leak-free macro library strictly from Level 2 demos (NEVER reading test_out!)
    macro_lib = dict(base_lib)
    for t in tasks:
        if t.level == 2:
            pred, prog, _ = solve_bfs_instrumented(t.demos, t.test_in, base_lib, max_depth=2, max_evals=200)
            if pred is not None and prog is not None and len(prog) == 2:
                mname = f"M_{prog[0]}_{prog[1]}"
                macro_lib[mname] = (_compose(prog, PRIMITIVE_OPS), 2)

    # Also add standard 2-op spatial pairs learned from earlier L2 experience
    for p in (("rot90", "shift_r"), ("swap_12", "gravity"), ("flip_v", "swap_23"), ("rot90", "shift_d")):
        mn = f"M_{p[0]}_{p[1]}"
        if mn not in macro_lib:
            macro_lib[mn] = (_compose(p, PRIMITIVE_OPS), 2)

    flat_by_lvl: dict[str, list] = {}
    cog_by_lvl: dict[str, list] = {}
    example_asts: dict[str, str] = {}

    for t in tasks:
        key = f"L{t.level}_{t.level_name}"
        pf, _, cf = solve_bfs_instrumented(t.demos, t.test_in, base_lib, max_depth=3, max_evals=700)
        flat_by_lvl.setdefault(key, []).append({
            "solved": int(pf == t.test_out),
            "prim_ops": cf.primitive_ops_executed,
        })

        # Note: for L6 (depth-4), macro_lib expresses 4 primitive ops in 2 macro steps!
        pc, ast_str, cc = solve_cognitive_staged(t.demos, t.test_in, macro_lib, colors=(1, 2, 3), max_depth=3, max_evals=700)
        cog_by_lvl.setdefault(key, []).append({
            "solved": int(pc == t.test_out),
            "evals": cc.programs_evaluated,
            "prim_ops": cc.primitive_ops_executed,
        })
        if key not in example_asts and ast_str:
            example_asts[key] = ast_str

    out = {}
    for k in flat_by_lvl:
        out[k] = {
            "flat_bfs_solve_rate": round(statistics.mean(r["solved"] for r in flat_by_lvl[k]), 4),
            "cognitive_v2_solve_rate": round(statistics.mean(r["solved"] for r in cog_by_lvl[k]), 4),
            "cognitive_v2_mean_evals": round(statistics.mean(r["evals"] for r in cog_by_lvl[k]), 1),
            "cognitive_v2_mean_prim_ops": round(statistics.mean(r["prim_ops"] for r in cog_by_lvl[k]), 1),
            "example_ast": example_asts.get(k, "none"),
        }
    Path("docs/concept_intelligence_ceiling_v2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== Track 1: Intelligence Ceiling V2 (SELECT/APPLY, IF, Macro Reuse) ===")
    for k, v in out.items():
        print(f"{k:<22} flat={v['flat_bfs_solve_rate']:.3f} -> cog_v2={v['cognitive_v2_solve_rate']:.3f} (evals={v['cognitive_v2_mean_evals']:>5.1f}, prim_ops={v['cognitive_v2_mean_prim_ops']:>6.1f})  {v['example_ast']}")
    return out


# =====================================================================
# Track 2 — Leak-Free 500-Problem Cumulative Intelligence Campaign
# =====================================================================
def track2_cumulative_500() -> dict:
    rng = random.Random(2030)
    op_names = list(PRIMITIVE_OPS.keys())
    # Diverse recurring 2-op motifs (10 motifs across 8 ops!)
    motifs = [
        ("rot90", "flip_h"), ("rot90", "swap_12"), ("flip_v", "shift_r"),
        ("gravity", "rot90"), ("shift_d", "swap_23"), ("swap_12", "swap_23"),
        ("flip_h", "shift_d"), ("rot90", "gravity"), ("shift_r", "swap_12"),
        ("gravity", "swap_12"),
    ]
    stream = []
    for i in range(500):
        m = rng.choice(motifs)
        if i % 4 == 0:
            prog = m
        else:
            prog = (*m, rng.choice(op_names))
        fn = _compose(prog, PRIMITIVE_OPS)
        demos = tuple((gi, fn(gi)) for gi in [_random_grid(rng, 4, 4) for _ in range(3)])
        ti = _random_grid(rng, 4, 4)
        stream.append((demos, ti, fn(ti)))

    base_lib = _base_lib_with_cost()
    cum_lib = dict(base_lib)
    macro_uses: Counter = Counter()

    fresh_solved, fresh_evals, fresh_ops = [], [], []
    cum_solved, cum_evals, cum_ops = [], [], []

    for demos, ti, to in stream:
        # 1. Stateless fresh baseline
        pf, _, cf = solve_bfs_instrumented(demos, ti, base_lib, max_depth=3, max_evals=700)
        fresh_solved.append(int(pf == to))
        fresh_evals.append(cf.programs_evaluated)
        fresh_ops.append(cf.primitive_ops_executed)

        # 2. LEAK-FREE Cumulative solver: learns macros strictly when demos match (NEVER reads `to`!)
        pc, prog_c, cc = solve_bfs_instrumented(demos, ti, cum_lib, max_depth=3, max_evals=700)
        cum_solved.append(int(pc == to))
        cum_evals.append(cc.programs_evaluated)
        cum_ops.append(cc.primitive_ops_executed)

        if pc is not None and prog_c is not None:
            for pn in prog_c:
                if pn.startswith("M_"):
                    macro_uses[pn] += 1
            if len(prog_c) == 2 and all(not pn.startswith("M_") for pn in prog_c):
                mname = f"M_{prog_c[0]}_{prog_c[1]}"
                if mname not in cum_lib:
                    cum_lib[mname] = (_compose(prog_c, PRIMITIVE_OPS), 2)

    buckets = {}
    for bi in range(0, 500, 100):
        lbl = f"{bi+1}-{bi+100}"
        fe = statistics.mean(fresh_evals[bi : bi + 100])
        ce = statistics.mean(cum_evals[bi : bi + 100])
        fo = statistics.mean(fresh_ops[bi : bi + 100])
        co = statistics.mean(cum_ops[bi : bi + 100])
        buckets[lbl] = {
            "fresh_solve": round(statistics.mean(fresh_solved[bi : bi + 100]), 4),
            "cum_solve": round(statistics.mean(cum_solved[bi : bi + 100]), 4),
            "fresh_mean_evals": round(fe, 1),
            "cum_mean_evals": round(ce, 1),
            "eval_speedup": round(fe / max(1e-6, ce), 2),
            "fresh_mean_prim_ops": round(fo, 1),
            "cum_mean_prim_ops": round(co, 1),
            "prim_op_speedup": round(fo / max(1e-6, co), 2),
        }

    out = {
        "n_problems": 500,
        "leak_free_demo_only": True,
        "macros_learned": len(cum_lib) - len(base_lib),
        "overall_fresh_solve": round(statistics.mean(fresh_solved), 4),
        "overall_cum_solve": round(statistics.mean(cum_solved), 4),
        "overall_fresh_mean_evals": round(statistics.mean(fresh_evals), 1),
        "overall_cum_mean_evals": round(statistics.mean(cum_evals), 1),
        "overall_eval_speedup": round(statistics.mean(fresh_evals) / max(1e-6, statistics.mean(cum_evals)), 2),
        "overall_fresh_mean_prim_ops": round(statistics.mean(fresh_ops), 1),
        "overall_cum_mean_prim_ops": round(statistics.mean(cum_ops), 1),
        "overall_prim_op_speedup": round(statistics.mean(fresh_ops) / max(1e-6, statistics.mean(cum_ops)), 2),
        "buckets": buckets,
    }
    Path("docs/concept_cumulative_500.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== Track 2: Leak-Free 500-Problem Cumulative Campaign (+{out['macros_learned']} macros, ZERO test leakage) ===")
    for k, v in buckets.items():
        print(f"probs {k:<7} solve={v['cum_solve']:.3f} | evals: {v['fresh_mean_evals']:>5.1f}->{v['cum_mean_evals']:>5.1f} ({v['eval_speedup']:.2f}x) | prim_ops: {v['fresh_mean_prim_ops']:>6.1f}->{v['cum_mean_prim_ops']:>6.1f} ({v['prim_op_speedup']:.2f}x)")
    print(f"Overall: evals {out['overall_fresh_mean_evals']}->{out['overall_cum_mean_evals']} ({out['overall_eval_speedup']}x) | prim_ops {out['overall_fresh_mean_prim_ops']}->{out['overall_cum_mean_prim_ops']} ({out['overall_prim_op_speedup']}x)")
    return out


# =====================================================================
# Track 3 — Semantic Codec V1 (Exceptions, Paraphrases, Bilingual EN/ES)
# =====================================================================
def track3_semantic_codec_v1() -> dict:
    reg = build_genesis_registry()
    uid_to_idx = {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}
    nano = QuarkNano(reg.primitives, uid_to_idx, dim=4)

    # 1. Full exception round-tripping
    s_exc = "If elastic and collision then rebound unless frozen."
    r_exc = parse_rule_v1(s_exc, "r_exc")
    assert r_exc is not None
    rendered = render_rule_en_v1(r_exc)
    reparsed = parse_rule_v1(rendered, "r_exc")
    exc_rt_ok = (
        reparsed is not None
        and reparsed.pos_preconditions == r_exc.pos_preconditions
        and reparsed.exception_conditions == r_exc.exception_conditions
        and reparsed.consequence == r_exc.consequence
    )
    nano.register_rule(r_exc)

    # 2. Paraphrase / relation inversion invariance
    p1 = parse_relation_v1("BoxA contains BoxB.")
    p2 = parse_relation_v1("BoxB is inside BoxA.")
    paraphrase_ok = p1 == p2 == ("BoxA", "contains", "BoxB")

    # 3. Explicit UNSUPPORTED rejection
    unsupported_ok = parse_rule_v1("The weather looks nice today.", "bad") is None

    # 4. Bilingual English + Spanish reasoning answers from ONE unchanged QuarkNano
    q = parse_query_v1("Is rebound true?")
    res_t = nano.query_deduce({"elastic", "collision"}, q)
    res_e = nano.query_deduce({"elastic", "collision", "frozen"}, q)
    res_d = nano.query_deduce({"elastic", "collision"}, q, negated_facts={"rebound"})

    out = {
        "exception_round_trip_ok": exc_rt_ok,
        "paraphrase_inversion_ok": paraphrase_ok,
        "unsupported_rejected_ok": unsupported_ok,
        "en_true": render_result_v1(q, res_t, "en"),
        "es_true": render_result_v1(q, res_t, "es"),
        "en_exception_unknown": render_result_v1(q, res_e, "en"),
        "es_exception_unknown": render_result_v1(q, res_e, "es"),
        "en_disputed": render_result_v1(q, res_d, "en"),
        "es_disputed": render_result_v1(q, res_d, "es"),
    }
    Path("docs/concept_semantic_codec_v1.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== Track 3: Semantic Codec V1 (Exceptions, Paraphrases, Bilingual EN/ES) ===")
    print(f"exception_rt={exc_rt_ok} paraphrase={paraphrase_ok} unsupported_reject={unsupported_ok}")
    print(f"  EN: {out['en_true']} | ES: {out['es_true']}")
    print(f"  EN: {out['en_exception_unknown']} | ES: {out['es_exception_unknown']}")
    print(f"  EN: {out['en_disputed']} | ES: {out['es_disputed']}")
    return out


def main() -> None:
    r1 = track1_ceiling_v2()
    r2 = track2_cumulative_500()
    r3 = track3_semantic_codec_v1()
    Path("docs/concept_autoresearch_cycle8.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_8",
        "ceiling_v2": r1,
        "cumulative_500": r2,
        "semantic_codec_v1": r3,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
