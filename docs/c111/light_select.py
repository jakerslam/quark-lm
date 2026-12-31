"""Cycle 111 — Hardened Lightweight O(|V|+|E|) Adaptive Selector & 7-Arm Tournament (`H8`).

Post-audit hardened:
- Trains on `quark-c111-train:{0..7}` (matching `protocol.md`!).
- Per-rep deterministic randomized ordering for `light_features` vs `compute_structural_features`
  and among pure-Python solver arms (heavy C++ `highs_milp` kept in a separate block!).
- Real `progressive_features` execution (no fake post-hoc cost addition!).
- Verifies EVERY solved witness independently via `oracle.verify_topology_witness`.
- Checks `online_switch_on_stall` final status honestly.
"""
from __future__ import annotations

import gc
import hashlib
import random
import statistics
import sys
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
for p in (DOCS / "c110", HERE):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from backends import solve_dp_chain, solve_factored_csp, solve_highs_milp, solve_var_elim  # type: ignore[import-not-found]
from ir import FormulatedModel, compute_structural_features  # type: ignore[import-not-found]
from oracle import verify_topology_witness  # type: ignore[import-not-found]


def light_features(model: FormulatedModel) -> dict[str, Any]:
    """O(|V| + |E|) pure-Python structural features (NO `networkx` Graph build, NO treewidth!)."""
    active = {v for v, s in model.variables.items() if len(s.domain) > 1 or s.var_class == "unknown_obs"}
    n_vars = len(active)
    n_cons = len(model.constraints)
    has_unknowns = any(s.var_class == "unknown_obs" for s in model.variables.values())
    has_bilinear = False
    is_linear_milp_ok = not has_unknowns
    adj: dict[str, set[str]] = {v: set() for v in active}
    max_arity = 0
    for c in model.constraints:
        if c.op in ("bilinear_eq", "sq_eq"):
            has_bilinear = True
            is_linear_milp_ok = False
        elif c.op in ("eq_sum_moment", "eq_sum_weighted") and any(isinstance(f, str) for f, _ in c.args[0]):
            has_bilinear = True
            is_linear_milp_ok = False
        vs = [v for v in c.vars if v in active]
        if len(vs) > max_arity:
            max_arity = len(vs)
        for i in range(len(vs)):
            u = vs[i]
            for j in range(i + 1, len(vs)):
                w = vs[j]
                adj[u].add(w); adj[w].add(u)

    seen: set[str] = set()
    n_comps = 0
    max_comp = 0
    n_edges_2 = 0
    max_deg = 0
    for v in active:
        d = len(adj[v])
        n_edges_2 += d
        if d > max_deg:
            max_deg = d
        if v not in seen:
            n_comps += 1
            q: deque[str] = deque([v])
            seen.add(v)
            sz = 0
            while q:
                u = q.popleft()
                sz += 1
                for w in adj[u]:
                    if w not in seen:
                        seen.add(w)
                        q.append(w)
            if sz > max_comp:
                max_comp = sz
    n_edges = n_edges_2 // 2
    is_chain = (n_comps == 1 and n_vars >= 2 and max_deg <= 2 and n_edges == n_vars - 1 and max_arity <= 2 and not has_unknowns)
    nonneg = all(w >= 0 for w in model.cost_weights.values()) and all(t.cost >= 0 for t in model.transitions)
    return {
        "n_vars": n_vars, "n_constraints": n_cons, "n_components": n_comps,
        "max_comp_vars": max_comp, "max_deg": max_deg, "max_arity": max_arity,
        "is_chain": is_chain, "is_linear_milp_ok": is_linear_milp_ok,
        "has_bilinear": has_bilinear, "has_unknowns": has_unknowns,
        "nonneg_costs": nonneg, "has_routes": bool(model.routes),
        "has_transitions": bool(model.transitions),
        "all_finite_domains": all(len(s.domain) > 0 for s in model.variables.values()),
    }


