"""Quark Concept — AutoResearch Cycle 6: Raw Intelligence, Baseline Correction & Autonomous Abstraction."""

import itertools
import json
import random
import statistics
from collections import Counter
from pathlib import Path

import torch
from torch.nn import functional as F

from concept.architecture.rule_slots import DifferentiableRuleSlots
from concept.benchmarks.intelligence.arc_procedural import (
    PRIMITIVE_OPS,
    _compose,
    generate_arc_procedural_tasks,
    solve_program_bfs,
)
from concept.environments.rule_families import DNFClause, FiniteRule, enumerate_binary_domain


# =====================================================================
# 1. P0 — Reproduce Noise-Tolerant Symbolic Baseline vs Neural Slots
# =====================================================================
def _exact_consistent_2lit(obs, n_bits=6):
    for k in (1, 2):
        for idxs in itertools.combinations(range(n_bits), k):
            for signs in itertools.product((0, 1), repeat=k):
                pos = frozenset(i for i, s in zip(idxs, signs) if s == 1)
                neg = frozenset(i for i, s in zip(idxs, signs) if s == 0)
                c = FiniteRule("s", "c", (DNFClause(pos, neg),))
                if all(c.eval_vec(x) == y for x, y in obs):
                    return c
    return None


def _min_disagreement_2lit(obs, n_bits=6):
    """Competent noise-tolerant symbolic baseline: returns 1-2 lit rule minimizing training error."""
    best_rule = None
    best_err = len(obs) + 1
    for k in (1, 2):
        for idxs in itertools.combinations(range(n_bits), k):
            for signs in itertools.product((0, 1), repeat=k):
                pos = frozenset(i for i, s in zip(idxs, signs) if s == 1)
                neg = frozenset(i for i, s in zip(idxs, signs) if s == 0)
                c = FiniteRule("s", "c", (DNFClause(pos, neg),))
                err = sum(c.eval_vec(x) != y for x, y in obs)
                if err < best_err:
                    best_err = err
                    best_rule = c
    return best_rule


def exp1_symbolic_noise_robustness() -> dict:
    """Honest Cycle 5 baseline correction: compare exact, min-disagreement symbolic, and neural slots."""
    domain = enumerate_binary_domain(6)
    X_all = torch.tensor(domain, dtype=torch.float32)
    q_all = torch.zeros(len(domain), dtype=torch.long)
    rng = random.Random(2028)
    rules = []
    for ri in range(15):
        idxs = rng.sample(range(6), 2)
        pos = frozenset(i for i in idxs if rng.random() < 0.65)
        neg = frozenset(i for i in idxs if i not in pos)
        rules.append(FiniteRule(f"nr{ri}", "conj", (DNFClause(pos, neg),)))

    out = {}
    for noise in (0.0, 0.05, 0.10, 0.15, 0.20):
        exact_a, mindis_a, neural_a = [], [], []
        for rule in rules:
            order = list(range(len(domain)))
            rng.shuffle(order)
            tr_idx, te_idx = order[:32], order[32:]
            tr_y = [
                (1 - rule.eval_vec(domain[i])) if rng.random() < noise else rule.eval_vec(domain[i])
                for i in tr_idx
            ]
            tr_obs = [(domain[i], yv) for i, yv in zip(tr_idx, tr_y)]

            re = _exact_consistent_2lit(tr_obs, 6)
            exact_a.append(
                sum(re.eval_vec(domain[i]) == rule.eval_vec(domain[i]) for i in te_idx) / len(te_idx)
                if re is not None else 0.5
            )
            rm = _min_disagreement_2lit(tr_obs, 6)
            mindis_a.append(
                sum(rm.eval_vec(domain[i]) == rule.eval_vec(domain[i]) for i in te_idx) / len(te_idx)
            )

            y_tr_t = torch.tensor(tr_y, dtype=torch.long)
            y_te_t = torch.tensor([rule.eval_vec(domain[i]) for i in te_idx], dtype=torch.long)
            torch.manual_seed(1337)
            rs = DifferentiableRuleSlots(6, 1, num_clauses=1, mode="signed")
            with torch.no_grad():
                rs.tri_logits.copy_(torch.randn_like(rs.tri_logits) * 0.8)
                rs.tri_logits[..., 0] += 0.5
                rs.clause_gate.fill_(1.0)
            opt = torch.optim.AdamW(rs.parameters(), lr=0.12)
            for _ in range(300):
                opt.zero_grad(set_to_none=True)
                loss = F.cross_entropy(rs.forward_presence(X_all[tr_idx], q_all[tr_idx]), y_tr_t) + 0.005 * rs.sparsity_loss()
                loss.backward()
                opt.step()
            rs.eval()
            with torch.no_grad():
                neural_a.append((rs.forward_presence(X_all[te_idx], q_all[te_idx]).argmax(-1) == y_te_t).float().mean().item())

        out[f"noise={noise:.2f}"] = {
            "exact_consistent_sym": round(statistics.mean(exact_a), 4),
            "min_disagreement_sym": round(statistics.mean(mindis_a), 4),
            "diff_rule_slots": round(statistics.mean(neural_a), 4),
        }
    Path("docs/concept_symbolic_noise_robustness.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== 1. P0 Baseline Correction: Noise-Tolerant Symbolic vs Neural (15 rules, k=32) ===")
    for k, v in out.items():
        print(f"{k:<11} exact_sym={v['exact_consistent_sym']:.3f} | min_disagree_sym={v['min_disagreement_sym']:.3f} | neural_slots={v['diff_rule_slots']:.3f}")
    return out


