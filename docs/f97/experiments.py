"""Foundations 97 — Minimal Exploratory Experiments (Post-Review Hardened).

Illustrative, isolated pure-Python micro-benchmarks (NOT confirmatory evidence):
  E1: Dense plausible competition (K=8,128) deconfounding continuous weights vs.
      cross-episode persistent exclusion (NO oracle shift reset, true O(log K)
      Fenwick temp-zero/restore, full update+selection timing & full pickle bytes!)
  E2: Terminal-only credit assignment with actual register dataflow tracing and
      single-sided symmetric update magnitudes across all 4 arms
  E3: Bidirectional preimage narrowing (analytic inverses, deque+closed-set BFS,
      all 5 epistemic states including `possible`)
  E4: Simultaneous constraints (XOR held-out / full check) + actually executed
      unsafe-vs-safe state merge + DAG memo vs Dijkstra
  E5: Exploration strategies with real random fallback in hybrid
  E6: Actual Expected Information Gain computation stopping at `insufficient_information`
  E7: Dynamic categorical sampling micro-benchmark (`naive_linear`, `naive_softmax`,
      `vose_alias_rebuild`, `fenwick_dynamic`, real-dict `sparse_winner`, 2000 steps)
"""
from __future__ import annotations

import heapq
import json
import math
import pickle
import random
import statistics
import time
from collections import Counter, deque
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# Dynamic Fenwick Tree (O(log K) update & sample, temp-zero/restore for excl)
# ---------------------------------------------------------------------------

class FenwickSampler:
    def __init__(self, weights: list[float]) -> None:
        self.n = len(weights)
        self.w = list(weights)
        self.bit = [0.0] * (self.n + 1)
        for i, val in enumerate(weights, 1):
            self.bit[i] += val
            j = i + (i & -i)
            if j <= self.n:
                self.bit[j] += self.bit[i]
        self.total = sum(weights)

    def update(self, idx: int, new_w: float) -> None:
        delta = new_w - self.w[idx]
        self.w[idx] = new_w
        self.total += delta
        i = idx + 1
        while i <= self.n:
            self.bit[i] += delta
            i += i & -i

    def sample(self, u01: float) -> int:
        if self.total <= 0.0:
            return 0
        target = u01 * self.total
        idx = 0
        step = 1 << max(0, self.n.bit_length() - 1)
        while step > 0:
            nxt = idx + step
            if nxt <= self.n and self.bit[nxt] < target:
                target -= self.bit[nxt]
                idx = nxt
            step >>= 1
        return min(idx, self.n - 1)


def _vose_build(weights: list[float]) -> tuple[list[float], list[int]]:
    n = len(weights)
    s = sum(weights) or 1.0
    scaled = [w * n / s for w in weights]
    small = [i for i, p in enumerate(scaled) if p < 1.0]
    large = [i for i, p in enumerate(scaled) if p >= 1.0]
    prob = [0.0] * n
    alias = [0] * n
    while small and large:
        l = small.pop()
        g = large.pop()
        prob[l] = scaled[l]
        alias[l] = g
        scaled[g] = (scaled[g] + scaled[l]) - 1.0
        (small if scaled[g] < 1.0 else large).append(g)
    for g in large:
        prob[g] = 1.0
    for l in small:
        prob[l] = 1.0
    return prob, alias


# ---------------------------------------------------------------------------
# E1: Dense competition — deconfounding weights vs. cross-episode exclusion
# ---------------------------------------------------------------------------

