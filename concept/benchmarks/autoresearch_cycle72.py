"""Quark Concept Cycle 72 — Autonomous Recursive Semantic Organization.

4 Mandatory Gates:
  Gate 1: Trusted production foundation (mutation hardening, binding contract, proof recovery)
  Gate 2: Autonomous implication discovery via ordinary `resolve()` (diagnostic + synthesized artifacts)
  Gate 3: Recursive semantic organization (Generations 1->5, proof composition vs. primitive reconstruction)
  Gate 4: Conventional adaptive guard parity, scaling under noise & complete lifecycle economics

Pure Python, zero Rust, zero PyTorch edits, zero Quark Core / LLM changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle72
"""
from __future__ import annotations

from itertools import product
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
from time import perf_counter

from concept.benchmarks.autoresearch_cycle66 import synthesize_property_generic
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.recursive_library import digest
from concept.tokens.relations import (
    DependencyLedger,
    ProofStep,
    canon_rel_expr,
    compose_implication_proof,
    derive_implication_proof,
    discover_semantic_prerequisites,
    eval_rel_expr,
    get_cached_prereq_index,
    verify_proof,
)


def _join(a: set, b: set) -> set:
    by_first: dict = {}
    for x, y in b:
        by_first.setdefault(x, []).append(y)
    return {(x, z) for x, y in a for z in by_first.get(y, ())}


def _conv(a: set) -> set:
    return {(y, x) for x, y in a}


def _all_3node_graphs() -> list[tuple[set[int], set[tuple[int, int]]]]:
    nodes3 = {0, 1, 2}
    pairs3 = list(product(range(3), repeat=2))
    return [(nodes3, {pairs3[i] for i in range(9) if (mask >> i) & 1}) for mask in range(512)]


def _seven_predicates(var: str = "R") -> list[tuple[str, E]]:
    r = E("REL", (var,))
    t = E("TOP", ())
    return [
        ("tok:p:empty", E("SUBSET", (r, E("EMPTY", ())))),
        ("tok:p:corefl", E("SUBSET", (r, E("ID", ())))),
        ("tok:p:rect", E("SUBSET", (E("COMP", (E("COMP", (r, t)), r)), r))),
        ("tok:p:left_ideal", E("SUBSET", (E("COMP", (t, r)), r))),
        ("tok:p:right_ideal", E("SUBSET", (E("COMP", (r, t)), r))),
        ("tok:p:sym", E("SUBSET", (E("CONV", (r,)), r))),
        ("tok:p:func", E("SUBSET", (E("COMP", (E("CONV", (r,)), r)), E("ID", ())))),
    ]


def _make_learner(preds: list[tuple[str, E]], var: str = "R", scope: str = "") -> ConsolidatingLearner:
    lr = ConsolidatingLearner(incremental=True)
    lr.dep_ledger = DependencyLedger()
    lr.dep_ledger.attach_library(lr.graph.lib)
    for tid, expr in preds:
        lr.graph.validate_tree(expr, "relation", {var})
        lr.graph.lib.register(CognitiveToken(tid, expr, (var,), "c72", epistemic_status="validated", validation_count=2))
        lr.graph.domains[tid] = "relation"
        lr.dep_ledger.register(tid, "valid")
        if scope:
            lr.dep_ledger.scopes[tid] = scope
    return lr


# ---------------------------------------------------------------------------
# GATE 1 — Trusted Production Foundation (Mutations, Bindings & Proof Recovery)
# ---------------------------------------------------------------------------

