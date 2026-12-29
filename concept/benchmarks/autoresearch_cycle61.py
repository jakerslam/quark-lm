"""Quark Concept Cycle 61 — Autonomous Cognitive Integration, Subtraction & Sparse Execution Audit.

Pure Python integration (plus read-only PyTorch comparison for existing `sparse_exec.py` vs `contextual_graph.py`).
Run: python3 -m concept.benchmarks.autoresearch_cycle61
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
    _random_non_transitive_graph,
    _random_transitive_graph,
)
from concept.benchmarks.relational_controls import distinct, transfer
from concept.benchmarks.autoresearch_cycle60 import _random_symmetric_graph
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.relations import DependencyLedger, RelationalPropertyStore, rel_tokens_in_lib


def run_autonomous_lifecycle_stages_1_to_8() -> dict:
    """Stages 1 -> 8 coordinated through ordinary `ConsolidatingLearner.resolve(req)` ONLY."""
    rng = Random(61)
    learner = ConsolidatingLearner(incremental=True)

    # Stage 1: Initial learning (no property name, no token ID, no detector supplied!)
    t0 = perf_counter()
    seen = set()
    g1_pos = distinct(lambda: _random_transitive_graph(rng, 6), 8, seen=seen)
    g1_neg = distinct(lambda: _random_non_transitive_graph(rng, 6), 8, seen=seen)
    r1 = learner.resolve({"pos_graphs": g1_pos, "neg_graphs": g1_neg, "episode_id": "s1"})
    stage1_ms = (perf_counter() - t0) * 1000.0
    trans_tid = r1.get("token_id")

    # Stage 2: Unfamiliar arithmetic requirement through the EXACT SAME resolve() entry point!
    demos_sq = [({"x": F(v)}, F(v * v)) for v in (2, 3, 5)]
    held_sq = [({"x": F(v)}, F(v * v)) for v in (4, 7)]
    r2 = learner.resolve({"demos": demos_sq, "names": ("x",), "held": held_sq, "domain": "number", "identity": "sq_61"})

    # Stage 3: Recursive reuse on derived C = B o B^-1 (NO ancestor token ID passed!)
    c_def = E("COMP", (E("REL", ("B",)), E("CONV", (E("REL", ("B",)),))))
    g3_pos, g3_neg = transfer(rng, 6, 10, seen)
    r3 = learner.resolve({
        "pos_graphs": g3_pos, "neg_graphs": g3_neg,
        "target_rel_expr": c_def, "input_rel_name": "B",
        "claim_id": "claim:equiv_trans",
    })

    # A selector that accepts every token must fail on swapped labels.
    # Probe a clone, with new synthesis disabled, to leave training state unchanged.
    contrast = ConsolidatingLearner.restore(learner.serialize()).resolve({
        "pos_graphs": g3_neg, "neg_graphs": g3_pos, "target_rel_expr": c_def,
        "input_rel_name": "B", "max_depth": 0,
    })

    # Stage 4: Ordinary v32 persistence (NO separate authoritative `rel_store`!)
    raw_json = learner.serialize()
    parsed = json.loads(raw_json)
    has_rel_store_key = "rel_store" in parsed.get("s", [])
    ser_bytes = len(raw_json.encode("utf-8"))

    # Stage 5: Fresh-process subprocess restoration + unseen 7-node transfer via resolve()!
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tf.write(raw_json)
        tf_path = tf.name
    try:
        code = (
            "import json\n"
            "from fractions import Fraction as F\n"
            "from random import Random\n"
            "from concept.tokens.constructive_reasoner import ConsolidatingLearner\n"
            "from concept.tokens.anti_unify import ExprNode as E\n"
            "from concept.benchmarks.relational_controls import transfer\n"
            "from concept.quantitative.engine import eval_math_expr\n"
            f"raw = open({tf_path!r}).read()\n"
            "rest = ConsolidatingLearner.restore(raw)\n"
            "c_def = E('COMP', (E('REL', ('B',)), E('CONV', (E('REL', ('B',)),))))\n"
            "g_pos, g_neg = transfer(Random(801), 7, 10)\n"
            "from concept.tokens.relations import eval_rel_expr, subst_rel\n"
            f"tok = rest.graph.lib.tokens[{trans_tid!r}]\n"
            "inst = subst_rel(tok.template, tok.param_names[0], c_def)\n"
            "correct = sum(eval_rel_expr(inst, {'B': es}, ns) == label for label, group in [(True,g_pos),(False,g_neg)] for ns,es in group)\n"
            "ans = rest.resolve({'pos_graphs': g_pos, 'neg_graphs': g_neg, 'target_rel_expr': c_def, 'input_rel_name': 'B'})\n"
            f"arith_tid = {r2['token_id']!r}\n"
            "val = str(eval_math_expr(E('CALL', (arith_tid, F(6))), {}, rest.graph.lib))\n"
            "print(json.dumps({'correct_before_selection': correct, 'resolve_status': ans['status'], 'exams': ans['exams'], 'token_id': ans.get('token_id'), 'arith_6': val, 'rel_store_is_none': rest.rel_store is None}))\n"
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
        r5 = json.loads(proc.stdout.strip())
    finally:
        Path(tf_path).unlink(missing_ok=True)

    # Stage 6: Contradictory evidence via resolve() (NO target token ID, NO invalidation list!)
    rest = ConsolidatingLearner.restore(raw_json)
    contra_rng = Random(909)
    contra_graphs = distinct(lambda: _random_non_transitive_graph(contra_rng, 6), 4, seen=seen)
    r6 = rest.resolve({"counterexample_graphs": contra_graphs, "input_rel_name": "R"})

    # Stage 7: Continued learning AFTER revision (must NOT reuse refuted token!)
    sym_rng = Random(910)
    sym_pos = distinct(lambda: _random_symmetric_graph(sym_rng, 6), 8, seen=seen)
    sym_neg = distinct(lambda: _random_non_transitive_graph(sym_rng, 6), 8,
                       lambda es: any((j,i) not in es for i,j in es), seen)
    r7 = rest.resolve({"pos_graphs": sym_pos, "neg_graphs": sym_neg, "episode_id": "s7"})
    refuted_not_reused = (r7.get("token_id") != trans_tid) and (rest.graph.lib.tokens[trans_tid].epistemic_status == "refuted")

    # Stage 8: Selective ablation (fresh learner with zero acquired relational tokens!)
    fresh = ConsolidatingLearner(incremental=True)
    r8_fresh = fresh.resolve({
        "pos_graphs": g3_pos, "neg_graphs": g3_neg,
        "target_rel_expr": c_def, "input_rel_name": "B",
    })
    ablation_ok = (
        r3["status"] == "resolved_by_reuse"
        and r8_fresh["status"] == "resolved_by_synthesis"
        and r3["exams"] < r8_fresh["exams"]
    )

    all_ok = (
        r1["status"] == "resolved_by_synthesis"
        and r1["expr"] == "SUBSET(COMP(REL('R'), REL('R')), REL('R'))"
        and r2["status"] == "resolved_by_synthesis"
        and r3["status"] == "resolved_by_reuse"
        and contrast["status"] == "unknown"
        and not has_rel_store_key
        and r5["resolve_status"] == "resolved_by_reuse"
        and r5["token_id"] == trans_tid
        and r5["correct_before_selection"] == 20
        and r5["arith_6"] == "36"
        and r5["rel_store_is_none"]
        and r6["status"] == "revised"
        and trans_tid in r6["refuted"]
        and "claim:equiv_trans" in r6["revision"]["invalidated"]
        and r7["status"] == "resolved_by_synthesis"
        and r7["expr"] == "SUBSET(CONV(REL('R')), REL('R'))"
        and refuted_not_reused
        and ablation_ok
    )

    return {
        "stage1_initial_learning": {**r1, "ms": round(stage1_ms, 2)},
        "stage2_arith_learning": r2,
        "stage3_recursive_reuse": r3,
        "swapped_labels": contrast,
        "stage4_v32_bytes": ser_bytes,
        "stage4_has_separate_rel_store_key": has_rel_store_key,
        "stage5_subprocess_restore_and_transfer": r5,
        "stage6_contradiction_revision": r6,
        "stage7_continued_learning": {**r7, "refuted_not_reused": refuted_not_reused},
        "stage8_ablation_fresh_vs_experienced": {
            "experienced_status": r3["status"],
            "experienced_exams": r3["exams"],
            "fresh_status": r8_fresh["status"],
            "fresh_exams": r8_fresh["exams"],
            "ok": ablation_ok,
        },
        "all_stages_passed": all_ok,
    }


def run_deep_dependency_and_grounding_audit() -> dict:
    """Verify well-founded grounding over deep, mixed, conjunctive, alt, cyclic & revalidated graphs."""
    dl = DependencyLedger()

    # 1. Deep 5-hop logical chain: p0 -> c1 -> c2 -> c3 -> c4 -> c5
    dl.register("p0")
    prev = "p0"
    for i in range(1, 6):
        cur = f"c{i}"
        dl.record_logical_support([prev], cur)
        prev = cur

    # 2. Discovery-only descendant (must survive AND keep provenance!)
    dl.record_discovery("p0", "disc_only")

    # 3. Conjunctive justification: {p0, valid_b} -> conj_c (must invalidate!)
    dl.register("valid_b")
    dl.record_logical_support(["p0", "valid_b"], "conj_c")

    # 4. Valid alternative justification: {p0} | {alt_ok} -> alt_survive (must survive!)
    dl.register("alt_ok")
    dl.record_logical_support(["p0"], "alt_survive")
    dl.record_logical_support(["alt_ok"], "alt_survive")

    # 5. Invalidated alternative justification: {p0} | {bad_alt} where bad_alt <- {p0}
    dl.record_logical_support(["p0"], "bad_alt")
    dl.record_logical_support(["p0"], "alt_fails")
    dl.record_logical_support(["bad_alt"], "alt_fails")

    # 6. Cyclic mutual justification: cyc_a <-> cyc_b seeded ONLY from p0 (MUST invalidate BOTH!)
    dl.record_logical_support(["p0"], "cyc_a")
    dl.record_logical_support(["cyc_b"], "cyc_a")
    dl.record_logical_support(["cyc_a"], "cyc_b")

    # 7. Independent evidence survival + execution dependency record
    dl.record_logical_support(["p0"], "indep_ok")
    dl.add_independent_evidence("indep_ok", "ev:heldout")
    dl.record_execution_dep("caller:1", "p0")

    # Contradict p0
    rep = dl.revise_on_contradiction("p0")
    chain_ok = all(dl.items[f"c{i}"] == "invalidated" for i in range(1, 6))
    disc_ok = dl.items["disc_only"] == "valid" and "disc_only" in dl.discovery_edges["p0"]
    conj_ok = dl.items["conj_c"] == "invalidated" and dl.items["valid_b"] == "valid"
    alt_ok = dl.items["alt_survive"] == "valid" and "alt_survive" in rep["preserved_alt_justification"]
    alt_fails_ok = dl.items["alt_fails"] == "invalidated" and dl.items["bad_alt"] == "invalidated"
    cycle_broken_ok = dl.items["cyc_a"] == "invalidated" and dl.items["cyc_b"] == "invalidated"
    indep_ok = dl.items["indep_ok"] == "valid" and "indep_ok" in rep["preserved_independent_evidence"]

    # Round-trip JSON persistence check
    dl2 = DependencyLedger.from_dict(json.loads(json.dumps(dl.to_dict())))
    persist_ok = (dl2.items == dl.items) and (dl2.execution_edges == dl.execution_edges) and (dl2.discovery_edges == dl.discovery_edges)

    # Revalidation when p0 is restored
    rev2 = dl2.revalidate("p0")
    reval_ok = all(dl2.items[f"c{i}"] == "valid" for i in range(1, 6)) and dl2.items["cyc_a"] == "valid" and "c5" in rev2["revalidated"]

    return {
        "deep_5hop_chain_invalidated": chain_ok,
        "discovery_only_preserved_with_provenance": disc_ok,
        "conjunctive_invalidated": conj_ok,
        "valid_alt_preserved": alt_ok,
        "invalidated_alt_propagated": alt_fails_ok,
        "cyclic_self_justification_broken": cycle_broken_ok,
        "independent_evidence_preserved": indep_ok,
        "json_roundtrip_ok": persist_ok,
        "revalidation_restored_chain": reval_ok,
        "all_passed": all([chain_ok, disc_ok, conj_ok, alt_ok, alt_fails_ok, cycle_broken_ok, indep_ok, persist_ok, reval_ok]),
    }


def run_epistemic_and_legacy_migration_audit() -> dict:
    """Verify honest insufficient-evidence handling & seamless Cycle 60 rel_store -> graph.lib migration."""
    lr = ConsolidatingLearner(incremental=True)
    r_empty = lr.resolve({"pos_graphs": [], "neg_graphs": []})
    r_no_neg = lr.resolve({"pos_graphs": [(set(["a", "b"]), {("a", "b")})], "neg_graphs": []})

    # Legacy Cycle 60 serialization with separate `rel_store`
    legacy = ConsolidatingLearner(incremental=True)
    legacy.rel_store = RelationalPropertyStore()
    rng = Random(60)
    legacy.rel_store.synthesize_and_add(
        [_random_transitive_graph(rng, 5) for _ in range(6)],
        [_random_non_transitive_graph(rng, 5) for _ in range(6)],
    )
    legacy_json = legacy.serialize()
    restored = ConsolidatingLearner.restore(legacy_json)
    migrated_toks = rel_tokens_in_lib(restored.graph)

    return {
        "empty_evidence_unknown": r_empty["status"] == "unknown" and r_empty["reason"] == "insufficient_evidence",
        "missing_neg_unknown": r_no_neg["status"] == "unknown" and r_no_neg["reason"] == "insufficient_evidence",
        "legacy_rel_store_had_key": "rel_store" in json.loads(legacy_json).get("s", []),
        "migrated_rel_token_count": len(migrated_toks),
        "migration_ok": len(migrated_toks) == 1 and migrated_toks[0].template.pretty() == "SUBSET(COMP(REL('R'), REL('R')), REL('R'))",
    }


def run_sparse_execution_audit() -> dict:
    """Audit existing `GenuineSparseGraph` vs masked-dense oracle & `ContextualSparseGraph` ST grad."""
    import torch
    from concept.connectivity.contextual_graph import ContextualSparseGraph
    from concept.connectivity.edges import TypedEdge
    from concept.connectivity.sparse_exec import GenuineSparseGraph
    from concept.ontology.schema import RelationType

    rels = list(RelationType)
    scaling = []
    max_diff_all = 0.0
    empty_ok = True
    batch_indep_ok = True

    for n_edges in (64, 256, 1024, 4096):
        rng = Random(100 + n_edges)
        n_nodes = 64
        dim = 16
        B = 4
        k = 8
        edges = [
            TypedEdge(rng.randrange(n_nodes), rng.randrange(n_nodes), rels[i % len(rels)])
            for i in range(n_edges)
        ]
        torch.manual_seed(42)
        sg = GenuineSparseGraph(n_nodes, dim, edges).eval()
        hooked_pairs = [0]

        def _hook(_mod, inp, _out):
            hooked_pairs[0] += int(inp[0].shape[0])

        handles = [op.register_forward_hook(_hook) for op in sg.rel_ops]
        try:
            h = torch.randn(B, n_nodes, dim)
            q = torch.randn(B, dim)

            # Warmup + measure sparse
            with torch.no_grad():
                sg.forward_sparse(h, q, top_k=k)
                sg.forward_masked_dense_ref(h, q, top_k=k)
                hooked_pairs[0] = 0
                t0 = perf_counter()
                out_sp, ctrs = sg.forward_sparse(h, q, top_k=k)
                sp_ms = (perf_counter() - t0) * 1000.0
                sp_hooked = hooked_pairs[0]

                # Dense reference
                t0 = perf_counter()
                out_ref = sg.forward_masked_dense_ref(h, q, top_k=k)
                ref_ms = (perf_counter() - t0) * 1000.0
                diff = float((out_sp - out_ref).abs().max().item())
                max_diff_all = max(max_diff_all, diff)

                # Empty selection check
                if n_edges == 64:
                    out_empty, c_empty = sg.forward_sparse(h, q, top_k=0)
                    empty_ok = (c_empty.executed_batch_edge_pairs == 0) and torch.equal(out_empty, h)
                    # Batch independence check (modify row 1, verify row 0 identical)
                    h2 = h.clone()
                    h2[1] += 10.0
                    q2 = q.clone()
                    q2[1] -= 5.0
                    out_sp2, _ = sg.forward_sparse(h2, q2, top_k=k)
                    batch_indep_ok = torch.allclose(out_sp[0], out_sp2[0], atol=1e-6)
        finally:
            for hd in handles:
                hd.remove()

        scaling.append({
            "live_edges": n_edges,
            "dense_batch_edge_pairs": B * n_edges,
            "selected_batch_edge_pairs": ctrs.selected_edges,
            "hooked_transformed_pairs": sp_hooked,
            "max_abs_diff": round(diff, 7),
            "sparse_ms": round(sp_ms, 2),
            "masked_dense_ms": round(ref_ms, 2),
        })

    # Verify Astra's straight-through gradient note on ContextualSparseGraph
    torch.manual_seed(7)
    edges_sm = [TypedEdge(0, 1, rels[0]), TypedEdge(1, 2, rels[0]), TypedEdge(2, 3, rels[0])]
    cg = ContextualSparseGraph(4, 4, edges_sm)
    h_sm = torch.randn(1, 4, 4)
    q_sm = torch.randn(1, 4, requires_grad=True)
    out_st, g_st = cg.propagate_contextual(h_sm, q_sm, top_k=1, straight_through=True)
    g_st.sum().backward()
    st_grad_norm = float(q_sm.grad.norm().item())

    q_exact = q_sm.detach().clone().requires_grad_(True)
    _, g_ex = cg.propagate_contextual(h_sm, q_exact, top_k=1, straight_through=False)
    g_ex.sum().backward()
    ex_grad_norm = float(q_exact.grad.norm().item())

    return {
        "max_abs_diff_vs_ref": round(max_diff_all, 7),
        "numerical_equivalent": max_diff_all < 1e-5,
        "empty_selection_ok": empty_ok,
        "batch_independent_ok": batch_indep_ok,
        "scaling": scaling,
        "contextual_st_grad_norm": round(st_grad_norm, 6),
        "contextual_exact_mask_grad_norm": round(ex_grad_norm, 6),
        "st_has_extra_grad_contribution": abs(st_grad_norm - ex_grad_norm) > 1e-5,
    }


def main() -> None:
    lifecycle = run_autonomous_lifecycle_stages_1_to_8()
    grounding = run_deep_dependency_and_grounding_audit()
    epistemic = run_epistemic_and_legacy_migration_audit()
    sparse = run_sparse_execution_audit()

    report = {
        "cycle": 61,
        "autonomous_lifecycle": lifecycle,
        "deep_dependency_grounding": grounding,
        "epistemic_and_legacy_migration": epistemic,
        "sparse_execution_audit": sparse,
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle61.json").write_text(json.dumps(report, indent=2) + "\n")

    print("=== 1. AUTONOMOUS LIFECYCLE (STAGES 1 -> 8 via resolve()) ===")
    print(f"  all_stages_passed={lifecycle['all_stages_passed']} | v32_bytes={lifecycle['stage4_v32_bytes']} | separate_rel_store_key={lifecycle['stage4_has_separate_rel_store_key']}")
    print(f"  S1={lifecycle['stage1_initial_learning']['status']} ({lifecycle['stage1_initial_learning']['exams']} ex) | S3={lifecycle['stage3_recursive_reuse']['status']} ({lifecycle['stage3_recursive_reuse']['exams']} ex) | S5={lifecycle['stage5_subprocess_restore_and_transfer']}")
    print(f"  S6={lifecycle['stage6_contradiction_revision']['status']} refuted={lifecycle['stage6_contradiction_revision']['refuted']} inv={lifecycle['stage6_contradiction_revision']['revision']['invalidated']}")
    print(f"  S7={lifecycle['stage7_continued_learning']['status']} ({lifecycle['stage7_continued_learning']['expr']}) | S8_ablation={lifecycle['stage8_ablation_fresh_vs_experienced']}")
    print("=== 2. WELL-FOUNDED DEPENDENCY GROUNDING ===")
    print(f"  all_passed={grounding['all_passed']} | cycle_broken={grounding['cyclic_self_justification_broken']} | reval={grounding['revalidation_restored_chain']}")
    print("=== 3. EPISTEMIC & LEGACY MIGRATION ===")
    print(f"  {epistemic}")
    print("=== 4. SPARSE EXECUTION AUDIT ===")
    print(f"  num_eq={sparse['numerical_equivalent']} (max_diff={sparse['max_abs_diff_vs_ref']}) | empty_ok={sparse['empty_selection_ok']} | batch_indep={sparse['batch_independent_ok']} | st_extra_grad={sparse['st_has_extra_grad_contribution']}")
    for row in sparse["scaling"]:
        print(f"  E={row['live_edges']:4d} | dense_pairs={row['dense_batch_edge_pairs']:5d} | hooked={row['hooked_transformed_pairs']:3d} | sp={row['sparse_ms']:.2f}ms vs ref={row['masked_dense_ms']:.2f}ms")


if __name__ == "__main__":
    main()
