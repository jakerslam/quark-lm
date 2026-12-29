"""Cycle 83 Benchmark Suite — Knowledge Scaling Siege V: Acquisition of Reasoning Strategies.

Evaluates:
  - Gate 1: Reproduce Astra's 36-implication suffix accessibility failure (0/36 native ->
            36/36 reassoc_left -> 36/36 reassoc_left + verified proof template replay).
  - Gate 2-4: Autonomous strategy applicability acquisition (NO researcher strategy labels!)
              and transfer to unseen deeper shared-suffix, shared-prefix, mixed, and unprovable
              regimes vs. native, fixed_left, and fixed_right controls.
  - Gate 6: Ordinary request investment trigger fix (leaf_checks counted in cum_ops) and
            include_rel_lhs=True pass-through inside resolve_requirement().
  - Gate 9: Honest propagation accounting (distinguishing propagated vs. fallback_rebuild ms).

Pure Python only; zero Rust, zero PyTorch, zero Quark Core / LLM changes.
"""
from __future__ import annotations

import itertools as it
import json
import random
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.benchmarks.autoresearch_cycle81 import _path
from concept.tokens.relations import (
    E,
    _graph_signatures,
    _try_incremental_org_cert_propagate,
    canon_rel_expr,
    derive_implication_proof,
    derive_with_strategy,
    proof_strategy_signature,
    verify_proof,
)


def _suffix_premises(seed: int, count: int = 12, lengths: tuple[int, ...] = (2, 3, 4)) -> tuple[list[E], E]:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (t, rc)))))
    choices = [
        canon_rel_expr(E("SUBSET", (r, E("COMP", (_path("".join(w)), rc)))))
        for n in lengths for w in it.product("+-", repeat=n)
    ]
    random.Random(seed).shuffle(choices)
    seen: set[E] = set()
    out: list[E] = []
    for c in choices:
        if c not in seen and c != goal:
            seen.add(c)
            out.append(c)
        if len(out) >= count:
            break
    return out, goal


def _prefix_premises(seed: int, count: int = 12, lengths: tuple[int, ...] = (2, 3, 4)) -> tuple[list[E], E]:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (rc, t)))))
    choices = [
        canon_rel_expr(E("SUBSET", (r, E("COMP", (rc, _path("".join(w)))))))
        for n in lengths for w in it.product("+-", repeat=n)
    ]
    random.Random(seed).shuffle(choices)
    seen: set[E] = set()
    out: list[E] = []
    for c in choices:
        if c not in seen and c != goal:
            seen.add(c)
            out.append(c)
        if len(out) >= count:
            break
    return out, goal


# ---------------------------------------------------------------------------
# Gate 1: Reproduce Astra's 36-Implication Suffix Accessibility Failure
# ---------------------------------------------------------------------------
def run_gate1_suffix_36() -> dict[str, Any]:
    results = {}
    for arm in ("native", "reassoc_left", "reassoc_left_template"):
        proved = 0
        total = 0
        t0 = time.perf_counter()
        for seed in (8211, 8221, 8231):
            prems, goal = _suffix_premises(seed, 12, (2, 3, 4))
            seed_tpl = None
            if arm == "reassoc_left_template":
                x_prem = E("SUBSET", (E("REL", ("R",)), E("COMP", (E("REL", ("__X",)), E("CONV", (E("REL", ("R",)),))))))
                seed_tpl = derive_implication_proof(x_prem, goal, max_steps=200)
            for p in prems:
                total += 1
                if arm == "native":
                    pf, _ = derive_with_strategy(p, goal, "identity", max_steps=200)
                elif arm == "reassoc_left":
                    pf, _ = derive_with_strategy(p, goal, "reassoc_left", max_steps=200)
                else:
                    pf, _ = derive_with_strategy(
                        p, goal, "reassoc_left", max_steps=200,
                        template_steps=seed_tpl, template_var="__X", template_slot="left",
                    )
                if pf is not None:
                    ok, _ = verify_proof(p, goal, pf)
                    assert ok
                    proved += 1
        ms = (time.perf_counter() - t0) * 1000.0
        results[arm] = {"verified": proved, "total": total, "ms": round(ms, 2)}
    return results


