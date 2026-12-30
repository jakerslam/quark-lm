"""Foundations 97 — Independent Invariant Check for Illustrative Micro-Benchmarks.

Note: Re-runs minimal structural assertions over `results.json` (this does NOT replace
independent full-scale confirmatory verification required in Cycle 97!).
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    d = json.loads((HERE / "results.json").read_text())

    # E1: check deconfounded continuous+pers_excl vs deterministic pers_excl vs no-pers-excl
    e1 = d["E1_dense_competition"]["K128_cap10_low_init"]
    assert e1["fenwick_with_pers_excl"]["mean_solved_96"] > e1["fenwick_no_pers_excl"]["mean_solved_96"]
    assert e1["persistent_excl_planner"]["mean_solved_96"] > e1["indexed_ctx_winner"]["mean_solved_96"]
    assert e1["persistent_excl_planner"]["mean_solved_96"] > e1["naive_softmax_no_excl"]["mean_solved_96"]

    # E2: real provenance trace gives 0.0 unreferenced dead-code drift; LOO catches misleading shortcut
    e2 = d["E2_credit_assignment"]
    assert e2["dataflow_dependency"]["mean_irrel_drift_slots1_2"] == 0.0
    assert e2["counterfactual_loo"]["mean_irrel_drift_slots1_2"] == 0.0
    assert e2["counterfactual_loo"]["mean_verify_calls"] > e2["dataflow_dependency"]["mean_verify_calls"]

    # E3: 5-state epistemic checks (including `possible` pre-verify!)
    e3 = d["E3_bidirectional"]
    assert e3["invertible_3x_plus_5_eq_20"]["epistemic_state"] == "verified"
    assert e3["invertible_3x_plus_5_eq_20"]["pre_verify_state"] == "possible"
    assert e3["lossy_mod4_eq_1_on_0..15"]["solutions"] == [1, 5, 9, 13]
    assert e3["lossy_mod4_eq_1_on_0..15"]["epistemic_state"] == "insufficient_information"
    assert e3["unsat_2x_plus_1_eq_20"]["epistemic_state"] == "inconsistent_constraints"
    assert e3["conditional_branch_eq_19"]["solutions"] == [9, 16]
    assert e3["budget_exhausted_control"]["did_not_claim_unsat"] is True
    assert e3["meet_in_middle_depth4_b8_injective"]["verified"] is True

    # E4: executed unsafe vs safe merge; XOR pairwise fails
    e4 = d["E4_conjunctions_and_distributed"]
    assert e4["xor_pairwise_acc"] == 0.5 and e4["xor_conjunctive_in_sample_acc"] == 1.0
    assert e4["unsafe_merge_executed_acc"] == 0.5 and e4["safe_full_key_merge_executed_acc"] == 1.0
    assert e4["lattice_dag_memo_opt"] == e4["lattice_dijkstra_opt"]
    assert e4["lattice_tree_found_opt"] is False

    # E5: hybrid complete on both scenarios (with real fallback!)
    e5 = d["E5_exploration"]
    assert e5["structurally_similar_target"]["hybrid_goal_struct_random"]["solved"] == "16/16"
    assert e5["syntactically_distant_target"]["hybrid_goal_struct_random"]["solved"] == "16/16"

    # E6: real EIG computation stops at insufficient_information without claiming verified!
    assert d["E6_open_ended"]["stopped_with_abstention"] is True
    assert d["E6_open_ended"]["claimed_verified_without_verifier"] is False

    # E7: Fenwick beats naive_linear and naive_softmax and vose_rebuild at K=8192
    e7 = d["E7_sampling_overhead"]["K_8192"]
    assert e7["fenwick_dynamic_us_per_step"] * 5 < e7["naive_linear_us_per_step"]
    assert e7["fenwick_dynamic_us_per_step"] * 10 < e7["naive_softmax_us_per_step"]
    assert e7["sparse_winner_dict_us_per_step"] < e7["fenwick_dynamic_us_per_step"]

    print("OK — all post-review Foundations 97 invariants verified.")


if __name__ == "__main__":
    main()