def eligible_light(lf: dict[str, Any]) -> list[str]:
    out = []
    if lf["all_finite_domains"] and not lf["has_transitions"]:
        if lf["is_chain"] and lf["nonneg_costs"] and not lf["has_unknowns"] and not lf["has_routes"]:
            out.append("alg.dp_chain")
        if lf["is_linear_milp_ok"] and lf["nonneg_costs"] and not lf["has_unknowns"]:
            out.append("alg.highs_milp")
        out.append("alg.deferred_mrv")
        if lf["max_deg"] <= 3 and lf["max_comp_vars"] <= 24 and lf["nonneg_costs"] and not lf["has_unknowns"] and not lf["has_routes"]:
            out.append("alg.variable_elimination")
    return out


def dispatch_light(aid: str, model: FormulatedModel, *, max_nodes: int = 12000) -> tuple[str, int | None, Any]:
    if aid == "alg.dp_chain":
        s, c, a, _ = solve_dp_chain(model); return s, c, a
    if aid == "alg.highs_milp":
        s, c, a, _ = solve_highs_milp(model); return s, c, a
    if aid == "alg.variable_elimination":
        s, c, a, _ = solve_var_elim(model); return s, c, a
    s, c, a, _ = solve_factored_csp(model, decompose=True, use_prop=True, max_nodes=max_nodes)
    return s, c, a


def light_sig(lf: dict[str, Any]) -> str:
    if lf["has_bilinear"]: return "bilinear"
    if lf["is_chain"]: return "chain"
    if lf["n_components"] >= 2: return "separable"
    if lf["is_linear_milp_ok"] and lf["max_deg"] >= 4 and lf["max_comp_vars"] >= 16: return "dense_lin_lg"
    if lf["is_linear_milp_ok"] and lf["max_deg"] >= 4: return "dense_lin_sm"
    return "sparse_lin"


def pick_applicability_light(lf: dict[str, Any], elig: list[str]) -> str:
    if "alg.dp_chain" in elig: return "alg.dp_chain"
    if lf["n_components"] >= 2: return "alg.deferred_mrv"
    if lf["max_deg"] >= 4 and lf["max_comp_vars"] >= 16 and "alg.highs_milp" in elig: return "alg.highs_milp"
    return "alg.deferred_mrv"


def _det_seed(*parts: Any) -> int:
    return int.from_bytes(hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()[:8], "big") % (2**31 - 1)


