"""Quark Concept — AutoResearch Cycle 5: Intelligence Scaling, Knowledge Reuse & Noise Robustness."""

import itertools
import json
import random
import statistics
import time
from pathlib import Path

import torch
from torch.nn import functional as F

from concept.architecture.indexed_engine import IndexedRuleEngine
from concept.architecture.nano import PersistentRule
from concept.architecture.rule_slots import DifferentiableRuleSlots
from concept.environments.rule_families import DNFClause, FiniteRule, enumerate_binary_domain


def _populate_universe(n_total_rules: int, rel_depth: int, seed: int = 42) -> IndexedRuleEngine:
    """Create a universe with `(n_total_rules - rel_depth)` distractors FIRST and the relevant chain LAST
    (worst-case scan order so full-scan vs indexed comparison is honest!)."""
    eng = IndexedRuleEngine()
    rng = random.Random(seed)
    n_dist = max(0, n_total_rules - rel_depth)
    for j in range(n_dist):
        p1 = f"d:{rng.randrange(max(10, n_dist // 2))}"
        p2 = f"d:{rng.randrange(max(10, n_dist // 2))}"
        eng.add_rule(PersistentRule(f"dist_{j}", f"d{j}", frozenset({p1, p2}), consequence=f"dc:{j}"))
    # Relevant chain placed LAST (worst-case insertion order for linear scan!)
    for i in range(rel_depth):
        eng.add_rule(PersistentRule(f"rel_{i}", f"r{i}", frozenset({f"rel:{i}"}), consequence=f"rel:{i+1}"))
    return eng