# =====================================================================
# 2. P1 — ARC-Inspired Procedural Grid Reasoning & Library Reuse
# =====================================================================
def exp2_arc_procedural() -> dict:
    tasks = generate_arc_procedural_tasks(seed=42)

    # Condition A: Fresh primitive library (no learned 2-op macros)
    fresh_stats: dict[str, list] = {"1op": [], "2op": [], "3op_ood": []}
    fresh_evals: dict[str, list] = {"1op": [], "2op": [], "3op_ood": []}
    discovered_macros: dict[str, object] = {}

    for t in tasks:
        pred, prog, ev = solve_program_bfs(t, PRIMITIVE_OPS, max_depth=3, max_evals=700)
        solved = int(pred is not None and pred == t.test_out)
        fresh_stats[t.split].append(solved)
        fresh_evals[t.split].append(ev)
        # Library learning: save discovered 2-op solutions from `2op` split ONLY!
        if t.split == "2op" and solved and prog is not None and len(prog) == 2:
            mname = f"M_{prog[0]}_{prog[1]}"
            if mname not in discovered_macros:
                discovered_macros[mname] = _compose(prog, PRIMITIVE_OPS)

    # Condition B: Library-augmented engine (reuses discovered 2-op macros on 3-op OOD!)
    lib_aug = {**PRIMITIVE_OPS, **discovered_macros}
    reuse_3op = []
    reuse_evals_3op = []
    for t in tasks:
        if t.split != "3op_ood":
            continue
        pred, prog, ev = solve_program_bfs(t, lib_aug, max_depth=2, max_evals=700)
        reuse_3op.append(int(pred is not None and pred == t.test_out))
        reuse_evals_3op.append(ev)

    out = {
        "n_tasks_by_split": {k: len(v) for k, v in fresh_stats.items()},
        "fresh_library": {
            k: {
                "exact_grid_solve_rate": round(statistics.mean(fresh_stats[k]), 4),
                "mean_programs_evaluated": round(statistics.mean(fresh_evals[k]), 1),
            }
            for k in fresh_stats
        },
        "discovered_2op_macros": len(discovered_macros),
        "library_reuse_3op_ood": {
            "exact_grid_solve_rate": round(statistics.mean(reuse_3op), 4),
            "mean_programs_evaluated": round(statistics.mean(reuse_evals_3op), 1),
        },
    }
    Path("docs/concept_arc_procedural.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== 2. ARC-Inspired Procedural Grid Puzzles (exact full-grid match) ===")
    for k, v in out["fresh_library"].items():
        print(f"fresh  {k:<8} solved={v['exact_grid_solve_rate']:.3f} mean_evals={v['mean_programs_evaluated']}")
    r3 = out["library_reuse_3op_ood"]
    f3 = out["fresh_library"]["3op_ood"]
    print(f"reuse  3op_ood  solved={r3['exact_grid_solve_rate']:.3f} mean_evals={r3['mean_programs_evaluated']} (vs fresh {f3['mean_programs_evaluated']} — {round(f3['mean_programs_evaluated']/max(1,r3['mean_programs_evaluated']), 2)}x fewer searches! +{out['discovered_2op_macros']} macros)")
    return out


