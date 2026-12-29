"""Quark Concept Cycle 60 — Unified Cognitive Architecture, Knowledge Integrity & End-to-End Lifecycle.

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle60
"""
from __future__ import annotations

from fractions import Fraction as F
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
from time import perf_counter

from concept.benchmarks.autoresearch_cycle59 import (
    _random_equivalence_graph,
    _random_non_transitive_graph,
    _random_transitive_graph,
)
from concept.ontology.registry import build_genesis_registry
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.relations import DependencyLedger, RelationalPropertyStore, eval_rel_expr
from concept.world.knowledge_engine import ExactQty, MultiDomainKnowledgeEngine, PrincipleInput, PrincipleSpec


def run_production_defects_and_perf() -> dict:
    """Verify 3 real production defect fixes + 4,000-token O(V+E) invalidation benchmarks."""
    # 1. Mutable derivation cache check
    reg = build_genesis_registry()
    res1 = reg.derive_for_concept("concept:basketball", {"prim:collision"})
    orig_len = len(res1)
    res1.clear()  # Attempt external mutation!
    res2 = reg.derive_for_concept("concept:basketball", {"prim:collision"})
    cache_immutable = (len(res2) == orig_len) and orig_len > 0

    # 2. Stale principles_by_output cleanup on replacement
    eng = MultiDomainKnowledgeEngine()
    eng.register_principle(PrincipleSpec(
        "p:test", "physics", "old_out", "m",
        (PrincipleInput("x", "m"),), kind="qualitative", qual_output_value=True,
    ))
    eng.register_principle(PrincipleSpec(
        "p:test", "physics", "new_out", "m",
        (PrincipleInput("x", "m"),), kind="qualitative", qual_output_value=True,
    ))
    stale_cleaned = ("p:test" not in eng.principles_by_output["old_out"]) and ("p:test" in eng.principles_by_output["new_out"])

    # 3. 4,000-token chain invalidation (O(V+E) reverse index!)
    lib_chain = CognitiveTokenLibrary()
    for i in range(4000):
        deps = (f"tok:c_{i - 1}",) if i > 0 else ("prim:base",)
        lib_chain.register(CognitiveToken(f"tok:c_{i}", E("VAR", ("x",)), ("x",), "bench", dependencies=deps))
    t0 = perf_counter()
    rm_chain = lib_chain.invalidate_dependency("prim:base")
    chain_ms = (perf_counter() - t0) * 1000.0

    # 4. 4,000-token fan-out invalidation (O(V+E) reverse index!)
    lib_fan = CognitiveTokenLibrary()
    for i in range(4000):
        lib_fan.register(CognitiveToken(f"tok:f_{i}", E("VAR", ("x",)), ("x",), "bench", dependencies=("prim:hub",)))
    t0 = perf_counter()
    rm_fan = lib_fan.invalidate_dependency("prim:hub")
    fan_ms = (perf_counter() - t0) * 1000.0

    return {
        "derivation_cache_immutable": cache_immutable,
        "stale_principle_index_cleaned": stale_cleaned,
        "chain_4000_removed": len(rm_chain),
        "chain_4000_ms": round(chain_ms, 2),
        "fanout_4000_removed": len(rm_fan),
        "fanout_4000_ms": round(fan_ms, 2),
    }


def _random_symmetric_graph(rng: Random, n_nodes: int = 6) -> tuple[set[str], set[tuple[str, str]]]:
    nodes = [f"v{i}" for i in range(n_nodes)]
    edges: set[tuple[str, str]] = set()
    for i in range(n_nodes):
        for j in range(i + 1, n_nodes):
            if rng.random() < 0.35:
                edges.add((nodes[i], nodes[j]))
                edges.add((nodes[j], nodes[i]))
    return set(nodes), edges