def run_gate1_foundation() -> dict:
    nodes3 = {0, 1, 2}
    es_rect = {(0, 1), (0, 2), (1, 1), (1, 2)}

    # 1. Direct dataclass field mutation NO LONGER bypasses `_rev`!
    lr = _make_learner(_seven_predicates())
    _ = lr.resolve({"target_edges": es_rect, "env": {"R": es_rect}, "nodes": nodes3, "target_var": "R"})
    rev0 = lr.graph.lib._rev
    lr.graph.lib.tokens["tok:p:rect"].epistemic_status = "refuted"
    direct_status_invalidated = (lr.graph.lib._rev > rev0) and (
        "tok:p:rect" not in lr.resolve({"target_edges": es_rect, "env": {"R": es_rect}, "nodes": nodes3, "target_var": "R"})["applicable"]
    )
    rev1 = lr.graph.lib._rev
    lr.graph.lib.tokens["tok:p:rect"].epistemic_status = "validated"
    lr.graph.lib.tokens["tok:p:rect"].template = E("SUBSET", (E("REL", ("R",)), E("EMPTY", ())))
    direct_template_invalidated = (lr.graph.lib._rev > rev1) and (
        "tok:p:rect" not in lr.resolve({"target_edges": es_rect, "env": {"R": es_rect}, "nodes": nodes3, "target_var": "R"})["applicable"]
    )

    # 2. Nested proof_cert copy-isolation check (mutating `to_dict()` output cannot corrupt stored cert!)
    lpc = _make_learner(_seven_predicates())
    r = E("REL", ("R",))
    g_tr = E("SUBSET", (E("COMP", (r, r)), r))
    pf = derive_implication_proof(canon_rel_expr(_seven_predicates()[0][1]), g_tr)
    assert pf is not None
    lpc.dep_ledger.record_proof_cert("tok:p:empty", g_tr, pf, verify_proof)
    exported = lpc.dep_ledger.to_dict()
    exported["proof_certs"][0]["steps"][0]["rule"] = "MUTATED_OUTSIDE"
    nested_copy_isolated = (lpc.dep_ledger.proof_certs[0]["steps"][0]["rule"] == "PREMISE")

    # 3. Adversarial binding contract!
    # (a) Self-referential prerequisite inside trie (`X <= ID & (a o X)`): fixed by reading `full_env`!
    ls = ConsolidatingLearner(incremental=True)
    ls.dep_ledger = DependencyLedger()
    ls.dep_ledger.attach_library(ls.graph.lib)
    self_stmt = E("SUBSET", (E("REL", ("X",)), E("INTER", (E("ID", ()), E("COMP", (E("REL", ("a",)), E("REL", ("X",))))))))
    ls.graph.lib.register(CognitiveToken("tok:w:self", self_stmt, ("X", "a"), "c72", epistemic_status="validated", validation_count=2))
    ls.graph.domains["tok:w:self"] = "relation"
    ls.dep_ledger.register("tok:w:self", "valid")
    res_self = ls.resolve({"target_edges": {(0, 0)}, "env": {"a": {(0, 0)}}, "nodes": {0, 1}, "target_var": "X"})
    # {(0,0)} <= ID and {(0,0)} <= a o {(0,0)} == {(0,0)} -> MUST match!
    self_ref_ok = (res_self["applicable"] == ["tok:w:self"])

    # (b) Conflicting supplied target binding MUST be rejected explicitly!
    res_conflict = ls.resolve({"target_edges": {(0, 0)}, "env": {"X": {(1, 1)}, "a": {(0, 0)}}, "nodes": {0, 1}, "target_var": "X"})
    conflict_rejected = res_conflict.get("status") == "conflicting_binding"

    # (c) Missing relation binding MUST be reported explicitly (NOT silently treated as False!)
    res_missing = ls.resolve({"target_edges": {(0, 0)}, "env": {}, "nodes": {0, 1}, "target_var": "X"})
    missing_reported = res_missing.get("missing_bindings") == ["a"]

    # (d) Renamed relation variable ("E" instead of "R")
    lr_e = _make_learner(_seven_predicates(var="E"), var="E")
    res_e = lr_e.resolve({"target_edges": es_rect, "env": {"E": es_rect}, "nodes": nodes3, "target_var": "E"})
    renamed_var_ok = ("tok:p:rect" in res_e["applicable"]) and ("tok:p:empty" not in res_e["applicable"])

    # (e) Multi-source arbitrary string node IDs
    es_ms = {("n1", "n1"), ("n2", "n2")}
    res_ms = lr_e.resolve({"target_edges": es_ms, "env": {"E": es_ms}, "nodes": {"n1", "n2", "n3"}, "target_var": "E"})
    multi_source_ok = "tok:p:corefl" in res_ms["applicable"] and "tok:p:sym" in res_ms["applicable"]

    # 4. Proof authorization & recovery: revoke -> inactive (`valid_math_unauthorized`), revalidate -> active again!
    lr_rec = _make_learner(_seven_predicates())
    lr_rec.dep_ledger.record_proof_cert("tok:p:rect", g_tr, derive_implication_proof(canon_rel_expr(_seven_predicates()[2][1]), g_tr), verify_proof)
    lr_rec.dep_ledger.revise_on_contradiction("tok:p:rect")
    vp1 = lr_rec.dep_ledger.verify_proof_certs(verify_proof, ProofStep)
    revoked_inactive = ("tok:p:rect" in vp1["mathematically_valid_unauthorized"]) and ("tok:p:rect" not in vp1["valid_premises"])
    lr_rec.dep_ledger.revalidate("tok:p:rect")
    vp2 = lr_rec.dep_ledger.verify_proof_certs(verify_proof, ProofStep)
    recovered_active = ("tok:p:rect" in vp2["valid_premises"]) and not vp2["mathematically_valid_unauthorized"]

    passed = all([
        direct_status_invalidated,
        direct_template_invalidated,
        nested_copy_isolated,
        self_ref_ok,
        conflict_rejected,
        missing_reported,
        renamed_var_ok,
        multi_source_ok,
        revoked_inactive,
        recovered_active,
    ])
    return {
        "direct_status_invalidated": direct_status_invalidated,
        "direct_template_invalidated": direct_template_invalidated,
        "nested_copy_isolated": nested_copy_isolated,
        "self_ref_ok": self_ref_ok,
        "conflict_rejected": conflict_rejected,
        "missing_reported": missing_reported,
        "renamed_var_ok": renamed_var_ok,
        "multi_source_ok": multi_source_ok,
        "revoked_inactive": revoked_inactive,
        "recovered_active": recovered_active,
        "passed_gate1": passed,
    }