# =====================================================================
# 3. P2 — Autonomous Abstraction Discovery & Downstream Utility
# =====================================================================
def exp3_abstraction_utility() -> dict:
    """Discover hidden recurring 2-bit functional concept `C = (b0 AND b1)` from observations,
    then measure whether injecting `C` speeds up learning a new dependent rule `C AND b4 -> y`!
    """
    domain = enumerate_binary_domain(8)
    rng = random.Random(55)
    # Hidden task 1 positives all share recurring pair (b0, b1)
    # Task 2 depends on (b0 AND b1 AND b4)
    y1 = [int(x[0] == 1 and x[1] == 1 and (x[2] == 1 or x[3] == 1)) for x in domain]
    y2 = [int(x[0] == 1 and x[1] == 1 and x[4] == 1) for x in domain]

    # Autonomous discovery: mine most frequent co-occurring 2-bit pair among task-1 positives!
    pair_counts: Counter = Counter()
    for x, y in zip(domain, y1):
        if y == 1:
            ones = [i for i, v in enumerate(x) if v == 1]
            for p in itertools.combinations(ones, 2):
                pair_counts[p] += 1
    discovered_pair, support = pair_counts.most_common(1)[0]

    # Downstream utility: learn Task 2 with ONLY k=16 observations under 3 conditions
    order = list(range(len(domain)))
    rng.shuffle(order)
    tr_idx, te_idx = order[:16], order[16:]

    def _fit_eval(features: list[tuple[int, ...]]) -> float:
        X = torch.tensor(features, dtype=torch.float32)
        y = torch.tensor(y2, dtype=torch.long)
        q = torch.zeros(len(features), dtype=torch.long)
        torch.manual_seed(1337)
        rs = DifferentiableRuleSlots(X.size(1), 1, num_clauses=1, mode="monotonic")
        opt = torch.optim.AdamW(rs.parameters(), lr=0.12)
        for _ in range(300):
            opt.zero_grad(set_to_none=True)
            loss = F.cross_entropy(rs.forward_presence(X[tr_idx], q[tr_idx]), y[tr_idx]) + 0.005 * rs.sparsity_loss()
            loss.backward()
            opt.step()
        rs.eval()
        with torch.no_grad():
            return round((rs.forward_presence(X[te_idx], q[te_idx]).argmax(-1) == y[te_idx]).float().mean().item(), 4)

    acc_no_abs = _fit_eval(domain)
    acc_disc_abs = _fit_eval([(*x, int(x[discovered_pair[0]] == 1 and x[discovered_pair[1]] == 1)) for x in domain])
    acc_rand_abs = _fit_eval([(*x, int(x[6] == 1 and x[7] == 1)) for x in domain])

    out = {
        "discovered_pair": list(discovered_pair),
        "matches_true_hidden_pair": list(discovered_pair) == [0, 1],
        "positive_support": support,
        "task2_unobs_acc_no_abstraction": acc_no_abs,
        "task2_unobs_acc_random_abstraction": acc_rand_abs,
        "task2_unobs_acc_discovered_abstraction": acc_disc_abs,
    }
    Path("docs/concept_abstraction_utility_v2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== 3. Autonomous Abstraction Discovery & Utility (8-bit domain, k=16) ===")
    print(f"Discovered pair: {discovered_pair} (true=[0,1], match={out['matches_true_hidden_pair']})")
    print(f"Task 2 unobs acc: no_abs={acc_no_abs:.3f} | rand_abs={acc_rand_abs:.3f} | discovered_abs={acc_disc_abs:.3f}")
    return out


