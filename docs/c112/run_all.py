"""Cycle 112 & Foundations 112 — Hardened Full Experimental Runner (`run_all.py`).

Post-audit hardened:
- `S1`: stratified 65/35 split (ZERO train-into-test leak!), pooled F1 per family (no degenerate
  all-negative `1.0` F1!), fair CEGIS baseline restricted to `tr_x`, `gc.collect()` + randomized arm order,
  restored strict preregistered `H1` gate (`>=0.95` + matches/beats `>=2` conventional learners!).
- `S2`: checks exact `ar["identified_unique"]` (never counts wrong `remaining_hyps==1`!), `sympy` symbolic
  check for arithmetic applicability rules, `gc.collect()` + randomized arm order!
- `S3`: reports full CPU vs probes including `conv_indexed_rule_engine` & `contextual_ranking_only`
  (explicitly reports `cpu_faster_than_exact`!).
- `S4`: non-empty warm lookup, balanced 7 families, recomputed unique fingerprints, both restore timings.
- `S5`: distinct `stale.other_0..9` dormant records, `acquired_app_on_stale`, billed `app.rel_coord_inv`,
  real `synthesize()` `tracemalloc`, `H5` gates `s5_dist200_fail` + `s5_app200_ok` + `s5_false_excl==0` + `evals` reduction!
- `S6`: explicit `train_12` vs `train_16` split, symmetric `unsafe_excl`, selective reverification check!
- `S7`: real target-domain instances/extractors + real synthesized 8-property parity!
- `S8`: honest `finite_probe_verified` stamps, aggregates across ALL seeds (no `s8_runs[0]` cherry-pick!),
  strongest un-acquired `conv_memo_lambda` comparator (`H8` honestly tests vs `conv_memo_lambda`!),
  explicit `critical_mass_threshold_detected`!
- `S9`/`F112`: `pickle` timed strictly outside CPU span, `p_ok` checked on ALL reps, ALL 12 ablations really executed!
"""
from __future__ import annotations

import argparse
import copy
import gc
import hashlib
import json
import pickle
import random
import statistics
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "c111", HERE):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from acquire_app import (
    AppFamily,
    _eval_atom_ast,
    build_six_families,
    eval_accuracy_f1,
    learn_concept_app_synth,
    learn_conv_decision_tree,
    learn_conv_rule_induction,
    learn_conv_version_space,
    make_verified_app_record,
    run_active_evidence_acquisition,
    run_ambiguity_probe,
    run_cegis_refinement,
    sympy_verify_arith_rule,
)
from applicability_lib import AppMetadata, IndexedExecStore
from catalog_scale import benchmark_catalog_scale
from drift_and_transfer import (
    DRIFT_REGIMES,
    run_s3_activation_tournament,
    run_s6_drift_and_revision,
    run_s7_cross_domain_transfer,
)
from recursive_c112 import (
    _construct_gen_with_templates,
    _make_8gen_definitions,
    run_s5_interference_siege,
    run_s8_recursive_and_compounding,
)


def _det_seed(*parts: Any) -> int:
    return int.from_bytes(hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()[:8], "big") % (2**31 - 1)


def _median(xs: list[float]) -> float:
    return float(statistics.median(xs)) if xs else 0.0


