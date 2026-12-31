"""Cycle 110 & Foundations 110 — Hardened Experimental Harness (`run_all.py`).

Post-audit build addressing all 28 pre-lock review items:
- Deterministic SHA-256 permutation seeds (zero Python salted `hash(...)`).
- Per-rep randomized arm order with `gc.collect()` before every timed call.
- Heavy C++ (`alg.highs_milp`) strictly separated from sub-ms pure-Python timing blocks.
- `compute_structural_features(m)` billed honestly to selectors (`concept_applicability`,
  `concept_conductivity`, `conv_feature_selector`)!
- `fixed_best_general` chosen strictly on disjoint training split (`quark-c110-train:*`).
- `conv_portfolio` uses true round-robin time-slicing (`k * min`) over cheapest-prior eligible pair.
- Per-stratum `distractor_retrieval_savings` and per-size `S5` `ind_decomp_vs_nodecomp` (zero pseudo-replication!).
- Complete raw JSONL logging of witnesses, lifecycle timings, `S5`/`S6`/`S7`/`S8`/`F110` for full `verify.py` replay.
"""
from __future__ import annotations

import argparse
import gc
import gzip
import hashlib
import json
import pickle
import random
import statistics
import sys
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "synthetic", HERE):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from backends import solve_dp_chain, solve_factored_csp, solve_highs_milp, solve_var_elim
from binder import bind_law_roles, retrieve_relevant_subgraph
from compose import (
    RelationalThreadV2,
    ScopedMemo,
    imperative_orchestrate,
    run_composed_pipeline,
    run_online_adaptation_test,
    solve_hybrid_world,
)
from equiv import default_equiv_tasks, derive_and_verify_equiv
from formulator import formulate_problem
from ir import FactWorld, FormulatedModel, IRConstraint, VarSpec, compute_structural_features
from knowledge import load_packs, write_and_verify_packs
from lowering import analyze_and_verify_lowering
from oracle import (
    oracle_solve_factworld_exact,
    oracle_verify_transitions,
    verify_model_witness_raw,
    verify_topology_witness,
)
from selector import (
    concept_applicability_pick,
    conv_feature_pick,
    dispatch_solver,
    eligible_solver_ids,
    researcher_domain_dispatch,
    structure_signature,
    train_selectors,
)
from worlds import (
    PILOT_SEEDS,
    build_seeds,
    make_binding_challenges,
    make_budget_factworld,
    make_circuit_factworld,
    make_lowering_suite,
    make_mechanics_factworld,
    make_topology_model,
)


def _det_seed(*parts: Any) -> int:
    s = "|".join(str(x) for x in parts)
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], "big") % (2**31 - 1)


def _median(xs: list[float]) -> float:
    return round(float(statistics.median(xs)), 4) if xs else 0.0


def _bootstrap_savings(base: list[float], cand: list[float], n_boot: int = 10000) -> dict[str, Any]:
    assert len(base) == len(cand)
    rng = random.Random(2026110)
    pcts = [100.0 * (b - c) / b for b, c in zip(base, cand) if b > 0]
    if not pcts:
        return {"n": 0, "median_base_ms": 0.0, "median_cand_ms": 0.0, "median_savings_pct": 0.0, "ci95_lo_pct": 0.0, "ci95_hi_pct": 0.0}
    med = float(statistics.median(pcts))
    boots = []
    n = len(pcts)
    for _ in range(n_boot):
        samp = [pcts[rng.randrange(n)] for _ in range(n)]
        boots.append(float(statistics.median(samp)))
    boots.sort()
    return {
        "n": n,
        "median_base_ms": _median(base),
        "median_cand_ms": _median(cand),
        "median_savings_pct": round(med, 3),
        "ci95_lo_pct": round(boots[int(0.025 * n_boot)], 3),
        "ci95_hi_pct": round(boots[int(0.975 * n_boot)], 3),
    }


def _time_paired_reps(arm_fns: dict[str, Any], reps: int, base_seed: int) -> tuple[dict[str, Any], dict[str, float]]:
    """Run paired arms with per-rep deterministic randomized order and `gc.collect()` per call!"""
    names = list(arm_fns.keys())
    per_arm_t: dict[str, list[float]] = {k: [] for k in names}
    last_res: dict[str, Any] = {}
    for r in range(reps):
        ord_r = list(names)
        random.Random(_det_seed(base_seed, r)).shuffle(ord_r)
        for k in ord_r:
            gc.collect()
            t0 = time.perf_counter()
            last_res[k] = arm_fns[k]()
            per_arm_t[k].append((time.perf_counter() - t0) * 1000.0)
    return last_res, {k: float(statistics.median(per_arm_t[k])) for k in names}


def _human_oracle_formulate(fw: FactWorld) -> FormulatedModel:
    """Reference ceiling arm A: researcher manually writes exact `FormulatedModel`."""
    vars_m: dict[str, VarSpec] = {}
    cost_vars: dict[str, int] = {}
    cons: list[IRConstraint] = []
    for p in fw.props:
        if p.unit in ("rgb", "tag", "idx", "K", "mm_unused", "note", "label"):
            continue
        if p.kind == "fixed_fact":
            vars_m[p.prop_id] = VarSpec(p.prop_id, frozenset({p.value}), "fixed_fact", p.unit, p.value, p.prop_id, "human_oracle")  # type: ignore[arg-type]
        elif p.kind == "mutable_state":
            iv = p.initial if p.initial is not None else p.domain[0]
            vars_m[p.prop_id] = VarSpec(p.prop_id, frozenset(p.domain), "decision_var", p.unit, iv, p.prop_id, "human_oracle")
            cost_vars[p.prop_id] = iv
        elif p.kind == "unknown_obs":
            vars_m[p.prop_id] = VarSpec(p.prop_id, frozenset(p.domain), "unknown_obs", p.unit, None, p.prop_id, "human_oracle")
    limit = None
    routes: list[tuple[str, int]] = []
    for obj in fw.objectives:
        if obj.limit is not None:
            limit = obj.limit
        routes.extend(obj.routes)
        if obj.law_id == "law.weighted_balance.v1":
            for se in obj.scope_entities:
                pe = [e.dst for e in fw.edges if e.src == se and e.rel_tag == "has_origin"][0]
                pv = [p for p in fw.props if p.entity_id == pe and p.unit == "m"][0].prop_id
                mems = [e.src for e in fw.edges if e.dst == se and e.rel_tag == "member_of"]
                terms = []
                vs = {pv}
                for me in mems:
                    fp = [p for p in fw.props if p.entity_id == me and p.unit == "N"][0]
                    xp = [p for p in fw.props if p.entity_id == me and p.unit == "m"][0]
                    vs.add(xp.prop_id)
                    if fp.kind == "unknown_obs":
                        vs.add(fp.prop_id); terms.append((fp.prop_id, xp.prop_id))
                    else:
                        terms.append((int(fp.value), xp.prop_id))  # type: ignore[arg-type]
                cons.append(IRConstraint(f"bal:{se}", "eq_sum_moment", (tuple(terms), pv), frozenset(vs), obj.law_id, "exact", "human_oracle"))
            for p in fw.props:
                if p.unit == "m_bound":
                    xp = [q for q in fw.props if q.entity_id == p.entity_id and q.unit == "m"][0]
                    cons.append(IRConstraint(f"clr:{p.entity_id}", "abs_le", (xp.prop_id, 0, int(p.value)), frozenset({xp.prop_id}), "law.symmetric_clearance.v1", "exact", "human_oracle"))  # type: ignore[arg-type]
            for e in fw.edges:
                if e.rel_tag in ("exclusive_with", "coupled_with"):
                    pa = [p for p in fw.props if p.entity_id == [ed.dst for ed in fw.edges if ed.src == e.src and ed.rel_tag == "has_origin"][0] and p.unit == "m"][0].prop_id
                    pb = [p for p in fw.props if p.entity_id == [ed.dst for ed in fw.edges if ed.src == e.dst and ed.rel_tag == "has_origin"][0] and p.unit == "m"][0].prop_id
                    cons.append(IRConstraint(f"pr:{e.src}:{e.dst}", "neq_var" if e.rel_tag == "exclusive_with" else "eq_var", (pa, pb), frozenset({pa, pb}), "pair", "exact", "human_oracle"))
        elif obj.law_id == "law.linear_budget.v1":
            for se in obj.scope_entities:
                cap = [p for p in fw.props if p.entity_id == se and p.unit == "cap"][0].value
                mems = [e.src for e in fw.edges if e.dst == se and e.rel_tag == "member_of"]
                terms = []
                vs = set()
                for me in mems:
                    wp = [p for p in fw.props if p.entity_id == me and p.unit == "rate"][0].value
                    ap = [p for p in fw.props if p.entity_id == me and p.unit == "qty"][0].prop_id
                    terms.append((int(wp), ap)); vs.add(ap)  # type: ignore[arg-type]
                cons.append(IRConstraint(f"bud:{se}", "le_linear_sum", (tuple(terms), int(cap)), frozenset(vs), obj.law_id, "exact", "human_oracle"))  # type: ignore[arg-type]
    used = {v for c in cons for v in c.vars}
    m = FormulatedModel(fw.world_id, {v: vars_m[v] for v in sorted(used)}, tuple(cons), {v: cost_vars[v] for v in sorted(used) if v in cost_vars}, limit=limit, routes=tuple(routes))
    m.structural_features = compute_structural_features(m)
    return m