# =====================================================================
# 4. P3 — Genuine Interactive Active Learning vs Passive Sampling
# =====================================================================
def exp4_active_learning_v3() -> dict:
    """Interactive experiment selection against a hidden 2-lit rule oracle (30 random rules)."""
    domain = enumerate_binary_domain(6)
    cands = [
        FiniteRule(f"c{i}", "conj", (DNFClause(frozenset(p), frozenset(n)),))
        for i, (idxs, signs) in enumerate(
            (idxs, signs)
            for k in (1, 2)
            for idxs in itertools.combinations(range(6), k)
            for signs in itertools.product((0, 1), repeat=k)
        )
        for p in ([i2 for i2, s in zip(idxs, signs) if s == 1],)
        for n in ([i2 for i2, s in zip(idxs, signs) if s == 0],)
    ]

    rng = random.Random(314)
    rules = []
    for ri in range(30):
        idxs = rng.sample(range(6), 2)
        pos = frozenset(i for i in idxs if rng.random() < 0.65)
        neg = frozenset(i for i in idxs if i not in pos)
        rules.append(FiniteRule(f"ar{ri}", "conj", (DNFClause(pos, neg),)))

    out = {}
    for strategy in ("random", "version_space_info_gain"):
        queries_to_identify = []
        solved_at_8 = 0
        for rule in rules:
            vs = list(cands)
            asked = set()
            q_cnt = 0
            for _ in range(32):
                if len({tuple(c.eval_vec(x) for x in domain) for c in vs}) == 1:
                    break
                if strategy == "random":
                    avail = [x for x in domain if x not in asked]
                    x_req = rng.choice(avail)
                else:
                    # True active query: request the unobserved x splitting version space closest to 50/50!
                    best_x, best_sc = None, -1
                    for x in domain:
                        if x in asked:
                            continue
                        pc = sum(c.eval_vec(x) for c in vs)
                        sc = min(pc, len(vs) - pc)
                        if sc > best_sc:
                            best_sc = sc
                            best_x = x
                    x_req = best_x
                y_obs = rule.eval_vec(x_req)
                asked.add(x_req)
                q_cnt += 1
                vs = [c for c in vs if c.eval_vec(x_req) == y_obs]
            queries_to_identify.append(q_cnt)
            solved_at_8 += int(q_cnt <= 8)
        out[strategy] = {
            "mean_queries_to_identify": round(statistics.mean(queries_to_identify), 2),
            "median_queries_to_identify": round(statistics.median(queries_to_identify), 2),
            "identified_within_8_rate": round(solved_at_8 / len(rules), 4),
        }
    Path("docs/concept_active_acquisition_v3.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== 4. Genuine Interactive Active Learning (30 random rules, 6-bit domain) ===")
    for k, v in out.items():
        print(f"{k:<26} mean_q={v['mean_queries_to_identify']:.2f} med_q={v['median_queries_to_identify']:.1f} <=8_rate={v['identified_within_8_rate']:.3f}")
    return out


def main() -> None:
    r1 = exp1_symbolic_noise_robustness()
    r2 = exp2_arc_procedural()
    r3 = exp3_abstraction_utility()
    r4 = exp4_active_learning_v3()
    Path("docs/concept_autoresearch_cycle6.json").write_text(json.dumps({
        "cycle": "autoresearch_cycle_6",
        "symbolic_noise_robustness": r1,
        "arc_procedural": r2,
        "abstraction_utility": r3,
        "active_learning_v3": r4,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