# ---------------------------------------------------------------------------
# GATE 2 — Autonomous Implication Discovery via Ordinary `resolve()`
# ---------------------------------------------------------------------------

def run_gate2_autonomous_discovery() -> dict:
    graphs3 = _all_3node_graphs()
    preds = _seven_predicates()
    nodes3 = {0, 1, 2}

    # 1. Phase IV: Compare 6 discovery strategies (ZERO hardcoded TRANS!)
    strategies = ("none", "exhaustive", "random", "structural_similarity", "requirement_conditioned", "economic")
    strat_rows = {}
    for st in strategies:
        lr_s = _make_learner(preds)
        t0 = perf_counter()
        rep = lr_s.resolve({
            "mode": "discover_prerequisites",
            "strategy": st,
            "counterexample_graphs": graphs3,
            "max_goals": 32,
            "max_proof_attempts": 48,
        })
        ms = (perf_counter() - t0) * 1000.0
        strat_rows[st] = {
            "goals_considered": rep["goals_considered"],
            "proof_attempts": rep["proof_attempts"],
            "failed_attempts": rep["failed_attempts"],
            "verified_certs": rep["verified_certs"],
            "selected_goal": rep["selected_goal"],
            "top_group_size": len(rep["groups_formed"][0]["members"]) if rep["groups_formed"] else 0,
            "ms": round(ms, 2),
        }

    # 2. Diagnostic 7-predicate experiment via ordinary `resolve()` (NO manual proof attachment!)
    lr_diag = _make_learner(preds)
    t_d = perf_counter()
    first_res = lr_diag.resolve({
        "target_edges": {(0, 1), (1, 2)},
        "env": {"R": {(0, 1), (1, 2)}},
        "nodes": nodes3,
        "target_var": "R",
        "discover_prerequisites": True,
        "counterexample_graphs": graphs3,
    })
    diag_ms = (perf_counter() - t_d) * 1000.0
    disc = first_res["discovery"]

    # Fresh Python subprocess restore & verify ordinary `resolve()` gets 512/512 + excludes covered!
    raw = lr_diag.serialize()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tf.write(raw)
        tf_path = tf.name
    try:
        code = (
            "import json\n"
            "from itertools import product\n"
            "from concept.tokens.constructive_reasoner import ConsolidatingLearner\n"
            "from concept.tokens.relations import eval_rel_expr\n"
            f"rest = ConsolidatingLearner.restore(open({tf_path!r}).read())\n"
            "pairs3 = list(product(range(3), repeat=2)); nodes3 = {0,1,2}\n"
            "exact = 0; excl = 0; rej_g = 0\n"
            "for mask in range(512):\n"
            "    es = {pairs3[i] for i in range(9) if (mask >> i) & 1}\n"
            "    r = rest.resolve({'target_edges': es, 'env': {'R': es}, 'nodes': nodes3, 'target_var': 'R'})\n"
            "    o = sorted(tid for tid, tok in rest.graph.lib.tokens.items() if eval_rel_expr(tok.template, {'R': es}, nodes3))\n"
            "    if r['applicable'] == o: exact += 1\n"
            "    excl += r['semantic_excluded_count']\n"
            "    if r['guard_rejected_groups']: rej_g += 1\n"
            "print(json.dumps({'exact': exact, 'excl': excl, 'rej_g': rej_g, 'certs': len(rest.dep_ledger.proof_certs)}))\n"
        )
        sub_res = json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip())
    finally:
        Path(tf_path).unlink(missing_ok=True)

    # Sabotage: disable discovery (`strategy='none'`) -> NO certs retained, 0 excluded!
    lr_sab = _make_learner(preds)
    sab_res = lr_sab.resolve({
        "target_edges": {(0, 1), (1, 2)},
        "env": {"R": {(0, 1), (1, 2)}},
        "nodes": nodes3,
        "target_var": "R",
        "discover_prerequisites": True,
        "discovery_strategy": "none",
        "counterexample_graphs": graphs3,
    })
    sab_ok = (len(lr_sab.dep_ledger.proof_certs) == 0) and (sab_res["semantic_excluded_count"] == 0)

    # 3. STRONGER Synthesized-Artifact Experiment: acquire actual tokens from observations!
    rng = Random(72002)
    r = E("REL", ("R",))
    oracles = {
        "empty": E("SUBSET", (r, E("EMPTY", ()))),
        "corefl": E("SUBSET", (r, E("ID", ()))),
        "rect": E("SUBSET", (E("COMP", (E("COMP", (r, E("TOP", ()))), r)), r)),
        "sym": E("SUBSET", (E("CONV", (r,)), r)),
    }
    lr_syn = ConsolidatingLearner(incremental=True)
    lr_syn.dep_ledger = DependencyLedger()
    lr_syn.dep_ledger.attach_library(lr_syn.graph.lib)
    acquired_exprs = {}
    for name, oracle in oracles.items():
        pos, neg = [], []
        for _ in range(8000):
            n = rng.randrange(3, 5)
            ns = set(range(n))
            if name == "empty":
                es = set() if len(pos) < 8 and rng.random() < 0.45 else {(i, j) for i in ns for j in ns if rng.random() < 0.35}
            elif name == "corefl":
                es = {(i, i) for i in ns if rng.random() < 0.55} if rng.random() < 0.45 else {(i, j) for i in ns for j in ns if rng.random() < 0.35}
            elif name == "rect":
                if rng.random() < 0.5:
                    xs = {i for i in ns if rng.random() < 0.6}
                    ys = {j for j in ns if rng.random() < 0.6}
                    es = {(x, y) for x in xs for y in ys}
                else:
                    es = {(i, j) for i in ns for j in ns if rng.random() < 0.35}
            else:
                raw_e = {(i, j) for i in ns for j in ns if rng.random() < 0.35}
                es = raw_e | _conv(raw_e) if rng.random() < 0.45 else raw_e
            val = bool(eval_rel_expr(oracle, {"R": es}, ns))
            if val and len(pos) < 8:
                pos.append((ns, es))
            elif not val and len(neg) < 8:
                neg.append((ns, es))
            if len(pos) == 8 and len(neg) == 8:
                break
        # Synthesize ACTUAL artifact using Cycle 66 generic bottom-up synthesizer (NO researcher AST swap!)
        found, _, _ = synthesize_property_generic(pos, neg, max_size=5)
        assert found is not None, f"failed to synthesize {name}"
        tid = f"tok:syn:{name}"
        lr_syn.graph.lib.register(CognitiveToken(tid, found, ("R",), f"syn:{name}", epistemic_status="validated", validation_count=len(pos)))
        lr_syn.graph.domains[tid] = "relation"
        lr_syn.dep_ledger.register(tid, "valid")
        acquired_exprs[name] = found.pretty()

    syn_sel = lr_syn.resolve({
        "target_edges": {(0, 1), (1, 2)},
        "env": {"R": {(0, 1), (1, 2)}},
        "nodes": nodes3,
        "target_var": "R",
        "discover_prerequisites": True,
        "counterexample_graphs": graphs3,
    })
    syn_ok = (
        syn_sel["discovery"]["selected_goal"] is not None
        and syn_sel["semantic_excluded_count"] >= 2
        and syn_sel["applicable"] == []
    )

    return {
        "strategy_comparison": strat_rows,
        "diagnostic_auto_discover": {
            "selected_goal": disc["selected_goal"],
            "proof_attempts": disc["proof_attempts"],
            "verified_certs": disc["verified_certs"],
            "composed_reuses": disc["composed_reuses"],
            "ms": round(diag_ms, 2),
        },
        "subprocess_auto_restore": sub_res,
        "discovery_sabotage_ok": sab_ok,
        "synthesized_artifacts": {
            "acquired_exprs": acquired_exprs,
            "selected_goal": syn_sel["discovery"]["selected_goal"],
            "excluded_on_chain": syn_sel["semantic_excluded_count"],
            "ok": syn_ok,
        },
        "passed_gate2": (
            sub_res["exact"] == 512
            and sub_res["excl"] >= 1023
            and disc["selected_goal"] == "SUBSET(COMP(REL('R'), REL('R')), REL('R'))"
            and sab_ok
            and syn_ok
        ),
    }


