"""Cycle 85 Benchmark Suite — Knowledge Scaling Siege VII: Reflective Intellectual Acquisition.

Evaluates:
  - Training from ordinary BFS episodes capturing BOTH positive & negative verification outcomes.
  - Structural generalization via EXISTING `concept.tokens.anti_unify.anti_unify()`
    (`induce_verification_patterns`).
  - Equal-budget Tournament (`max_states=40, max_steps=64, reserved_native=8`) across:
      * first_target (10), last_target (10), interior_target (10)
      * direct_proof (10), renamed_variable (10), alternate_goal (10), false_conclusions (10)
    comparing: native, hard_handoff, soft_protected_handoff, permuted_control.
  - Real process CPU (`time.process_time()`) charging FULL training + induction lifecycle cost.

Pure Python only; zero Rust, zero PyTorch, zero Quark Core / LLM changes.
"""
from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any

from concept.benchmarks.autoresearch_cycle81 import _path
from concept.tokens.relations import (
    E,
    canon_rel_expr,
    discover_strategy_guided,
    induce_verification_patterns,
    subst_rel,
    verify_proof,
)


def _distractor_terms(r: E, rc: E, count: int, seed: int) -> list[E]:
    pool = []
    for n in (2, 3, 4):
        for mask in range(1 << n):
            w = "".join("+" if (mask >> i) & 1 else "-" for i in range(n))
            if w.endswith("+"):  # R-ending so distractor does NOT imply TOP o CONV(R)!
                term = canon_rel_expr(_path(w))
                if term != r:
                    pool.append(term)
    uniq = list(dict.fromkeys(pool))
    rng = random.Random(seed)
    rng.shuffle(uniq)
    return uniq[:count]


def _make_conj_prem(r: E, target: E, distractors: list[E], position: str) -> E:
    """Build a canonical conjunction with `target` placed first, last, or interior."""
    if position == "first":
        items = [target] + distractors
    elif position == "last":
        items = distractors + [target]
    else:
        mid = len(distractors) // 2
        items = distractors[:mid] + [target] + distractors[mid:]
    acc = items[-1]
    for it in reversed(items[:-1]):
        acc = E("INTER", (it, acc))
    return E("SUBSET", (r, acc))


def _measure(fn):
    c0, w0 = time.process_time(), time.perf_counter()
    res = fn()
    return res, (time.process_time() - c0) * 1000.0, (time.perf_counter() - w0) * 1000.0