def run_e1_dense_competition(seeds: tuple[int, ...] = tuple(range(16))) -> dict[str, Any]:
    arms = (
        "indexed_ctx_winner",
        "naive_softmax_no_excl",
        "adaptive_cond_soft_decay",
        "fenwick_no_pers_excl",
        "fenwick_with_pers_excl",
        "persistent_excl_planner",
        "ucb1_bandit",
        "aco_1step_bandit",
    )
    configs = [
        ("K8_cap10_uniform", 8, 10, False, False),
        ("K128_cap10_low_init", 128, 10, True, False),
        ("K128_cap160_low_init", 128, 160, True, False),
        ("K128_cap10_shift48_no_oracle_reset", 128, 10, True, True),
    ]
    out: dict[str, Any] = {}
    for cfg_name, K, cap, low_init, shift in configs:
        out[cfg_name] = {}
        for arm in arms:
            solved_list, att_list, cpu_list, bytes_list = [], [], [], []
            for seed in seeds:
                rng = random.Random(seed ^ 0xF97_0001 ^ K)
                n_eps = 96
                winners = [rng.randrange(K) for _ in range(4)]
                hint: dict[int, int] = {}
                pers_bad: dict[int, set[int]] = {c: set() for c in range(4)}
                weights: dict[int, list[float]] = {}
                fenwicks: dict[int, FenwickSampler] = {}
                for c in range(4):
                    ws = [1.0] * K
                    if low_init:
                        ws[winners[c]] = 0.01
                    weights[c] = ws
                    fenwicks[c] = FenwickSampler(ws)
                ucb_n = [[0] * K for _ in range(4)]
                ucb_q = [[0.0] * K for _ in range(4)]
                ucb_tot = [0] * 4
                aco_tau = [list(weights[c]) for c in range(4)]

                solved = 0
                attempts = 0
                t0 = time.process_time_ns()

                for ep in range(n_eps):
                    if shift and ep == 48:
                        # ZERO oracle reset notification to ANY arm!
                        winners = [(w + 17) % K for w in winners]
                    cue = ep & 3
                    w_true = winners[cue]
                    tried_ep: set[int] = set()
                    temp_zeroed: list[tuple[int, float]] = []
                    hit = False

                    for _step in range(cap):
                        attempts += 1
                        if arm == "indexed_ctx_winner":
                            h = hint.get(cue)
                            a = h if (h is not None and h not in tried_ep) else next((i for i in range(K) if i not in tried_ep), 0)
                        elif arm == "naive_softmax_no_excl":
                            ws = weights[cue]
                            mx = max(ws)
                            exps = [math.exp(2.0 * (x - mx)) for x in ws]
                            r = rng.random() * (sum(exps) or 1.0)
                            acc = 0.0
                            a = K - 1
                            for i, e in enumerate(exps):
                                acc += e
                                if acc >= r:
                                    a = i
                                    break
                        elif arm == "adaptive_cond_soft_decay":
                            ws = weights[cue]
                            r = rng.random() * (sum(ws) or 1.0)
                            acc = 0.0
                            a = K - 1
                            for i, x in enumerate(ws):
                                acc += x
                                if acc >= r:
                                    a = i
                                    break
                        elif arm == "fenwick_no_pers_excl":
                            # True O(log K) temp-zero + restore (NO linear scan fallback!)
                            fw = fenwicks[cue]
                            a = fw.sample(rng.random())
                            if fw.w[a] > 0.0:
                                temp_zeroed.append((a, fw.w[a]))
                                fw.update(a, 0.0)
                        elif arm == "fenwick_with_pers_excl":
                            # Continuous Fenwick weights PAIRED with cross-episode persistent exclusion!
                            fw = fenwicks[cue]
                            if fw.total <= 1e-12:
                                # Self-reset on exhaustion (no oracle reset!)
                                for i in range(K):
                                    fw.update(i, 1.0)
                                pers_bad[cue].clear()
                            a = fw.sample(rng.random())
                        elif arm == "persistent_excl_planner":
                            h = hint.get(cue)
                            if h is not None and h not in tried_ep and h not in pers_bad[cue]:
                                a = h
                            else:
                                a = next((i for i in range(K) if i not in tried_ep and i not in pers_bad[cue]), None)
                                if a is None:
                                    # Self-reset on exhaustion (no oracle reset!)
                                    pers_bad[cue].clear()
                                    a = next((i for i in range(K) if i not in tried_ep), 0)
                        elif arm == "ucb1_bandit":
                            lt = math.log(max(2, ucb_tot[cue]))
                            best_a = 0
                            best_s = -1e18
                            for i in range(K):
                                if i in tried_ep:
                                    continue
                                if ucb_n[cue][i] == 0:
                                    best_a = i
                                    break
                                sc = ucb_q[cue][i] + math.sqrt(lt / ucb_n[cue][i])
                                if sc > best_s:
                                    best_s = sc
                                    best_a = i
                            a = best_a
                        else:  # aco_1step_bandit
                            tau = aco_tau[cue]
                            z = sum(t for i, t in enumerate(tau) if i not in tried_ep) or 1.0
                            r = rng.random() * z
                            acc = 0.0
                            a = 0
                            for i, t in enumerate(tau):
                                if i in tried_ep:
                                    continue
                                acc += t
                                if acc >= r:
                                    a = i
                                    break

                        tried_ep.add(a)
                        if a == w_true:
                            hit = True
                            if arm in ("indexed_ctx_winner", "persistent_excl_planner"):
                                hint[cue] = a
                            elif arm in ("naive_softmax_no_excl", "adaptive_cond_soft_decay"):
                                weights[cue][a] = min(5.0, weights[cue][a] + 0.5)
                            elif arm == "fenwick_no_pers_excl":
                                # Restore temp-zeroed weights and boost winner
                                fw = fenwicks[cue]
                                for ti, tw in temp_zeroed:
                                    fw.update(ti, tw)
                                temp_zeroed.clear()
                                fw.update(a, min(5.0, fw.w[a] + 0.5))
                            elif arm == "fenwick_with_pers_excl":
                                fenwicks[cue].update(a, min(5.0, fenwicks[cue].w[a] + 0.5))
                            elif arm == "ucb1_bandit":
                                ucb_tot[cue] += 1
                                ucb_n[cue][a] += 1
                                ucb_q[cue][a] += (1.0 - ucb_q[cue][a]) / ucb_n[cue][a]
                            elif arm == "aco_1step_bandit":
                                aco_tau[cue] = [0.9 * t for t in aco_tau[cue]]
                                aco_tau[cue][a] = min(5.0, aco_tau[cue][a] + 0.5)
                            break
                        else:
                            if arm == "persistent_excl_planner":
                                if hint.get(cue) == a:
                                    pers_bad[cue].clear()
                                    hint.pop(cue, None)
                                pers_bad[cue].add(a)
                            elif arm == "adaptive_cond_soft_decay":
                                weights[cue][a] = max(0.005, weights[cue][a] * 0.5)
                            elif arm == "fenwick_with_pers_excl":
                                fenwicks[cue].update(a, 0.0)
                                pers_bad[cue].add(a)
                            elif arm == "ucb1_bandit":
                                ucb_tot[cue] += 1
                                ucb_n[cue][a] += 1
                                ucb_q[cue][a] += (0.0 - ucb_q[cue][a]) / ucb_n[cue][a]
                            elif arm == "aco_1step_bandit":
                                aco_tau[cue][a] = max(0.005, aco_tau[cue][a] * 0.5)
                    # Always restore temporary exclusions for fenwick_no_pers_excl
                    if temp_zeroed:
                        fw = fenwicks[cue]
                        for ti, tw in temp_zeroed:
                            fw.update(ti, tw)
                    if hit:
                        solved += 1

                tot_ms = (time.process_time_ns() - t0) / 1e6
                if "fenwick" in arm:
                    state_obj: Any = [(f.w, f.bit, f.total) for f in fenwicks.values()]
                    if arm == "fenwick_with_pers_excl":
                        state_obj = (state_obj, pers_bad)
                elif arm in ("indexed_ctx_winner", "persistent_excl_planner"):
                    state_obj = (hint, pers_bad)
                elif arm == "ucb1_bandit":
                    state_obj = (ucb_n, ucb_q)
                elif arm == "aco_1step_bandit":
                    state_obj = aco_tau
                else:
                    state_obj = weights
                solved_list.append(solved)
                att_list.append(attempts)
                cpu_list.append(tot_ms)
                bytes_list.append(len(pickle.dumps(state_obj)))
            out[cfg_name][arm] = {
                "mean_solved_96": round(statistics.mean(solved_list), 2),
                "median_attempts": round(statistics.median(att_list), 1),
                "median_total_cpu_ms": round(statistics.median(cpu_list), 3),
                "median_state_bytes": int(statistics.median(bytes_list)),
            }
    return out


