"""Quark Concept Cycle 62 — Authoritative Knowledge, Autonomous Relational Construction & Adversarial Controls.

Pure Python, zero Rust, zero PyTorch edits, zero Quark Core / LLM changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle62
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

from concept.benchmarks import post61_audit as pa
from concept.benchmarks.autoresearch_cycle59 import _random_non_transitive_graph, _random_transitive_graph
from concept.benchmarks.autoresearch_cycle60 import _random_symmetric_graph
from concept.benchmarks.relational_controls import distinct, transitive, transfer
from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.relations import DependencyLedger, eval_rel_expr, rel_tokens_in_lib


def _draw_graph(rng: Random, n: int, p: float = 0.22) -> tuple[set[str], set[tuple[str, str]]]:
    nodes = [f"v{i}" for i in range(n)]
    return set(nodes), {(i, j) for i in nodes for j in nodes if i != j and rng.random() < p}


def _family_graphs(expr: E, avoid_exprs: list[E], rng: Random, n: int, count: int, seen: set) -> tuple[list, list]:
    """Generate distinct graphs where raw B & `avoid_exprs` fail transitivity, separating `expr`."""
    raw = E("REL", ("B",))
    pred = E("SUBSET", (E("COMP", (expr, expr)), expr))

    def accepts(nodes: set[str], edges: set[tuple[str, str]], label: bool) -> bool:
        if transitive(edges):
            return False
        derived = eval_rel_expr(expr, {"B": edges}, nodes)
        if not any(i != j for i, j in derived):
            return False
        if bool(eval_rel_expr(pred, {"B": edges}, nodes)) != label:
            return False
        # Avoid degenerate equality with any competing relation expression
        for av in avoid_exprs:
            av_es = eval_rel_expr(av, {"B": edges}, nodes)
            if av_es == derived or av_es == edges:
                return False
        return True

    def pick(label: bool) -> list:
        rows = []
        for _ in range(1000 * count):
            ns, es = _draw_graph(rng, n)
            k = (frozenset(ns), frozenset(es))
            if k not in seen and accepts(ns, es, label):
                seen.add(k)
                rows.append((ns, es))
                if len(rows) == count:
                    return rows
        raise ValueError(f"insufficient_graphs:{expr.pretty()}:{label}")

    return pick(True), pick(False)


def run_authoritative_integrity_suite() -> dict:
    """Verify all 10 Cycle 62 authoritative execution, dependency & epistemic invariants."""
    learner = ConsolidatingLearner(incremental=True)
    demos_sq = [({"x": F(v)}, F(v * v)) for v in (2, 3, 5)]
    held_sq = [({"x": F(v)}, F(v * v)) for v in (4, 7)]
    r_sq = learner.resolve({"demos": demos_sq, "names": ("x",), "held": held_sq, "domain": "number", "identity": "sq_62"})
    sq_tid = r_sq["token_id"]

    # 1. Validated token executes
    v_ok = eval_math_expr(E("CALL", (sq_tid, F(6))), {}, learner.graph.lib)

    # Nested wrapper calling `sq_tid` -> automatic execution dependency extraction!
    x = E("VAR", ("x",))
    wrap_expr = E("ADD", (E("CALL", (sq_tid, x)), F(1)))
    wrap_tid = learner.promote("wrap_62", wrap_expr, ("x",), [({"x": F(v)}, F(v * v + 1)) for v in (2, 3, 4)])
    exec_dep_recorded = sq_tid in learner.dep_ledger.execution_edges.get(wrap_tid, set())
    learner.dep_ledger.record_logical_support([sq_tid], wrap_tid)

    # 2. Incorrect held-out arithmetic must fail verification (NEVER resolved_by_reuse!)
    r_wrong = learner.resolve({"demos": demos_sq, "names": ("x",), "held": [({"x": F(7)}, F(-1))], "domain": "number"})

    # 3. Contradict sq_tid -> syncs ledger + token + nested caller!
    learner.dep_ledger.revise_on_contradiction(sq_tid)
    ledger_st = learner.dep_ledger.items[sq_tid]
    tok_st = learner.graph.lib.tokens[sq_tid].epistemic_status
    wrap_st = learner.graph.lib.tokens[wrap_tid].epistemic_status
    trusted_call = eval_math_expr(E("CALL", (sq_tid, F(6))), {}, learner.graph.lib, _trusted=True)
    nested_call = eval_math_expr(E("CALL", (wrap_tid, F(6))), {}, learner.graph.lib, _trusted=True)

    # 4. Experimental evaluation with _trusted=False still works explicitly!
    exp_call = eval_math_expr(E("CALL", (sq_tid, F(6))), {}, learner.graph.lib, _trusted=False)

    # 5. Subprocess restore never revives contradicted token
    raw_json = learner.serialize()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tf.write(raw_json)
        tf_path = tf.name
    try:
        code = (
            "import json\n"
            "from fractions import Fraction as F\n"
            "from concept.tokens.constructive_reasoner import ConsolidatingLearner\n"
            "from concept.quantitative.engine import MathError, eval_math_expr\n"
            "from concept.tokens.anti_unify import ExprNode as E\n"
            f"rest = ConsolidatingLearner.restore(open({tf_path!r}).read())\n"
            f"res = eval_math_expr(E('CALL', ({sq_tid!r}, F(8))), {{}}, rest.graph.lib)\n"
            f"print(json.dumps({{'tok_status': rest.graph.lib.tokens[{sq_tid!r}].epistemic_status, 'is_blocked': isinstance(res, MathError) and 'untrusted_token' in res.reason}}))\n"
        )
        sub = json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip())
    finally:
        Path(tf_path).unlink(missing_ok=True)

    # 6. Reconstructing same expression x^2 cannot bypass contradiction
    rest = ConsolidatingLearner.restore(raw_json)
    r_replay = rest.resolve({"demos": demos_sq, "names": ("x",), "held": held_sq, "domain": "number", "identity": "again_62"})

    # 7. Refuted relational token cannot return via synthesis fallback
    ns = set("abc")
    pos = (ns, {("a", "b"), ("b", "c"), ("a", "c")})
    neg = (ns, {("a", "b"), ("b", "c")})
    rl = ConsolidatingLearner(incremental=True)
    r_rel = rl.resolve({"pos_graphs": [pos], "neg_graphs": [neg], "episode_id": "ep1"})
    rel_tid = r_rel["token_id"]
    r_conflict = rl.resolve({"pos_graphs": [pos], "neg_graphs": [pos, neg]})
    rl.resolve({"counterexample_graphs": [neg]})
    rl = ConsolidatingLearner.restore(rl.serialize())
    r_rel_replay = rl.resolve({"pos_graphs": [pos], "neg_graphs": [neg]})

    # 8. Empty logical justification rejected
    empty_just_rejected = False
    dl = DependencyLedger()
    try:
        dl.record_logical_support([], "bad_claim")
    except ValueError as exc:
        empty_just_rejected = (str(exc) == "empty_logical_justification")

    # 9. Automatic recovery on new independent evidence (NO manual revalidate() call!)
    dl.register("p_auto")
    dl.record_logical_support(["p_auto"], "dep_auto")
    dl.revise_on_contradiction("p_auto")
    before_auto = dl.items["dep_auto"]
    dl.add_independent_evidence("dep_auto", "ev:new_independent")
    after_auto = dl.items["dep_auto"]

    return {
        "validated_exec_ok": v_ok == F(36),
        "auto_exec_dep_recorded": exec_dep_recorded,
        "wrong_held_status": r_wrong["status"],
        "ledger_and_token_synced": ledger_st == "contradicted" and tok_st == "contradicted" and wrap_st == "invalidated",
        "trusted_call_blocked": isinstance(trusted_call, MathError) and "untrusted_token" in trusted_call.reason,
        "nested_call_blocked": isinstance(nested_call, MathError) and "untrusted_token" in nested_call.reason,
        "experimental_call_allowed": exp_call == F(36),
        "restore_preserves_block": sub["tok_status"] == "contradicted" and sub["is_blocked"],
        "replay_blocked_untrusted": r_replay["status"] == "blocked_untrusted",
        "conflicting_labels_detected": r_conflict["status"] == "contradictory_evidence",
        "refuted_rel_replay_blocked": r_rel_replay["status"] == "blocked_refuted" and r_rel_replay.get("token_id") != rel_tid,
        "empty_justification_rejected": empty_just_rejected,
        "auto_recovery_without_revalidate": before_auto == "invalidated" and after_auto == "valid",
        "all_passed": all([
            v_ok == F(36),
            exec_dep_recorded,
            r_wrong["status"] == "failed_verification",
            ledger_st == "contradicted" and tok_st == "contradicted" and wrap_st == "invalidated",
            isinstance(trusted_call, MathError) and "untrusted_token" in trusted_call.reason,
            isinstance(nested_call, MathError) and "untrusted_token" in nested_call.reason,
            exp_call == F(36),
            sub["tok_status"] == "contradicted" and sub["is_blocked"],
            r_replay["status"] == "blocked_untrusted",
            r_conflict["status"] == "contradictory_evidence",
            r_rel_replay["status"] == "blocked_refuted" and r_rel_replay.get("token_id") != rel_tid,
            empty_just_rejected,
            before_auto == "invalidated" and after_auto == "valid",
        ]),
    }


def run_multi_family_autonomous_construction() -> dict:
    """Test autonomous relational construction (NO `target_rel_expr`!) across 3 distinct families + depth sweep."""
    b = E("REL", ("B",))
    shared_dest = E("COMP", (b, E("CONV", (b,))))
    shared_orig = E("COMP", (E("CONV", (b,)), b))
    two_hop = E("COMP", (b, b))

    # Base learner acquires ONLY transitivity from opaque R graphs
    base = ConsolidatingLearner(incremental=True)
    r_rng = Random(62)
    seen: set = set()
    g1_pos = distinct(lambda: _random_transitive_graph(r_rng, 6), 8, seen=seen)
    g1_neg = distinct(lambda: _random_non_transitive_graph(r_rng, 6), 8, seen=seen)
    r_base = base.resolve({"pos_graphs": g1_pos, "neg_graphs": g1_neg, "episode_id": "base"})
    base_raw = base.serialize()

    # Exact depth sweep on Astra's corrected transfer(Random(801), 7, 10)
    a_pos, a_neg = transfer(Random(801), 7, 10)
    depth_sweep = {}
    for d in (1, 2, 3):
        lr = ConsolidatingLearner.restore(base_raw)
        res = lr.resolve({"pos_graphs": a_pos, "neg_graphs": a_neg, "input_rel_name": "B", "max_depth": d})
        depth_sweep[f"depth_{d}"] = {
            "status": res["status"],
            "construction": res.get("construction_expr"),
            "exams": res["exams"],
        }

    # Ablation: remove acquired transitivity ancestor (fresh learner, no target_rel_expr!)
    fresh = ConsolidatingLearner(incremental=True)
    r_ablation = fresh.resolve({"pos_graphs": a_pos, "neg_graphs": a_neg, "input_rel_name": "B", "max_depth": 2})

    # Three distinct opaque families (no target_rel_expr passed!)
    families = {}
    specs = [
        ("shared_destination", shared_dest, [shared_orig, two_hop], 701),
        ("shared_origin", shared_orig, [shared_dest, two_hop], 702),
        ("two_hop_comp", two_hop, [shared_dest, shared_orig], 703),
    ]
    for name, expr, avoids, seed in specs:
        lr = ConsolidatingLearner.restore(base_raw)
        rng = Random(seed)
        f_seen: set = set()
        tr_pos, tr_neg = _family_graphs(expr, avoids, rng, 6, 8, f_seen)
        te_pos, te_neg = _family_graphs(expr, avoids, rng, 7, 10, f_seen)
        t0 = perf_counter()
        ans = lr.resolve({"pos_graphs": tr_pos, "neg_graphs": tr_neg, "input_rel_name": "B", "max_depth": 2})
        ms = (perf_counter() - t0) * 1000.0
        # Verify BOTH construction token & statement token persisted and evaluate 20/20 on unseen 7-node graphs!
        rest = ConsolidatingLearner.restore(lr.serialize())
        stmt_tid = ans.get("statement_id")
        constr_tid = ans.get("construction_id")
        held_ok = 0
        if stmt_tid and stmt_tid in rest.graph.lib.tokens:
            stmt_tok = rest.graph.lib.tokens[stmt_tid]
            for label, grp in ((True, te_pos), (False, te_neg)):
                for ns, es in grp:
                    if eval_rel_expr(stmt_tok.template, {"B": es}, ns) == label:
                        held_ok += 1
        families[name] = {
            "status": ans["status"],
            "discovered_construction": ans.get("construction_expr"),
            "statement_expr": ans.get("statement_expr"),
            "expected_construction": expr.pretty(),
            "exact_expr_match": ans.get("construction_expr") == expr.pretty(),
            "construction_persisted": bool(constr_tid and constr_tid in rest.graph.lib.tokens),
            "statement_persisted": bool(stmt_tid and stmt_tid in rest.graph.lib.tokens),
            "heldout_20": f"{held_ok}/20",
            "competing_count": len(ans.get("competing_constructions", ())),
            "exams": ans["exams"],
            "ms": round(ms, 2),
        }

    return {
        "base_property": r_base["expr"],
        "astra_omitted_expr_depth_sweep": depth_sweep,
        "ablation_no_ancestor": {"status": r_ablation["status"], "exams": r_ablation["exams"]},
        "families": families,
        "all_3_families_20_of_20": all(f["heldout_20"] == "20/20" and f["status"] == "resolved_by_construction" for f in families.values()),
    }


def run_end_to_end_authoritative_lifecycle() -> dict:
    """Stages 1 -> 11 combining autonomous construction, persistence, authority enforcement & sabotage."""
    t_total = perf_counter()
    learner = ConsolidatingLearner(incremental=True)
    rng = Random(620)
    seen: set = set()

    # Stages 1-2: Observe & acquire transitivity
    g1_pos = distinct(lambda: _random_transitive_graph(rng, 6), 8, seen=seen)
    g1_neg = distinct(lambda: _random_non_transitive_graph(rng, 6), 8, seen=seen)
    s12 = learner.resolve({"pos_graphs": g1_pos, "neg_graphs": g1_neg, "episode_id": "lc12"})
    prop_tid = s12["token_id"]

    # Stages 3-4: Autonomous construction with NO target_rel_expr!
    tr_pos, tr_neg = transfer(rng, 6, 10, seen)
    s34 = learner.resolve({"pos_graphs": tr_pos, "neg_graphs": tr_neg, "input_rel_name": "B", "max_depth": 2, "claim_id": "claim:derived_sd"})
    constr_tid = s34.get("construction_id")
    stmt_tid = s34.get("statement_id")

    # Stage 5-6: Persist & fresh-process subprocess restore + 20/20 unseen 7-node graphs!
    raw_json = learner.serialize()
    v32_bytes = len(raw_json.encode("utf-8"))
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tf.write(raw_json)
        tf_path = tf.name
    try:
        code = (
            "import json\n"
            "from random import Random\n"
            "from concept.tokens.constructive_reasoner import ConsolidatingLearner\n"
            "from concept.tokens.relations import eval_rel_expr\n"
            "from concept.benchmarks.relational_controls import transfer\n"
            f"rest = ConsolidatingLearner.restore(open({tf_path!r}).read())\n"
            f"stmt = rest.graph.lib.tokens[{stmt_tid!r}]\n"
            "gp, gn = transfer(Random(801), 7, 10)\n"
            "ok = sum(eval_rel_expr(stmt.template, {'B': es}, ns) == lab for lab, grp in ((True, gp), (False, gn)) for ns, es in grp)\n"
            f"print(json.dumps({{'heldout_20': ok, 'tokens': len(rest.graph.lib.tokens), 'exec_edges': rest.dep_ledger.to_dict()['execution_edges'].get({stmt_tid!r}, [])}}))\n"
        )
        s56 = json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip())
    finally:
        Path(tf_path).unlink(missing_ok=True)

    # Stages 7-8: Contradict ancestor transitivity -> derived statement & claim invalidated + blocked!
    rest = ConsolidatingLearner.restore(raw_json)
    contra_rng = Random(909)
    contra = distinct(lambda: _random_non_transitive_graph(contra_rng, 6), 4, seen=seen)
    s78 = rest.resolve({"counterexample_graphs": contra, "input_rel_name": "R"})
    stmt_status_after = rest.graph.lib.tokens[stmt_tid].epistemic_status
    claim_status_after = rest.dep_ledger.items["claim:derived_sd"]
    s8_replay = rest.resolve({"pos_graphs": g1_pos, "neg_graphs": g1_neg})

    # Stage 9: Automatic recovery on invalidated claim via independent evidence (NO manual revalidate()!)
    rest.dep_ledger.add_independent_evidence("claim:derived_sd", "ev:indep_7node")
    s9_recovered = rest.dep_ledger.items["claim:derived_sd"] == "valid"

    # Stage 10: Continued learning (symmetry!)
    sym_rng = Random(910)
    sym_pos = distinct(lambda: _random_symmetric_graph(sym_rng, 6), 8, seen=seen)
    sym_neg = distinct(lambda: _random_non_transitive_graph(sym_rng, 6), 8, lambda es: any((j, i) not in es for i, j in es), seen)
    s10 = rest.resolve({"pos_graphs": sym_pos, "neg_graphs": sym_neg, "episode_id": "s10"})

    # Stage 11: Astra sabotage controls
    sab = {m: pa.sabotage(m) for m in ("normal", "disabled", "raw", "blind")}

    total_ms = (perf_counter() - t_total) * 1000.0
    all_ok = (
        s12["status"] == "resolved_by_synthesis"
        and s34["status"] == "resolved_by_construction"
        and s56["heldout_20"] == 20
        and prop_tid in s56["exec_edges"] and constr_tid in s56["exec_edges"]
        and s78["status"] == "revised"
        and stmt_status_after in ("refuted", "invalidated")
        and claim_status_after == "invalidated"
        and s8_replay["status"] == "blocked_refuted"
        and s9_recovered
        and s10["status"] == "resolved_by_synthesis"
        and s10["expr"] == "SUBSET(CONV(REL('R')), REL('R'))"
        and sab["normal"]["passed"]
        and not sab["disabled"]["passed"]
        and not sab["raw"]["passed"]
        and not sab["blind"]["passed"]
    )
    return {
        "v32_bytes": v32_bytes,
        "total_ms": round(total_ms, 2),
        "stage12_acquire": s12["status"],
        "stage34_construct": {"status": s34["status"], "construction": s34.get("construction_expr"), "exams": s34["exams"]},
        "stage56_subprocess": s56,
        "stage78_enforce": {"stmt_status": stmt_status_after, "claim_status": claim_status_after, "replay_status": s8_replay["status"]},
        "stage9_auto_recovered": s9_recovered,
        "stage10_continued_learning": {"status": s10["status"], "expr": s10["expr"]},
        "stage11_sabotage": sab,
        "all_stages_passed": all_ok,
    }


def main() -> None:
    auth = run_authoritative_integrity_suite()
    constr = run_multi_family_autonomous_construction()
    lc = run_end_to_end_authoritative_lifecycle()
    report = {
        "cycle": 62,
        "authoritative_integrity": auth,
        "autonomous_relational_construction": constr,
        "end_to_end_lifecycle": lc,
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle62.json").write_text(json.dumps(report, indent=2) + "\n")

    print("=== 1. AUTHORITATIVE INTEGRITY & EPISTEMIC FIXES ===")
    print(f"  all_passed={auth['all_passed']} | synced={auth['ledger_and_token_synced']} | trusted_blocked={auth['trusted_call_blocked']} | nested_blocked={auth['nested_call_blocked']} | exp_ok={auth['experimental_call_allowed']}")
    print(f"  replay_blocked={auth['replay_blocked_untrusted']} | wrong_held={auth['wrong_held_status']} | rel_refuted_blocked={auth['refuted_rel_replay_blocked']} | conflict={auth['conflicting_labels_detected']} | auto_rec={auth['auto_recovery_without_revalidate']}")
    print("=== 2. MULTI-FAMILY AUTONOMOUS RELATIONAL CONSTRUCTION ===")
    print(f"  depth_sweep={constr['astra_omitted_expr_depth_sweep']}")
    print(f"  ablation_no_ancestor={constr['ablation_no_ancestor']}")
    for k, v in constr["families"].items():
        print(f"  {k}: {v['status']} | {v['discovered_construction']} | held={v['heldout_20']} | ex={v['exams']} | {v['ms']}ms")
    print("=== 3. END-TO-END LIFECYCLE (STAGES 1 -> 11) ===")
    print(f"  all_stages_passed={lc['all_stages_passed']} | v32={lc['v32_bytes']} B | total={lc['total_ms']} ms | S34={lc['stage34_construct']} | S56={lc['stage56_subprocess']}")
    print(f"  S78={lc['stage78_enforce']} | S9={lc['stage9_auto_recovered']} | S10={lc['stage10_continued_learning']}")
    print(f"  S11_sabotage={{k: v['passed'] for k, v in lc['stage11_sabotage'].items()}} -> " + str({k: v["passed"] for k, v in lc["stage11_sabotage"].items()}))


if __name__ == "__main__":
    main()