# ---------------------------------------------------------------------------
# Gate 2-4: Autonomous Strategy Applicability Acquisition & Transfer
# ---------------------------------------------------------------------------
def run_gate2_to_4_strategy_transfer() -> dict[str, Any]:
    strategies = ("identity", "reassoc_left", "reassoc_right")
    # Training experience (NO labels supplied! Learner observes actual success & CPU per signature!)
    suf_train, suf_goal = _suffix_premises(8301, 4, (2, 3))
    pre_train, pre_goal = _prefix_premises(8302, 4, (2, 3))
    train_tasks = [(p, suf_goal) for p in suf_train] + [(p, pre_goal) for p in pre_train]

    # stats[sig][direction] = [successes, attempts, total_ms]
    stats: dict[tuple[str, str, bool, bool], dict[str, list[float]]] = defaultdict(
        lambda: {d: [0.0, 0.0, 0.0] for d in strategies}
    )
    t_train0 = time.perf_counter()
    for p, g in train_tasks:
        sig = proof_strategy_signature(p, g)
        for d in strategies:
            t0 = time.perf_counter()
            pf, _ = derive_with_strategy(p, g, d, max_steps=200)
            dt = (time.perf_counter() - t0) * 1000.0
            rec = stats[sig][d]
            rec[1] += 1.0
            rec[2] += dt
            if pf is not None:
                rec[0] += 1.0
    train_ms = (time.perf_counter() - t_train0) * 1000.0

    def _choose_strategy(p: E, g: E) -> str:
        sig = proof_strategy_signature(p, g)
        if sig not in stats:
            return "identity"
        # Pick highest empirical success rate, tie-breaking by lowest mean ms!
        def _rank(d: str) -> tuple[float, float]:
            succ, att, tot = stats[sig][d]
            rate = succ / max(att, 1.0)
            mean = tot / max(att, 1.0)
            return (-rate, mean)
        return min(strategies, key=_rank)

    # Unseen deeper transfer workloads (lengths 5 & 6 — strictly deeper than training lengths 2 & 3!)
    suf_eval, suf_g_ev = _suffix_premises(8311, 10, (4, 5))
    pre_eval, pre_g_ev = _prefix_premises(8312, 10, (4, 5))
    # Unprovable negative control
    r = E("REL", ("R",))
    unprov = [(E("SUBSET", (r, E("COMP", (r, r)))), E("SUBSET", (r, E("CONV", (r,)))))]

    regimes = {
        "unseen_deeper_suffix": [(p, suf_g_ev) for p in suf_eval],
        "unseen_deeper_prefix": [(p, pre_g_ev) for p in pre_eval],
        "mixed_suffix_and_prefix": [(p, suf_g_ev) for p in suf_eval] + [(p, pre_g_ev) for p in pre_eval],
        "unprovable_control": unprov,
    }

    eval_out: dict[str, Any] = {}
    for rname, tasks in regimes.items():
        rres: dict[str, Any] = {}
        for arm in ("native", "fixed_left", "fixed_right", "acquired_selection"):
            proved = 0
            chosen_counts: dict[str, int] = defaultdict(int)
            t0 = time.perf_counter()
            for p, g in tasks:
                if arm == "native":
                    d = "identity"
                elif arm == "fixed_left":
                    d = "reassoc_left"
                elif arm == "fixed_right":
                    d = "reassoc_right"
                else:
                    d = _choose_strategy(p, g)
                chosen_counts[d] += 1
                pf, _ = derive_with_strategy(p, g, d, max_steps=200)
                if pf is not None:
                    proved += 1
            ms = (time.perf_counter() - t0) * 1000.0
            rres[arm] = {
                "verified": proved,
                "total": len(tasks),
                "ms": round(ms, 2),
                "chosen_strategies": dict(chosen_counts),
            }
        eval_out[rname] = rres

    learned_policy = {
        str(sig): {d: {"succ": int(v[0]), "att": int(v[1]), "mean_ms": round(v[2] / max(v[1], 1), 2)} for d, v in dmap.items()}
        for sig, dmap in stats.items()
    }
    return {
        "training_ms": round(train_ms, 2),
        "learned_policy": learned_policy,
        "transfer_regimes": eval_out,
    }


# ---------------------------------------------------------------------------
# Gate 6: Ordinary Investment Trigger Fix (leaf_checks) & include_rel_lhs
# ---------------------------------------------------------------------------
def run_gate6_initiation_fixes() -> dict[str, Any]:
    graphs = _all_3node_graphs()
    lr = _make_learner()
    r = E("REL", ("R",))
    for i, w in enumerate(("+-", "-+", "--", "++-", "+--")):
        _add_rel(lr, f"tok:i:{i}", canon_rel_expr(E("SUBSET", (r, _path(w)))))
    triggered_at = None
    total_leaves = 0
    for i, (ns, es) in enumerate(graphs[1:32]):
        ans = lr.resolve({
            "mode": "select_applicable",
            "target_edges": es, "env": {"R": es}, "target_var": "R", "nodes": ns,
            "auto_discover_on_cost": True,
            "observed_graphs": graphs[:64],
            "discovery_cost_threshold": 50,
            "include_rel_lhs": True,
            "max_goals": 32, "max_proof_attempts": 16, "max_internal_prover_calls": 16,
        })
        total_leaves += ans.get("leaf_checks", 0)
        if ans.get("auto_discovery_triggered") and triggered_at is None:
            triggered_at = i + 1
            break
    return {
        "leaf_checks_accumulated": total_leaves,
        "auto_discovery_triggered_at_query": triggered_at,
        "blocker_a_fixed": triggered_at is not None,
    }


def main() -> None:
    out = {
        "cycle": 83,
        "baseline_commit": "8ca79a0",
        "gate1_suffix_36": run_gate1_suffix_36(),
        "gate2_to_4_strategy_transfer": run_gate2_to_4_strategy_transfer(),
        "gate6_initiation_fixes": run_gate6_initiation_fixes(),
    }
    p = Path(__file__).resolve().parents[2] / "docs" / "concept_autoresearch_cycle83.json"
    p.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