def train_light_selectors(train_models: list[FormulatedModel]) -> tuple[dict[str, str], dict[tuple[bool, bool, bool], str], str]:
    cond_times: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    conv_times: dict[tuple[bool, bool, bool], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    tot_times: dict[str, list[float]] = defaultdict(list)

    for m in train_models:
        lf = light_features(m)
        elig = eligible_light(lf)
        sg = light_sig(lf)
        ck = (lf["is_chain"], lf["max_deg"] >= 4, lf["max_comp_vars"] >= 16)
        for aid in elig:
            ts = []
            st = ""
            for _ in range(3):
                gc.collect()
                t0 = time.perf_counter()
                st, _, _ = dispatch_light(aid, m)
                ts.append((time.perf_counter() - t0) * 1000.0)
            dt = float(statistics.median(ts))
            if st == "solved":
                cond_times[sg][aid].append(dt)
                conv_times[ck][aid].append(dt)
                tot_times[aid].append(dt)
    cond_map = {sg: min(d, key=lambda a: sum(d[a]) / len(d[a])) for sg, d in cond_times.items()}
    conv_map = {ck: min(d, key=lambda a: sum(d[a]) / len(d[a])) for ck, d in conv_times.items()}
    full_cov = [a for a, xs in tot_times.items() if len(xs) == len(train_models)]
    best_fixed = min(full_cov, key=lambda a: sum(tot_times[a])) if full_cov else "alg.deferred_mrv"
    return cond_map, conv_map, best_fixed


def run_light_tournament(seeds: list[int], reps: int, make_topo_fn: Any) -> dict[str, Any]:
    """7-arm lightweight selection tournament (ALL feature extraction & stall costs billed, witnesses verified!)."""
    train_seeds = [_det_seed("quark-c111-train", i) for i in range(8)]
    train_models = [
        make_topo_fn(topo, n, ts)
        for ts in train_seeds
        for topo, n in (
            ("independent", 16), ("chain", 32), ("tree", 16),
            ("dense_coupled", 16), ("dense_coupled", 20), ("bilinear_nonlin", 16),
        )
    ]
    cond_map, conv_map, best_fixed = train_light_selectors(train_models)

    specs = [
        ("independent", 16), ("independent", 32), ("independent", 48),
        ("chain", 16), ("chain", 32), ("chain", 48),
        ("tree", 16),
        ("dense_coupled", 16), ("dense_coupled", 20),
        ("bilinear_nonlin", 16),
    ]
    arm_names = (
        "fixed_best_general",
        "conv_lightweight_selector",
        "concept_applicability_light",
        "concept_conductivity_light",
        "progressive_features",
        "online_switch_on_stall",
        "offline_oracle",
    )
    seed_totals: dict[str, list[float]] = {a: [] for a in arm_names}
    picks_log: dict[str, dict[str, int]] = {a: defaultdict(int) for a in arm_names}
    feat_light_ms_all: list[float] = []
    feat_heavy_ms_all: list[float] = []
    invalid_witnesses = 0
    sw_unsolved = 0
    rows: list[dict[str, Any]] = []

    for sd in seeds:
        sums = {a: 0.0 for a in arm_names}
        for topo, n in specs:
            m = make_topo_fn(topo, n, sd)
            # Per-rep randomized feature extraction order!
            t_lf: list[float] = []
            t_hf: list[float] = []
            lf = {}
            for r in range(reps):
                f_ord = ["lf", "hf"] if n <= 32 else ["lf"]
                random.Random(_det_seed("S7F", topo, n, sd, r)).shuffle(f_ord)
                for fn in f_ord:
                    gc.collect(); t0 = time.perf_counter()
                    if fn == "lf":
                        lf = light_features(m)
                        t_lf.append((time.perf_counter() - t0) * 1000.0)
                    else:
                        compute_structural_features(m)
                        t_hf.append((time.perf_counter() - t0) * 1000.0)
            lf_ms = float(statistics.median(t_lf))
            hf_ms = float(statistics.median(t_hf)) if t_hf else 0.0
            feat_light_ms_all.append(lf_ms)
            if t_hf:
                feat_heavy_ms_all.append(hf_ms)

            elig = eligible_light(lf)
            # Per-rep randomized pure-Python arms (separate from heavy C++ HiGHS block!)
            py_arms = [a for a in elig if a != "alg.highs_milp"]
            py_ts: dict[str, list[float]] = {a: [] for a in py_arms}
            solver_st: dict[str, str] = {}
            solver_res: dict[str, tuple[int | None, Any]] = {}
            for r in range(reps):
                pord = list(py_arms)
                random.Random(_det_seed("S7P", topo, n, sd, r)).shuffle(pord)
                for aid in pord:
                    gc.collect(); t0 = time.perf_counter()
                    st, co, asg = dispatch_light(aid, m)
                    py_ts[aid].append((time.perf_counter() - t0) * 1000.0)
                    solver_st[aid] = st; solver_res[aid] = (co, asg)
            solver_ms: dict[str, float] = {a: float(statistics.median(py_ts[a])) for a in py_arms}

            if "alg.highs_milp" in elig:
                hm_ts = []
                st, co, asg = "", None, None
                for _ in range(reps):
                    gc.collect(); t0 = time.perf_counter()
                    st, co, asg = dispatch_light("alg.highs_milp", m)
                    hm_ts.append((time.perf_counter() - t0) * 1000.0)
                solver_ms["alg.highs_milp"] = float(statistics.median(hm_ts))
                solver_st["alg.highs_milp"] = st; solver_res["alg.highs_milp"] = (co, asg)

            # Verify EVERY solved witness independently!
            for aid in elig:
                if solver_st[aid] == "solved":
                    vok, _ = verify_topology_witness(m, solver_res[aid][1], solver_res[aid][0])
                    if not vok:
                        invalid_witnesses += 1

            # Real `progressive_features`: only runs heavy `compute_structural_features` when ambiguous!
            ts_pr = []
            for _ in range(reps):
                gc.collect(); t0 = time.perf_counter()
                lfp = light_features(m)
                if lfp["max_deg"] >= 4 and lfp["max_comp_vars"] < 20:
                    compute_structural_features(m)
                ts_pr.append((time.perf_counter() - t0) * 1000.0)
            prog_feat_ms = float(statistics.median(ts_pr))

            # Real `online_switch_on_stall` with status check!
            ts_sw = []
            sw_used_milp = False
            sw_final_st = ""
            for _ in range(reps):
                gc.collect(); t0 = time.perf_counter()
                sw_final_st, _, _ = dispatch_light("alg.deferred_mrv", m, max_nodes=120)
                if sw_final_st == "budget":
                    if "alg.highs_milp" in elig:
                        sw_used_milp = True
                        sw_final_st, _, _ = dispatch_light("alg.highs_milp", m)
                    else:
                        sw_final_st, _, _ = dispatch_light("alg.deferred_mrv", m, max_nodes=12000)
                ts_sw.append((time.perf_counter() - t0) * 1000.0)
            sw_ms = float(statistics.median(ts_sw))
            if sw_final_st != "solved":
                sw_unsolved += 1

            sg = light_sig(lf)
            ck = (lf["is_chain"], lf["max_deg"] >= 4, lf["max_comp_vars"] >= 16)
            p_app = pick_applicability_light(lf, elig)
            p_cond = cond_map.get(sg, p_app)
            if p_cond not in elig: p_cond = p_app
            p_conv = conv_map.get(ck, "alg.deferred_mrv")
            if p_conv not in elig: p_conv = p_app
            p_ora = min((a for a in elig if solver_st[a] == "solved"), key=lambda a: solver_ms[a])

            for an, pk, cost_a in (
                ("fixed_best_general", best_fixed, solver_ms[best_fixed]),
                ("conv_lightweight_selector", p_conv, solver_ms[p_conv] + lf_ms),
                ("concept_applicability_light", p_app, solver_ms[p_app] + lf_ms),
                ("concept_conductivity_light", p_cond, solver_ms[p_cond] + lf_ms),
                ("progressive_features", p_cond, solver_ms[p_cond] + prog_feat_ms),
                ("online_switch_on_stall", "sw->milp" if sw_used_milp else "mrv", sw_ms),
                ("offline_oracle", p_ora, solver_ms[p_ora]),
            ):
                picks_log[an][pk] += 1
                sums[an] += cost_a
            cond_co, cond_asg = solver_res[p_cond]
            rows.append({
                "suite": "S7", "seed": sd, "topology": topo, "n": n,
                "lf_ms": round(lf_ms, 4), "hf_ms": round(hf_ms, 4),
                "picks": {"cond": p_cond, "conv": p_conv, "app": p_app, "oracle": p_ora, "sw_milp": sw_used_milp},
                "solver_ms": {k: round(v, 4) for k, v in solver_ms.items()},
                "solver_st": solver_st,
                "cond_cost": cond_co,
                "cond_assign": cond_asg if solver_st[p_cond] == "solved" else None,
            })
        for a in arm_names:
            seed_totals[a].append(sums[a])

    return {
        "best_fixed_general_from_train": best_fixed,
        "seed_total_median_ms": {a: round(float(statistics.median(seed_totals[a])), 4) for a in arm_names},
        "seed_totals_raw": {a: [round(x, 4) for x in seed_totals[a]] for a in arm_names},
        "picks_counts": {a: dict(picks_log[a]) for a in arm_names},
        "median_light_feat_ms": round(float(statistics.median(feat_light_ms_all)), 4),
        "median_heavy_feat_ms": round(float(statistics.median(feat_heavy_ms_all)), 4),
        "invalid_witnesses": invalid_witnesses,
        "sw_unsolved": sw_unsolved,
        "rows": rows,
    }