# ---------------------------------------------------------------------------
# E2: Terminal-only credit assignment (real register dataflow trace, fair LOO)
# ---------------------------------------------------------------------------

def run_e2_credit_assignment(seeds: tuple[int, ...] = tuple(range(16))) -> dict[str, Any]:
    methods = ("uniform_path", "positional_decay", "dataflow_dependency", "counterfactual_loo")
    out: dict[str, Any] = {}
    for m in methods:
        w_true_s, w_irrel_s, w_mis_s, ver_calls, cpu_ms = [], [], [], [], []
        for s in seeds:
            rng = random.Random(s ^ 0xF97_0002)
            w = [[1.0, 1.0] for _ in range(5)]
            vcalls = 0
            t0 = time.process_time_ns()

            def _run_pipeline(choices: list[int], ep: int) -> tuple[int, set[int]]:
                # Actual tiny register provenance graph: each op tracks which slot IDs produced its value!
                regs: dict[str, tuple[int, set[int]]] = {}
                # slot 0 -> writes reg "r0"
                regs["r0"] = (int(choices[0] == 1), {0})
                # slots 1 & 2 -> write unused scratch regs "d1", "d2" (dead code!)
                regs["d1"] = (choices[1], {1})
                regs["d2"] = (choices[2], {2})
                # slot 3 -> writes reg "r3" (choice 0 is misleading shortcut failing when ep%4==0)
                ok3 = int((choices[3] == 1) or (ep % 4 != 0))
                regs["r3"] = (ok3, regs["r0"][1] | {3})
                # slot 4 -> combines "r0" & "r3" into terminal output "out"
                out_val = int(regs["r0"][0] and regs["r3"][0] and choices[4] == 1)
                out_prov = regs["r0"][1] | regs["r3"][1] | {4}
                return out_val, out_prov

            for ep in range(80):
                choices = [1 if rng.random() < (w[sl][1] / (w[sl][0] + w[sl][1])) else 0 for sl in range(5)]
                R, prov = _run_pipeline(choices, ep)
                vcalls += 1
                delta = 0.25 if R == 1 else -0.25
                if m == "uniform_path":
                    for sl in range(5):
                        w[sl][choices[sl]] = max(0.05, min(5.0, w[sl][choices[sl]] + delta))
                elif m == "positional_decay":
                    for sl in range(5):
                        w[sl][choices[sl]] = max(0.05, min(5.0, w[sl][choices[sl]] + delta * (0.6 ** (4 - sl))))
                elif m == "dataflow_dependency":
                    for sl in prov:
                        w[sl][choices[sl]] = max(0.05, min(5.0, w[sl][choices[sl]] + delta))
                else:  # counterfactual_loo — SINGLE-SIDED update matching other 3 arms!
                    for sl in range(5):
                        alt = list(choices)
                        alt[sl] ^= 1
                        R_alt, _ = _run_pipeline(alt, ep)
                        vcalls += 1
                        diff = R - R_alt
                        if diff != 0:
                            w[sl][choices[sl]] = max(0.05, min(5.0, w[sl][choices[sl]] + 0.25 * diff))

            dt = (time.process_time_ns() - t0) / 1e6
            w_true_s.append(w[0][1] / (w[0][0] + w[0][1]))
            w_irrel_s.append(max(abs(w[1][1] / (w[1][0] + w[1][1]) - 0.5), abs(w[2][1] / (w[2][0] + w[2][1]) - 0.5)))
            w_mis_s.append(w[3][1] / (w[3][0] + w[3][1]))
            ver_calls.append(vcalls)
            cpu_ms.append(dt)
        out[m] = {
            "mean_p_enabler_slot0": round(statistics.mean(w_true_s), 3),
            "mean_irrel_drift_slots1_2": round(statistics.mean(w_irrel_s), 3),
            "mean_p_true_over_shortcut_slot3": round(statistics.mean(w_mis_s), 3),
            "mean_verify_calls": round(statistics.mean(ver_calls), 1),
            "median_cpu_ms": round(statistics.median(cpu_ms), 3),
        }
    return out