def main() -> None:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (t, rc)))))
    alt_goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (rc, t)))))

    # ------------------------------------------------------------------
    # 1. Training: ordinary BFS collecting BOTH positive & negative obs!
    # ------------------------------------------------------------------
    train_obs: list[tuple[str, E, E, bool]] = []
    train_ep = 0
    def _train():
        nonlocal train_ep
        for seed in (8501, 8502):
            for nd in (1, 2):
                dists = _distractor_terms(r, rc, nd, seed + nd * 10)
                tgt = canon_rel_expr(E("COMP", (_path("++-"), rc)))
                for pos_kind in ("first", "last"):
                    prem = _make_conj_prem(r, tgt, dists, pos_kind)
                    train_ep += 1
                    res = discover_strategy_guided(
                        prem, goal, guidance_mode="native", max_states=30,
                        max_steps=64, collect_observations=True, episode_id=f"ep_{train_ep}",
                    )
                    train_obs.extend(res["observations"])
        return train_ep

    n_train_eps, train_cpu_ms, train_wall_ms = _measure(_train)
    n_pos_obs = sum(1 for _, _, _, ok in train_obs if ok)
    n_neg_obs = sum(1 for _, _, _, ok in train_obs if not ok)

    # ------------------------------------------------------------------
    # 2. Reflective induction using EXISTING `anti_unify()`!
    # ------------------------------------------------------------------
    patterns, ind_cpu_ms, ind_wall_ms = _measure(
        lambda: induce_verification_patterns(train_obs, max_depth=3, min_episodes=2, max_patterns=8)
    )
    # Wrong/irrelevant pattern for causal ablation (matches nothing useful!)
    bogus_patterns = [(E("SUBSET", (E("REL", ("__R",)), E("ID", ()))), E("SUBSET", (E("REL", ("__R",)), E("EMPTY", ()))))]

    # ------------------------------------------------------------------
    # 3. Frozen Equal-Budget Evaluation Suite (70 problems total!)
    # ------------------------------------------------------------------
    eval_families: dict[str, list[tuple[E, E, bool]]] = {
        "first_target": [], "last_target": [], "interior_target": [],
        "direct_proof": [], "renamed_variable": [], "alternate_goal": [],
        "false_conclusions": [],
    }
    for i in range(10):
        sd = 8600 + i
        dists = _distractor_terms(r, rc, 3, sd)
        tgt = canon_rel_expr(E("COMP", (_path("+-+" if i % 2 == 0 else "+++"), rc)))
        eval_families["first_target"].append((_make_conj_prem(r, tgt, dists, "first"), goal, True))
        eval_families["last_target"].append((_make_conj_prem(r, tgt, dists, "last"), goal, True))
        eval_families["interior_target"].append((_make_conj_prem(r, tgt, dists, "interior"), goal, True))
        eval_families["direct_proof"].append((goal, goal, True))
        # Renamed variable: R -> S!
        p_ren = subst_rel(_make_conj_prem(r, tgt, dists, "last"), "R", E("REL", ("S",)))
        g_ren = subst_rel(goal, "R", E("REL", ("S",)))
        eval_families["renamed_variable"].append((p_ren, g_ren, True))
        # Alternate goal: COMP(CONV(R), TOP) with R-ending target? Use CONV(R)-starting target
        alt_tgt = canon_rel_expr(E("COMP", (rc, _path("++"))))
        eval_families["alternate_goal"].append((_make_conj_prem(r, alt_tgt, dists, "first"), alt_goal, True))
        # False conclusion: only R-ending distractors (counterexample exists!)
        eval_families["false_conclusions"].append((_make_conj_prem(r, dists[0], dists[1:], "first"), goal, False))

    arms = [
        ("native", {"guidance_mode": "native", "verification_patterns": ()}),
        ("hard_handoff", {"guidance_mode": "hard", "verification_patterns": patterns}),
        ("soft_protected_handoff", {"guidance_mode": "soft_protected", "verification_patterns": patterns}),
        ("permuted_control", {"guidance_mode": "soft_protected", "verification_patterns": bogus_patterns}),
    ]

    results: dict[str, Any] = {}
    for aname, kw in arms:
        def _run_arm():
            fam_ok: dict[str, int] = {}
            tot_attempts = 0
            tot_pops = 0
            tot_fb = 0
            false_accepted = 0
            for fname, cases in eval_families.items():
                ok_cnt = 0
                for prem, g, want_provable in cases:
                    ans = discover_strategy_guided(
                        prem, g, max_states=40, reserved_native=8, max_steps=64, **kw,
                    )
                    tot_attempts += ans["proof_attempts"]
                    tot_pops += ans["states_popped"]
                    if ans["fallback_used"]:
                        tot_fb += 1
                    if ans["found"]:
                        v_ok, _ = verify_proof(prem, g, ans["steps"])
                        assert v_ok
                        if want_provable:
                            ok_cnt += 1
                        else:
                            false_accepted += 1
                    elif not want_provable:
                        ok_cnt += 1
                fam_ok[fname] = ok_cnt
            return {
                "by_family": fam_ok,
                "provable_solved": sum(v for k, v in fam_ok.items() if k != "false_conclusions"),
                "provable_total": 60,
                "false_accepted": false_accepted,
                "proof_attempts": tot_attempts,
                "states_popped": tot_pops,
                "fallback_used_count": tot_fb,
            }
        res, cpu_ms, wall_ms = _measure(_run_arm)
        res["eval_cpu_ms"] = round(cpu_ms, 2)
        res["eval_wall_ms"] = round(wall_ms, 2)
        if aname in ("hard_handoff", "soft_protected_handoff"):
            res["full_lifecycle_cpu_ms"] = round(cpu_ms + train_cpu_ms + ind_cpu_ms, 2)
        else:
            res["full_lifecycle_cpu_ms"] = round(cpu_ms, 2)
        results[aname] = res

    out = {
        "cycle": 85,
        "baseline_commit": "3d2f009",
        "training": {
            "episodes": n_train_eps,
            "positive_obs": n_pos_obs,
            "negative_obs": n_neg_obs,
            "train_cpu_ms": round(train_cpu_ms, 2),
            "induction_cpu_ms": round(ind_cpu_ms, 2),
            "patterns_induced": len(patterns),
        },
        "arms": results,
    }
    p = Path(__file__).resolve().parents[2] / "docs" / "concept_autoresearch_cycle85.json"
    p.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
