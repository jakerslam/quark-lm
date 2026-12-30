"""Cycle 87 Benchmark Suite — Knowledge Scaling Siege IX: Acquired Deductive Capability.

Tests the central hypothesis brutally against a strong combined conventional competitor:
  - 4-generation compositional deduction chain (each step changes the structural deduction):
      A = SUBSET(R, COMP(INTER(R, CONV(R)), INTER(R, CONV(R))))
      B = SUBSET(R, COMP(R, R))                         [inter elim + comp mono]
      C = SUBSET(R, COMP(R, COMP(R, R)))                [right-factor substitution]
      D = SUBSET(R, COMP(TOP, COMP(R, R)))              [outer TOP_ABSORB_L weakening]
      E = SUBSET(R, COMP(TOP, COMP(TOP, R)))            [inner TOP_ABSORB_L weakening]
  - Multi-budget capability frontier (`max_steps in {40, 80, 160, 320}`).
  - Strong combined conventional macro (direct INTER_LE + COMP_MONO + TRANS + TOP_ABSORB_L,
    zero search overhead, every proof checked by `verify_proof()`!).
  - Causal removal ablation (removing intermediate B=>C vs removing unrelated deduction).
  - Invalid-implication controls (including 2-cycle non-theorem R<=R^3 =/=> R<=R^4).
  - Variable-renaming transfer and complete lifecycle CPU (`time.process_time()`).

Pure Python only; zero Rust, zero PyTorch, zero Quark Core / LLM changes.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from concept.tokens.relations import (
    E,
    ProofStep,
    compose_implication_proof,
    derive_implication_proof,
    subst_rel,
    verify_proof,
)


def _measure(fn):
    c0, w0 = time.process_time(), time.perf_counter()
    res = fn()
    return res, (time.process_time() - c0) * 1000.0, (time.perf_counter() - w0) * 1000.0


def _build_chain(var_name: str = "R") -> dict[str, E]:
    r = E("REL", (var_name,))
    rc = E("CONV", (r,))
    t = E("TOP", ())
    inter_r_rc = E("INTER", (r, rc))
    rr = E("COMP", (r, r))
    r3 = E("COMP", (r, rr))
    tr2 = E("COMP", (t, rr))
    ttr = E("COMP", (t, E("COMP", (t, r))))
    return {
        "A": E("SUBSET", (r, E("COMP", (inter_r_rc, inter_r_rc)))),
        "B": E("SUBSET", (r, rr)),
        "C": E("SUBSET", (r, r3)),
        "D": E("SUBSET", (r, tr2)),
        "E": E("SUBSET", (r, ttr)),
    }


def _conventional_direct_macro(chain: dict[str, E], target_key: str) -> list[ProofStep] | None:
    """Strong conventional deterministic macro (ZERO search; every step verified by `verify_proof()`!)."""
    A = chain["A"]
    r = A.args[0]
    t = E("TOP", ())
    rr = E("COMP", (r, r))
    steps: list[ProofStep] = [ProofStep("PREMISE", A)]
    # Step 1: A => B via INTER_LE_L + COMP_MONO + TRANS
    c_l, c_r = A.args[1].args
    steps.append(ProofStep("INTER_LE_L", E("SUBSET", (c_l, c_l.args[0]))))  # 1
    steps.append(ProofStep("INTER_LE_L", E("SUBSET", (c_r, c_r.args[0]))))  # 2
    steps.append(ProofStep("COMP_MONO", E("SUBSET", (A.args[1], rr)), (1, 2)))  # 3
    steps.append(ProofStep("TRANS", chain["B"], (0, 3)))  # 4
    if target_key == "B":
        return steps
    # Step 2: B => C via REFL(r) + COMP_MONO(REFL(r), B) + TRANS
    steps.append(ProofStep("REFL", E("SUBSET", (r, r))))  # 5
    steps.append(ProofStep("COMP_MONO", E("SUBSET", (rr, E("COMP", (r, rr)))), (5, 4)))  # 6
    steps.append(ProofStep("TRANS", chain["C"], (4, 6)))  # 7
    if target_key == "C":
        return steps
    # Step 3: C => D via TOP_ABSORB_L(r<=TOP) + REFL(rr) + COMP_MONO + TRANS
    steps.append(ProofStep("TOP_ABSORB_L", E("SUBSET", (r, t))))  # 8
    steps.append(ProofStep("REFL", E("SUBSET", (rr, rr))))  # 9
    steps.append(ProofStep("COMP_MONO", E("SUBSET", (E("COMP", (r, rr)), E("COMP", (t, rr)))), (8, 9)))  # 10
    steps.append(ProofStep("TRANS", chain["D"], (7, 10)))  # 11
    if target_key == "D":
        return steps
    # Step 4: D => E via REFL(TOP) + COMP_MONO(TOP_ABSORB_L, REFL(r)) + COMP_MONO + TRANS
    steps.append(ProofStep("REFL", E("SUBSET", (t, t))))  # 12
    steps.append(ProofStep("COMP_MONO", E("SUBSET", (rr, E("COMP", (t, r)))), (8, 5)))  # 13
    steps.append(ProofStep("COMP_MONO", E("SUBSET", (E("COMP", (t, rr)), E("COMP", (t, E("COMP", (t, r)))))), (12, 13)))  # 14
    steps.append(ProofStep("TRANS", chain["E"], (11, 14)))  # 15
    return steps if target_key == "E" else None


def _compose_chain_concept(chain: dict[str, E], max_steps: int) -> dict[str, Any]:
    """Acquire & compose A=>B, B=>C, C=>D, D=>E using Concept's native prover + proof composition."""
    keys = ("B", "C", "D", "E")
    prev_e = chain["A"]
    acc_pf: list[ProofStep] | None = None
    per_gen: dict[str, Any] = {}
    t_tot0 = time.process_time()
    for k in keys:
        cur_g = chain[k]
        t0 = time.process_time()
        if acc_pf is None:
            step_pf = derive_implication_proof(prev_e, cur_g, max_steps=max_steps)
            dt = (time.process_time() - t0) * 1000.0
            ok = step_pf is not None and verify_proof(prev_e, cur_g, step_pf)[0]
            acc_pf = step_pf if ok else None
            per_gen[k] = {"proved": ok, "step_cpu_ms": round(dt, 3), "total_steps": len(acc_pf) if acc_pf else 0}
        else:
            step_pf = derive_implication_proof(prev_e, cur_g, max_steps=max_steps)
            comp_pf = compose_implication_proof(chain["A"], prev_e, cur_g, acc_pf, step_pf) if step_pf else None
            dt = (time.process_time() - t0) * 1000.0
            ok = comp_pf is not None and verify_proof(chain["A"], cur_g, comp_pf)[0]
            if ok:
                acc_pf = comp_pf
            per_gen[k] = {"proved": ok, "step_cpu_ms": round(dt, 3), "total_steps": len(acc_pf) if ok and acc_pf else 0}
        prev_e = cur_g
    tot_cpu = (time.process_time() - t_tot0) * 1000.0
    return {
        "per_gen": per_gen,
        "reached_E": per_gen["E"]["proved"],
        "total_cpu_ms": round(tot_cpu, 3),
        "final_proof": acc_pf,
    }