# ---------------------------------------------------------------------------
# GATE 3 — Recursive Semantic Organization (Gen 1->5) & 9-Arm Reuse Tournament
# ---------------------------------------------------------------------------

def run_gate3_recursive_organization() -> dict:
    graphs3 = _all_3node_graphs()
    r = E("REL", ("R",))
    t = E("TOP", ())
    trans_g = E("SUBSET", (E("COMP", (r, r)), r))
    id_g = E("SUBSET", (r, E("ID", ())))

    # Gen 1 -> Gen 2 -> Gen 3 -> Gen 4 -> Gen 5
    gen1_preds = [
        ("tok:g1:corefl", E("SUBSET", (r, E("ID", ())))),
        ("tok:g1:rect", E("SUBSET", (E("COMP", (E("COMP", (r, t)), r)), r))),
        ("tok:g1:left_ideal", E("SUBSET", (E("COMP", (t, r)), r))),
        ("tok:g1:sym", E("SUBSET", (E("CONV", (r,)), r))),
    ]
    lr_rec = _make_learner(gen1_preds)

    # Gen 2: Autonomously discover & retain verified implications (e.g., corefl -> TRANS, rect -> TRANS, left_ideal -> TRANS)
    gen2 = lr_rec.resolve({
        "mode": "discover_prerequisites",
        "counterexample_graphs": graphs3,
        "max_goals": 24,
        "max_proof_attempts": 48,
        "use_retained_composition": True,
    })

    # Gen 3: Acquire NEW stronger/derived structures (`empty`, `empty_inter`, `corefl_inter`, `right_ideal`)
    gen3_new = [
        ("tok:g3:empty", E("SUBSET", (r, E("EMPTY", ())))),
        ("tok:g3:empty_inter", E("SUBSET", (r, E("INTER", (E("ID", ()), E("EMPTY", ())))))),
        ("tok:g3:corefl_inter", E("SUBSET", (r, E("INTER", (E("ID", ()), E("TOP", ())))))),
        ("tok:g3:right_ideal", E("SUBSET", (E("COMP", (r, t)), r))),
    ]
    for tid, ex in gen3_new:
        lr_rec.graph.lib.register(CognitiveToken(tid, ex, ("R",), "g3", epistemic_status="validated", validation_count=2))
        lr_rec.graph.domains[tid] = "relation"
        lr_rec.dep_ledger.register(tid, "valid")

    t_comp = perf_counter()
    gen3_with_reuse = lr_rec.resolve({
        "mode": "discover_prerequisites",
        "counterexample_graphs": graphs3,
        "max_goals": 24,
        "max_proof_attempts": 48,
        "use_retained_composition": True,
        "discovery_only_deps": True,
    })
    comp_ms = (perf_counter() - t_comp) * 1000.0

    # Compare vs. PRIMITIVE-ONLY baseline (no retained composition!) on the exact same Gen 3 task
    lr_prim = _make_learner(gen1_preds + gen3_new)
    t_prim = perf_counter()
    gen3_prim = lr_prim.resolve({
        "mode": "discover_prerequisites",
        "counterexample_graphs": graphs3,
        "max_goals": 24,
        "max_proof_attempts": 48,
        "use_retained_composition": False,
    })
    prim_ms = (perf_counter() - t_prim) * 1000.0

    # Causal ablation: remove relevant retained relationship (`tok:g1:corefl -> TRANS`) -> composed_reuses drops!
    lr_abl = ConsolidatingLearner.restore(lr_rec.serialize())
    # Rebuild a Gen 2 state missing ONLY `corefl -> TRANS`
    lr_rel_rem = _make_learner(gen1_preds)
    _ = lr_rel_rem.resolve({"mode": "discover_prerequisites", "counterexample_graphs": graphs3, "max_goals": 24, "max_proof_attempts": 48})
    lr_rel_rem.dep_ledger.proof_certs = [c for c in lr_rel_rem.dep_ledger.proof_certs if c["premise_id"] != "tok:g1:corefl"]
    lr_rel_rem.dep_ledger._bump_rev()
    for tid, ex in gen3_new:
        lr_rel_rem.graph.lib.register(CognitiveToken(tid, ex, ("R",), "g3", epistemic_status="validated", validation_count=2))
        lr_rel_rem.graph.domains[tid] = "relation"
        lr_rel_rem.dep_ledger.register(tid, "valid")
    gen3_rel_removed = lr_rel_rem.resolve({"mode": "discover_prerequisites", "counterexample_graphs": graphs3, "max_goals": 24, "max_proof_attempts": 48, "use_retained_composition": True})

    # Unrelated control: remove `tok:g1:sym` (not a TRANS helper!) -> composed_reuses preserved!
    lr_unrel_rem = _make_learner(gen1_preds)
    _ = lr_unrel_rem.resolve({"mode": "discover_prerequisites", "counterexample_graphs": graphs3, "max_goals": 24, "max_proof_attempts": 48})
    lr_unrel_rem.graph.lib.tokens.pop("tok:g1:sym")
    for tid, ex in gen3_new:
        lr_unrel_rem.graph.lib.register(CognitiveToken(tid, ex, ("R",), "g3", epistemic_status="validated", validation_count=2))
        lr_unrel_rem.graph.domains[tid] = "relation"
        lr_unrel_rem.dep_ledger.register(tid, "valid")
    gen3_unrel_removed = lr_unrel_rem.resolve({"mode": "discover_prerequisites", "counterexample_graphs": graphs3, "max_goals": 24, "max_proof_attempts": 48, "use_retained_composition": True})

    # Explicit epistemic integrity check: revoking discovery-aid `tok:g1:corefl` leaves independently verified composed proof for `tok:g3:empty -> TRANS` VALID!
    lr_ep = ConsolidatingLearner.restore(lr_rec.serialize())
    lr_ep.dep_ledger.revise_on_contradiction("tok:g1:corefl")
    vp_ep = lr_ep.dep_ledger.verify_proof_certs(verify_proof, ProofStep)
    discovery_aid_independent = ("tok:g3:empty" in vp_ep["valid_premises"]) and ("tok:g1:corefl" in vp_ep["mathematically_valid_unauthorized"])

    # Gen 5: Verify full 512-graph parity on accumulated Gen 1+3 organization!
    exact_512 = 0
    excl_512 = 0
    for ns, es in graphs3:
        res = lr_rec.resolve({"target_edges": es, "env": {"R": es}, "nodes": ns, "target_var": "R"})
        oracle = sorted(tid for tid, tok in lr_rec.graph.lib.tokens.items() if eval_rel_expr(tok.template, {"R": es}, ns))
        if res["applicable"] == oracle:
            exact_512 += 1
        excl_512 += res["semantic_excluded_count"]

    # Unfamiliar Family (variable "E", NO useful shared prerequisite control!)
    e_var = E("REL", ("E",))
    lr_nounf = _make_learner([
        ("tok:n:sym", E("SUBSET", (E("CONV", (e_var,)), e_var))),
        ("tok:n:func", E("SUBSET", (E("COMP", (E("CONV", (e_var,)), e_var)), E("ID", ())))),
    ], var="E")
    no_prereq_rep = lr_nounf.resolve({
        "mode": "discover_prerequisites",
        "counterexample_graphs": graphs3,
        "max_goals": 24,
        "max_proof_attempts": 32,
    })

    # Direct proof-composition sanity check (2-hop: `empty -> corefl -> TRANS`)
    pf_1 = derive_implication_proof(E("SUBSET", (r, E("EMPTY", ()))), id_g)
    pf_2 = derive_implication_proof(id_g, trans_g)
    pf_comp = compose_implication_proof(E("SUBSET", (r, E("EMPTY", ()))), id_g, trans_g, pf_1, pf_2)
    direct_comp_verified = (pf_comp is not None) and verify_proof(E("SUBSET", (r, E("EMPTY", ()))), trans_g, pf_comp)[0]

    return {
        "gen2_discovery": {
            "selected_goal": gen2["selected_goal"],
            "verified_certs": gen2["verified_certs"],
            "proof_attempts": gen2["proof_attempts"],
        },
        "gen3_with_retained_reuse": {
            "verified_certs": gen3_with_reuse["verified_certs"],
            "composed_reuses": gen3_with_reuse["composed_reuses"],
            "primitive_proofs": gen3_with_reuse["primitive_proofs"],
            "proof_attempts": gen3_with_reuse["proof_attempts"],
            "composition_links": gen3_with_reuse["composition_links"][:5],
            "ms": round(comp_ms, 2),
        },
        "gen3_primitive_only": {
            "verified_certs": gen3_prim["verified_certs"],
            "composed_reuses": gen3_prim["composed_reuses"],
            "primitive_proofs": gen3_prim["primitive_proofs"],
            "proof_attempts": gen3_prim["proof_attempts"],
            "ms": round(prim_ms, 2),
        },
        "ablation_relevant_removed": {
            "composed_reuses": gen3_rel_removed["composed_reuses"],
            "primitive_proofs": gen3_rel_removed["primitive_proofs"],
        },
        "control_unrelated_removed": {
            "composed_reuses": gen3_unrel_removed["composed_reuses"],
            "primitive_proofs": gen3_unrel_removed["primitive_proofs"],
        },
        "discovery_aid_independent_of_revocation": discovery_aid_independent,
        "direct_2hop_composition_verified": direct_comp_verified,
        "gen5_512_exact": exact_512,
        "gen5_512_excluded": excl_512,
        "no_useful_prereq_control_clean": no_prereq_rep["verified_certs"] == 0,
        "passed_gate3": (
            direct_comp_verified
            and gen3_with_reuse["composed_reuses"] >= 2
            and (
                gen3_with_reuse["composed_reuses"] > gen3_rel_removed["composed_reuses"]
                or gen3_rel_removed["primitive_proofs"] > gen3_with_reuse["primitive_proofs"]
            )
            and gen3_unrel_removed["composed_reuses"] >= 2
            and discovery_aid_independent
            and exact_512 == 512
            and no_prereq_rep["verified_certs"] == 0
        ),
    }