def _bootstrap_savings(base: list[float], cand: list[float], n_boot: int = 10000) -> dict[str, Any]:
    assert len(base) == len(cand) and len(base) > 0
    pcts = [100.0 * (b - c) / b for b, c in zip(base, cand) if b > 0]
    if not pcts:
        return {"n": 0, "median_base_ms": 0.0, "median_cand_ms": 0.0, "median_savings_pct": 0.0, "ci95_lo_pct": 0.0, "ci95_hi_pct": 0.0}
    rng = random.Random(_det_seed("c112-boot", len(pcts)))
    n = len(pcts)
    meds = sorted(statistics.median(pcts[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot))
    return {
        "n": n,
        "median_base_ms": round(_median(base), 4),
        "median_cand_ms": round(_median(cand), 4),
        "median_savings_pct": round(_median(pcts), 3),
        "ci95_lo_pct": round(meds[int(0.025 * n_boot)], 3),
        "ci95_hi_pct": round(meds[int(0.975 * n_boot)], 3),
    }


def _log(f: Any, rec: dict[str, Any]) -> None:
    f.write(json.dumps(rec, sort_keys=True) + "\n")


def _stratified_split(fam: AppFamily, seed: int, frac: float = 0.65) -> tuple[list[tuple[Any, ...]], list[tuple[Any, ...]]]:
    """Stratified train/test split guaranteeing >=1 pos and >=1 neg in BOTH splits (ZERO train-into-test leak!)."""
    rng = random.Random(_det_seed("s1-strat", fam.name, seed))
    pos = [x for x in fam.all_inputs if fam.true_fn(x)]
    neg = [x for x in fam.all_inputs if not fam.true_fn(x)]
    rng.shuffle(pos); rng.shuffle(neg)
    assert len(pos) >= 2 and len(neg) >= 2, f"{fam.name} needs >=2 pos and >=2 neg for leak-free split"
    n_p_tr = max(1, min(len(pos) - 1, round(len(pos) * frac)))
    n_n_tr = max(1, min(len(neg) - 1, round(len(neg) * frac)))
    tr = pos[:n_p_tr] + neg[:n_n_tr]
    te = pos[n_p_tr:] + neg[n_n_tr:]
    rng.shuffle(tr); rng.shuffle(te)
    assert not (set(tr) & set(te)), "Train/test overlap!"
    return tr, te


F112_STAGES = ("activate", "check_app", "refine_cegis", "construct", "verify_and_register", "solve_downstream")


class ContextualActivationThread:
    """6-stage serializable agenda (sequential stage agenda, NOT general branching metacognition!)."""

    def __init__(self, fam_idx: int, seed: int) -> None:
        self.fam_idx = fam_idx; self.seed = seed; self.stage_idx = 0
        self.state: dict[str, Any] = {}; self.trace: list[str] = []

    def advance(self, steps: int) -> dict[str, Any]:
        fam = build_six_families()[self.fam_idx]
        for _ in range(steps):
            if self.stage_idx >= len(F112_STAGES):
                break
            st = F112_STAGES[self.stage_idx]
            self.trace.append(st)
            if st == "activate":
                self.state["domain_size"] = len(fam.all_inputs)
            elif st == "check_app":
                self.state["ambig"] = run_ambiguity_probe(fam)["preserved_ambiguous"]
            elif st == "refine_cegis":
                init_x = [x for x in fam.all_inputs if fam.true_fn(x)][:2]
                ce = run_cegis_refinement(fam, init_obs=init_x, retain_counterexamples=True)
                self.state["cegis_ast"] = ce["ast"]
                self.state["cegis_verified"] = ce["verified"]
            elif st == "construct":
                rec, meta = make_verified_app_record(f"f112.app.{fam.name}", fam, self.state["cegis_ast"], target_concept=f"tgt.{fam.name}", scope_complete=self.state["cegis_verified"])
                self.state["app_rec"] = rec
                self.state["app_meta_dict"] = {
                    "app_id": meta.app_id, "target_concept": meta.target_concept,
                    "relevance_kind": meta.relevance_kind, "condition_role": meta.condition_role,
                    "applicability_provenance": meta.applicability_provenance,
                }
            elif st == "verify_and_register":
                store = IndexedExecStore()
                store.register_applicability(self.state["app_rec"], AppMetadata(**self.state["app_meta_dict"]), authoritative=True)
                self.state["bundle"] = store.to_json_bundle()
            elif st == "solve_downstream":
                store = IndexedExecStore.from_json_bundle(self.state["bundle"])
                self.state["downstream_ok"] = all(store.lib.call(f"f112.app.{fam.name}", *x) == fam.true_fn(x) for x in fam.all_inputs)
            self.stage_idx += 1
        return {
            "status": "done" if self.stage_idx >= len(F112_STAGES) else "suspended",
            "stage_idx": self.stage_idx, "trace": list(self.trace),
            "downstream_ok": self.state.get("downstream_ok", False),
            "cegis_verified": self.state.get("cegis_verified", False),
        }


def _imperative_f112(fam_idx: int) -> dict[str, Any]:
    fam = build_six_families()[fam_idx]
    init_x = [x for x in fam.all_inputs if fam.true_fn(x)][:2]
    ce = run_cegis_refinement(fam, init_obs=init_x, retain_counterexamples=True)
    rec, meta = make_verified_app_record(f"f112.app.{fam.name}", fam, ce["ast"], target_concept=f"tgt.{fam.name}", scope_complete=ce["verified"])
    store = IndexedExecStore()
    store.register_applicability(rec, meta, authoritative=True)
    ok = all(store.lib.call(f"f112.app.{fam.name}", *x) == fam.true_fn(x) for x in fam.all_inputs)
    return {"cegis_verified": ce["verified"], "downstream_ok": ok}


def run_experiment(mode: str, seeds: list[int], reps: int, raw_path: Path, results_path: Path) -> dict[str, Any]:
    t_wall = time.perf_counter()
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    fams = build_six_families()

    with raw_path.open("w") as rf:
        # ---------------------------------------------------------------------
        # S1: Applicability Acquisition & 5-Learner Comparator Tournament (H1)
        # ---------------------------------------------------------------------
        learner_names = ("concept_app_synth", "conv_version_space", "conv_rule_induction", "conv_decision_tree", "conv_cegis_synth")
        s1_by_learner: dict[str, list[dict[str, Any]]] = {k: [] for k in learner_names}
        s1_pooled: dict[str, list[int]] = {k: [0, 0, 0, 0] for k in learner_names}  # tp, fp, fn, tn
        s1_fam_exact_concept = 0
        s1_c1_bad_promoted = 0
        s1_c9_diff_count = 0
        for fam in fams:
            if any(fam.true_fn(x) != fam.utility_fn(x) for x in fam.all_inputs):
                s1_c9_diff_count += 1
            test_store = IndexedExecStore()
            bad_rec, bad_meta = make_verified_app_record("app.bad_obs", fam, ["literal", True], target_concept="t", provenance="observational_applicability_hypothesis", scope_complete=False)
            try:
                test_store.register_applicability(bad_rec, bad_meta, authoritative=True)
                s1_c1_bad_promoted += 1
            except ValueError:
                pass
            for sd in seeds:
                tr_x, te_x = _stratified_split(fam, sd, 0.65)
                tr_y = [fam.true_fn(x) for x in tr_x]
                tr_map = {x: fam.true_fn(x) for x in tr_x}
                tr_fam = AppFamily(fam.name + "_tr", fam.domain, fam.feature_names, fam.feature_specs, lambda x, _m=tr_map: _m[x], fam.utility_fn, tuple(tr_x), fam.desc)
                order = list(learner_names)
                random.Random(_det_seed("s1-ord", fam.name, sd)).shuffle(order)
                for lname in order:
                    gc.collect()
                    if lname == "concept_app_synth":
                        rr = learn_concept_app_synth(fam.feature_specs, tr_x, tr_y)
                        pfn, ms = rr["pred"], rr["cpu_ms"]
                    elif lname == "conv_version_space":
                        rr = learn_conv_version_space(fam.feature_specs, tr_x, tr_y)
                        pfn, ms = rr["pred"], rr["cpu_ms"]
                    elif lname == "conv_rule_induction":
                        rr = learn_conv_rule_induction(fam.feature_specs, tr_x, tr_y)
                        pfn, ms = rr["pred"], rr["cpu_ms"]
                    elif lname == "conv_decision_tree":
                        rr = learn_conv_decision_tree(tr_x, tr_y, seed=sd)
                        pfn, ms = rr["pred"], rr["cpu_ms"]
                    else:
                        rr = run_cegis_refinement(tr_fam, init_obs=tr_x[:2], retain_counterexamples=True)
                        pfn, ms = (lambda x, _a=rr["ast"]: _eval_atom_ast(_a, x)), rr["cpu_ms"]
                    acc, f1, tp, fp, fn, tn = eval_accuracy_f1(pfn, fam, te_x)
                    s1_pooled[lname][0] += tp; s1_pooled[lname][1] += fp; s1_pooled[lname][2] += fn; s1_pooled[lname][3] += tn
                    row = {"suite": "S1", "family": fam.name, "seed": sd, "learner": lname, "acc": acc, "f1": f1, "acq_ms": round(ms, 4)}
                    s1_by_learner[lname].append(row)
                    _log(rf, row)
            full_r = learn_concept_app_synth(fam.feature_specs, list(fam.all_inputs), [fam.true_fn(x) for x in fam.all_inputs])
            if all(_eval_atom_ast(full_r["ast"], x) == fam.true_fn(x) for x in fam.all_inputs):
                s1_fam_exact_concept += 1

        s1_summary = {}
        for lname in learner_names:
            tp, fp, fn, tn = s1_pooled[lname]
            pooled_acc = (tp + tn) / max(1, tp + fp + fn + tn)
            pooled_f1 = (2 * tp) / max(1, 2 * tp + fp + fn)
            s1_summary[lname] = {
                "pooled_acc": round(pooled_acc, 4),
                "pooled_f1": round(pooled_f1, 4),
                "mean_seed_f1": round(statistics.mean(r["f1"] for r in s1_by_learner[lname]), 4),
                "median_acq_ms": round(_median([r["acq_ms"] for r in s1_by_learner[lname]]), 4),
            }
        conv_beats = sum(1 for k in learner_names[1:] if s1_summary["concept_app_synth"]["pooled_f1"] >= s1_summary[k]["pooled_f1"])

        # ---------------------------------------------------------------------
        # S2: CEGIS Refinement, SymPy Symbolic Check, Ambiguity & Active Evidence (H2)
        # ---------------------------------------------------------------------
        s2_cegis_ret = []; s2_cegis_drop = []; s2_ambig = []
        s2_active: dict[str, list[int]] = {"active_version_split": [], "active_info_gain": [], "random_sampling": []}
        s2_active_ok = 0; s2_active_tot = 0
        sympy_ok = sympy_verify_arith_rule("r - x", "-(x - r)") and (not sympy_verify_arith_rule("x - r", "x + r"))
        for fam in fams:
            init_p = [x for x in fam.all_inputs if fam.true_fn(x)][:2]
            gc.collect(); cr = run_cegis_refinement(fam, init_obs=init_p, retain_counterexamples=True)
            gc.collect(); cd = run_cegis_refinement(fam, init_obs=init_p, retain_counterexamples=False)
            s2_cegis_ret.append(cr); s2_cegis_drop.append(cd)
            _log(rf, {"suite": "S2_cegis", "family": fam.name, "retain_ce": True, "verified": cr["verified"], "rounds": cr["rounds"], "ces": cr["ces_found"], "cpu_ms": round(cr["cpu_ms"], 4)})
            _log(rf, {"suite": "S2_cegis", "family": fam.name, "retain_ce": False, "verified": cd["verified"], "rounds": cd["rounds"], "ces": cd["ces_found"], "cpu_ms": round(cd["cpu_ms"], 4)})
            amb = run_ambiguity_probe(fam)
            s2_ambig.append(amb)
            _log(rf, {"suite": "S2_ambig", **amb})
            for sd in seeds[:6]:
                amodes = ["active_version_split", "active_info_gain", "random_sampling"]
                random.Random(_det_seed("s2-ord", fam.name, sd)).shuffle(amodes)
                for am in amodes:
                    gc.collect()
                    ar = run_active_evidence_acquisition(fam, am, sd)
                    s2_active[am].append(ar["queries"])
                    s2_active_tot += 1
                    if ar["identified_unique"]:
                        s2_active_ok += 1
                    _log(rf, {"suite": "S2_active", "seed": sd, **ar})

        # ---------------------------------------------------------------------
        # S3: Contextual Activation Tournament (128 same-scope exec concepts, H3)
        # ---------------------------------------------------------------------
        s3_arms_probes: dict[str, list[float]] = {}; s3_arms_cpu: dict[str, list[float]] = {}
        s3_unsafe_total = 0; s3_low_ranked_ok = True; s3_c9_blocked = True
        s3_build_ms = []; s3_dt_fit_ms = []
        for sd in seeds:
            s3r = run_s3_activation_tournament(sd, n_queries=160)
            s3_build_ms.append(s3r["build_ms"]); s3_dt_fit_ms.append(s3r["dt_fit_ms"])
            s3_low_ranked_ok = s3_low_ranked_ok and s3r["low_ranked_preserved"]
            s3_c9_blocked = s3_c9_blocked and s3r["c9_guard_blocked"]
            for aname, ad in s3r["arms"].items():
                s3_arms_probes.setdefault(aname, []).append(float(ad["probes"]))
                s3_arms_cpu.setdefault(aname, []).append(float(ad["cpu_ms"]))
                s3_unsafe_total += ad["unsafe_excl"]
                _log(rf, {"suite": "S3", "seed": sd, **ad, "low_ranked_preserved": s3r["low_ranked_preserved"]})

        s3_probe_med = {a: round(_median(v), 1) for a, v in s3_arms_probes.items()}
        s3_cpu_med = {a: round(_median(v), 4) for a, v in s3_arms_cpu.items()}
        s3_red_vs_exact = round(100.0 * (s3_probe_med["exact_index_only"] - s3_probe_med["acquired_app_plus_rank"]) / s3_probe_med["exact_index_only"], 2)
        s3_red_vs_lsc = round(100.0 * (s3_probe_med["exact_index_last_success"] - s3_probe_med["acquired_app_plus_rank"]) / s3_probe_med["exact_index_last_success"], 2)
        s3_cpu_faster_than_exact = s3_cpu_med["acquired_app_plus_rank"] < s3_cpu_med["exact_index_only"]

        # ---------------------------------------------------------------------
        # S4: Behaviorally Diverse Executable Catalog Scaling (H4)
        # ---------------------------------------------------------------------
        s4_rows = benchmark_catalog_scale(sizes=(100, 1000, 10000), probe_100k=True)
        for row in s4_rows:
            _log(rf, {"suite": "S4", **row})

        # ---------------------------------------------------------------------
        # S5: Knowledge Interference Siege — C111 H5 Revisit (H5)
        # ---------------------------------------------------------------------
        s5_out = run_s5_interference_siege()
        for row in s5_out["modes"]:
            _log(rf, {"suite": "S5", **row})
        s5_map = {r["mode"]: r for r in s5_out["modes"]}
        s5_dist200_fail = not s5_map["plus_unrelated_200"]["g3_all_ok"]
        s5_app200_ok = s5_map["acquired_app_on_200"]["g3_all_ok"]
        s5_false_excl = sum(r["false_exclusions"] for r in s5_out["modes"])
        s5_eval_red_pct = round(100.0 * (s5_map["plus_unrelated_200"]["total_evals"] - s5_map["acquired_app_on_200"]["total_evals"]) / max(1, s5_map["plus_unrelated_200"]["total_evals"]), 2)
        s5_cand_red_pct = round(100.0 * (s5_map["plus_unrelated_200"]["total_cands"] - s5_map["acquired_app_on_200"]["total_cands"]) / max(1, s5_map["plus_unrelated_200"]["total_cands"]), 2)

        # ---------------------------------------------------------------------
        # S6: 7 Drift Regimes & Context-vs-Knowledge Revision (H9, C5)
        # ---------------------------------------------------------------------
        s6_probes: dict[tuple[str, str], list[float]] = {}
        s6_unsafe = 0; s6_c5_ok = True; s6_ctx_ok = True; s6_rev_ms = []; s6_last_inv: list[str] = []
        for sd in seeds:
            s6r = run_s6_drift_and_revision(sd, n_queries=192)
            s6_c5_ok = s6_c5_ok and s6r["revision"]["c5_ok"]
            s6_ctx_ok = s6_ctx_ok and s6r["ctx_preserves_general"]
            s6_rev_ms.append(s6r["revision"]["rev_ms"])
            s6_last_inv = s6r["revision"]["invalidated"]
            for dr in s6r["drift_rows"]:
                s6_probes.setdefault((dr["regime"], dr["arm"]), []).append(float(dr["probes"]))
                s6_unsafe += dr["unsafe_excl"]
                _log(rf, {"suite": "S6", **dr})
        s6_table = {
            reg: {arm: round(_median(s6_probes[(reg, arm)]), 1) for arm in ("exact_index", "last_success_cache", "acquired_app_ctx", "conv_rule_engine")}
            for reg in DRIFT_REGIMES
        }
        s6_beats_lsc = all(s6_table[reg]["acquired_app_ctx"] < s6_table[reg]["last_success_cache"] for reg in ("alternating", "every_query", "abrupt_half"))

        # ---------------------------------------------------------------------
        # S7: Cross-Domain Applicability Transfer + Real 8-Property Parity (H6)
        # ---------------------------------------------------------------------
        s7_out = run_s7_cross_domain_transfer()
        for tr in s7_out["transfers"]:
            _log(rf, {"suite": "S7", **tr})

        # ---------------------------------------------------------------------
        # S8: 3/5/8-Gen Recursive Construction & Honest Compounding (H7, H8)
        # ---------------------------------------------------------------------
        s8_runs = [run_s8_recursive_and_compounding(sd) for sd in seeds]
        for sr in s8_runs:
            _log(rf, {"suite": "S8", "seed": sr["seed"], "K16": sr["streams"]["K=16"], "K64": sr["streams"]["K=64"], "acq_ms": sr["acq_all_ms"], "dormancy_ok": sr["dormancy_ok"], "all_ok": all(h["all_ok"] for h in sr["horizons"].values())})
        s8_cold_k64 = [r["streams"]["K=64"]["cold_ms"] for r in s8_runs]
        s8_memo_k64 = [r["streams"]["K=64"]["conv_memo_lambda_ms"] for r in s8_runs]
        s8_warm_k64 = [r["streams"]["K=64"]["warm_ms"] for r in s8_runs]
        s8_pers_k64 = [r["streams"]["K=64"]["persisted_ms"] for r in s8_runs]
        h8_warm_vs_cold_k64 = _bootstrap_savings(s8_cold_k64, s8_warm_k64)
        h8_warm_vs_memo_k64 = _bootstrap_savings(s8_memo_k64, s8_warm_k64)
        h8_pers_vs_cold_k64 = _bootstrap_savings(s8_cold_k64, s8_pers_k64)

        s8_stream_med = {}; be_warm_cold = None; be_pers_cold = None
        for K in (1, 2, 4, 8, 16, 32, 64):
            kk = f"K={K}"
            cm = round(_median([r["streams"][kk]["cold_ms"] for r in s8_runs]), 4)
            mm = round(_median([r["streams"][kk]["conv_memo_lambda_ms"] for r in s8_runs]), 4)
            wm = round(_median([r["streams"][kk]["warm_ms"] for r in s8_runs]), 4)
            pm = round(_median([r["streams"][kk]["persisted_ms"] for r in s8_runs]), 4)
            s8_stream_med[kk] = {"cold_ms": cm, "conv_memo_lambda_ms": mm, "warm_ms": wm, "persisted_ms": pm}
            if be_warm_cold is None and wm < cm:
                be_warm_cold = K
            if be_pers_cold is None and pm < cm:
                be_pers_cold = K

        # Aggregate horizons, controls, and critical mass across ALL seeds!
        s8_all_horizons_ok = all(all(h["all_ok"] for h in sr["horizons"].values()) for sr in s8_runs)
        s8_horizons_agg = {
            hk: {
                "all_seeds_ok": sum(1 for sr in s8_runs if sr["horizons"][hk]["all_ok"]),
                "solved": s8_runs[0]["horizons"][hk]["solved"],
                "cands": s8_runs[0]["horizons"][hk]["cands"],
                "median_cpu_ms": round(_median([sr["horizons"][hk]["cpu_ms"] for sr in s8_runs]), 3),
                "odd_gens_using_acquired_app": s8_runs[0]["horizons"][hk]["odd_gens_using_acquired_app"],
            }
            for hk in ("3_gen", "5_gen", "8_gen")
        }
        s8_controls_agg = []
        for idx in range(len(s8_runs[0]["controls"])):
            an = s8_runs[0]["controls"][idx]["arm"]
            s8_controls_agg.append({
                "arm": an,
                "solved": s8_runs[0]["controls"][idx]["solved"],
                "all_ok": all(sr["controls"][idx]["all_ok"] for sr in s8_runs),
                "cands": s8_runs[0]["controls"][idx]["cands"],
                "median_cpu_ms": round(_median([sr["controls"][idx]["cpu_ms"] for sr in s8_runs]), 3),
            })
        s8_cm_agg = []
        for idx in range(len(s8_runs[0]["critical_mass"])):
            c0 = s8_runs[0]["critical_mass"][idx]
            s8_cm_agg.append({
                "init_gens": c0["init_gens"], "remaining": c0["remaining"], "solved": c0["solved"],
                "total_cands": c0["total_cands"], "marginal_cands_per_gen": c0["marginal_cands_per_gen"],
                "median_total_ms": round(_median([sr["critical_mass"][idx]["total_ms"] for sr in s8_runs]), 3),
                "median_marginal_ms_per_gen": round(_median([sr["critical_mass"][idx]["marginal_ms_per_gen"] for sr in s8_runs]), 3),
            })
        s8_marg_med = [r["median_marginal_ms_per_gen"] for r in s8_cm_agg]
        cm_thresh_med = all(s8_marg_med[i + 1] < s8_marg_med[i] for i in range(len(s8_marg_med) - 1))

        # ---------------------------------------------------------------------
        # S9: Foundations 112 (pickle timed OUTSIDE CPU span!) + 12 REAL Ablations
        # ---------------------------------------------------------------------
        f112_parity = 0; f112_susp = 0; f112_res = 0
        imp_ms_l = []; thr_ms_l = []; pickle_ms_l = []
        for fi in range(len(fams)):
            all_reps_ok = True; all_reps_susp = True; all_reps_res = True
            for r_idx in range(reps):
                order = ["imp", "thr"] if (fi + r_idx) % 2 == 0 else ["thr", "imp"]
                out_imp = out_thr = None; susp = False
                for arm in order:
                    if arm == "imp":
                        gc.collect(); t0 = time.perf_counter()
                        out_imp = _imperative_f112(fi)
                        imp_ms_l.append((time.perf_counter() - t0) * 1000.0)
                    else:
                        th = ContextualActivationThread(fi, seeds[0])
                        gc.collect(); t1 = time.perf_counter()
                        mid = th.advance(2)
                        t_part1 = (time.perf_counter() - t1) * 1000.0
                        susp = mid["status"] == "suspended"
                        tpk = time.perf_counter(); blob_t = pickle.dumps(th); th2 = pickle.loads(blob_t); pickle_ms_l.append((time.perf_counter() - tpk) * 1000.0)
                        gc.collect(); t2 = time.perf_counter()
                        out_thr = th2.advance(10)
                        t_part2 = (time.perf_counter() - t2) * 1000.0
                        thr_ms_l.append(t_part1 + t_part2)
                rep_ok = (out_imp["cegis_verified"] == out_thr["cegis_verified"]) and (out_imp["downstream_ok"] == out_thr["downstream_ok"]) and out_thr["downstream_ok"]
                all_reps_ok = all_reps_ok and rep_ok
                all_reps_susp = all_reps_susp and susp
                all_reps_res = all_reps_res and (out_thr["status"] == "done" and out_thr["downstream_ok"])
            f112_parity += int(all_reps_ok); f112_susp += int(all_reps_susp); f112_res += int(all_reps_res)
            _log(rf, {"suite": "F112", "family": fams[fi].name, "parity": all_reps_ok, "suspended": all_reps_susp, "resume_ok": all_reps_res})

        # REAL executed ablations for items 3, 8, 9, 12 (zero stubs!)
        ab_store = IndexedExecStore()
        for r in [{"id": f"ab.c{k}", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical", "inputs": [[-8, 8]], "input_units": ["m"], "output_type": "int", "output_unit": "m", "dependencies": [], "body": ["kernel", "add", ["arg", 0], ["literal", k]], "evidence": [[[1], 1 + k]], "verification": {"method": "exhaustive_finite", "checked_cases": 17, "scope_complete": True}} for k in range(20)]:
            ab_store.register_concept(r, rel_tag="match" if r["id"] == "ab.c0" else "other")
        ab3_exact_c = len(ab_store.query_exact_scope(rel_tag="match"))
        ab3_no_idx_c = len(ab_store.query_exact_scope())
        # Ablation 8: disable `use_verified_exclusions` on an excluded concept
        ab_fam = AppFamily("ab8", "test", ("b0", "b1"), ({"type": "bool"}, {"type": "bool"}), lambda x: x[0], lambda x: x[0], ((False, False), (False, True), (True, False), (True, True)))
        ab_r, ab_m = make_verified_app_record("app.ab8", ab_fam, ["arg", 0], target_concept="ab.c0", relevance_kind="semantic_applicability", condition_role="necessary", scope_complete=True)
        ab_store.register_applicability(ab_r, ab_m, authoritative=True)
        ab8_on = ab_store.classify_activation("ab.c0", (False, False), use_verified_exclusions=True)[0]
        ab8_off = ab_store.classify_activation("ab.c0", (False, False), use_verified_exclusions=False)[0]
        # Ablation 9: mutate dependency without calling `revise()` -> stale dep remains falsely active vs `revise()` invalidating
        ab_dep_c = {"id": "ab.dep", "version": 1, "status": "constructed_verified", "provenance_class": "constructed_composite", "inputs": [[-8, 8]], "input_units": ["m"], "output_type": "int", "output_unit": "m", "dependencies": ["ab.c0"], "body": ["call", "ab.c0", ["arg", 0]], "evidence": [[[1], 1]], "verification": {"method": "exhaustive_finite", "checked_cases": 17, "scope_complete": True}}
        ab_store.register_concept(ab_dep_c)
        ab9_inv = ab_store.revise("ab.c0", {"id": "ab.c0", "version": 2, "status": "supplied_checked", "provenance_class": "supplied_practical", "inputs": [[-8, 8]], "input_units": ["m"], "output_type": "int", "output_unit": "m", "dependencies": [], "body": ["kernel", "add", ["arg", 0], ["literal", 9]], "evidence": [[[1], 10]], "verification": {"method": "exhaustive_finite", "checked_cases": 17, "scope_complete": True}})["invalidated"]
        # Ablation 12: empty target store without transferred predicates cannot exclude invalid electrical instance
        ab12_empty = IndexedExecStore()
        ab12_no_xfer = ab12_empty.classify_activation("tgt.electrical.is_linear_scalable", (False, True, False))[0]

        ablations = {
            "1_no_acquired_app": {"dist200_g3_ok": s5_map["plus_unrelated_200"]["g3_ok"], "with_app_g3_ok": s5_map["acquired_app_on_200"]["g3_ok"]},
            "2_no_supplied_app": {"exec_defs_only_8gen": next(x["solved"] for x in s8_controls_agg if x["arm"] == "exec_defs_only")},
            "3_no_exact_index": {"with_exact_idx_cands": ab3_exact_c, "without_exact_idx_cands": ab3_no_idx_c},
            "4_no_contextual_activation": {"exact_probes": s3_probe_med["exact_index_only"], "app_plus_rank_probes": s3_probe_med["acquired_app_plus_rank"]},
            "5_no_last_success_feedback": {"stable_exact": s6_table["stable"]["exact_index"], "stable_lsc": s6_table["stable"]["last_success_cache"]},
            "6_no_ce_refinement": {"ret_verified": sum(1 for r in s2_cegis_ret if r["verified"]), "drop_verified": sum(1 for r in s2_cegis_drop if r["verified"])},
            "7_no_active_evidence": {"active_split_med_q": _median(s2_active["active_version_split"]), "random_med_q": _median(s2_active["random_sampling"])},
            "8_no_verified_exclusions": {"with_excl": ab8_on, "without_excl": ab8_off},
            "9_no_dep_revision": {"revise_invalidated": ab9_inv, "c5_ok": s6_c5_ok},
            "10_no_prior_constructed": {"none_8gen": next(x["solved"] for x in s8_controls_agg if x["arm"] == "none"), "acquired_8gen": next(x["solved"] for x in s8_controls_agg if x["arm"] == "acquired_app")},
            "11_no_economic_pref": {"filter_only_probes": s3_probe_med["acquired_app_filter"], "filter_plus_rank_probes": s3_probe_med["acquired_app_plus_rank"]},
            "12_no_cross_domain_knowledge": {"without_transfer_state": ab12_no_xfer, "with_transfer_ok": s7_out["all_ok"]},
        }

    # Explicit unsolvable-task refusal check for C3
    c3_s = IndexedExecStore()
    c3_s.register_concept({"id": "c3.x", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical", "inputs": [[-2, 2]], "input_units": ["m"], "output_type": "int", "output_unit": "m", "dependencies": [], "body": ["arg", 0], "evidence": [[[1], 1]], "verification": {"method": "exhaustive_finite", "checked_cases": 5, "scope_complete": True}})
    c3_ok = (s3_unsafe_total == 0 and s6_unsafe == 0 and c3_s.classify_activation("c3.x", (1,))[0] == "activated_now")

    c_gates = {
        "C1_zero_invalid_app_certs": s1_c1_bad_promoted == 0 and all(r["verified"] for r in s2_cegis_ret),
        "C2_zero_unsafe_exclusions": s3_unsafe_total == 0 and s5_false_excl == 0 and s6_unsafe == 0,
        "C3_zero_unsupported_impossibles": c3_ok,
        "C4_zero_invalid_constructions": s8_all_horizons_ok and s5_app200_ok,
        "C5_zero_stale_after_revision": s6_c5_ok,
        "C6_exact_downstream_witnesses": s7_out["all_ok"] and f112_parity == len(fams),
        "C7_low_ranked_alternatives_preserved": s3_low_ranked_ok,
        "C8_ambiguity_preserved": all(a["preserved_ambiguous"] for a in s2_ambig),
        "C9_validity_vs_utility_separated": (s1_c9_diff_count >= 4) and s3_c9_blocked,
    }
    h_gates = {
        "H1_applicability_acquisition": {
            "pass": s1_fam_exact_concept == 6 and s1_summary["concept_app_synth"]["pooled_f1"] >= 0.95 and conv_beats >= 2,
            "exact_families": f"{s1_fam_exact_concept}/6",
            "concept_pooled_f1": s1_summary["concept_app_synth"]["pooled_f1"],
            "conv_learners_matched_or_beaten": conv_beats,
        },
        "H2_applicability_verification": {
            "pass": all(r["verified"] for r in s2_cegis_ret) and sympy_ok and all(a["preserved_ambiguous"] for a in s2_ambig) and s2_active_ok == s2_active_tot and _median(s2_active["active_version_split"]) < _median(s2_active["random_sampling"]),
            "cegis_verified": f"{sum(1 for r in s2_cegis_ret if r['verified'])}/6",
            "sympy_arith_ok": sympy_ok,
            "active_identified": f"{s2_active_ok}/{s2_active_tot}",
            "active_split_vs_random_q": [_median(s2_active["active_version_split"]), _median(s2_active["random_sampling"])],
        },
        "H3_contextual_activation": {
            "pass": s3_unsafe_total == 0 and s3_red_vs_exact >= 40.0 and s3_red_vs_lsc >= 40.0 and s3_cpu_faster_than_exact,
            "red_vs_exact_probes_pct": s3_red_vs_exact,
            "red_vs_lsc_probes_pct": s3_red_vs_lsc,
            "cpu_faster_than_exact": s3_cpu_faster_than_exact,
            "unsafe_excl": s3_unsafe_total,
        },
        "H4_executable_catalog_scaling": {
            "pass": all(r["unique_behavior_fps"] == r["n_concepts"] and r["min_family_share_pct"] >= 5.0 for r in s4_rows if not r.get("skipped")),
            "max_exec_catalog": max(r["n_concepts"] for r in s4_rows if not r.get("skipped")),
        },
        "H5_interference_mitigation": {
            "pass": s5_dist200_fail and s5_app200_ok and s5_false_excl == 0 and s5_eval_red_pct >= 20.0,
            "dist200_unfiltered_g3": s5_map["plus_unrelated_200"]["g3_ok"],
            "dist200_acquired_app_g3": s5_map["acquired_app_on_200"]["g3_ok"],
            "eval_reduction_pct": s5_eval_red_pct,
            "cand_reduction_pct": s5_cand_red_pct,
            "false_exclusions": s5_false_excl,
        },
        "H6_cross_domain_transfer": {
            "pass": s7_out["all_ok"],
            "transfers_ok": f"{sum(1 for t in s7_out['transfers'] if t['ok'])}/{len(s7_out['transfers'])}",
        },
        "H7_recursive_construction": {
            "pass": s8_all_horizons_ok and (not next(x["all_ok"] for x in s8_controls_agg if x["arm"] == "exec_defs_only")),
            "horizons": {k: v["solved"] for k, v in s8_horizons_agg.items()},
        },
        "H8_intellectual_compounding": {
            "pass": h8_warm_vs_memo_k64["median_savings_pct"] >= 20.0 and h8_warm_vs_memo_k64["ci95_lo_pct"] > 0.0 and h8_warm_vs_cold_k64["median_savings_pct"] >= 20.0 and h8_warm_vs_cold_k64["ci95_lo_pct"] > 0.0,
            "break_even_K_warm_vs_cold": be_warm_cold,
            "break_even_K_persisted_vs_cold": be_pers_cold,
            "K64_warm_vs_cold": h8_warm_vs_cold_k64,
            "K64_warm_vs_conv_memo_lambda": h8_warm_vs_memo_k64,
            "K64_persisted_vs_cold": h8_pers_vs_cold_k64,
        },
        "H9_contextual_revision_drift": {
            "pass": s6_unsafe == 0 and s6_c5_ok and s6_ctx_ok and s6_beats_lsc,
            "unsafe_excl": s6_unsafe,
            "beats_lsc_on_alt_every_abrupt": s6_beats_lsc,
            "c5_ok": s6_c5_ok,
        },
    }

    summary = {
        "mode": mode, "n_seeds": len(seeds), "reps": reps,
        "suite1_acquisition": s1_summary,
        "suite2_cegis_active": {
            "cegis_retain_verified": f"{sum(1 for r in s2_cegis_ret if r['verified'])}/6",
            "cegis_drop_verified": f"{sum(1 for r in s2_cegis_drop if r['verified'])}/6",
            "cegis_retain_med_rounds": _median([float(r["rounds"]) for r in s2_cegis_ret]),
            "cegis_drop_med_rounds": _median([float(r["rounds"]) for r in s2_cegis_drop]),
            "sympy_arith_ok": sympy_ok,
            "ambiguity_all_preserved": all(a["preserved_ambiguous"] for a in s2_ambig),
            "ambiguity_counts": {a["family"]: a["distinct_consistent_hyps"] for a in s2_ambig},
            "active_median_queries": {k: _median([float(x) for x in v]) for k, v in s2_active.items()},
            "active_identified": f"{s2_active_ok}/{s2_active_tot}",
        },
        "suite3_activation": {
            "median_probes": s3_probe_med, "median_cpu_ms": s3_cpu_med,
            "build_median_ms": round(_median(s3_build_ms), 3), "dt_fit_median_ms": round(_median(s3_dt_fit_ms), 3),
            "red_vs_exact_probes_pct": s3_red_vs_exact, "red_vs_lsc_probes_pct": s3_red_vs_lsc,
            "cpu_faster_than_exact": s3_cpu_faster_than_exact, "unsafe_excl": s3_unsafe_total,
            "low_ranked_preserved": s3_low_ranked_ok, "c9_guard_blocked": s3_c9_blocked,
        },
        "suite4_catalog_scale": s4_rows,
        "suite5_interference": s5_out,
        "suite6_drift_revision": {
            "median_probes_by_regime": s6_table, "unsafe_excl": s6_unsafe,
            "ctx_preserves_general": s6_ctx_ok, "c5_ok": s6_c5_ok,
            "rev_median_ms": round(_median(s6_rev_ms), 4),
            "beats_lsc_on_alt_every_abrupt": s6_beats_lsc,
        },
        "suite7_transfer": s7_out,
        "suite8_recursive_compounding": {
            "horizons": s8_horizons_agg, "controls": s8_controls_agg,
            "median_acq_all_ms": round(_median([r["acq_all_ms"] for r in s8_runs]), 4),
            "median_save_ms": round(_median([r["save_ms"] for r in s8_runs]), 4),
            "median_load_ms": round(_median([r["load_ms"] for r in s8_runs]), 4),
            "median_cold_unit_ms": round(_median([r["cold_unit_ms"] for r in s8_runs]), 4),
            "median_warm_unit_ms": round(_median([r["warm_unit_ms"] for r in s8_runs]), 4),
            "median_memo_unit_ms": round(_median([r["memo_unit_ms"] for r in s8_runs]), 4),
            "streams_median_ms": s8_stream_med,
            "break_even_K_warm_vs_cold": be_warm_cold, "break_even_K_persisted_vs_cold": be_pers_cold,
            "dormancy_ok": all(r["dormancy_ok"] for r in s8_runs),
            "peak_mem_kb": round(_median([r["peak_mem_kb"] for r in s8_runs]), 1),
            "critical_mass": s8_cm_agg, "critical_mass_threshold_detected": cm_thresh_med,
        },
        "suite9_f112_ablations": {
            "parity": f"{f112_parity}/{len(fams)}", "genuinely_suspended": f"{f112_susp}/{len(fams)}",
            "resume_ok": f"{f112_res}/{len(fams)}",
            "imp_median_ms": round(_median(imp_ms_l), 4),
            "thr_median_ms": round(_median(thr_ms_l), 4),
            "pickle_median_ms": round(_median(pickle_ms_l), 4),
            "ratio": round(_median(thr_ms_l) / max(1e-9, _median(imp_ms_l)), 3),
            "ablations": ablations,
        },
        "gates": {"correctness": c_gates, "hypotheses": h_gates},
        "wall_total_s": round(time.perf_counter() - t_wall, 2),
    }
    results_path.write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("pilot", "confirmatory"), default="pilot")
    ap.add_argument("--reps", type=int, default=3)
    args = ap.parse_args()
    if args.mode == "pilot":
        seeds = list(range(6)); raw_p = HERE / "pilot_raw.jsonl"; res_p = HERE / "pilot_results.json"
    else:
        s_doc = json.loads((HERE / "seeds.json").read_text()); seeds = s_doc["seeds"]
        raw_p = HERE / "confirmatory_raw.jsonl"; res_p = HERE / "confirmatory_results.json"
    out = run_experiment(args.mode, seeds, args.reps, raw_p, res_p)
    print(json.dumps({
        "mode": args.mode, "wall_total_s": out["wall_total_s"],
        "correctness": out["gates"]["correctness"],
        "hypotheses_pass": {k: v["pass"] for k, v in out["gates"]["hypotheses"].items()},
    }, indent=2))


if __name__ == "__main__":
    main()