def run_end_to_end_lifecycle() -> dict:
    """Principal Cycle 60 Acceptance Experiment: Stages A -> H via ordinary `ConsolidatingLearner` + v32!"""
    rng = Random(60)
    lr = ConsolidatingLearner(incremental=True)
    lr.rel_store = RelationalPropertyStore()
    lr.dep_ledger = DependencyLedger()

    # Stage A: Autonomous synthesis of relational property `SUBSET(COMP(R, R), R)`
    g1_pos = [_random_transitive_graph(rng, 6) for _ in range(8)]
    g1_neg = [_random_non_transitive_graph(rng, 6) for _ in range(8)]
    props_a, exams_a = lr.rel_store.synthesize_and_add(g1_pos, g1_neg, rel_name="R", max_depth=1, episode_id="stage_a")
    trans_prop = next(p for p in props_a if p.expr.pretty() == "SUBSET(COMP(REL('R'), REL('R')), REL('R'))")
    pid = trans_prop.prop_id
    lr.dep_ledger.register(pid, "valid")

    # Stage B: Autonomous selection & recursive use on derived C = B o B^-1
    c_def = E("COMP", (E("REL", ("B",)), E("CONV", (E("REL", ("B",)),))))
    g2_pos = [_random_equivalence_graph(rng, 6) for _ in range(10)]
    g2_neg = [_random_non_transitive_graph(rng, 6) for _ in range(10)]
    matched_b, exams_b = lr.rel_store.select_for_derived(c_def, g2_pos, g2_neg, input_rel_name="B")
    stage_b_ok = any(p.prop_id == pid for p in matched_b)

    # Record ALL 5 dependency archetypes to test selective revision cleanly!
    lr.dep_ledger.record_logical_support([pid], "conc:logical_only")
    lr.dep_ledger.record_discovery(pid, "conc:discovered_only")
    lr.dep_ledger.register("prem:alt_ok", "valid")
    lr.dep_ledger.record_logical_support([pid], "conc:alt_justified")
    lr.dep_ledger.record_logical_support(["prem:alt_ok"], "conc:alt_justified")
    lr.dep_ledger.record_logical_support([pid], "conc:indep_verified")
    lr.dep_ledger.add_independent_evidence("conc:indep_verified", "ev:heldout_independent")
    lr.dep_ledger.register("conc:unrelated", "valid")

    # Promote an ordinary executable arithmetic token into the SAME ConsolidatingLearner!
    x = E("VAR", ("x",))
    arith_tid = lr.promote("sq_60", E("MUL", (x, x)), ("x",), [({"x": F(v)}, F(v * v)) for v in (2, 3, 5)])

    # Stage C: Persist complete learner state to schema v32 JSON
    raw_json = lr.serialize()
    ser_bytes = len(raw_json.encode("utf-8"))

    # Stage D: Restore in a genuinely FRESH Python subprocess!
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tf.write(raw_json)
        tf_path = tf.name
    try:
        code = (
            "import json\n"
            "from fractions import Fraction as F\n"
            "from concept.tokens.constructive_reasoner import ConsolidatingLearner\n"
            "from concept.tokens.anti_unify import ExprNode as E\n"
            "from concept.quantitative.engine import eval_math_expr\n"
            f"raw = open({tf_path!r}).read()\n"
            "rest = ConsolidatingLearner.restore(raw)\n"
            f"val = eval_math_expr(E('CALL', ({arith_tid!r}, F(6))), {{}}, rest.graph.lib)\n"
            "print(json.dumps({'props': len(rest.rel_store.properties), 'ledger': len(rest.dep_ledger.items), 'arith_6': str(val)}))\n"
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
        sub_out = json.loads(proc.stdout.strip())
    finally:
        Path(tf_path).unlink(missing_ok=True)
    stage_d_ok = (sub_out["props"] >= 1 and sub_out["ledger"] >= 5 and sub_out["arith_6"] == "36")

    # Stage E: Restore locally and verify independent transfer on unseen equivalence graphs
    rest = ConsolidatingLearner.restore(raw_json)
    g_unseen_pos = [_random_equivalence_graph(Random(777), 7) for _ in range(12)]
    g_unseen_neg = [_random_non_transitive_graph(Random(778), 7) for _ in range(12)]
    matched_e, exams_e = rest.rel_store.select_for_derived(c_def, g_unseen_pos, g_unseen_neg, input_rel_name="B")
    stage_e_ok = any(p.prop_id == pid for p in matched_e)

    # Stage F & G: Contradictory evidence refutes `pid` -> selective revision!
    rest.rel_store.record_counterexample(pid, episode_id="contra_60")
    rev_report = rest.dep_ledger.revise_on_contradiction(pid)
    stage_fg_ok = (
        rest.rel_store.properties[pid].status == "refuted"
        and rev_report["invalidated"] == ["conc:logical_only"]
        and rev_report["preserved_discovery_only"] == ["conc:discovered_only"]
        and rev_report["preserved_alt_justification"] == ["conc:alt_justified"]
        and rev_report["preserved_independent_evidence"] == ["conc:indep_verified"]
        and "conc:unrelated" in rev_report["unaffected"]
    )

    # Stage H: Continue acquiring a NEW relational property (symmetry!) AFTER revision!
    sym_pos = [_random_symmetric_graph(rng, 6) for _ in range(8)]
    sym_neg = [_random_non_transitive_graph(rng, 6) for _ in range(8)]
    new_props, exams_h = rest.rel_store.synthesize_and_add(sym_pos, sym_neg, rel_name="R", max_depth=1, episode_id="stage_h")
    stage_h_ok = any(p.expr.pretty() == "SUBSET(CONV(REL('R')), REL('R'))" for p in new_props)

    return {
        "stage_a_synthesized": trans_prop.expr.pretty(),
        "stage_a_exams": exams_a,
        "stage_b_recursive_selected": stage_b_ok,
        "stage_b_exams": exams_b,
        "stage_c_v32_bytes": ser_bytes,
        "stage_d_fresh_process_restore": sub_out,
        "stage_d_ok": stage_d_ok,
        "stage_e_unseen_transfer_ok": stage_e_ok,
        "stage_e_exams": exams_e,
        "stage_fg_revision_report": rev_report,
        "stage_fg_ok": stage_fg_ok,
        "stage_h_continued_learning_ok": stage_h_ok,
        "stage_h_exams": exams_h,
        "all_stages_passed": stage_b_ok and stage_d_ok and stage_e_ok and stage_fg_ok and stage_h_ok,
    }


def main() -> None:
    report = {
        "cycle": 60,
        "astra_external_patch_present": False,
        "production_defects_and_perf": run_production_defects_and_perf(),
        "end_to_end_lifecycle": run_end_to_end_lifecycle(),
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle60.json").write_text(json.dumps(report, indent=2) + "\n")

    pd = report["production_defects_and_perf"]
    print("=== 1. PRODUCTION DEFECTS & O(V+E) INVALIDATION ===")
    print(f"  cache_immutable={pd['derivation_cache_immutable']} | stale_principle_cleaned={pd['stale_principle_index_cleaned']}")
    print(f"  chain_4000={pd['chain_4000_removed']} ({pd['chain_4000_ms']} ms) | fanout_4000={pd['fanout_4000_removed']} ({pd['fanout_4000_ms']} ms)")

    el = report["end_to_end_lifecycle"]
    print("=== 2. END-TO-END RECURSIVE LIFECYCLE (STAGES A -> H) ===")
    print(f"  A={el['stage_a_synthesized']} ({el['stage_a_exams']} ex) | B={el['stage_b_recursive_selected']} ({el['stage_b_exams']} ex) | C={el['stage_c_v32_bytes']} B")
    print(f"  D(subprocess)={el['stage_d_ok']} {el['stage_d_fresh_process_restore']} | E(transfer)={el['stage_e_unseen_transfer_ok']} | FG(revision)={el['stage_fg_ok']} | H(continue)={el['stage_h_continued_learning_ok']}")
    print(f"  revision={el['stage_fg_revision_report']}")


if __name__ == "__main__":
    main()
