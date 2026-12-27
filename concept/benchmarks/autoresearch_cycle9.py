"""Quark Concept — AutoResearch Cycle 9: Selective Intelligence, 10K-Op Scaling, Knowledge Banks & Codec V2."""

import json
import os
import platform
import random
import resource
import statistics
import time
from pathlib import Path

import torch

from concept.architecture.nano import PersistentRule, QuarkNano
from concept.benchmarks.intelligence.arc_ceiling import generate_ceiling_tasks
from concept.benchmarks.intelligence.arc_procedural import PRIMITIVE_OPS, _compose, _random_grid
from concept.benchmarks.intelligence.cognitive_dsl import apply_masked, if_color_present, solve_bfs_instrumented
from concept.benchmarks.intelligence.selective_library import (
    OperatorDescriptor,
    SelectiveOperatorLibrary,
    build_base_descriptors,
    extract_problem_signature,
)
from concept.codec.semantic_codec_v2 import parse_rule_bilingual, render_result_bilingual
from concept.ontology.registry import build_genesis_registry
from concept.ontology.schema import TruthStatus


# =====================================================================
# 1. P0 — Reproduce Cycle 8 L3 Regression & Restore with Selective Activation
# =====================================================================
def exp1_restore_l3_regression() -> dict:
    tasks = generate_ceiling_tasks(seed=77)
    base_descs = build_base_descriptors()

    # Build the exact Cycle 8 bloated macro library (16 ops total: 8 prims + 8 macros)
    lib_bloated = SelectiveOperatorLibrary(base_descs)
    extra_pairs = [
        ("rot90", "flip_h"), ("flip_v", "swap_23"), ("gravity", "rot90"), ("shift_d", "swap_12"),
        ("rot90", "shift_r"), ("swap_12", "gravity"), ("rot90", "shift_d"), ("flip_h", "swap_12"),
    ]
    for a, b in extra_pairs:
        lib_bloated.add(OperatorDescriptor(
            op_id=f"macro:{a}_{b}",
            name=f"M_{a}_{b}",
            changes_colors=("swap" in a or "swap" in b),
            changes_geometry=True,
            is_primitive=False,
            expanded_depth=2,
            fn=_compose((a, b), PRIMITIVE_OPS),
        ))

    # Flat bloated library dict (reproducing Cycle 8 regression!)
    flat_dict = {op.name: (op.fn, op.expanded_depth) for op in lib_bloated.ops.values()}

    out = {}
    for lvl_name in ("L1", "L2", "L3", "L6"):
        lvl_num = int(lvl_name[1])
        ltasks = [t for t in tasks if t.level == lvl_num]
        flat_ok, sel_ok, sel_active, sel_stages = [], [], [], []
        for t in ltasks:
            pf, _, _ = solve_bfs_instrumented(t.demos, t.test_in, flat_dict, max_depth=3, max_evals=700)
            flat_ok.append(int(pf == t.test_out))
            ps, _, _, meta = lib_bloated.solve_adaptive(t.demos, t.test_in, max_depth=3, max_evals=700)
            sel_ok.append(int(ps == t.test_out))
            sel_active.append(meta["active_ops"])
            sel_stages.append(meta["stage_used"])
        out[lvl_name] = {
            "flat_bloated_16ops_solve": round(statistics.mean(flat_ok), 4),
            "selective_adaptive_solve": round(statistics.mean(sel_ok), 4),
            "mean_active_ops": round(statistics.mean(sel_active), 1),
            "stored_ops": len(lib_bloated.ops),
            "stages_used": sel_stages,
        }
    Path("docs/concept_adaptive_activation.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== 1. P0 Cycle 8 L3 Regression Restoration (16 stored ops) ===")
    for k, v in out.items():
        print(f"{k:<4} flat_bloated={v['flat_bloated_16ops_solve']:.3f} -> selective={v['selective_adaptive_solve']:.3f} (active={v['mean_active_ops']}/{v['stored_ops']} stages={v['stages_used']})")
    return out


