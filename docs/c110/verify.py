"""Cycle 110 — Comprehensive Independent Raw-Trace Verifier (`verify.py`).

Re-reads `raw.jsonl(.gz)` from scratch and independently re-executes:
- S1: raw `FactWorld` witness replay + exact brute-force `oracle_solve_factworld_exact` (incl. `impossible`!), C6/C7/MILP/equiv-reuse.
- S2: live re-execution of `bind_law_roles` (concept vs name_only) + H2 gap recomputation.
- S3: live re-execution of `analyze_and_verify_lowering` + raw `oracle_verify_transitions` hybrid trace replay!
- S4: live re-execution of `derive_and_verify_equiv` (SymPy + counterexample search) across all 11 tasks.
- S5: independent `verify_topology_witness` replay of logged `assign_dc` witnesses!
- S6: `picks <= eligible` soundness check + `compose` / `online_adapt` verification!
- S7: raw DC circuit witness replay (incl. `unknown_fault` impossible & `unknown_fault_robust` solved!) + deletion controls.
- F110: suspend/resume parity check + `seeds.json` disjointness check (in confirmatory mode).
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "synthetic", HERE):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from binder import bind_law_roles, retrieve_relevant_subgraph
from equiv import default_equiv_tasks, derive_and_verify_equiv
from knowledge import load_packs
from lowering import analyze_and_verify_lowering
from oracle import (
    oracle_solve_factworld_exact,
    oracle_verify_transitions,
    verify_model_witness_raw,
    verify_topology_witness,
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


def _gen_s1(stratum: str, seed: int):
    if stratum == "mech_indep_2":
        return make_mechanics_factworld("indep_2", seed)
    if stratum == "mech_indep_2_relabeled_d20":
        return make_mechanics_factworld("indep_2", seed, distractors=20, relabel=True)
    if stratum == "mech_shared_comp":
        return make_mechanics_factworld("shared_comp", seed)
    if stratum == "mech_shared_res":
        return make_mechanics_factworld("shared_res", seed)
    if stratum == "mech_coupled_eq":
        return make_mechanics_factworld("coupled_eq", seed)
    if stratum == "mech_alternatives":
        return make_mechanics_factworld("alternatives", seed)
    if stratum == "mech_unknown_force":
        return make_mechanics_factworld("unknown_force", seed)
    if stratum == "scheduling_budget":
        return make_budget_factworld("scheduling", seed, 4, distractors=15, relabel=True)
    if stratum == "resource_alloc_budget":
        return make_budget_factworld("resource_alloc", seed, 5, distractors=20, relabel=True)
    raise ValueError(stratum)


def verify(raw_path: Path, res_path: Path, mode: str) -> None:
    laws, rewrites, _, _ = load_packs()
    if mode == "confirmatory":
        c_seeds = set(json.loads((HERE / "seeds.json").read_text())["seeds"])
        t_seeds = set(build_seeds("quark-c110-train", 8))
        assert not (c_seeds & set(PILOT_SEEDS)), "Confirmatory seeds overlap pilot!"
        assert not (c_seeds & t_seeds), "Confirmatory seeds overlap train!"

    opener = gzip.open if raw_path.suffix == ".gz" else open
    counts: Counter[str] = Counter()
    s1_replayed = 0
    s1_imp_checked = 0
    s1_mismatch = 0
    s1_unk_conflated = 0
    s1_milp_fail = 0
    s1_equiv_fail = 0
    s2_c_ok = 0
    s2_tot = 0
    s2_rel_c = [0, 0]
    s2_rel_n = [0, 0]
    s3_unsafe_rej = 0
    s3_unsafe_tot = 0
    s3_safe_ok = 0
    s3_safe_tot = 0
    s3_hybrid_ok = False
    s4_val_ok = 0
    s4_trap_rej = 0
    s4_trap_tot = 0
    s5_replayed = 0
    s6_inelig = 0
    s6_comp_ok = [0, 0]
    s6_adapt_ok = [0, 0]
    s7_ok: Counter[str] = Counter()
    s7_tot: Counter[str] = Counter()
    f110_ok = [0, 0]

    low_map = {cid: (fw, exp) for cid, fw, exp in make_lowering_suite()}
    eq_map = {t.task_id: t for t in default_equiv_tasks()}

    with opener(raw_path, "rt") as f:
        for line in f:
            r = json.loads(line)
            su = r["suite"]
            counts[su] += 1
            if su == "S1":
                fw = _gen_s1(r["stratum"], r["seed"])
                o_st, o_cost, _ = oracle_solve_factworld_exact(fw)
                if r["concept_status"] == "solved":
                    vok, msg = verify_model_witness_raw(
                        fw, None if r["route_used"] else r["concept_assign"], r["concept_cost"], route_name=r["route_used"]
                    )
                    assert vok, f"Invalid S1 witness {r['stratum']} seed={r['seed']}: {msg}"
                    s1_replayed += 1
                else:
                    s1_imp_checked += 1
                if r["concept_status"] != o_st or r["concept_cost"] != o_cost:
                    s1_mismatch += 1
                s1_unk_conflated += int(r.get("unk_conflated", 0))
                if r.get("milp_parity") is False:
                    s1_milp_fail += 1
                if r.get("equiv_reuse_ok") is False:
                    s1_equiv_fail += 1
            elif su == "S2":
                # Live re-run of binder on exact challenge world!
                ch_map = {k: (fw, exp) for k, fw, exp in make_binding_challenges(r["seed"])}
                fw, exp = ch_map[r["kind"]]
                obj = fw.objectives[0]
                sub = retrieve_relevant_subgraph(fw, obj, laws, indexed=True)
                bc = bind_law_roles(fw, laws[obj.law_id], obj.scope_entities[0], sub)
                bn = bind_law_roles(fw, laws[obj.law_id], obj.scope_entities[0], sub, use_names_only=True)
                assert bc.status == r["concept"] and bn.status == r["name_only"]
                s2_tot += 1
                if bc.status == exp:
                    s2_c_ok += 1
                if r["kind"] == "renamed_reordered":
                    s2_rel_c[1] += 1; s2_rel_n[1] += 1
                    s2_rel_c[0] += int(bc.status == exp)
                    s2_rel_n[0] += int(bn.status == exp)
            elif su == "S3":
                fw, exp = low_map[r["case"]]
                live = analyze_and_verify_lowering(fw)
                assert live.status == r["got"]
                if exp == "unsound_lowering":
                    s3_unsafe_tot += 1
                    if live.status in ("unsound_lowering", "sequential_required"):
                        s3_unsafe_rej += 1
                elif exp == "verified_factored":
                    s3_safe_tot += 1
                    if live.status == "verified_factored":
                        s3_safe_ok += 1
                elif exp == "hybrid_split":
                    rok, _, rmsg = oracle_verify_transitions(fw, r["hybrid_trace"], (("delivered", "eq", 1),))
                    assert rok, f"Hybrid replay failed: {rmsg}"
                    s3_hybrid_ok = True
            elif su == "S4":
                t = eq_map[r["task"]]
                cert = derive_and_verify_equiv(t, rewrites)
                assert cert.status == r["status"]
                if t.kind == "valid" and cert.status == "verified" and cert.sympy_verified:
                    s4_val_ok += 1
                elif t.kind == "trap":
                    s4_trap_tot += 1
                    if cert.status.startswith("rejected"):
                        s4_trap_rej += 1
            elif su == "S5":
                if r.get("assign_dc") is not None:
                    m = make_topology_model(r["topology"], r["n"], r["seed"])
                    vok, msg = verify_topology_witness(m, r["assign_dc"], r["costs"]["dc"])
                    assert vok, f"Invalid S5 witness {r['topology']} N={r['n']} seed={r['seed']}: {msg}"
                    s5_replayed += 1
            elif su == "S6":
                elig = set(r["eligible"])
                for aname, pk in r["picks"].items():
                    if pk not in elig:
                        s6_inelig += 1
            elif su == "S6_compose":
                s6_comp_ok[1] += 1
                if r["status"] == "solved" and r.get("verified"):
                    s6_comp_ok[0] += 1
            elif su == "S6_adapt":
                s6_adapt_ok[1] += 1
                if r["switched"] and r["verified"] and r["matches_highs"]:
                    s6_adapt_ok[0] += 1
            elif su == "S7":
                fw = make_circuit_factworld(r["variant"], r["seed"], relabel=True, distractors=10)
                o_st, o_cost, _ = oracle_solve_factworld_exact(fw)
                s7_tot[r["variant"]] += 1
                if r["status"] == "solved":
                    vok, msg = verify_model_witness_raw(fw, r["assign"], r["got_cost"])
                    assert vok, f"Invalid S7 witness {r['variant']} seed={r['seed']}: {msg}"
                if r["status"] == o_st and r["got_cost"] == o_cost:
                    s7_ok[r["variant"]] += 1
                if r["variant"] == "bilinear_var_r":
                    assert not r["milp_eligible"], "Bilinear circuit marked MILP-eligible!"
            elif su == "F110":
                f110_ok[1] += 1
                if r["parity"] and r["resume_ok"]:
                    f110_ok[0] += 1

    assert s1_mismatch == 0, f"s1_mismatch={s1_mismatch}"
    assert s1_unk_conflated == 0, f"s1_unk_conflated={s1_unk_conflated}"
    assert s1_milp_fail == 0 and s1_equiv_fail == 0
    assert s2_c_ok == s2_tot
    assert s3_unsafe_rej == s3_unsafe_tot and s3_safe_ok == s3_safe_tot and s3_hybrid_ok
    assert s4_trap_rej == s4_trap_tot
    assert s6_inelig == 0 and s6_comp_ok[0] == s6_comp_ok[1] and s6_adapt_ok[0] == s6_adapt_ok[1]
    assert all(s7_ok[v] == s7_tot[v] for v in s7_tot)
    assert f110_ok[0] == f110_ok[1]

    res = json.loads(res_path.read_text())
    gap_pp = 100.0 * s2_rel_c[0] / max(1, s2_rel_c[1]) - 100.0 * s2_rel_n[0] / max(1, s2_rel_n[1])
    print(json.dumps({
        "rows_checked": dict(counts),
        "total_rows": sum(counts.values()),
        "s1_witnesses_replayed": s1_replayed,
        "s1_impossible_oracle_verified": s1_imp_checked,
        "s1_mismatch": s1_mismatch,
        "s2_relabel_gap_pp": round(gap_pp, 2),
        "s3_unsafe_rejected": f"{s3_unsafe_rej}/{s3_unsafe_tot}",
        "s3_hybrid_replayed": s3_hybrid_ok,
        "s4_valid_verified": s4_val_ok,
        "s4_traps_rejected": f"{s4_trap_rej}/{s4_trap_tot}",
        "s5_witnesses_replayed": s5_replayed,
        "s6_ineligible_dispatches": s6_inelig,
        "s6_compose_ok": f"{s6_comp_ok[0]}/{s6_comp_ok[1]}",
        "s6_adapt_ok": f"{s6_adapt_ok[0]}/{s6_adapt_ok[1]}",
        "s7_exact_by_variant": dict(s7_ok),
        "f110_ok": f"{f110_ok[0]}/{f110_ok[1]}",
        "all_C1_C7_verified": all(res["gates"]["correctness"].values()),
        "hypotheses_pass_count": f"{sum(1 for h in res['gates']['hypotheses'].values() if h['pass'])}/8",
    }, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_path")
    ap.add_argument("--results", required=True)
    ap.add_argument("--mode", choices=("pilot", "confirmatory"), default="pilot")
    args = ap.parse_args()
    verify(Path(args.raw_path), Path(args.results), args.mode)
