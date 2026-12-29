"""Cycle 84 Benchmark Suite — Knowledge Scaling Siege VI: Autonomous Strategy Construction.

Measures BOTH real process CPU (`time.process_time()`) AND wall-clock (`time.perf_counter()`).

Evaluates:
  - Gate 1: Challenge Cycle 83 with zero-training `goal_conditioned_reassoc_direction()`.
  - Gate 3 (Condition C): Autonomous multi-operation strategy discovery (`discover_strategy_seq`)
            with ZERO supplied sequence, persisted in v32 `DependencyLedger.strategy_records`,
            restored in a fresh subprocess, and transferred to unseen deeper instances.
  - Gate 6 (Condition D): Causal recursive strategy composition (`S1` acquired -> enables depth-3
            `M3` within `max_depth=2`; removing `S1` or using irrelevant macro fails!).
  - Gate 7: Ordinary `resolve()` auto-promotion of a missing organizing expression (`promote_discovered_goals=True`).

Pure Python only; zero Rust, zero PyTorch, zero Quark Core / LLM changes.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.benchmarks.autoresearch_cycle81 import _path
from concept.benchmarks.autoresearch_cycle83 import _prefix_premises, _suffix_premises
from concept.tokens.relations import (
    E,
    canon_rel_expr,
    derive_with_strategy,
    derive_with_strategy_seq,
    discover_strategy_seq,
    goal_conditioned_reassoc_direction,
    verify_proof,
)


def _measure(fn):
    c0, w0 = time.process_time(), time.perf_counter()
    res = fn()
    return res, (time.process_time() - c0) * 1000.0, (time.perf_counter() - w0) * 1000.0


# ---------------------------------------------------------------------------
# Gate 1: Challenge Cycle 83 with Goal-Conditioned Conventional Control
# ---------------------------------------------------------------------------
def run_gate1_challenge_c83() -> dict[str, Any]:
    suf_eval, suf_g = _suffix_premises(8311, 10, (4, 5))
    pre_eval, pre_g = _prefix_premises(8312, 10, (4, 5))
    tasks = [(p, suf_g) for p in suf_eval] + [(p, pre_g) for p in pre_eval]

    out: dict[str, Any] = {}
    for arm in ("native", "fixed_left", "fixed_right", "goal_conditioned_conventional"):
        def _run():
            ok_cnt = 0
            for p, g in tasks:
                if arm == "native":
                    d = "identity"
                elif arm == "fixed_left":
                    d = "reassoc_left"
                elif arm == "fixed_right":
                    d = "reassoc_right"
                else:
                    d = goal_conditioned_reassoc_direction(g)
                pf, _ = derive_with_strategy(p, g, d, max_steps=200)
                if pf is not None:
                    ok_cnt += 1
            return ok_cnt
        ok_cnt, cpu_ms, wall_ms = _measure(_run)
        out[arm] = {"verified": ok_cnt, "total": len(tasks), "cpu_ms": round(cpu_ms, 2), "wall_ms": round(wall_ms, 2)}
    return out


# ---------------------------------------------------------------------------
# Gate 3 (Condition C): Multi-Operation Discovery, Persistence & Transfer
# ---------------------------------------------------------------------------
def run_gate3_condition_c() -> dict[str, Any]:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    q_extra1 = E("COMP", (rc, t))
    q_extra2 = E("ID", ())
    goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (t, rc)))))

    # M1: canonical INTER(d1, target) -> needs inter_proj_r + reassoc_left (d1 ends in R, NOT CONV(R)!)
    # M2: canonical INTER(target, d_right) -> needs inter_proj_l + reassoc_left
    d1 = canon_rel_expr(E("COMP", (rc, E("COMP", (r, r)))))
    d2 = canon_rel_expr(E("COMP", (rc, E("COMP", (rc, r)))))
    d_right = canon_rel_expr(E("COMP", (r, E("COMP", (r, E("COMP", (r, r)))))))

    def _make_m1(word: str) -> E:
        return canon_rel_expr(E("SUBSET", (r, E("INTER", (d1, E("COMP", (_path(word), rc)))))))

    def _make_m2(word: str) -> E:
        return canon_rel_expr(E("SUBSET", (r, E("INTER", (E("COMP", (_path(word), rc)), d_right)))))

    m1_train = _make_m1("+++")
    m2_train = _make_m2("+++")

    # Verify depth-1 fails on both (truly multi-operation!)
    d1_m1 = discover_strategy_seq(m1_train, goal, max_depth=1, max_steps=200, max_prover_calls=20)
    d1_m2 = discover_strategy_seq(m2_train, goal, max_depth=1, max_steps=200, max_prover_calls=20)

    # Condition C: bounded BFS depth-2 discovers sequences with ZERO supplied sequence!
    res_m1, cpu_m1, wall_m1 = _measure(lambda: discover_strategy_seq(m1_train, goal, max_depth=2, max_steps=200, max_prover_calls=40))
    res_m2, cpu_m2, wall_m2 = _measure(lambda: discover_strategy_seq(m2_train, goal, max_depth=2, max_steps=200, max_prover_calls=40))
    assert res_m1["found"] and res_m2["found"]

    # Persist inside v32 DependencyLedger.strategy_records and test fresh subprocess restore + transfer!
    lr = _make_learner()
    lr.dep_ledger.strategy_records.append({"sig": "M1", "ops": res_m1["ops"], "succ": 1, "att": 1})
    lr.dep_ledger.strategy_records.append({"sig": "M2", "ops": res_m2["ops"], "succ": 1, "att": 1})
    snap = lr.serialize()
    sub_code = (
        "import json, sys\n"
        "from concept.benchmarks.autoresearch_cycle77 import _make_learner\n"
        "from concept.benchmarks.autoresearch_cycle81 import _path\n"
        "from concept.tokens.relations import E, canon_rel_expr, derive_with_strategy_seq, verify_proof\n"
        "lr = _make_learner().restore(sys.stdin.read())\n"
        "r = E('REL', ('R',)); rc = E('CONV', (r,)); t = E('TOP', ())\n"
        "goal = canon_rel_expr(E('SUBSET', (r, E('COMP', (t, rc)))))\n"
        "m1_unseen = canon_rel_expr(E('SUBSET', (r, E('INTER', (E('COMP', (rc, E('COMP', (r, r)))), E('COMP', (_path('++++'), rc)))))))\n"
        "m2_unseen = canon_rel_expr(E('SUBSET', (r, E('INTER', (E('COMP', (_path('++++'), rc)), E('COMP', (r, E('COMP', (r, E('COMP', (r, r)))))))))))\n"
        "ops1 = tuple(lr.dep_ledger.strategy_records[0]['ops'])\n"
        "ops2 = tuple(lr.dep_ledger.strategy_records[1]['ops'])\n"
        "pf1, _ = derive_with_strategy_seq(m1_unseen, goal, ops1, max_steps=200)\n"
        "pf2, _ = derive_with_strategy_seq(m2_unseen, goal, ops2, max_steps=200)\n"
        "print(json.dumps({'count': len(lr.dep_ledger.strategy_records), 'm1_ok': pf1 is not None and verify_proof(m1_unseen, goal, pf1)[0], 'm2_ok': pf2 is not None and verify_proof(m2_unseen, goal, pf2)[0]}))\n"
    )
    sub_out = json.loads(subprocess.check_output([sys.executable, "-c", sub_code], input=snap, text=True))

    return {
        "depth1_fails_as_expected": {"m1_found": d1_m1["found"], "m2_found": d1_m2["found"]},
        "condition_c_m1": {"ops": res_m1["ops"], "depth": res_m1["depth"], "calls": res_m1["prover_calls"], "cpu_ms": round(cpu_m1, 2), "wall_ms": round(wall_m1, 2)},
        "condition_c_m2": {"ops": res_m2["ops"], "depth": res_m2["depth"], "calls": res_m2["prover_calls"], "cpu_ms": round(cpu_m2, 2), "wall_ms": round(wall_m2, 2)},
        "subprocess_restore_and_deeper_transfer": sub_out,
        "s1_ops": res_m1["ops"],
    }


# ---------------------------------------------------------------------------
# Gate 6 (Condition D): Causal Recursive Strategy Composition (S1 -> M3!)
# ---------------------------------------------------------------------------
def run_gate6_condition_d(s1_ops: list[str]) -> dict[str, Any]:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    goal = canon_rel_expr(E("SUBSET", (r, E("COMP", (t, rc)))))
    # M3 needs depth 3 atomically: inter_proj_r -> inter_proj_r -> reassoc_left!
    d1 = canon_rel_expr(E("COMP", (rc, E("COMP", (r, r)))))
    d2 = canon_rel_expr(E("COMP", (rc, E("COMP", (rc, r)))))
    target = canon_rel_expr(E("COMP", (_path("+++"), rc)))
    m3 = canon_rel_expr(E("SUBSET", (r, E("INTER", (d1, E("INTER", (d2, target)))))))

    # 1. Without S1 (atomic ops only, max_depth=2) -> MUST FAIL!
    no_s1, cpu_no, _ = _measure(lambda: discover_strategy_seq(m3, goal, max_depth=2, max_steps=200, max_prover_calls=40))
    # 2. With acquired S1 macro (max_depth=2) -> MUST SUCCEED causally!
    with_s1, cpu_yes, _ = _measure(lambda: discover_strategy_seq(m3, goal, acquired_macros=(tuple(s1_ops),), max_depth=2, max_steps=200, max_prover_calls=40))
    # 3. Irrelevant macro negative control -> MUST FAIL!
    irr, cpu_irr, _ = _measure(lambda: discover_strategy_seq(m3, goal, acquired_macros=(("inter_proj_r", "reassoc_right"),), max_depth=2, max_steps=200, max_prover_calls=40))

    verified_ok = bool(with_s1["found"] and verify_proof(m3, goal, with_s1["steps"])[0])
    return {
        "without_s1_atomic_only": {"found": no_s1["found"], "calls": no_s1["prover_calls"], "cpu_ms": round(cpu_no, 2)},
        "with_acquired_s1": {"found": with_s1["found"], "ops": with_s1["ops"], "depth": with_s1["depth"], "calls": with_s1["prover_calls"], "cpu_ms": round(cpu_yes, 2), "independently_verified": verified_ok},
        "irrelevant_macro_control": {"found": irr["found"], "calls": irr["prover_calls"], "cpu_ms": round(cpu_irr, 2)},
        "causal_recursive_gain": (not no_s1["found"] and verified_ok and not irr["found"]),
    }


# ---------------------------------------------------------------------------
# Gate 7: Ordinary Production Auto-Promotion of Missing Organizing Expression
# ---------------------------------------------------------------------------
def run_gate7_auto_promote() -> dict[str, Any]:
    graphs = _all_3node_graphs()
    r = E("REL", ("R",))
    lr = _make_learner()
    for i, w in enumerate(("-+", "--", "-++", "-+-")):
        _add_rel(lr, f"tok:g7:{i}", canon_rel_expr(E("SUBSET", (r, _path(w)))))
    before_org = [t for t in lr.graph.lib.tokens if t.startswith("tok:org:")]
    res = lr.resolve({
        "mode": "discover_prerequisites",
        "counterexample_graphs": graphs[:120],
        "include_rel_lhs": True,
        "promote_discovered_goals": True,
        "max_goals": 42, "max_proof_attempts": 32, "max_internal_prover_calls": 32,
    })
    after_org = [t for t in lr.graph.lib.tokens if t.startswith("tok:org:")]
    return {
        "before_org_tokens": len(before_org),
        "after_org_tokens": len(after_org),
        "promoted_org_ids": after_org,
        "verified_certs": res["verified_certs"],
        "auto_promoted_successfully": len(after_org) > len(before_org),
    }


def main() -> None:
    g1 = run_gate1_challenge_c83()
    g3 = run_gate3_condition_c()
    s1 = g3.pop("s1_ops")
    g6 = run_gate6_condition_d(s1)
    g7 = run_gate7_auto_promote()
    out = {
        "cycle": 84,
        "baseline_commit": "bbd39a5",
        "gate1_goal_conditioned_challenge": g1,
        "gate3_condition_c_construction": g3,
        "gate6_condition_d_recursive": g6,
        "gate7_ordinary_auto_promote": g7,
    }
    p = Path(__file__).resolve().parents[2] / "docs" / "concept_autoresearch_cycle84.json"
    p.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