# =====================================================================
# 2. P1 — Operator Library Scaling (8 -> 32 -> 128 -> 512 -> 2,048 -> 10,000)
# =====================================================================
def exp2_knowledge_scaling() -> dict:
    rng = random.Random(42)
    base_descs = build_base_descriptors()
    # Fixed L2 target task: rot90 -> swap_12
    fn_tgt = _compose(("rot90", "swap_12"), PRIMITIVE_OPS)
    demos = tuple((gi, fn_tgt(gi)) for gi in [_random_grid(rng, 4, 4) for _ in range(3)])
    ti = _random_grid(rng, 4, 4)
    to = fn_tgt(ti)

    out = {}
    for target_size in (8, 32, 128, 512, 2048, 10000):
        lib = SelectiveOperatorLibrary(base_descs)
        for j in range(target_size - len(base_descs)):
            cc = j % 2 == 0
            cg = j % 3 != 0
            lib.add(OperatorDescriptor(
                op_id=f"dist:{j}",
                name=f"D_{j}",
                changes_colors=cc,
                changes_geometry=cg,
                is_primitive=False,
                expanded_depth=2,
                fn=lambda g: g,
            ))

        # Warmup
        ps, _, _, meta = lib.solve_adaptive(demos, ti, max_depth=3, max_evals=700)
        assert ps == to
        times_ms = []
        for _ in range(10):
            t0 = time.perf_counter()
            lib.solve_adaptive(demos, ti, max_depth=3, max_evals=700)
            times_ms.append((time.perf_counter() - t0) * 1000.0)
        out[f"O{target_size}"] = {
            "stored_ops": target_size,
            "active_ops": meta["active_ops"],
            "solve_ok": ps == to,
            "median_ms": round(statistics.median(times_ms), 3),
            "p95_ms": round(sorted(times_ms)[-1], 3),
        }
    Path("docs/concept_knowledge_scaling.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== 2. P1 Operator Library Scaling (8 -> 10,000 Stored Operators) ===")
    for k, v in out.items():
        print(f"{k:<7} stored={v['stored_ops']:>6,} active={v['active_ops']:>2} solve={v['solve_ok']} median={v['median_ms']:.3f}ms")
    return out


# =====================================================================
# 3. P2 — Modular Knowledge Banks Genesis (Selective Loading)
# =====================================================================
def exp3_knowledge_banks() -> dict:
    banks = {
        "spatial": [PersistentRule("sp1", "nested", frozenset({"inside_a", "inside_b"}), consequence="transitively_inside")],
        "material": [PersistentRule("ma1", "bounce", frozenset({"mat.elastic", "state.collision"}), exception_conditions=frozenset({"state.frozen"}), consequence="motion.rebound")],
        "logic": [PersistentRule("lg1", "chain", frozenset({"transitively_inside", "motion.rebound"}), consequence="safe_rebound")],
    }
    reg = build_genesis_registry()
    uid_to_idx = {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}

    # Monolithic: load all 3 banks
    mono = QuarkNano(reg.primitives, uid_to_idx, dim=4)
    for b in banks.values():
        for r in b:
            mono.register_rule(r)
    rm = mono.query_deduce({"mat.elastic", "state.collision"}, "motion.rebound")

    # Selective: load ONLY the relevant `material` bank (1/3 banks!)
    sel = QuarkNano(reg.primitives, uid_to_idx, dim=4)
    for r in banks["material"]:
        sel.register_rule(r)
    rs = sel.query_deduce({"mat.elastic", "state.collision"}, "motion.rebound")

    out = {
        "total_banks": len(banks),
        "banks_loaded_selective": 1,
        "monolithic_status": rm.status.value,
        "selective_status": rs.status.value,
        "exact_match": rm.status == rs.status == TruthStatus.TRUE,
        "selective_rules_loaded": len(sel.rules),
        "monolithic_rules_loaded": len(mono.rules),
    }
    Path("docs/concept_knowledge_bank_genesis.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== 3. Modular Knowledge Banks Genesis: {out['banks_loaded_selective']}/{out['total_banks']} banks loaded, match={out['exact_match']} ===")
    return out