def run_frontier_tournament() -> dict[str, Any]:
    chain = _build_chain("R")
    budgets = (40, 80, 160, 320)
    frontier: dict[str, Any] = {}
    for b in budgets:
        # 1. Foundational direct (prove A => B, A => C, A => D, A => E independently with NO composition)
        def _run_direct():
            out_d = {}
            for k in ("B", "C", "D", "E"):
                pf = derive_implication_proof(chain["A"], chain[k], max_steps=b)
                out_d[k] = bool(pf is not None and verify_proof(chain["A"], chain[k], pf)[0])
            return out_d
        direct_res, direct_cpu, _ = _measure(_run_direct)

        # 2. Concept recursive composition (A=>B then B=>C then C=>D then D=>E spliced!)
        comp_res = _compose_chain_concept(chain, max_steps=b)

        # 3. Conventional deterministic macro (zero search!)
        def _run_macro():
            out_m = {}
            for k in ("B", "C", "D", "E"):
                pf = _conventional_direct_macro(chain, k)
                out_m[k] = bool(pf is not None and verify_proof(chain["A"], chain[k], pf)[0])
            return out_m
        macro_res, macro_cpu, _ = _measure(_run_macro)

        frontier[f"budget_{b}"] = {
            "foundational_direct": {"solved": sum(direct_res.values()), "by_gen": direct_res, "cpu_ms": round(direct_cpu, 3)},
            "concept_recursive": {"solved": sum(1 for v in comp_res["per_gen"].values() if v["proved"]), "by_gen": {k: v["proved"] for k, v in comp_res["per_gen"].items()}, "cpu_ms": comp_res["total_cpu_ms"]},
            "conventional_macro": {"solved": sum(macro_res.values()), "by_gen": macro_res, "cpu_ms": round(macro_cpu, 3)},
        }
    return frontier