def _log_row(raw_f, rec: dict[str, Any]) -> None:
    raw_f.write(json.dumps(rec, sort_keys=True) + "\n")


def run_experiment(mode: str, seeds: list[int], reps: int, raw_path: Path, results_path: Path) -> dict[str, Any]:
    t_wall0 = time.perf_counter()
    t_load0 = time.perf_counter()
    laws, rewrites, algs, domains_meta = load_packs()
    pack_load_ms = round((time.perf_counter() - t_load0) * 1000.0, 3)

    # Disjoint training set (`quark-c110-train:*`) covering ALL structural families!
    train_seeds = build_seeds("quark-c110-train", 8)
    train_models: list[FormulatedModel] = []
    for ts in train_seeds:
        for topo, n in (
            ("independent", 12), ("independent", 24), ("chain", 16), ("chain", 32), ("tree", 12),
            ("bounded_tw_ladder", 12), ("sparse_cycle", 12),
            ("dense_coupled", 12), ("dense_coupled", 16), ("bilinear_nonlin", 12),
        ):
            train_models.append(make_topology_model(topo, n, ts))
    cond_model, conv_table, best_fixed_general = train_selectors(train_models, algs)

    with open(raw_path, "w") as raw_f:
        # -------------------------------------------------------------------
        # Suite 1: Autonomous Formulation & Same-Backend Isolation (`H1`, `C6`)
        # -------------------------------------------------------------------
        s1_strata = (
            ("mech_indep_2", lambda s: make_mechanics_factworld("indep_2", s)),
            ("mech_indep_2_relabeled_d20", lambda s: make_mechanics_factworld("indep_2", s, distractors=20, relabel=True)),
            ("mech_shared_comp", lambda s: make_mechanics_factworld("shared_comp", s)),
            ("mech_shared_res", lambda s: make_mechanics_factworld("shared_res", s)),
            ("mech_coupled_eq", lambda s: make_mechanics_factworld("coupled_eq", s)),
            ("mech_alternatives", lambda s: make_mechanics_factworld("alternatives", s)),
            ("mech_unknown_force", lambda s: make_mechanics_factworld("unknown_force", s)),
            ("scheduling_budget", lambda s: make_budget_factworld("scheduling", s, 4, distractors=15, relabel=True)),
            ("resource_alloc_budget", lambda s: make_budget_factworld("resource_alloc", s, 5, distractors=20, relabel=True)),
        )
        s1_ok = 0
        s1_tot = 0
        s1_invalid = 0
        s1_opt_mismatch = 0
        s1_unk_conflated = 0
        s1_alt_lost = 0
        s1_milp_parity = [0, 0]
        s1_equiv_reuse = [0, 0]
        s1_summary: dict[str, dict[str, Any]] = {}
        equiv_cache: dict[str, Any] = {}
        lifecycle_samples: dict[str, list[float]] = defaultdict(list)

        for sname, gen in s1_strata:
            exact_cnt = 0
            solved_cnt = 0
            f_ms_c: list[float] = []
            f_ms_s: list[float] = []
            irr_c: list[int] = []
            irr_s: list[int] = []
            for sd in seeds:
                fw = gen(sd)
                o_st, o_cost, _ = oracle_solve_factworld_exact(fw)
                res_f, tm_f = _time_paired_reps(
                    {
                        "concept": lambda: formulate_problem(fw, laws, rewrites, indexed=True),
                        "scan": lambda: formulate_problem(fw, laws, rewrites, indexed=False),
                    },
                    reps, _det_seed("S1", sname, sd),
                )
                out_c, out_s = res_f["concept"], res_f["scan"]
                f_ms_c.append(tm_f["concept"]); f_ms_s.append(tm_f["scan"])
                irr_c.append(out_c.metrics["irrelevant_props"])
                irr_s.append(out_s.metrics["irrelevant_props"])
                for tk, tv in out_c.timings_ms.items():
                    lifecycle_samples[tk].append(tv)

                s1_tot += 1
                if out_c.status != "ok" or out_c.model is None:
                    continue
                for p in fw.props:
                    if p.kind == "unknown_obs" and p.prop_id in out_c.model.variables:
                        if out_c.model.variables[p.prop_id].var_class != "unknown_obs":
                            s1_unk_conflated += 1

                h_model = _human_oracle_formulate(fw)
                hc_st, hc_cost, _, _ = solve_factored_csp(h_model)
                t_e0 = time.perf_counter()
                cc_st, cc_cost, cc_a, _ = solve_factored_csp(out_c.model)
                lifecycle_samples["execute_ms"].append((time.perf_counter() - t_e0) * 1000.0)
                route_used = cc_a.get("__route__") if (isinstance(cc_a, dict) and "__route__" in cc_a) else None
                w_ok = True
                if cc_st == "solved":
                    solved_cnt += 1
                    t_v0 = time.perf_counter()
                    w_ok, _ = verify_model_witness_raw(fw, None if route_used else cc_a, cc_cost, route_name=route_used)
                    lifecycle_samples["verify_ms"].append((time.perf_counter() - t_v0) * 1000.0)
                    if not w_ok:
                        s1_invalid += 1
                if o_st != cc_st or o_cost != cc_cost or hc_st != cc_st or hc_cost != cc_cost:
                    s1_opt_mismatch += 1
                elif w_ok:
                    exact_cnt += 1
                    s1_ok += 1
                if sname == "mech_alternatives" and o_st == "solved" and cc_st != "solved":
                    s1_alt_lost += 1

                milp_ok_flag = None
                if out_c.model.structural_features.get("is_linear_milp_ok") and not out_c.model.unknown_vars():
                    ms, mc, _, _ = solve_highs_milp(out_c.model)
                    s1_milp_parity[1] += 1
                    milp_ok_flag = (ms == cc_st and mc == cc_cost)
                    if milp_ok_flag:
                        s1_milp_parity[0] += 1

                eq_ok_flag = None
                if sname == "mech_indep_2":
                    out_eq = formulate_problem(fw, laws, rewrites, indexed=True, enable_equiv=True, equiv_cache=equiv_cache)
                    if out_eq.model is not None:
                        es, ec, _, _ = solve_factored_csp(out_eq.model)
                        s1_equiv_reuse[1] += 1
                        eq_ok_flag = (es == cc_st and ec == cc_cost and len(out_eq.model.applied_equiv_certs) > 0)
                        if eq_ok_flag:
                            s1_equiv_reuse[0] += 1

                _log_row(raw_f, {
                    "suite": "S1", "stratum": sname, "seed": sd,
                    "form_status": out_c.status, "oracle_status": o_st, "oracle_cost": o_cost,
                    "concept_status": cc_st, "concept_cost": cc_cost,
                    "concept_assign": {k: v for k, v in (cc_a or {}).items()} if isinstance(cc_a, dict) else None,
                    "route_used": route_used, "human_cost": hc_cost,
                    "concept_form_ms": round(tm_f["concept"], 4), "scan_form_ms": round(tm_f["scan"], 4),
                    "irr_indexed": out_c.metrics["irrelevant_props"], "irr_scan": out_s.metrics["irrelevant_props"],
                    "milp_parity": milp_ok_flag, "equiv_reuse_ok": eq_ok_flag,
                    "unk_conflated": sum(1 for p in fw.props if p.kind == "unknown_obs" and p.prop_id in out_c.model.variables and out_c.model.variables[p.prop_id].var_class != "unknown_obs"),
                })
            s1_summary[sname] = {
                "exact": f"{exact_cnt}/{len(seeds)}",
                "solved_feasible": f"{solved_cnt}/{len(seeds)}",
                "indexed_vs_scan": _bootstrap_savings(f_ms_s, f_ms_c),
                "median_irr_indexed": _median([float(x) for x in irr_c]),
                "median_irr_scan": _median([float(x) for x in irr_s]),
            }

        # -------------------------------------------------------------------
        # Suite 2: Adversarial Role Binding (`H2`)
        # -------------------------------------------------------------------
        s2_concept_ok = 0
        s2_name_ok = 0
        s2_unit_blind_ok = 0
        s2_dir_blind_ok = 0
        s2_tot = 0
        s2_by_kind: dict[str, dict[str, int]] = defaultdict(lambda: {"n": 0, "concept": 0, "name_only": 0, "unit_blind": 0, "dir_blind": 0})
        s2_relabel_concept = [0, 0]
        s2_relabel_name = [0, 0]

        for sd in seeds:
            for kind, fw, expected in make_binding_challenges(sd):
                obj = fw.objectives[0]
                law = laws[obj.law_id]
                sub = retrieve_relevant_subgraph(fw, obj, laws, indexed=True)
                se = obj.scope_entities[0]
                bc = bind_law_roles(fw, law, se, sub)
                bn = bind_law_roles(fw, law, se, sub, use_names_only=True)
                bu = bind_law_roles(fw, law, se, sub, use_units=False)
                bd = bind_law_roles(fw, law, se, sub, use_directions=False)
                s2_tot += 1
                s2_by_kind[kind]["n"] += 1
                if bc.status == expected:
                    s2_concept_ok += 1; s2_by_kind[kind]["concept"] += 1
                if bn.status == expected:
                    s2_name_ok += 1; s2_by_kind[kind]["name_only"] += 1
                if bu.status == expected:
                    s2_unit_blind_ok += 1; s2_by_kind[kind]["unit_blind"] += 1
                if bd.status == expected:
                    s2_dir_blind_ok += 1; s2_by_kind[kind]["dir_blind"] += 1
                if kind == "renamed_reordered":
                    s2_relabel_concept[1] += 1; s2_relabel_name[1] += 1
                    s2_relabel_concept[0] += int(bc.status == expected)
                    s2_relabel_name[0] += int(bn.status == expected)
                _log_row(raw_f, {
                    "suite": "S2", "seed": sd, "kind": kind, "expected": expected,
                    "concept": bc.status, "name_only": bn.status, "unit_blind": bu.status, "dir_blind": bd.status,
                })

        # -------------------------------------------------------------------
        # Suite 3: Verified Lowering, Interference & Hybrid (`H3`, `C2`, `C7`)
        # -------------------------------------------------------------------
        s3_cases: list[dict[str, Any]] = []
        s3_unsafe_rejected = 0
        s3_unsafe_total = 0
        s3_safe_ok = 0
        s3_safe_total = 0
        s3_ablation_unsafe_passed = 0
        hybrid_out: dict[str, Any] = {}
        for cid, fw, expected in make_lowering_suite():
            res = analyze_and_verify_lowering(fw)
            abl = analyze_and_verify_lowering(fw, enabled=False)
            ok = res.status == expected
            row: dict[str, Any] = {
                "suite": "S3", "case": cid, "expected": expected, "got": res.status,
                "proof_kind": res.proof_kind, "verification_steps": res.verification_steps,
                "states_checked": res.exhaustive_states_checked, "violations": res.violations[:3],
                "ok": ok,
            }
            if expected == "unsound_lowering":
                s3_unsafe_total += 1
                if res.status in ("unsound_lowering", "sequential_required"):
                    s3_unsafe_rejected += 1
                if abl.status == "verified_factored":
                    s3_ablation_unsafe_passed += 1
            elif expected == "verified_factored":
                s3_safe_total += 1
                if ok:
                    s3_safe_ok += 1
            elif expected == "hybrid_split":
                # Goal passed explicitly by caller (ZERO `fw.meta` reads inside Concept!)
                goal_preds = (("delivered", "eq", 1),)
                hy = solve_hybrid_world(fw, algs, goal_preds=goal_preds)
                rep_ok, rep_cost, rep_msg = oracle_verify_transitions(fw, hy.get("trace", []), goal_preds)
                hybrid_out = {**hy, "oracle_replay_ok": rep_ok, "oracle_cost": rep_cost, "oracle_msg": rep_msg}
                row["hybrid_trace"] = hy.get("trace", [])
                row["hybrid_replay_ok"] = rep_ok
                if not rep_ok:
                    s1_invalid += 1
            s3_cases.append(row)
            _log_row(raw_f, row)

        # -------------------------------------------------------------------
        # Suite 4: Autonomous Equivalence Derivation (`H4`, `C4`)
        # -------------------------------------------------------------------
        s4_cases: list[dict[str, Any]] = []
        s4_valid_ok = 0
        s4_valid_tot = 0
        s4_trap_rej = 0
        s4_trap_tot = 0
        s4_invalid_cert = 0
        for task in default_equiv_tasks():
            res_eq, tm_eq = _time_paired_reps({"eq": lambda t=task: derive_and_verify_equiv(t, rewrites)}, reps, _det_seed("S4", task.task_id))
            cert = res_eq["eq"]
            if task.kind == "valid":
                s4_valid_tot += 1
                if cert.status == "verified" and cert.sympy_verified:
                    s4_valid_ok += 1
            else:
                s4_trap_tot += 1
                if cert.status.startswith("rejected"):
                    s4_trap_rej += 1
                else:
                    s4_invalid_cert += 1
            row = {
                "suite": "S4", "task": task.task_id, "kind": task.kind, "status": cert.status,
                "rewrite_chain": cert.rewrite_chain, "guards": cert.guards_required,
                "sympy_verified": cert.sympy_verified, "has_counterexample": cert.counterexample is not None,
                "cpu_ms": round(tm_eq["eq"], 4),
            }
            s4_cases.append(row)
            _log_row(raw_f, row)

        # -------------------------------------------------------------------
        # Suite 5: Larger-Scale Topology & Matched Decomposition (`N=8..32`, `H8`)
        # -------------------------------------------------------------------
        s5_configs = [
            ("independent", 8), ("independent", 12), ("independent", 16), ("independent", 24), ("independent", 32),
            ("chain", 8), ("chain", 16), ("chain", 32),
            ("tree", 12), ("tree", 24),
            ("bounded_tw_ladder", 8), ("bounded_tw_ladder", 12), ("bounded_tw_ladder", 16),
            ("sparse_cycle", 12), ("sparse_cycle", 24),
            ("dense_coupled", 8), ("dense_coupled", 12), ("dense_coupled", 16),
            ("bilinear_nonlin", 8), ("bilinear_nonlin", 16), ("bilinear_nonlin", 24),
        ]
        s5_seeds = seeds[:8]
        s5_summary: list[dict[str, Any]] = []
        s5_ind_by_n: dict[int, tuple[list[float], list[float], int]] = defaultdict(lambda: ([], [], 0))
        s5_topo_invalid = 0
        s5_opt_mismatch = 0

        for topo, n in s5_configs:
            t_dc: list[float] = []
            t_nd: list[float] = []
            t_dp: list[float] = []
            t_ve: list[float] = []
            t_ml: list[float] = []
            b_nd = 0
            tw_vals: list[int] = []
            for sd in s5_seeds:
                m = make_topology_model(topo, n, sd)
                tw_vals.append(int(m.structural_features["est_treewidth"]))
                elig = eligible_solver_ids(m, algs)
                # Separate pure-Python arms from heavy C++ HiGHS block!
                py_fns: dict[str, Any] = {"dc": lambda: solve_factored_csp(m, decompose=True, max_nodes=8000)}
                if n <= 16 or topo == "independent":
                    py_fns["nd"] = lambda: solve_factored_csp(m, decompose=False, max_nodes=8000)
                if "alg.dp_chain" in elig:
                    py_fns["dp"] = lambda: solve_dp_chain(m)
                if "alg.variable_elimination" in elig:
                    py_fns["ve"] = lambda: solve_var_elim(m)

                py_res, py_tm = _time_paired_reps(py_fns, reps, _det_seed("S5", topo, n, sd))
                results_m: dict[str, tuple[str, int | None, Any, float]] = {}
                for k, val in py_res.items():
                    results_m[k] = (val[0], val[1], val[2], py_tm[k])
                if "dc" in results_m: t_dc.append(results_m["dc"][3])
                if "nd" in results_m:
                    t_nd.append(results_m["nd"][3])
                    if results_m["nd"][0] == "budget": b_nd += 1
                if "dp" in results_m: t_dp.append(results_m["dp"][3])
                if "ve" in results_m: t_ve.append(results_m["ve"][3])

                if "alg.highs_milp" in elig:
                    ml_res, ml_tm = _time_paired_reps({"milp": lambda: solve_highs_milp(m)}, reps, _det_seed("S5M", topo, n, sd))
                    v = ml_res["milp"]
                    results_m["milp"] = (v[0], v[1], v[2], ml_tm["milp"])
                    t_ml.append(ml_tm["milp"])

                ref_cost = None
                for k, (st, co, asg, _) in results_m.items():
                    if st == "solved":
                        vok, _ = verify_topology_witness(m, asg, co)
                        if not vok:
                            s5_topo_invalid += 1
                        if ref_cost is None:
                            ref_cost = co
                        elif co != ref_cost:
                            s5_opt_mismatch += 1
                if topo == "independent" and "nd" in results_m:
                    nd_l, dc_l, bh = s5_ind_by_n[n]
                    nd_l.append(results_m["nd"][3]); dc_l.append(results_m["dc"][3])
                    s5_ind_by_n[n] = (nd_l, dc_l, bh + int(results_m["nd"][0] == "budget"))

                _log_row(raw_f, {
                    "suite": "S5", "topology": topo, "n": n, "seed": sd,
                    "tw": m.structural_features["est_treewidth"],
                    "times_ms": {k: round(v[3], 4) for k, v in results_m.items()},
                    "statuses": {k: v[0] for k, v in results_m.items()},
                    "costs": {k: v[1] for k, v in results_m.items()},
                    "assign_dc": results_m["dc"][2] if results_m["dc"][0] == "solved" else None,
                })

            m0 = make_topology_model(topo, n, s5_seeds[0])
            tracemalloc.start()
            solve_factored_csp(m0, decompose=True, max_nodes=4000)
            _, peak_dc = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            s5_summary.append({
                "topology": topo, "n": n, "median_tw": _median([float(x) for x in tw_vals]),
                "decomp_ms": _median(t_dc), "no_decomp_ms": _median(t_nd) if t_nd else None,
                "no_decomp_budget_hits": b_nd,
                "dp_chain_ms": _median(t_dp) if t_dp else None,
                "var_elim_ms": _median(t_ve) if t_ve else None,
                "highs_milp_ms": _median(t_ml) if t_ml else None,
                "peak_dc_bytes": peak_dc,
            })

        s5_ind_per_size = {
            f"N={n}": {**_bootstrap_savings(v[0], v[1]), "no_decomp_budget_hits": v[2]}
            for n, v in sorted(s5_ind_by_n.items())
        }

        # -------------------------------------------------------------------
        # Suite 6: 7-Arm Adaptive Selection Tournament (fair, billed features!)
        # -------------------------------------------------------------------
        tourn_specs = [
            ("independent", 16), ("independent", 24),
            ("chain", 16), ("chain", 32),
            ("tree", 16),
            ("bounded_tw_ladder", 12), ("bounded_tw_ladder", 16),
            ("sparse_cycle", 12),
            ("dense_coupled", 12), ("dense_coupled", 16),
            ("bilinear_nonlin", 16),
        ]
        s6_arm_names = (
            "fixed_best_general",
            "researcher_domain_dispatch",
            "conv_feature_selector",
            "conv_portfolio",
            "concept_applicability",
            "concept_conductivity",
            "offline_oracle",
        )
        s6_seed_totals: dict[str, list[float]] = {a: [] for a in s6_arm_names}
        s6_ineligible_dispatches = 0
        s6_app_sound_hits = [0, 0]
        s6_picks_log: dict[str, Counter[str]] = {a: Counter() for a in s6_arm_names}
        s6_compose_rows: list[dict[str, Any]] = []
        s6_online_adapt_rows: list[dict[str, Any]] = []

        for sd in s5_seeds:
            per_arm_sum: dict[str, float] = {a: 0.0 for a in s6_arm_names}
            for topo, n in tourn_specs:
                m = make_topology_model(topo, n, sd)
                # Bill `compute_structural_features` honestly to feature-reading selectors!
                _, feat_tm = _time_paired_reps({"feat": lambda: compute_structural_features(m)}, reps, _det_seed("S6F", topo, n, sd))
                feat_ms = feat_tm["feat"]
                elig = eligible_solver_ids(m, algs)
                sig = structure_signature(m.structural_features)

                # Separate heavy C++ `alg.highs_milp` from pure-Python solver arms!
                py_fns = {aid: (lambda a=aid: dispatch_solver(a, m)) for aid in elig if aid != "alg.highs_milp"}
                py_res, py_tm = _time_paired_reps(py_fns, reps, _det_seed("S6P", topo, n, sd)) if py_fns else ({}, {})
                solver_ms: dict[str, float] = dict(py_tm)
                solver_stat: dict[str, str] = {k: v[0] for k, v in py_res.items()}
                solver_assign: dict[str, Any] = {k: (v[1], v[2]) for k, v in py_res.items()}
                if "alg.highs_milp" in elig:
                    hm_res, hm_tm = _time_paired_reps({"alg.highs_milp": lambda: dispatch_solver("alg.highs_milp", m)}, reps, _det_seed("S6H", topo, n, sd))
                    solver_ms["alg.highs_milp"] = hm_tm["alg.highs_milp"]
                    solver_stat["alg.highs_milp"] = hm_res["alg.highs_milp"][0]
                    solver_assign["alg.highs_milp"] = (hm_res["alg.highs_milp"][1], hm_res["alg.highs_milp"][2])

                for aid in elig:
                    st_a = solver_stat[aid]
                    co_a, asg_a = solver_assign[aid]
                    vok = (st_a == "solved") and verify_topology_witness(m, asg_a, co_a)[0]
                    if st_a != "ineligible" and (st_a != "solved" or vok):
                        s6_app_sound_hits[0] += 1
                    s6_app_sound_hits[1] += 1

                # Time selectors cleanly with `reps` + `gc.collect()`
                sel_res, sel_tm = _time_paired_reps(
                    {
                        "app": lambda: concept_applicability_pick(m.structural_features, elig),
                        "cond": lambda: cond_model.rank(sig, elig),
                        "conv": lambda: conv_feature_pick(m.structural_features, conv_table, elig),
                        "hum": lambda: researcher_domain_dispatch(m, elig),
                    },
                    reps, _det_seed("S6S", topo, n, sd),
                )
                p_ora = min((a for a in elig if solver_stat[a] == "solved"), key=lambda a: solver_ms[a])
                picks = {
                    "fixed_best_general": (best_fixed_general, 0.0),
                    "researcher_domain_dispatch": (sel_res["hum"], sel_tm["hum"]),
                    "conv_feature_selector": (sel_res["conv"], feat_ms + sel_tm["conv"]),
                    "concept_applicability": (sel_res["app"], feat_ms + sel_tm["app"]),
                    "concept_conductivity": (sel_res["cond"], feat_ms + sel_tm["cond"]),
                    "offline_oracle": (p_ora, 0.0),
                }
                for aname, (pk, ov) in picks.items():
                    if pk not in elig:
                        s6_ineligible_dispatches += 1
                    s6_picks_log[aname][pk] += 1
                    per_arm_sum[aname] += solver_ms[pk] + ov

                # True round-robin time-sliced portfolio over fast-prior pair (e.g., dp_chain/deferred_mrv or deferred_mrv/highs_milp)
                pref_order = ["alg.dp_chain", "alg.deferred_mrv", "alg.highs_milp", "alg.variable_elimination"]
                port_pick = [a for a in pref_order if a in elig][:2]
                port_time = len(port_pick) * min(solver_ms[a] for a in port_pick)
                s6_picks_log["conv_portfolio"]["+".join(port_pick)] += 1
                per_arm_sum["conv_portfolio"] += port_time

                _log_row(raw_f, {
                    "suite": "S6", "seed": sd, "topology": topo, "n": n,
                    "eligible": elig, "feat_ms": round(feat_ms, 4),
                    "solver_ms": {k: round(v, 4) for k, v in solver_ms.items()},
                    "solver_status": solver_stat,
                    "picks": {k: v[0] for k, v in picks.items()},
                    "portfolio_pair": port_pick, "portfolio_ms": round(port_time, 4),
                })
            for a in s6_arm_names:
                s6_seed_totals[a].append(per_arm_sum[a])

        # Procedure composition (`H6`) including actual derived equivalence cert & `ScopedMemo` hit!
        memo_c = ScopedMemo()
        for topo, n in (("independent", 12), ("chain", 16), ("bounded_tw_ladder", 12), ("bilinear_nonlin", 12)):
            m = make_topology_model(topo, n, seeds[0])
            ps = run_composed_pipeline(m, algs, rewrites, memo=memo_c)
            vok, _ = verify_topology_witness(m, ps.partial_assign, ps.partial_cost) if ps.status == "solved" else (False, "unsolved")
            row_c = {"suite": "S6_compose", "topology": topo, "n": n, "status": ps.status, "verified": vok, "stages": ps.applied_stages, "comps": ps.component_count, "cost": ps.partial_cost, "memo_hits": ps.memo_hits}
            s6_compose_rows.append(row_c)
            _log_row(raw_f, row_c)
        fw_m = make_mechanics_factworld("indep_2", seeds[0])
        fm_out = formulate_problem(fw_m, laws, rewrites, indexed=True)
        assert fm_out.model is not None
        ps_m = run_composed_pipeline(fm_out.model, algs, rewrites, memo=memo_c)
        vok_m, _ = verify_model_witness_raw(fw_m, ps_m.partial_assign, ps_m.partial_cost, route_name=ps_m.route_used) if ps_m.status == "solved" else (False, "unsolved")
        row_cm = {"suite": "S6_compose", "topology": "mech_indep_2", "n": 6, "status": ps_m.status, "verified": vok_m, "stages": ps_m.applied_stages, "derived_certs": ps_m.derived_certs, "comps": ps_m.component_count, "cost": ps_m.partial_cost}
        s6_compose_rows.append(row_cm)
        _log_row(raw_f, row_cm)

        # Online adaptation test (forced stall on `dense_coupled N=12` -> real switch under shared budget!)
        for sd in seeds[:4]:
            m_d = make_topology_model("dense_coupled", 12, sd)
            oa = run_online_adaptation_test(m_d, algs)
            _, ref_c, _, _ = solve_highs_milp(m_d)
            vok, _ = verify_topology_witness(m_d, oa.get("assign"), oa.get("cost")) if oa.get("status") == "solved" else (False, "unsolved")
            row_oa = {
                "suite": "S6_adapt", "seed": sd, "switched": oa.get("switched"), "status": oa.get("status"),
                "verified": vok, "matches_highs": oa.get("cost") == ref_c,
                "stages": oa.get("stages"), "domains_narrowed_preserved": oa.get("domains_narrowed_preserved", 0),
                "switch_penalty_nodes": oa.get("switch_penalty_nodes", 0), "budget_remaining": oa.get("budget_remaining"),
            }
            s6_online_adapt_rows.append(row_oa)
            _log_row(raw_f, row_oa)

        # -------------------------------------------------------------------
        # Suite 7: New Synthetic Domain — DC Electrical Circuits (`H7`, ALL relabeled + robust positive!)
        # -------------------------------------------------------------------
        s7_seeds = seeds[:12]
        s7_variants = ("linear_kcl_kvl", "bilinear_var_r", "unknown_fault", "unknown_fault_robust")
        s7_summary: dict[str, Any] = {}
        s7_invalid = 0
        for var in s7_variants:
            ok_cnt = 0
            milp_elig_cnt = 0
            unk_ok_cnt = 0
            for sd in s7_seeds:
                fw = make_circuit_factworld(var, sd, relabel=True, distractors=10)
                o_st, o_cost, _ = oracle_solve_factworld_exact(fw)
                out = formulate_problem(fw, laws, rewrites, indexed=True)
                if out.status != "ok" or out.model is None:
                    continue
                if out.model.structural_features.get("is_linear_milp_ok"):
                    milp_elig_cnt += 1
                elig = eligible_solver_ids(out.model, algs)
                pick = concept_applicability_pick(out.model.structural_features, elig)
                st, co, asg, _ = dispatch_solver(pick, out.model)
                if st == "solved":
                    vok, _ = verify_model_witness_raw(fw, asg, co)
                    if not vok:
                        s7_invalid += 1
                    elif st == o_st and co == o_cost:
                        ok_cnt += 1
                elif st == o_st:
                    ok_cnt += 1
                if var in ("unknown_fault", "unknown_fault_robust"):
                    if all(out.model.variables[p.prop_id].var_class == "unknown_obs" for p in fw.props if p.kind == "unknown_obs" and p.prop_id in out.model.variables):
                        unk_ok_cnt += 1
                _log_row(raw_f, {
                    "suite": "S7", "variant": var, "seed": sd, "pick": pick, "eligible": elig,
                    "oracle_status": o_st, "oracle_cost": o_cost, "status": st, "got_cost": co,
                    "assign": asg if st == "solved" else None,
                    "milp_eligible": bool(out.model.structural_features.get("is_linear_milp_ok")),
                })
            n7 = len(s7_seeds)
            s7_summary[var] = {
                "exact": f"{ok_cnt}/{n7}",
                "milp_eligible": f"{milp_elig_cnt}/{n7}",
                "unknown_ok": f"{unk_ok_cnt}/{n7}" if "unknown" in var else "n/a",
            }

        # Real `formulate_problem` deletion controls for ALL 3 laws!
        fw_lin0 = make_circuit_factworld("linear_kcl_kvl", seeds[0], distractors=0)
        n_full_c = formulate_problem(fw_lin0, laws, rewrites, indexed=True).metrics["n_constraints"]
        del_controls: dict[str, Any] = {}
        for drop_law in ("law.linear_conservation.v1", "law.ohm_bilinear.v1", "law.kvl_sum.v1"):
            stripped = {k: v for k, v in laws.items() if k != drop_law}
            out_d = formulate_problem(fw_lin0, stripped, rewrites, indexed=True)
            n_drop = out_d.metrics.get("n_constraints", 0) if out_d.model else 0
            del_controls[drop_law] = {
                "status": out_d.status,
                "full_constraints": n_full_c,
                "stripped_constraints": n_drop,
                "degraded": (out_d.status != "ok") or (n_drop < n_full_c),
            }

        # -------------------------------------------------------------------
        # Suite 8: 11 Causal Ablations + Foundations 110 (randomized order!)
        # -------------------------------------------------------------------
        fw_unk = make_mechanics_factworld("unknown_force", seeds[0])
        fw_d20 = make_mechanics_factworld("indep_2", seeds[0], distractors=20, relabel=True)
        fw_neg = make_lowering_suite()[2][1]
        m_ind16 = make_topology_model("independent", 16, seeds[0])
        m_ch16 = make_topology_model("chain", 16, seeds[0])
        m_d12_0 = make_topology_model("dense_coupled", 12, seeds[0])
        abl_var_id = formulate_problem(fw_unk, laws, rewrites, enable_var_id=False)
        abl_role = bind_law_roles(fw_d20, laws["law.weighted_balance.v1"], fw_d20.objectives[0].scope_entities[0], use_names_only=True)
        abl_idx = formulate_problem(fw_d20, laws, rewrites, indexed=False)
        full_idx = formulate_problem(fw_d20, laws, rewrites, indexed=True)
        abl_low = analyze_and_verify_lowering(fw_neg, enabled=False)
        abl_eq = derive_and_verify_equiv(default_equiv_tasks()[0], rewrites, enabled=False)
        abl_no_comp = run_composed_pipeline(m_ch16, algs, rewrites, force_no_compose=True)
        _, _, _, st_nd = solve_factored_csp(m_ind16, decompose=False, max_nodes=4000)
        _, _, _, st_dc = solve_factored_csp(m_ind16, decompose=True, max_nodes=4000)
        from backends import propagate_ir as _prop_ir
        pd_0, _ = _prop_ir(m_d12_0.domains_map(), m_d12_0.constraints, m_d12_0.unknown_vars())
        narrowed_d12 = sum(len(m_d12_0.variables[v].domain) - len(pd_0[v]) for v in pd_0) if pd_0 else 0
        sr_re, _, _, st_re = solve_factored_csp(m_d12_0, decompose=True, use_prop=True, init_domains=pd_0)
        sr_dr, _, _, st_dr = solve_factored_csp(m_d12_0, decompose=True, use_prop=False)

        ablations = {
            "1_no_var_id": {"unknown_conflated_as_decision": any(v.var_class == "decision_var" for v in (abl_var_id.model.variables.values() if abl_var_id.model else ()) if v.vid == "f:u0")},
            "2_no_relational_binding": {"name_only_status_on_relabeled": abl_role.status},
            "3_no_indexed_retrieval": {"irr_full_scan": abl_idx.metrics["irrelevant_props"], "irr_indexed": full_idx.metrics["irrelevant_props"]},
            "4_no_lowering_verif": {"unsafe_certified_factored": abl_low.status == "verified_factored"},
            "5_no_equiv_derivation": {"status": abl_eq.status},
            "6_no_applicability_rules": {"milp_on_bilinear_backend_refusal": solve_highs_milp(make_topology_model("bilinear_nonlin", 8, seeds[0]))[0]},
            "7_no_adaptive_selection": {"fixed_vs_oracle_ratio": round(statistics.median(s6_seed_totals["fixed_best_general"]) / max(1e-6, statistics.median(s6_seed_totals["offline_oracle"])), 2)},
            "8_no_procedure_composition": {"bare_chain16_status": abl_no_comp.status},
            "9_no_partial_result_reuse": {"domains_narrowed_d12": narrowed_d12, "reused_status": sr_re, "reused_nodes": int(st_re["branch_nodes"]), "dropped_status": sr_dr, "dropped_nodes": int(st_dr["branch_nodes"])},
            "10_no_dep_decomp": {"ind16_no_decomp_nodes": int(st_nd["branch_nodes"]), "ind16_decomp_nodes": int(st_dc["branch_nodes"])},
            "11_no_portable_knowledge": {"kcl_status": del_controls["law.linear_conservation.v1"]["status"], "ohm_degraded": del_controls["law.ohm_bilinear.v1"]["degraded"], "kvl_degraded": del_controls["law.kvl_sum.v1"]["degraded"]},
        }

        # Foundations 110: randomized arm order across mechanics + linear/bilinear/unknown circuits!
        f110_parity = [0, 0]
        f110_suspend_ok = 0
        f110_suspended_genuinely = 0
        f110_imp_ms: list[float] = []
        f110_thr_ms: list[float] = []
        f110_worlds = (
            [make_mechanics_factworld("indep_2", s) for s in seeds[:6]]
            + [make_circuit_factworld("linear_kcl_kvl", s, relabel=True) for s in seeds[:6]]
            + [make_circuit_factworld("bilinear_var_r", s, relabel=True) for s in seeds[:4]]
            + [make_circuit_factworld("unknown_fault_robust", s, relabel=True) for s in seeds[:4]]
        )
        for fw in f110_worlds:
            r_f, t_f = _time_paired_reps(
                {
                    "imp": lambda: imperative_orchestrate(fw, laws, rewrites, algs),
                    "thr": lambda: RelationalThreadV2(fw, laws, rewrites, algs).advance(10),
                },
                reps, _det_seed("F110", fw.world_id),
            )
            r_imp, r_thr = r_f["imp"], r_f["thr"]
            f110_imp_ms.append(t_f["imp"]); f110_thr_ms.append(t_f["thr"])
            f110_parity[1] += 1
            eq_p = (r_imp["status"] == r_thr["status"] and r_imp["cost"] == r_thr["cost"] and r_imp["alg"] == r_thr["alg"])
            if eq_p:
                f110_parity[0] += 1
            th_s = RelationalThreadV2(fw, laws, rewrites, algs)
            mid = th_s.advance(1)
            susp = mid["status"] == "suspended"
            if susp:
                f110_suspended_genuinely += 1
            th_rest = pickle.loads(pickle.dumps(th_s))
            fin = th_rest.advance(10)
            sok = (fin["status"] == r_imp["status"] and fin["cost"] == r_imp["cost"])
            if sok:
                f110_suspend_ok += 1
            _log_row(raw_f, {"suite": "F110", "world": fw.world_id, "parity": eq_p, "suspended": susp, "resume_ok": sok, "imp_ms": round(t_f["imp"], 4), "thr_ms": round(t_f["thr"], 4)})

        sample_out = formulate_problem(fw_d20, laws, rewrites, indexed=True)
        t_pk0 = time.perf_counter()
        blob = pickle.dumps(sample_out.model)
        _ = pickle.loads(blob)
        cold_roundtrip_ms = round((time.perf_counter() - t_pk0) * 1000.0, 4)

    # -----------------------------------------------------------------------
    # Compute C1–C7 & H1–H8 Verdicts
    # -----------------------------------------------------------------------
    s1_rate = 100.0 * s1_ok / max(1, s1_tot)
    s2_relabel_c_pct = 100.0 * s2_relabel_concept[0] / max(1, s2_relabel_concept[1])
    s2_relabel_n_pct = 100.0 * s2_relabel_name[0] / max(1, s2_relabel_name[1])
    s5_n24 = s5_ind_per_size.get("N=24", {"ci95_lo_pct": 0.0})
    s6_cond_boot = _bootstrap_savings(s6_seed_totals["fixed_best_general"], s6_seed_totals["concept_conductivity"])
    app_prec = 100.0 * s6_app_sound_hits[0] / max(1, s6_app_sound_hits[1])
    n7 = len(s7_seeds)

    correctness = {
        "C1_zero_invalid_witnesses": (s1_invalid == 0 and s5_topo_invalid == 0 and s7_invalid == 0),
        "C2_zero_unsafe_lowering": (s3_unsafe_rejected == s3_unsafe_total),
        "C3_zero_unsupported_imp": (s1_opt_mismatch == 0 and s5_opt_mismatch == 0),
        "C4_zero_invalid_equiv": (s4_invalid_cert == 0 and s4_trap_rej == s4_trap_tot),
        "C5_exact_optima_agree": (s1_opt_mismatch == 0 and s5_opt_mismatch == 0),
        "C6_unknown_vs_decision": (s1_unk_conflated == 0),
        "C7_alternatives_preserved": (s1_alt_lost == 0),
    }
    hypotheses = {
        "H1_autonomous_formulation": {"pass": s1_rate >= 90.0 and s1_invalid == 0, "pct_exact": round(s1_rate, 2), "exact": f"{s1_ok}/{s1_tot}"},
        "H2_role_binding": {
            "pass": (s2_concept_ok == s2_tot) and ((s2_relabel_c_pct - s2_relabel_n_pct) >= 50.0),
            "concept_exact": f"{s2_concept_ok}/{s2_tot}",
            "name_only_relabel_pct": round(s2_relabel_n_pct, 2),
            "concept_relabel_pct": round(s2_relabel_c_pct, 2),
            "gap_pp": round(s2_relabel_c_pct - s2_relabel_n_pct, 2),
        },
        "H3_verified_lowering_hybrid": {
            "pass": (s3_unsafe_rejected == s3_unsafe_total) and (s3_safe_ok == s3_safe_total) and bool(hybrid_out.get("oracle_replay_ok")),
            "unsafe_rejected": f"{s3_unsafe_rejected}/{s3_unsafe_total}",
            "safe_certified": f"{s3_safe_ok}/{s3_safe_total}",
            "hybrid_replay_ok": bool(hybrid_out.get("oracle_replay_ok")),
        },
        "H4_equiv_derivation": {
            "pass": s4_valid_ok >= 4 and s4_trap_rej == s4_trap_tot and s1_equiv_reuse[0] == s1_equiv_reuse[1] and s1_equiv_reuse[1] > 0,
            "valid_derived": f"{s4_valid_ok}/{s4_valid_tot}",
            "traps_rejected": f"{s4_trap_rej}/{s4_trap_tot}",
            "runtime_reuse_parity": f"{s1_equiv_reuse[0]}/{s1_equiv_reuse[1]}",
        },
        "H5_algorithmic_cognition": {
            "pass": app_prec >= 95.0 and s6_ineligible_dispatches == 0,
            "eligibility_precision_pct": round(app_prec, 2),
            "ineligible_dispatches": s6_ineligible_dispatches,
        },
        "H6_composition_and_adaptation": {
            "pass": all(r.get("verified", False) and r["status"] == "solved" for r in s6_compose_rows) and all(r["switched"] and r["verified"] and r["matches_highs"] for r in s6_online_adapt_rows),
            "pipelines_ok": f"{sum(1 for r in s6_compose_rows if r['status'] == 'solved' and r.get('verified'))}/{len(s6_compose_rows)}",
            "online_adapt_ok": f"{sum(1 for r in s6_online_adapt_rows if r['switched'] and r['verified'])}/{len(s6_online_adapt_rows)}",
        },
        "H7_circuits_portability": {
            "pass": all(s7_summary[v]["exact"] == f"{n7}/{n7}" for v in s7_variants)
            and s7_summary["bilinear_var_r"]["milp_eligible"] == f"0/{n7}"
            and s7_summary["unknown_fault"]["unknown_ok"] == f"{n7}/{n7}"
            and s7_summary["unknown_fault_robust"]["unknown_ok"] == f"{n7}/{n7}"
            and all(v["degraded"] for v in del_controls.values()),
            "engine_edits": domains_meta["engine_edits_required"],
            "variants": s7_summary,
        },
        "H8_adaptive_economics": {
            "pass": (s6_cond_boot["median_savings_pct"] >= 20.0 and s6_cond_boot["ci95_lo_pct"] > 0.0)
            and (s5_n24["ci95_lo_pct"] > 0.0),
            "best_fixed_general_from_train": best_fixed_general,
            "conductivity_vs_fixed": s6_cond_boot,
            "ind_decomp_vs_nodecomp_N24": s5_n24,
        },
    }

    report = {
        "mode": mode,
        "n_seeds": len(seeds),
        "reps": reps,
        "pack_load_ms": pack_load_ms,
        "cold_pickle_roundtrip_ms": cold_roundtrip_ms,
        "lifecycle_median_ms": {k: _median(v) for k, v in sorted(lifecycle_samples.items())},
        "suite1_formulation": {
            "strata": s1_summary,
            "exact_total": f"{s1_ok}/{s1_tot}",
            "invalid": s1_invalid,
            "opt_mismatch": s1_opt_mismatch,
            "unknown_conflated": s1_unk_conflated,
            "milp_parity": f"{s1_milp_parity[0]}/{s1_milp_parity[1]}",
            "equiv_reuse_parity": f"{s1_equiv_reuse[0]}/{s1_equiv_reuse[1]}",
        },
        "suite2_role_binding": {
            "total": s2_tot,
            "concept_exact": f"{s2_concept_ok}/{s2_tot}",
            "name_only_exact": f"{s2_name_ok}/{s2_tot}",
            "unit_blind_exact": f"{s2_unit_blind_ok}/{s2_tot}",
            "dir_blind_exact": f"{s2_dir_blind_ok}/{s2_tot}",
            "by_kind": dict(s2_by_kind),
        },
        "suite3_lowering": {
            "cases": s3_cases,
            "unsafe_rejected": f"{s3_unsafe_rejected}/{s3_unsafe_total}",
            "safe_ok": f"{s3_safe_ok}/{s3_safe_total}",
            "ablation_unsafe_passed": s3_ablation_unsafe_passed,
            "hybrid_result": hybrid_out,
        },
        "suite4_equiv": {"cases": s4_cases, "valid_ok": f"{s4_valid_ok}/{s4_valid_tot}", "traps_rejected": f"{s4_trap_rej}/{s4_trap_tot}"},
        "suite5_topology": {
            "summary": s5_summary,
            "invalid": s5_topo_invalid,
            "opt_mismatch": s5_opt_mismatch,
            "ind_decomp_per_size": s5_ind_per_size,
        },
        "suite6_tournament": {
            "best_fixed_general_from_train": best_fixed_general,
            "seed_total_median_ms": {a: _median(s6_seed_totals[a]) for a in s6_arm_names},
            "picks_counts": {a: dict(s6_picks_log[a]) for a in s6_arm_names},
            "conductivity_vs_fixed": s6_cond_boot,
            "ineligible_dispatches": s6_ineligible_dispatches,
            "compose_pipelines": s6_compose_rows,
            "online_adaptation": s6_online_adapt_rows,
        },
        "suite7_circuits": {"summary": s7_summary, "invalid": s7_invalid, "deletion_controls": del_controls},
        "suite8_ablations_and_f110": {
            "ablations": ablations,
            "f110_parity": f"{f110_parity[0]}/{f110_parity[1]}",
            "f110_suspend_resume_parity": f"{f110_suspend_ok}/{len(f110_worlds)}",
            "f110_genuinely_suspended": f110_suspended_genuinely,
            "f110_imperative_median_ms": _median(f110_imp_ms),
            "f110_thread_median_ms": _median(f110_thr_ms),
            "f110_ratio": round(_median(f110_thr_ms) / max(1e-6, _median(f110_imp_ms)), 3),
        },
        "gates": {"correctness": correctness, "hypotheses": hypotheses},
        "wall_total_s": round(time.perf_counter() - t_wall0, 2),
    }
    results_path.write_text(json.dumps(report, indent=2) + "\n")
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("pilot", "confirmatory"), default="pilot")
    args = ap.parse_args()
    write_and_verify_packs()
    if args.mode == "pilot":
        seeds = PILOT_SEEDS
        reps = 1
        raw_p = HERE / "pilot_raw.jsonl"
        res_p = HERE / "pilot_results.json"
    else:
        seeds = json.loads((HERE / "seeds.json").read_text())["seeds"]
        reps = 3
        raw_p = HERE / "confirmatory_raw.jsonl"
        res_p = HERE / "confirmatory_results.json"
    rep = run_experiment(args.mode, seeds, reps, raw_p, res_p)
    print(json.dumps({"mode": args.mode, "wall_s": rep["wall_total_s"], "gates": rep["gates"]}, indent=2))
    if args.mode == "confirmatory":
        gz_p = HERE / "confirmatory_raw.jsonl.gz"
        raw_bytes = raw_p.read_bytes()
        with gzip.open(gz_p, "wb") as gf:
            gf.write(raw_bytes)
        print("raw_sha256:", hashlib.sha256(raw_bytes).hexdigest())
        print("gz_sha256:", hashlib.sha256(gz_p.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