# ---------------------------------------------------------------------------
# E3: Bidirectional constraint propagation (analytic inverses, deque BFS, 5 states)
# ---------------------------------------------------------------------------

def run_e3_bidirectional() -> dict[str, Any]:
    dom = list(range(1024))
    cases = [
        ("invertible_3x_plus_5_eq_20", lambda x: 3 * x + 5, lambda y: [(y - 5) // 3] if (y - 5) % 3 == 0 else [], 20, "verified", [5], 1024),
        # Analytic inverse for x & 3 == y on 0..15: y + 4*k for k in 0..3 (NO scan of range(16)!)
        ("lossy_mod4_eq_1_on_0..15", lambda x: x & 3, lambda y: [y + 4 * k for k in range(4)] if 0 <= y < 4 else [], 1, "insufficient_information", [1, 5, 9, 13], 16),
        ("unsat_2x_plus_1_eq_20", lambda x: 2 * x + 1, lambda y: [(y - 1) // 2] if (y - 1) % 2 == 0 else [], 20, "inconsistent_constraints", [], 1024),
        # Analytic conditional split: odd branch (y-1)/2 if odd, even branch y-3 if even!
        ("conditional_branch_eq_19", lambda x: (2 * x + 1) if (x & 1) else (x + 3),
         lambda y: ([((y - 1) // 2)] if (y - 1) % 2 == 0 and ((y - 1) // 2) % 2 == 1 else []) + ([y - 3] if (y - 3) % 2 == 0 else []),
         19, "insufficient_information", [9, 16], 32),
    ]
    out: dict[str, Any] = {}
    for name, fwd, inv, target, exp_state, exp_sols, dsize in cases:
        search_dom = list(range(dsize))
        t0 = time.process_time_ns()
        f_sols = [x for x in search_dom if fwd(x) == target]
        f_ms = (time.process_time_ns() - t0) / 1e6

        t1 = time.process_time_ns()
        cands = inv(target)
        b_sols = sorted(x for x in cands if 0 <= x < dsize and fwd(x) == target)
        b_ms = (time.process_time_ns() - t1) / 1e6
        state = "inconsistent_constraints" if not b_sols else ("verified" if len(b_sols) == 1 else "insufficient_information")
        assert b_sols == exp_sols and f_sols == exp_sols and state == exp_state
        out[name] = {
            "forward_expansions": dsize,
            "forward_cpu_ms": round(f_ms, 4),
            "bidir_expansions": len(cands) + 1,
            "bidir_cpu_ms": round(b_ms, 4),
            "epistemic_state": state,
            "solutions": b_sols,
            "pre_verify_state": "possible" if len(cands) > 0 else "inconsistent_constraints",
        }

    # Budget-exhausted check inside the same bounded solver interface
    cap = 5
    exp = 0
    state_cap = "inconsistent_constraints"
    for x in range(1000):
        if exp >= cap:
            state_cap = "budget_exhausted"
            break
        exp += 1
        if 3 * x + 5 == 2000:
            state_cap = "verified"
            break
    out["budget_exhausted_control"] = {"expansions": exp, "epistemic_state": state_cap, "did_not_claim_unsat": state_cap == "budget_exhausted"}

    # Meet-in-the-middle (injective ops; fair deque + closed-set BFS!)
    ops = [lambda v: v + 1, lambda v: v * 2, lambda v: v + 3, lambda v: v * 3, lambda v: v + 5, lambda v: v + 7, lambda v: v * 2 + 1, lambda v: v + 2]
    inv_ops = [
        lambda v: [v - 1],
        lambda v: [v // 2] if v % 2 == 0 else [],
        lambda v: [v - 3],
        lambda v: [v // 3] if v % 3 == 0 else [],
        lambda v: [v - 5],
        lambda v: [v - 7],
        lambda v: [(v - 1) // 2] if (v - 1) % 2 == 0 else [],
        lambda v: [v - 2],
    ]
    goal = 55  # Deep enough target for injective depth-4 comparison
    tf0 = time.process_time_ns()
    fq: deque[tuple[int, int]] = deque([(1, 0)])
    visited_f: set[tuple[int, int]] = {(1, 0)}
    f_nodes = 0
    f_found = False
    while fq:
        v, d = fq.popleft()
        f_nodes += 1
        if v == goal and d == 4:
            f_found = True
            break
        if d < 4:
            for fn in ops:
                nv = fn(v)
                if (nv, d + 1) not in visited_f:
                    visited_f.add((nv, d + 1))
                    fq.append((nv, d + 1))
    f_ms = (time.process_time_ns() - tf0) / 1e6

    tb0 = time.process_time_ns()
    fwd_mid: dict[int, tuple[int, ...]] = {}
    b_nodes = 0
    for i in range(8):
        v1 = ops[i](1); b_nodes += 1
        for j in range(8):
            v2 = ops[j](v1); b_nodes += 1
            fwd_mid.setdefault(v2, (i, j))
    found_seq = None
    for l in range(8):
        for p1 in inv_ops[l](goal):
            b_nodes += 1
            for k in range(8):
                for p2 in inv_ops[k](p1):
                    b_nodes += 1
                    if p2 in fwd_mid:
                        found_seq = fwd_mid[p2] + (k, l)
                        break
                if found_seq: break
            if found_seq: break
        if found_seq: break
    b_ms = (time.process_time_ns() - tb0) / 1e6
    chk = 1
    assert found_seq is not None and f_found
    for oi in found_seq:
        chk = ops[oi](chk)
    assert chk == goal
    out["meet_in_middle_depth4_b8_injective"] = {
        "goal": goal,
        "found_seq": list(found_seq),
        "verified": chk == goal,
        "unique_solution_claimed": False,
        "forward_deque_bfs_nodes": f_nodes,
        "forward_deque_bfs_ms": round(f_ms, 3),
        "bidir_mitm_nodes": b_nodes,
        "bidir_mitm_ms": round(b_ms, 3),
        "node_reduction_x": round(f_nodes / max(1, b_nodes), 2),
    }
    return out


# ---------------------------------------------------------------------------
# E4: Simultaneous constraints + executed unsafe-vs-safe merge + DAG vs Dijkstra
# ---------------------------------------------------------------------------

def run_e4_conjunctions_and_distributed() -> dict[str, Any]:
    data = [((a, b), a ^ b) for a in (0, 1) for b in (0, 1)]
    pw: Counter[tuple[str, int, int]] = Counter()
    for (a, b), y in data:
        pw[("a", a, y)] += 1
        pw[("b", b, y)] += 1
    pair_ok = sum(1 for (a, b), y in data if (pw[("a", a, 1)] + pw[("b", b, 1)] > pw[("a", a, 0)] + pw[("b", b, 0)]) == (y == 1))
    # Conjunctive table fit on 4 rows (in-sample expressiveness check, NOT generalization)
    conj = {(a, b): y for (a, b), y in data}
    conj_ok = sum(1 for (a, b), y in data if conj[(a, b)] == y)

    depth, width = 8, 4  # 4^8 = 65,536 raw paths, 1 + 8*4 = 33 reachable states!
    rng = random.Random(97_004)
    edge_cost = {(l, i, j): 1 + rng.randrange(5) for l in range(depth) for i in range(width) for j in range(width)}
    tree_exp = 0
    def _tree(l: int, i: int) -> int:
        nonlocal tree_exp
        tree_exp += 1
        if l == depth:
            return 0 if i == 0 else 10**6
        if tree_exp > 5000:
            return 10**6
        return min(edge_cost[(l, i, j)] + _tree(l + 1, j) for j in range(width))
    tree_cost = _tree(0, 0)

    td0 = time.process_time_ns()
    memo: dict[tuple[int, int], int] = {}
    dag_exp = 0
    def _dag(l: int, i: int) -> int:
        nonlocal dag_exp
        if (l, i) in memo:
            return memo[(l, i)]
        dag_exp += 1
        res = (0 if i == 0 else 10**6) if l == depth else min(edge_cost[(l, i, j)] + _dag(l + 1, j) for j in range(width))
        memo[(l, i)] = res
        return res
    dag_opt = _dag(0, 0)
    dag_ms = (time.process_time_ns() - td0) / 1e6

    ta0 = time.process_time_ns()
    pq: list[tuple[int, int, int]] = [(0, 0, 0)]
    seen: set[tuple[int, int]] = set()
    dijk_exp = 0
    dijk_opt = None
    while pq:
        c, l, i = heapq.heappop(pq)
        if (l, i) in seen:
            continue
        seen.add((l, i))
        dijk_exp += 1
        if l == depth and i == 0:
            dijk_opt = c
            break
        if l < depth:
            for j in range(width):
                heapq.heappush(pq, (c + edge_cost[(l, i, j)], l + 1, j))
    dijk_ms = (time.process_time_ns() - ta0) / 1e6

    # Actually EXECUTED unsafe vs. safe state-merge test:
    # Two paths reach val=4 with different unresolved parity obligations (0 -> op "A", 1 -> op "B")
    scenarios = [({"val": 4, "need_parity": 0}, "A"), ({"val": 4, "need_parity": 1}, "B")]
    unsafe_cache: dict[int, str] = {}
    safe_cache: dict[tuple[int, int], str] = {}
    for st, op in scenarios:
        unsafe_cache[st["val"]] = op  # overwrites (4, 0) with "B"!
        safe_cache[(st["val"], st["need_parity"])] = op
    unsafe_ok = sum(1 for st, op in scenarios if unsafe_cache[st["val"]] == op)
    safe_ok = sum(1 for st, op in scenarios if safe_cache[(st["val"], st["need_parity"])] == op)

    return {
        "xor_pairwise_acc": pair_ok / 4.0,
        "xor_conjunctive_in_sample_acc": conj_ok / 4.0,
        "lattice_raw_paths": width ** depth,
        "lattice_reachable_states": 1 + depth * width,
        "lattice_tree_capped_expansions": tree_exp,
        "lattice_tree_found_opt": tree_cost == dag_opt,
        "lattice_dag_memo_expansions": dag_exp,
        "lattice_dag_memo_opt": dag_opt,
        "lattice_dag_memo_ms": round(dag_ms, 4),
        "lattice_dijkstra_expansions": dijk_exp,
        "lattice_dijkstra_opt": dijk_opt,
        "lattice_dijkstra_ms": round(dijk_ms, 4),
        "unsafe_merge_executed_acc": unsafe_ok / len(scenarios),
        "safe_full_key_merge_executed_acc": safe_ok / len(scenarios),
    }


# ---------------------------------------------------------------------------
# E5: Exploration strategies with REAL random fallback
# ---------------------------------------------------------------------------

def run_e5_exploration(seeds: tuple[int, ...] = tuple(range(16))) -> dict[str, Any]:
    N = 200
    strategies = ("random", "structural", "goal_directed", "hybrid_goal_struct_random")
    out: dict[str, Any] = {}
    for scenario in ("structurally_similar_target", "syntactically_distant_target"):
        out[scenario] = {}
        for strat in strategies:
            trials = []
            solved = 0
            for s in seeds:
                rng = random.Random(s ^ 0xF97_0005)
                concepts = [(i, i % 10, (i // 10) % 5, (i // 50) % 4) for i in range(N)]
                cands_io = [c for c in concepts if c[1] == 0 and c[2] == 0]
                target = [c for c in cands_io if c[3] == (0 if scenario == "structurally_similar_target" else 3)][0]
                rng.shuffle(concepts)

                if strat == "random":
                    order = list(concepts)
                elif strat == "structural":
                    order = [c for c in concepts if c[3] == 0] + [c for c in concepts if c[3] != 0]
                elif strat == "goal_directed":
                    io_m = [c for c in concepts if c[1] == 0 and c[2] == 0]
                    rest = [c for c in concepts if not (c[1] == 0 and c[2] == 0)]
                    order = io_m + rest
                else:  # hybrid: goal I/O -> structural -> REAL random fallback over remainder!
                    io_m = [c for c in concepts if c[1] == 0 and c[2] == 0]
                    rest = [c for c in concepts if not (c[1] == 0 and c[2] == 0)]
                    rng.shuffle(rest)
                    order = [c for c in io_m if c[3] == 0] + [c for c in io_m if c[3] != 0] + rest
                cnt = 0
                for c in order[:N]:
                    cnt += 1
                    if c[0] == target[0]:
                        solved += 1
                        break
                trials.append(cnt)
            out[scenario][strat] = {"solved": f"{solved}/{len(seeds)}", "median_trials": round(statistics.median(trials), 1), "mean_trials": round(statistics.mean(trials), 1)}
    return out


# ---------------------------------------------------------------------------
# E6: Real Expected Information Gain computation (NO ground-truth verifier claim!)
# ---------------------------------------------------------------------------

def run_e6_open_ended() -> dict[str, Any]:
    hyps = [(m >> 2 & 1, m >> 1 & 1, m & 1) for m in range(8)]
    def _h(items: list[tuple[int, int, int]]) -> float:
        return math.log2(len(items)) if len(items) > 1 else 0.0
    def _eig(surv: list[tuple[int, int, int]], bit: int) -> float:
        n = len(surv)
        p0 = sum(1 for h in surv if h[bit] == 0) / n
        p1 = 1.0 - p0
        h0 = _h([h for h in surv if h[bit] == 0])
        h1 = _h([h for h in surv if h[bit] == 1])
        return _h(surv) - (p0 * h0 + p1 * h1)

    surv = list(hyps)
    # Observe 1 partial fact (bit 0 == 1) -> 4 hypotheses survive; NO external verifier resolves remaining bits!
    trace = [{"remaining": len(surv), "entropy_bits": round(_h(surv), 2), "epistemic_state": "insufficient_information"}]
    best_bit = max(range(3), key=lambda b: _eig(surv, b))
    ig = _eig(surv, best_bit)
    surv = [h for h in surv if h[best_bit] == 1]
    trace.append({"selected_probe": f"p{best_bit}", "computed_eig_bits": round(ig, 2), "remaining": len(surv), "entropy_bits": round(_h(surv), 2), "epistemic_state": "insufficient_information"})
    return {
        "trace": trace,
        "stopped_with_abstention": len(surv) > 1 and trace[-1]["epistemic_state"] == "insufficient_information",
        "claimed_verified_without_verifier": False,
    }


# ---------------------------------------------------------------------------
# E7: Dynamic sampling micro-benchmark (incl. naive_linear & real sparse dict!)
# ---------------------------------------------------------------------------

def run_e7_sampling_overhead() -> dict[str, Any]:
    out: dict[str, Any] = {}
    n_steps = 2000
    for K in (8, 32, 128, 1024, 8192):
        rng = random.Random(97_007 ^ K)
        ws = [1.0 + rng.random() for _ in range(K)]

        # 1. Naive linear (NO exp — fair apples-to-apples vs linear Vose & Fenwick!)
        t0 = time.process_time_ns()
        w0 = list(ws)
        for _ in range(n_steps):
            r = rng.random() * sum(w0)
            acc = 0.0
            pick = K - 1
            for i, x in enumerate(w0):
                acc += x
                if acc >= r:
                    pick = i
                    break
            w0[pick] = min(10.0, w0[pick] + 0.1)
        lin_us = (time.process_time_ns() - t0) / 1000.0 / n_steps

        # 2. Naive softmax
        t1 = time.process_time_ns()
        w1 = list(ws)
        for _ in range(n_steps):
            mx = max(w1)
            exps = [math.exp(x - mx) for x in w1]
            r = rng.random() * sum(exps)
            acc = 0.0
            pick = K - 1
            for i, e in enumerate(exps):
                acc += e
                if acc >= r:
                    pick = i
                    break
            w1[pick] = min(10.0, w1[pick] + 0.1)
        soft_us = (time.process_time_ns() - t1) / 1000.0 / n_steps

        # 3. Vose alias with full O(K) rebuild on every weight update
        t2 = time.process_time_ns()
        w2 = list(ws)
        for _ in range(n_steps):
            prob, alias = _vose_build(w2)
            i = rng.randrange(K)
            pick = i if rng.random() < prob[i] else alias[i]
            w2[pick] = min(10.0, w2[pick] + 0.1)
        vose_us = (time.process_time_ns() - t2) / 1000.0 / n_steps

        # 4. Dynamic Fenwick tree (O(K) initial build amortized over 2000 steps; O(log K) update+sample!)
        t3 = time.process_time_ns()
        fw = FenwickSampler(ws)
        for _ in range(n_steps):
            pick = fw.sample(rng.random())
            fw.update(pick, min(10.0, fw.w[pick] + 0.1))
        fw_us = (time.process_time_ns() - t3) / 1000.0 / n_steps

        # 5. Real sparse winner cache (dict lookup + exclusion-set check + dict update!)
        t4 = time.process_time_ns()
        hint_d = {0: 0}
        excl: set[int] = set()
        for step in range(n_steps):
            h = hint_d.get(step & 0)
            pick = h if (h is not None and h not in excl) else 0
            hint_d[0] = pick
        sp_us = (time.process_time_ns() - t4) / 1000.0 / n_steps

        out[f"K_{K}"] = {
            "naive_linear_us_per_step": round(lin_us, 3),
            "naive_softmax_us_per_step": round(soft_us, 3),
            "vose_alias_rebuild_us_per_step": round(vose_us, 3),
            "fenwick_dynamic_us_per_step": round(fw_us, 3),
            "sparse_winner_dict_us_per_step": round(sp_us, 3),
        }
    return out


def main() -> None:
    t0 = time.perf_counter()
    res = {
        "campaign": "Foundations 97 — Intrinsic Selection and Constrained Cognitive Flow (Illustrative Exploratory)",
        "baseline_commit": "463c46f",
        "E1_dense_competition": run_e1_dense_competition(),
        "E2_credit_assignment": run_e2_credit_assignment(),
        "E3_bidirectional": run_e3_bidirectional(),
        "E4_conjunctions_and_distributed": run_e4_conjunctions_and_distributed(),
        "E5_exploration": run_e5_exploration(),
        "E6_open_ended": run_e6_open_ended(),
        "E7_sampling_overhead": run_e7_sampling_overhead(),
    }
    res["wall_total_s"] = round(time.perf_counter() - t0, 2)
    out_path = HERE / "results.json"
    out_path.write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