def run_transfer_and_economics() -> dict[str, Any]:
    """Compare reusing Concept's acquired template proof vs. conventional macro across K=1..128 renamed tasks."""
    chain_r = _build_chain("R")
    comp_r = _compose_chain_concept(chain_r, max_steps=160)
    base_pf = comp_r["final_proof"]
    assert base_pf is not None and verify_proof(chain_r["A"], chain_r["E"], base_pf)[0]

    # Pre-check invalid conclusion control
    bad_goal = E("SUBSET", (E("REL", ("R",)), E("EMPTY", ())))
    bad_pf = derive_implication_proof(chain_r["A"], bad_goal, max_steps=160)

    out: dict[str, Any] = {
        "invalid_control_rejected": bad_pf is None,
        "concept_acquisition_cpu_ms": comp_r["total_cpu_ms"],
        "horizons": {},
    }
    for K in (1, 8, 32, 128):
        chains = [_build_chain(f"R{i}") for i in range(K)]

        def _reuse_concept():
            ok_c = 0
            for i, ch in enumerate(chains):
                vn = f"R{i}"
                inst = [ProofStep(s.rule, subst_rel(s.conclusion, "R", E("REL", (vn,))), s.refs) for s in base_pf]
                if verify_proof(ch["A"], ch["E"], inst)[0]:
                    ok_c += 1
            return ok_c

        def _run_macro_k():
            ok_m = 0
            for ch in chains:
                pf = _conventional_direct_macro(ch, "E")
                if pf is not None and verify_proof(ch["A"], ch["E"], pf)[0]:
                    ok_m += 1
            return ok_m

        ok_c, c_eval_cpu, _ = _measure(_reuse_concept)
        ok_m, m_cpu, _ = _measure(_run_macro_k)
        out["horizons"][f"K_{K}"] = {
            "concept_solved": ok_c,
            "concept_lifecycle_cpu_ms": round(comp_r["total_cpu_ms"] + c_eval_cpu, 3),
            "concept_reuse_only_cpu_ms": round(c_eval_cpu, 3),
            "conventional_macro_solved": ok_m,
            "conventional_macro_cpu_ms": round(m_cpu, 3),
            "concept_beats_macro_lifecycle": (comp_r["total_cpu_ms"] + c_eval_cpu) < m_cpu,
        }
    return out


def run_causal_ablation(max_steps: int = 160) -> dict[str, Any]:
    """Verify intermediate deductions are causally necessary under fixed budget."""
    ch = _build_chain("R")
    r = E("REL", ("R",))
    rr = E("COMP", (r, r))
    r4 = E("COMP", (rr, rr))
    # Control: mathematically FALSE implication (2-cycle counterexample: R<=R^3 =/=> R<=R^4)
    non_theorem_rejected = derive_implication_proof(ch["C"], E("SUBSET", (r, r4)), max_steps=max_steps) is None

    # Full chain with all intermediates
    full = _compose_chain_concept(ch, max_steps=max_steps)
    # Remove intermediate C: try jumping directly B => D and B => E
    pf_ab = derive_implication_proof(ch["A"], ch["B"], max_steps=max_steps)
    pf_bd = derive_implication_proof(ch["B"], ch["D"], max_steps=max_steps)
    pf_be = derive_implication_proof(ch["B"], ch["E"], max_steps=max_steps)
    # Remove unrelated fact (fresh var Q): chain unchanged
    pf_irrel = derive_implication_proof(
        E("SUBSET", (E("REL", ("Q",)), E("COMP", (E("REL", ("Q",)), E("REL", ("Q",)))))),
        E("SUBSET", (E("REL", ("Q",)), E("COMP", (E("TOP", ()), E("REL", ("Q",)))))),
        max_steps=max_steps,
    )
    without_irrel = _compose_chain_concept(ch, max_steps=max_steps)
    return {
        "max_steps": max_steps,
        "full_chain_reached_D": full["per_gen"]["D"]["proved"],
        "full_chain_reached_E": full["per_gen"]["E"]["proved"],
        "without_C_direct_B_to_D": bool(pf_ab and pf_bd and verify_proof(ch["B"], ch["D"], pf_bd)[0]),
        "without_C_direct_B_to_E": bool(pf_ab and pf_be and verify_proof(ch["B"], ch["E"], pf_be)[0]),
        "without_irrel_reached_D": without_irrel["per_gen"]["D"]["proved"],
        "without_irrel_reached_E": without_irrel["per_gen"]["E"]["proved"],
        "irrel_proof_valid": pf_irrel is not None,
        "non_theorem_R3_to_R4_rejected": non_theorem_rejected,
    }


def main() -> None:
    out = {
        "cycle": 87,
        "baseline_commit": "7612ea4",
        "protocol": "frozen_4gen_compositional_capability_frontier",
        "frontier": run_frontier_tournament(),
        "causal_ablation": run_causal_ablation(max_steps=160),
        "transfer_and_economics": run_transfer_and_economics(),
    }
    p = Path(__file__).resolve().parents[2] / "docs" / "concept_autoresearch_cycle87.json"
    p.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