def exp_a_fixed_difficulty_scaling() -> dict:
    """Experiment A: Stored rules 16 -> 128 -> 1,024 -> 10,000 at FIXED relevant depth=4."""
    out = {}
    for n_rules in (16, 128, 1024, 10000):
        eng = _populate_universe(n_rules, rel_depth=4, seed=42)
        t_scan, t_idx = [], []
        # Warmup
        r_scan = eng.query_full_scan({"rel:0"}, "rel:4")
        r_idx = eng.query_indexed({"rel:0"}, "rel:4")
        assert r_scan.status == r_idx.status == "true"

        reps = 15 if n_rules <= 1024 else 5
        for _ in range(reps):
            t0 = time.perf_counter()
            eng.query_full_scan({"rel:0"}, "rel:4")
            t_scan.append((time.perf_counter() - t0) * 1000.0)
            t1 = time.perf_counter()
            eng.query_indexed({"rel:0"}, "rel:4")
            t_idx.append((time.perf_counter() - t1) * 1000.0)

        med_scan = statistics.median(t_scan)
        med_idx = statistics.median(t_idx)
        out[f"R{n_rules}"] = {
            "rules_stored": n_rules,
            "full_scan_retrieved": r_scan.counters.rules_retrieved,
            "indexed_retrieved": r_idx.counters.rules_retrieved,
            "indexed_evaluated": r_idx.counters.rules_evaluated,
            "full_scan_median_ms": round(med_scan, 4),
            "indexed_median_ms": round(med_idx, 4),
            "speedup": round(med_scan / max(1e-6, med_idx), 1),
            "equiv_status": r_scan.status == r_idx.status,
        }
    Path("docs/concept_indexed_reasoning.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("=== Exp A: Fixed Depth=4 Scaling (Stored Rules 16 -> 10,000) ===")
    for k, v in out.items():
        print(f"{k:<7} scan={v['full_scan_median_ms']:>8.4f}ms ({v['full_scan_retrieved']:>6} ret) | idx={v['indexed_median_ms']:>6.4f}ms ({v['indexed_retrieved']} ret, {v['indexed_evaluated']} eval) | speedup={v['speedup']:>7.1f}x")
    return out


def exp_b_depth_scaling() -> dict:
    """Experiment B: Fixed 1,024 stored rules, increasing reasoning depth 2 -> 4 -> 8 -> 16 -> 32."""
    out = {}
    for depth in (2, 4, 8, 16, 32):
        eng = _populate_universe(1024, rel_depth=depth, seed=99)
        t_idx = []
        r = eng.query_indexed({"rel:0"}, f"rel:{depth}")
        assert r.status == "true"
        for _ in range(25):
            t0 = time.perf_counter()
            eng.query_indexed({"rel:0"}, f"rel:{depth}")
            t_idx.append((time.perf_counter() - t0) * 1000.0)
        out[f"D{depth}"] = {
            "depth": depth,
            "rules_stored": 1024,
            "rules_retrieved": r.counters.rules_retrieved,
            "rules_fired": r.counters.rules_fired,
            "indexed_median_ms": round(statistics.median(t_idx), 4),
        }
    Path("docs/concept_intelligence_scaling.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== Exp B: Depth Scaling (Fixed 1,024 Stored Rules, Depth 2 -> 32) ===")
    for k, v in out.items():
        print(f"{k:<5} retrieved={v['rules_retrieved']:>3} fired={v['rules_fired']:>3} median_ms={v['indexed_median_ms']:.4f}ms")
    return out


def _exact_sym_search_2lit(obs, n_bits=6):
    for k in (1, 2):
        for idxs in itertools.combinations(range(n_bits), k):
            for signs in itertools.product((0, 1), repeat=k):
                pos = frozenset(i for i, s in zip(idxs, signs) if s == 1)
                neg = frozenset(i for i, s in zip(idxs, signs) if s == 0)
                c = FiniteRule("s", "c", (DNFClause(pos, neg),))
                if all(c.eval_vec(x) == y for x, y in obs):
                    return c
    return None


def exp_c_noisy_neural_vs_symbolic() -> dict:
    """Test WHERE DifferentiableRuleSlots beats ExactBoundedSymbolicSearch (noisy label flips!)."""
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
        sym_accs, diff_accs, sym_found_rate = [], [], []
        for rule in rules:
            order = list(range(len(domain)))
            rng.shuffle(order)
            tr_idx = order[:32]
            te_idx = order[32:]
            # Corrupt training labels with probability `noise` (TEST labels stay CLEAN!)
            tr_y = []
            for i in tr_idx:
                yv = rule.eval_vec(domain[i])
                if rng.random() < noise:
                    yv = 1 - yv
                tr_y.append(yv)
            tr_obs = [(domain[i], yv) for i, yv in zip(tr_idx, tr_y)]

            sr = _exact_sym_search_2lit(tr_obs, 6)
            sym_found_rate.append(float(sr is not None))
            if sr is not None:
                sym_accs.append(sum(sr.eval_vec(domain[i]) == rule.eval_vec(domain[i]) for i in te_idx) / len(te_idx))
            else:
                sym_accs.append(0.5)  # abstains / collapses on inconsistent noisy data!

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
                acc = (rs.forward_presence(X_all[te_idx], q_all[te_idx]).argmax(-1) == y_te_t).float().mean().item()
            diff_accs.append(acc)

        out[f"noise={noise:.2f}"] = {
            "exact_symbolic_acc": round(statistics.mean(sym_accs), 4),
            "exact_symbolic_consistent_rate": round(statistics.mean(sym_found_rate), 4),
            "diff_rule_slots_acc": round(statistics.mean(diff_accs), 4),
            "neural_advantage": round(statistics.mean(diff_accs) - statistics.mean(sym_accs), 4),
        }
    Path("docs/concept_neural_symbolic_tournament.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n=== Exp C: Noisy Label Robustness — Neural vs Exact Symbolic (15 rules, k=32) ===")
    for k, v in out.items():
        print(f"{k:<11} symbolic={v['exact_symbolic_acc']:.3f} (found={v['exact_symbolic_consistent_rate']:.2f}) | neural_slots={v['diff_rule_slots_acc']:.3f} | diff={v['neural_advantage']:+.3f}")
    return out


def exp_d_pathway_consolidation() -> dict:
    """Consolidate `A->B, B&Z->W` into reusable macro `A&Z->W`, then verify invalidation on revision!"""
    eng = IndexedRuleEngine()
    eng.add_rule(PersistentRule("rA", "a_to_b", frozenset({"A"}), consequence="B"))
    eng.add_rule(PersistentRule("rB", "bz_to_w", frozenset({"B", "Z"}), consequence="W"))
    before = eng.query_indexed({"A", "Z"}, "W")

    macro = eng.consolidate_two_step_macro("rA", "rB", "macro_AB_to_W")
    assert macro is not None
    after = eng.query_indexed({"A", "Z"}, "W")

    # Revise underlying rule rA -> macro MUST be automatically invalidated!
    eng.remove_rule("rA")
    post_rev = eng.query_indexed({"A", "Z"}, "W")

    res = {
        "before_steps": before.counters.rules_fired,
        "after_macro_steps": after.counters.rules_fired,
        "macro_present_after_add": "macro_AB_to_W" in eng.rules,
        "macro_invalidated_on_revision": "macro_AB_to_W" not in eng.rules,
        "post_revision_status": post_rev.status,
    }
    Path("docs/concept_pathway_consolidation.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("\n=== Exp D: Reusable Pathway Consolidation & Dependency Invalidation ===")
    print(f"steps: {res['before_steps']} -> {res['after_macro_steps']} | macro_invalidated_on_revision={res['macro_invalidated_on_revision']} | post_rev={res['post_revision_status']}")
    return res


def main() -> None:
    res = {
        "cycle": "autoresearch_cycle_5",
        "exp_a_scaling": exp_a_fixed_difficulty_scaling(),
        "exp_b_depth": exp_b_depth_scaling(),
        "exp_c_noisy_neural_vs_symbolic": exp_c_noisy_neural_vs_symbolic(),
        "exp_d_pathway_consolidation": exp_d_pathway_consolidation(),
    }
    Path("docs/concept_autoresearch_cycle5.json").write_text(json.dumps(res, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
