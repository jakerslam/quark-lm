"""Cycle 98 — Independent Verification Script (Post-Audit Hardened).

Validates WITHOUT importing `run_all`:
  1. `seeds.json` SHA-256 derivation (`build_confirmatory_seeds(32)`).
  2. Bijectivity & exact inverse consistency of all 8 substrate primitives on `{0..15}`.
  3. Complete raw JSONL validation across ALL 7 suites (`S1..S7`): uniqueness, bounds,
     exact expected row counts, and non-empty coverage.
  4. Independent behavioral re-execution of Suite 3 discovered `A, B, C` sequences
     against target primitive sequences (`eval_seq(found) == eval_seq(target)`).
  5. Full-seed (ALL `n_seeds`, not just 4!) graph hygiene & Maslov-Sneppen verification:
     `E == 2048`, 0 self-loops, 0 duplicate neighbors, symmetry, exact degree-sequence match,
     and non-identity rewiring.
  6. Independent paired-bootstrap recomputation (5,000 draws, seed 98005) directly from raw
     rows for ALL 8 milestones (A–H), including Milestone C's `>=40%` clause, Milestone F's
     strict `B AND C` conjunction, Milestone E from S3/S6 raw rows, and Milestone H's
     persistent-memory check from S5 raw rows.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import random
import statistics
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from substrate import (
    DEV_SEEDS,
    PRIM_FWD_TABLES,
    PRIM_INV_TABLES,
    build_catalog,
    build_confirmatory_seeds,
    build_named_topologies,
    degree_signature,
    edge_count,
    eval_seq,
)


def _boot_savings(base_vals: list[float], cand_vals: list[float], n_draws: int = 5000, seed: int = 98005) -> tuple[float, float, float]:
    assert len(base_vals) == len(cand_vals) and len(base_vals) > 0
    n = len(base_vals)
    diffs = [(b - c) / b * 100.0 if b > 0 else 0.0 for b, c in zip(base_vals, cand_vals)]
    obs = statistics.median(diffs)
    rng = random.Random(seed)
    boot = sorted(statistics.median(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_draws))
    return round(obs, 3), round(boot[int(0.025 * n_draws)], 3), round(boot[int(0.975 * n_draws)], 3)


def _read_lines(path: Path) -> list[str]:
    if path.suffix == ".gz":
        return gzip.decompress(path.read_bytes()).decode("utf-8").splitlines()
    return path.read_text().splitlines()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_jsonl", type=Path)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--mode", choices=("dev", "confirmatory"), default="confirmatory")
    args = ap.parse_args()

    if args.mode == "confirmatory":
        expected_seeds = json.loads((HERE / "seeds.json").read_text())["seeds"]
        recomp_seeds = [
            int.from_bytes(hashlib.sha256(f"quark-c98-confirmatory-v2:{i}".encode()).digest()[:8], "big") % (2**31 - 1)
            for i in range(32)
        ]
        assert expected_seeds == recomp_seeds == build_confirmatory_seeds(32), "seeds.json SHA-256 mismatch!"
    else:
        expected_seeds = DEV_SEEDS
    n_seeds = len(expected_seeds)
    seed_set = set(expected_seeds)

    # Primitive bijectivity & exact inverse tables
    for op, (fwd, inv) in enumerate(zip(PRIM_FWD_TABLES, PRIM_INV_TABLES)):
        assert sorted(fwd) == list(range(16))
        assert all(inv[fwd[x]] == x and fwd[inv[x]] == x for x in range(16))

    s1: dict[tuple[int, str], dict[str, Any]] = {}
    s2: dict[tuple[int, str], dict[str, Any]] = {}
    s3: dict[tuple[int, str], dict[str, Any]] = {}
    s4: dict[tuple[int, int, str], dict[str, Any]] = {}
    s5: dict[str, dict[str, Any]] = {}
    s6: dict[int, dict[str, Any]] = {}
    s7: dict[tuple[int, str], dict[str, Any]] = {}
    s3_seq_verified = 0

    for line in _read_lines(args.raw_jsonl):
        if not line.strip():
            continue
        r = json.loads(line)
        st = r["suite"]
        if st == 5:
            k5 = r["key"]
            assert k5 not in s5
            s5[k5] = r
            continue
        assert r["seed"] in seed_set
        if st == 1:
            k = (r["seed"], r["arm"])
            assert k not in s1
            assert r["solved"] == 64 and r["sib_prop"] >= 1.0 and r["mis_prop"] >= 1.0
            assert r["sib_vec"] >= r["sib_prop"] and r["sib_rej_saved"] >= 0.0
            if r["arm"] in ("no_topology", "verified_experience"):
                assert r["edges"] == 0
            else:
                assert r["edges"] == 2048 and r["final_edges"] == 2048
            s1[k] = r
        elif st == 2:
            k = (r["seed"], r["arm"])
            assert k not in s2
            assert r["equalized_proposals"] >= 1.0 and r["median_vec_steps"] >= r["equalized_proposals"]
            assert r["state_bytes_full"] > 0 and r["state_bytes_c1_scope"] > 0
            s2[k] = r
        elif st == 3:
            k = (r["seed"], r["arm"])
            assert k not in s3
            assert r["A_ok"] == 1 and 1 <= r["A_prop"] <= 600
            assert r["B_ok"] in (0, 1) and 1 <= r["B_prop"] <= 600
            assert r["C_ok"] in (0, 1) and 1 <= r["C_prop"] <= 600
            # Independent behavioral verification of EVERY discovered program!
            assert eval_seq(tuple(r["A_seq"])) == eval_seq(tuple(r["A_target"]))
            s3_seq_verified += 1
            if r["B_ok"] == 1:
                assert eval_seq(tuple(r["B_seq"])) == eval_seq(tuple(r["B_target"]))
                s3_seq_verified += 1
            if r["C_ok"] == 1:
                assert eval_seq(tuple(r["C_seq"])) == eval_seq(tuple(r["C_target"]))
                s3_seq_verified += 1
            s3[k] = r
        elif st == 4:
            k4 = (r["seed"], r["K"], r["arm"])
            assert k4 not in s4
            assert r["K"] in (64, 256, 1024) and r["solved"] in (0, 1) and 1.0 <= r["proposals"] <= r["K"]
            s4[k4] = r
        elif st == 6:
            assert r["seed"] not in s6
            s6[r["seed"]] = r
        elif st == 7:
            k = (r["seed"], r["horizon"])
            assert k not in s7
            assert r["solved_ok"] == 1
            assert r["p_no_K"] > 0 and r["p_topo_L0"] > 0 and r["p_conv_ngram"] > 0
            assert r["cost_topo_L0"] >= 0.01 * r["p_topo_L0"] - 1e-6
            assert r["cost_conv_ngram"] >= 0.01 * r["p_conv_ngram"] - 1e-6
            assert abs(r["U_topo_L0"] - (r["cost_no_K"] - r["cost_topo_L0"])) < 1e-3
            s7[k] = r
        else:
            raise AssertionError(f"Unknown suite {st}")

    assert len(s1) == n_seeds * 8
    assert len(s2) == n_seeds * 5
    assert len(s3) == n_seeds * 9
    assert len(s4) == n_seeds * 3 * 7
    assert len(s5) == 11  # 3*3 + 2
    assert len(s6) == n_seeds
    assert len(s7) == n_seeds * 2

    # Verify graph hygiene & exact Maslov-Sneppen degree match across ALL seeds!
    for s in expected_seeds:
        progs, behs = build_catalog(s, m_programs=512, depth=4)
        topos = build_named_topologies(progs, behs, target_deg=8, seed=s)
        for name, adj in topos.items():
            if name in ("no_topology", "verified_experience"):
                assert edge_count(adj) == 0
                continue
            assert edge_count(adj) == 2048
            for u, nbrs in adj.items():
                assert u not in nbrs and len(nbrs) == len(set(nbrs))
                for v in nbrs:
                    assert u in adj[v]
        ss, dr = topos["shared_subexpr"], topos["degree_matched_random"]
        assert degree_signature(ss) == degree_signature(dr)
        assert {u: set(v) for u, v in ss.items()} != {u: set(v) for u, v in dr.items()}

    data = json.loads(args.results.read_text())
    ms = data["milestones"]

    # Independent Milestone A
    deg_r = [s1[(s, "degree_matched_random")]["sib_prop"] for s in expected_seeds]
    best_topo = min(
        ("shared_primitive", "shared_subexpr", "hierarchical_comp", "functional_equiv"),
        key=lambda a: statistics.median(s1[(s, a)]["sib_prop"] for s in expected_seeds),
    )
    a_obs, a_lo, _ = _boot_savings(deg_r, [s1[(s, best_topo)]["sib_prop"] for s in expected_seeds])
    assert ms["A_topological_relevance"]["pass"] == (a_obs >= 25.0 and a_lo > 0.0)

    # Independent Milestone B
    b_obs, b_lo, _ = _boot_savings(
        [s2[(s, "no_inherited_links")]["equalized_proposals"] for s in expected_seeds],
        [s2[(s, "inherited_topology_L0")]["equalized_proposals"] for s in expected_seeds],
    )
    assert ms["B_compositional_acquisition"]["pass"] == (b_obs >= 25.0 and b_lo > 0.0)

    # Independent Milestone C (strict: >=95% solved, <20% K=1024, >=40% vs unindexed & boltzmann)
    bi_p = [s4[(s, 1024, "bidir_topo_intersection")]["proposals"] for s in expected_seeds]
    bi_ok = sum(s4[(s, 1024, "bidir_topo_intersection")]["solved"] for s in expected_seeds) / n_seeds
    cu_obs, cu_lo, _ = _boot_savings([s4[(s, 1024, "unindexed_rotating_excl")]["proposals"] for s in expected_seeds], bi_p)
    cb_obs, cb_lo, _ = _boot_savings([s4[(s, 1024, "boltzmann_exp_R_T")]["proposals"] for s in expected_seeds], bi_p)
    ms_c = (bi_ok >= 0.95) and (statistics.median(bi_p) / 1024.0 * 100.0 < 20.0) and (cu_obs >= 40.0 and cu_lo > 0.0) and (cb_obs >= 40.0 and cb_lo > 0.0)
    assert ms["C_intrinsic_selection"]["pass"] == ms_c

    # Independent Milestone D
    l3p, _, _ = _boot_savings([s2[(s, "inherited_topology_L0")]["equalized_proposals"] for s in expected_seeds], [s2[(s, "explicit_applicability_L3")]["equalized_proposals"] for s in expected_seeds])
    l3c, _, _ = _boot_savings([s2[(s, "inherited_topology_L0")]["lifecycle_cpu_ms"] for s in expected_seeds], [s2[(s, "explicit_applicability_L3")]["lifecycle_cpu_ms"] for s in expected_seeds])
    l2p, _, _ = _boot_savings([s2[(s, "comp_derived_applicability_L2")]["equalized_proposals"] for s in expected_seeds], [s2[(s, "explicit_applicability_L3")]["equalized_proposals"] for s in expected_seeds])
    l2c, _, _ = _boot_savings([s2[(s, "comp_derived_applicability_L2")]["lifecycle_cpu_ms"] for s in expected_seeds], [s2[(s, "explicit_applicability_L3")]["lifecycle_cpu_ms"] for s in expected_seeds])
    assert ms["D_architectural_efficiency"]["pass"] == ((l3p <= 5.0) or (l3p >= 15.0 and l3c >= 15.0 and l2p >= 15.0 and l2c >= 15.0))

    # Independent Milestone E (from S3 & S6 raw rows!)
    e_gen1 = all(s3[(s, "full_acquired_topology")]["A_ok"] == 1 for s in expected_seeds)
    e_ncs = all(s6[s]["nc4_ok"] == 1 and s6[s]["nc5_ok"] == 1 and s6[s]["nc6_ok"] == 1 for s in expected_seeds)
    assert ms["E_autonomous_discovery"]["pass"] == (e_gen1 and e_ncs)

    # Independent Milestone F (strict B AND C conjunction!)
    f_sol = all(sum(s3[(s, "full_acquired_topology")][f"{g}_ok"] for s in expected_seeds) / n_seeds >= 0.90 for g in ("A", "B", "C"))
    da, da_lo, _ = _boot_savings([float(s3[(s, "drop_composite_A")]["B_prop"]) for s in expected_seeds], [float(s3[(s, "full_acquired_topology")]["B_prop"]) for s in expected_seeds])
    db, db_lo, _ = _boot_savings([float(s3[(s, "drop_composite_B")]["C_prop"]) for s in expected_seeds], [float(s3[(s, "full_acquired_topology")]["C_prop"]) for s in expected_seeds])
    deb, deb_lo, _ = _boot_savings([float(s3[(s, "drop_edges_keep_exec")]["B_prop"]) for s in expected_seeds], [float(s3[(s, "full_acquired_topology")]["B_prop"]) for s in expected_seeds])
    dec, dec_lo, _ = _boot_savings([float(s3[(s, "drop_edges_keep_exec")]["C_prop"]) for s in expected_seeds], [float(s3[(s, "full_acquired_topology")]["C_prop"]) for s in expected_seeds])
    assert ms["F_cumulative_3gen"]["pass"] == (f_sol and da >= 25.0 and da_lo > 0.0 and db >= 25.0 and db_lo > 0.0 and deb >= 15.0 and deb_lo > 0.0 and dec >= 15.0 and dec_lo > 0.0)

    # Independent Milestone G (from S7 raw rows)
    g_obs, g_lo, _ = _boot_savings(
        [s7[(s, "persistent_related_64")]["cost_conv_ngram"] for s in expected_seeds],
        [s7[(s, "persistent_related_64")]["cost_topo_L0"] for s in expected_seeds],
    )
    assert ms["G_economic_advantage"]["pass"] == (g_obs >= 20.0 and g_lo > 0.0)

    # Independent Milestone H (from S5 raw rows, including persistent memory check!)
    h100, h100k = s5["N100_d16"], s5["N100000_d16"]
    h_mem = (h100k["cap_peak_bytes"] < h100k["uncap_peak_bytes"]) and (h100k["cap_total_directed_edges"] < h100k["uncap_total_directed_edges"])
    ms_h = (h100k["cap_median_active_degree"] <= 16) and (h100k["cap_hot_degree"] <= 16) and (h100k["cap_warm_trav_us"] / max(1e-9, h100["cap_warm_trav_us"]) < 10.0) and h_mem and h100k["rare_pinned_retained"]
    assert ms["H_scalable_maintenance"]["pass"] == ms_h

    print(json.dumps({
        "mode": args.mode,
        "rows_checked": {"S1": len(s1), "S2": len(s2), "S3": len(s3), "S4": len(s4), "S5": len(s5), "S6": len(s6), "S7": len(s7)},
        "s3_discovered_programs_reexecuted": s3_seq_verified,
        "all_seeds_graph_hygiene_and_rewiring_verified": n_seeds,
        "raw_bootstrap_spot": {"A": a_obs, "B": b_obs, "C_unidx": cu_obs, "C_boltz": cb_obs, "G": g_obs},
        "all_8_milestones_independently_verified": True,
    }, indent=2))


if __name__ == "__main__":
    main()