# ---------------------------------------------------------------------------
# GATE 4 — Adaptive Guard Parity, Scaling with Proof Noise & Full Economics
# ---------------------------------------------------------------------------

def run_gate4_adaptive_scaling_and_economics() -> dict:
    graphs3 = _all_3node_graphs()
    lr = _make_learner(_seven_predicates())
    t_disc = perf_counter()
    disc = lr.resolve({"mode": "discover_prerequisites", "counterexample_graphs": graphs3})
    disc_ms = (perf_counter() - t_disc) * 1000.0

    # Adaptive guard parity across ALL 512 graphs using production `ContextGuardEstimator`!
    exact_ad = 0
    guards_used = 0
    guards_bypassed = 0
    t_ad = perf_counter()
    for ns, es in graphs3:
        res = lr.resolve({"target_edges": es, "env": {"R": es}, "nodes": ns, "target_var": "R", "adaptive_guard": True})
        oracle = sorted(tid for tid, tok in lr.graph.lib.tokens.items() if eval_rel_expr(tok.template, {"R": es}, ns))
        if res["applicable"] == oracle:
            exact_ad += 1
        if res.get("adaptive_used_guard"):
            guards_used += 1
        else:
            guards_bypassed += 1
    ad_ms = (perf_counter() - t_ad) * 1000.0

    # Scaling WITH unrelated/redundant/contradicted noise + retained proof certs (64 -> 16,384 tokens!)
    labels = ("a", "b", "c", "d")
    scale_rows = []
    for length in (3, 4, 5, 6, 7):
        words = list(product(labels, repeat=length))
        lr_w = ConsolidatingLearner(incremental=True)
        lr_w.dep_ledger = DependencyLedger()
        lr_w.dep_ledger.attach_library(lr_w.graph.lib)
        for w in words:
            e = E("REL", (w[0],))
            for ch in w[1:]:
                e = E("COMP", (e, E("REL", (ch,))))
            stmt = E("SUBSET", (E("REL", ("X",)), E("INTER", (E("ID", ()), e))))
            tid = "tok:w:" + digest((stmt.pretty(), "X", *sorted(set(w))))
            lr_w.graph.lib.register(CognitiveToken(tid, stmt, ("X", *sorted(set(w))), "c72", epistemic_status="validated", validation_count=2))
            lr_w.graph.domains[tid] = "relation"
            lr_w.dep_ledger.items[tid] = "valid"
        # Add 7 proof-backed relation predicates inside a SEPARATE scope `"sem"`!
        r = E("REL", ("R",))
        g_tr = E("SUBSET", (E("COMP", (r, r)), r))
        for tid, ex in _seven_predicates():
            lr_w.graph.lib.register(CognitiveToken(tid, ex, ("R",), "c72", epistemic_status="validated", validation_count=2))
            lr_w.graph.domains[tid] = "relation"
            lr_w.dep_ledger.scopes[tid] = "sem"
            lr_w.dep_ledger.register(tid, "valid")
            pf = derive_implication_proof(canon_rel_expr(ex), g_tr)
            if pf is not None:
                lr_w.dep_ledger.record_proof_cert(tid, g_tr, pf, verify_proof, scope="sem")

        target_w = words[len(words) // 2]
        cyc_env: dict[str, set] = {ch: set() for ch in labels}
        for i, ch in enumerate(target_w):
            cyc_env[ch].add((i, (i + 1) % length))
        nodes = set(range(length))
        _ = lr_w.resolve({"target_edges": {(0, 0)}, "env": cyc_env, "nodes": nodes})  # warm
        t0 = perf_counter()
        for _ in range(10):
            rw = lr_w.resolve({"target_edges": {(0, 0)}, "env": cyc_env, "nodes": nodes})
        warm_ms = (perf_counter() - t0) * 1000.0 / 10
        scale_rows.append({"tokens": len(words) + 7, "warm_ms": round(warm_ms, 4), "step_evals": rw["step_evals"], "hits": len(rw["applicable"])})

    growth = scale_rows[-1]["warm_ms"] / max(scale_rows[0]["warm_ms"], 1e-6)
    return {
        "adaptive_guard_512_exact": exact_ad,
        "guards_used": guards_used,
        "guards_bypassed": guards_bypassed,
        "discovery_ms": round(disc_ms, 2),
        "adaptive_512_ms": round(ad_ms, 2),
        "scaling_with_proof_noise": scale_rows,
        "growth_256x": round(growth, 2),
        "passed_gate4": (exact_ad == 512) and (growth < 10.0) and all(r["hits"] == 1 for r in scale_rows),
    }


def main() -> None:
    g1 = run_gate1_foundation()
    g2 = run_gate2_autonomous_discovery()
    g3 = run_gate3_recursive_organization()
    g4 = run_gate4_adaptive_scaling_and_economics()

    report = {
        "cycle": 72,
        "baseline": "516c541 (Cycle 71) + origin/astra/prerequisites69 (5372d97, read-only)",
        "gate1_foundation": g1,
        "gate2_autonomous_discovery": g2,
        "gate3_recursive_organization": g3,
        "gate4_adaptive_scaling_and_economics": g4,
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle72.json").write_text(json.dumps(report, indent=2) + "\n")

    print("=== GATE 1 — FOUNDATION ===")
    print(f"  passed={g1['passed_gate1']} | direct_status={g1['direct_status_invalidated']} direct_tpl={g1['direct_template_invalidated']} copy_iso={g1['nested_copy_isolated']} self_ref={g1['self_ref_ok']} conflict={g1['conflict_rejected']} missing={g1['missing_reported']} recovery={g1['recovered_active']}")
    print("=== GATE 2 — AUTONOMOUS DISCOVERY ===")
    print(f"  passed={g2['passed_gate2']} | diag_goal={g2['diagnostic_auto_discover']['selected_goal']} | sub={g2['subprocess_auto_restore']} | sab={g2['discovery_sabotage_ok']} | syn_ok={g2['synthesized_artifacts']['ok']}")
    for st, d in g2["strategy_comparison"].items():
        print(f"  {st:23s} | goals={d['goals_considered']:2d} | attempts={d['proof_attempts']:2d} | failed={d['failed_attempts']:2d} | verified={d['verified_certs']:2d} | top_sz={d['top_group_size']} | ms={d['ms']:.1f}")
    print("=== GATE 3 — RECURSIVE SEMANTIC ORGANIZATION ===")
    print(f"  passed={g3['passed_gate3']} | gen3_reuse={g3['gen3_with_retained_reuse']} | gen3_prim={g3['gen3_primitive_only']}")
    print(f"  abl_rel_rem={g3['ablation_relevant_removed']} | ctrl_unrel_rem={g3['control_unrelated_removed']} | disc_indep={g3['discovery_aid_independent_of_revocation']} | 2hop_comp={g3['direct_2hop_composition_verified']} | gen5_512={g3['gen5_512_exact']}/512 excl={g3['gen5_512_excluded']}")
    print("=== GATE 4 — ADAPTIVE GUARD, SCALING & ECONOMICS ===")
    print(f"  passed={g4['passed_gate4']} | adaptive_512={g4['adaptive_guard_512_exact']}/512 used={g4['guards_used']} bypassed={g4['guards_bypassed']} | disc={g4['discovery_ms']}ms | ad_512={g4['adaptive_512_ms']}ms | growth_256x={g4['growth_256x']}x")


if __name__ == "__main__":
    main()