# =====================================================================
# 4. Parallel — Semantic Codec V2 (Canonical IDs, EN/ES Equivalence)
# =====================================================================
def exp4_semantic_codec_v2() -> dict:
    r_en, st_en = parse_rule_bilingual("If elastic and collision then rebound unless frozen.", "r1", lang="en")
    r_es, st_es = parse_rule_bilingual("Si elástico y colisión entonces rebote a menos que congelado.", "r1", lang="es")
    assert r_en is not None and r_es is not None
    equiv = (
        r_en.pos_preconditions == r_es.pos_preconditions
        and r_en.neg_preconditions == r_es.neg_preconditions
        and r_en.exception_conditions == r_es.exception_conditions
        and r_en.consequence == r_es.consequence
    )

    # Rejection checks
    _, st_disj = parse_rule_bilingual("If elastic or rigid then rebound.", "bad1", lang="en")
    _, st_unk = parse_rule_bilingual("If quantum and plasma then rebound.", "bad2", lang="en")

    reg = build_genesis_registry()
    uid_to_idx = {p.uid: i for i, p in enumerate(reg.primitives.all_primitives())}
    nano = QuarkNano(reg.primitives, uid_to_idx, dim=4)
    nano.register_rule(r_es)  # taught in SPANISH!
    res = nano.query_deduce({"mat.elastic", "state.collision"}, "motion.rebound")
    en_out = render_result_bilingual("motion.rebound", res, "en")
    es_out = render_result_bilingual("motion.rebound", res, "es")

    out = {
        "en_parse_status": st_en,
        "es_parse_status": st_es,
        "en_es_canonical_equiv": equiv,
        "disjunction_rejected_status": st_disj,
        "unknown_vocab_rejected_status": st_unk,
        "taught_in_es_answered_en": en_out,
        "taught_in_es_answered_es": es_out,
        "es_has_no_untranslated_en_id": ("motion.rebound" not in es_out and "rebound" not in es_out and "rebote" in es_out),
    }
    Path("docs/concept_semantic_codec_v2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== 4. Semantic Codec V2 (Canonical EN <-> ES Equivalence, Zero LLM) ===")
    print(f"EN==ES canonical={equiv} | disj_reject={st_disj} | unk_reject={st_unk}")
    print(f"  Taught in ES -> EN: {en_out}")
    print(f"  Taught in ES -> ES: {es_out}")
    return out


# =====================================================================
# 5. P4 — MacBook Hardware & Efficiency Profile
# =====================================================================
def exp5_macbook_profile() -> dict:
    rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # On macOS ru_maxrss is in bytes; on Linux it's in KiB
    rss_mb = rss_kb / (1024 * 1024) if platform.system() == "Darwin" else rss_kb / 1024
    out = {
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "mps_available_in_this_env": bool(torch.backends.mps.is_available()),
        "peak_rss_mb": round(rss_mb, 1),
    }
    Path("docs/concept_macbook_profile.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\n=== 5. MacBook Hardware Profile: {out['machine']} ({out['cpu_count']} cores) | RSS={out['peak_rss_mb']} MB ===")
    return out


def main() -> None:
    r1 = exp1_restore_l3_regression()
    r2 = exp2_knowledge_scaling()
    r3 = exp3_knowledge_banks()
    r4 = exp4_semantic_codec_v2()
    r5 = exp5_macbook_profile()
    Path("docs/concept_autoresearch_cycle9.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_9",
        "restore_l3_regression": r1,
        "knowledge_scaling": r2,
        "knowledge_banks": r3,
        "semantic_codec_v2": r4,
        "macbook_profile": r5,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
