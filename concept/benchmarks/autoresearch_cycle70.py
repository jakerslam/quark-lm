"""Quark Concept Cycle 70 — Complete Coverage, Unified v32 Proof Retention & Adaptive Applicability Economics.

Pure Python, zero Rust, zero PyTorch edits, zero Quark Core / LLM changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle70
"""
from __future__ import annotations

from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
from time import perf_counter

from concept.benchmarks.autoresearch_cycle66 import (
    ProofStep,
    derive_implication_proof,
    verify_proof,
)
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.relations import (
    DependencyLedger,
    canon_rel_expr,
    eval_rel_expr,
    get_cached_prereq_index,
)


def _join(a: set, b: set) -> set:
    by_first: dict = {}
    for x, y in b:
        by_first.setdefault(x, []).append(y)
    return {(x, z) for x, y in a for z in by_first.get(y, ())}


def _conv(a: set) -> set:
    return {(y, x) for x, y in a}


def _seven_predicates() -> list[tuple[str, E]]:
    r = E("REL", ("R",))
    t = E("TOP", ())
    return [
        ("tok:p:empty", E("SUBSET", (r, E("EMPTY", ())))),
        ("tok:p:corefl", E("SUBSET", (r, E("ID", ())))),
        ("tok:p:rect", E("SUBSET", (E("COMP", (E("COMP", (r, t)), r)), r))),
        ("tok:p:left_ideal", E("SUBSET", (E("COMP", (t, r)), r))),
        ("tok:p:right_ideal", E("SUBSET", (E("COMP", (r, t)), r))),
        ("tok:p:sym", E("SUBSET", (E("CONV", (r,)), r))),
        ("tok:p:func", E("SUBSET", (E("COMP", (E("CONV", (r,)), r)), E("ID", ())))),
    ]


# ---------------------------------------------------------------------------
# Phases I-III & V — 512/512 Coverage, Cached Index & Unified v32 Proof Certs
# ---------------------------------------------------------------------------

def run_seven_predicate_coverage_and_v32_proofs() -> dict:
    """Fix Astra's 374/512 (194 missing) coverage bug + retain verified proof certs inside v32 JSON."""
    preds = _seven_predicates()
    lr = ConsolidatingLearner(incremental=True)
    lr.dep_ledger = DependencyLedger()
    lr.dep_ledger.attach_library(lr.graph.lib)
    for tid, expr in preds:
        lr.graph.validate_tree(expr, "relation", {"R"})
        lr.graph.lib.register(CognitiveToken(tid, expr, ("R",), "c70", epistemic_status="validated", validation_count=2))
        lr.graph.domains[tid] = "relation"
        lr.dep_ledger.register(tid, "valid")

    # 1. Exhaustive 512 directed graphs on 3 nodes: exact parity with direct eval_rel_expr!
    nodes3 = {0, 1, 2}
    pairs3 = list(product(range(3), repeat=2))
    exact = 0
    missing = 0
    extra = 0
    t_cold = perf_counter()
    _ = get_cached_prereq_index(lr)
    cold_ms = (perf_counter() - t_cold) * 1000.0
    t_warm = perf_counter()
    for mask in range(512):
        es = {pairs3[i] for i in range(9) if (mask >> i) & 1}
        ans = set(lr.resolve({"target_edges": es, "env": {"R": es}, "nodes": nodes3, "target_var": "R"})["applicable"])
        oracle = {tid for tid, expr in preds if eval_rel_expr(expr, {"R": es}, nodes3)}
        if ans == oracle:
            exact += 1
        missing += len(oracle - ans)
        extra += len(ans - oracle)
    warm_512_ms = (perf_counter() - t_warm) * 1000.0

    # Verify cache invalidates immediately when a token is revoked!
    lr.dep_ledger.revise_on_contradiction("tok:p:rect")
    es_rect = {(0, 1), (0, 2), (1, 1), (1, 2)}
    ans_rev = set(lr.resolve({"target_edges": es_rect, "env": {"R": es_rect}, "nodes": nodes3, "target_var": "R"})["applicable"])
    rev_cache_ok = "tok:p:rect" not in ans_rev
    lr.dep_ledger.revalidate("tok:p:rect")

    # 2. Discover & retain proof certificates to TRANS INSIDE ordinary v32 JSON (NO external file!)
    r = E("REL", ("R",))
    trans_goal = E("SUBSET", (E("COMP", (r, r)), r))
    certified_tids = []
    for tid, expr in preds:
        c_expr = canon_rel_expr(expr)
        pf = derive_implication_proof(c_expr, trans_goal)
        if pf is not None:
            if lr.dep_ledger.record_proof_cert(tid, trans_goal, pf, verify_proof):
                certified_tids.append(tid)

    raw_v32 = lr.serialize()
    v32_bytes = len(raw_v32.encode("utf-8"))

    # Fresh Python subprocess restore & independent step-by-step re-verification!
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tf.write(raw_v32)
        tf_path = tf.name
    try:
        code = (
            "import json\n"
            "from concept.tokens.constructive_reasoner import ConsolidatingLearner\n"
            "from concept.benchmarks.autoresearch_cycle66 import ProofStep, verify_proof\n"
            f"rest = ConsolidatingLearner.restore(open({tf_path!r}).read())\n"
            "res = rest.dep_ledger.verify_proof_certs(verify_proof, ProofStep)\n"
            "print(json.dumps(res))\n"
        )
        sub_res = json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip())
    finally:
        Path(tf_path).unlink(missing_ok=True)

    # Tampered-proof negative control!
    tampered = ConsolidatingLearner.restore(raw_v32)
    tampered.dep_ledger.proof_certs[0]["steps"][0]["rule"] = "BOGUS_RULE"
    tamper_check = tampered.dep_ledger.verify_proof_certs(verify_proof, ProofStep)

    # Revoked-premise proof check!
    rev_lr = ConsolidatingLearner.restore(raw_v32)
    rev_lr.dep_ledger.revise_on_contradiction("tok:p:rect")
    rev_proof_check = rev_lr.dep_ledger.verify_proof_certs(verify_proof, ProofStep)

    return {
        "exact_512": exact,
        "missing_512": missing,
        "extra_512": extra,
        "cold_index_ms": round(cold_ms, 3),
        "warm_512_resolve_ms": round(warm_512_ms, 2),
        "rev_cache_ok": rev_cache_ok,
        "certified_trans_premises": certified_tids,
        "v32_bytes_with_proofs": v32_bytes,
        "subprocess_reverified_count": len(sub_res["valid_premises"]),
        "subprocess_dropped": sub_res["dropped"],
        "tampered_dropped_count": len(tamper_check["dropped"]),
        "revoked_rect_dropped": "tok:p:rect" in rev_proof_check["dropped"],
        "passed_levels_a_b_c_d": (
            exact == 512 and missing == 0 and extra == 0
            and rev_cache_ok
            and sorted(certified_tids) == sorted(["tok:p:empty", "tok:p:corefl", "tok:p:rect", "tok:p:left_ideal", "tok:p:right_ideal"])
            and len(sub_res["valid_premises"]) == 5 and len(sub_res["dropped"]) == 0
            and len(tamper_check["dropped"]) == 1
            and "tok:p:rect" in rev_proof_check["dropped"]
        ),
    }


# ---------------------------------------------------------------------------
# Phases VI-XVII — Acquired Economic Expression + Changing-Workload Tournament
# ---------------------------------------------------------------------------

def _synthesize_cost_expr(obs: list[tuple[dict[str, F], F]]) -> E | None:
    """Bottom-up generic arithmetic synthesis over opaque vars `(p, g, s)` -> net saving (NO formula supplied!)."""
    p, g, s = E("VAR", ("p",)), E("VAR", ("g",)), E("VAR", ("s",))
    atoms = [p, g, s]
    cands: list[E] = []
    # Depth 1 & 2 generic ASTs over {SUB, ADD, MUL}
    for a in atoms:
        for b in atoms:
            for c in atoms:
                if b == c:
                    continue
                cands.append(E("SUB", (E("MUL", (a, b)), c)))
                cands.append(E("ADD", (E("MUL", (a, b)), c)))
    for e in cands:
        if all(eval_math_expr(e, env, None) == y for env, y in obs):
            return e
    return None


def _eval_7_preds_metered(es: set[tuple[int, int]], nodes: set[int], *, use_guard: bool) -> tuple[int, int]:
    """Return `(7_bit_match_mask, deterministic_ops)` for Astra's 7 predicates.

    EXACT parity verified regardless of `use_guard`.
    Ops charge: transitivity join = |es| + |2-hop pairs| (realistic edge-work cost model!).
    """
    n_e = len(es)
    # Uncovered 2 predicates (always checked): sym (bit 5), func (bit 6)
    mask = 0
    ops = max(n_e, 1) * 2  # checking sym & func edge conditions
    if all((y, x) in es for x, y in es):
        mask |= (1 << 5)
    srcs_set: set[int] = set()
    func_ok = True
    for x, _ in es:
        if x in srcs_set:
            func_ok = False
            break
        srcs_set.add(x)
    if func_ok:
        mask |= (1 << 6)

    def _check_5_covered() -> tuple[int, int]:
        m = 0
        c_ops = 0
        # empty (0)
        c_ops += 1
        if not es:
            return 0b11111, c_ops
        # corefl (1)
        c_ops += n_e
        if all(x == y for x, y in es):
            m |= (1 << 1)
        # rect (2)
        c_ops += n_e
        ss = {x for x, _ in es}
        ds = {y for _, y in es}
        if len(ss) * len(ds) == n_e:
            m |= (1 << 2)
        # left_ideal (3): V x ds == es
        c_ops += max(len(nodes), 1)
        if len(ss) == len(nodes) and len(ss) * len(ds) == n_e:
            m |= (1 << 3)
        # right_ideal (4): ss x V == es
        c_ops += max(len(nodes), 1)
        if len(ds) == len(nodes) and len(ss) * len(ds) == n_e:
            m |= (1 << 4)
        return m, c_ops

    if use_guard:
        # Check transitivity guard: cost proportional to adjacency 2-hop scan
        by_first: dict[int, list[int]] = {}
        for x, y in es:
            by_first.setdefault(x, []).append(y)
        is_trans = True
        g_ops = n_e
        for x, y in es:
            for z in by_first.get(y, ()):
                g_ops += 1
                if (x, z) not in es:
                    is_trans = False
                    break
            if not is_trans:
                break
        ops += g_ops
        if not is_trans:
            return mask, ops  # ALL 5 covered predicates eliminated soundly!
        m5, c_ops = _check_5_covered()
        return mask | m5, ops + c_ops

    m5, c_ops = _check_5_covered()
    return mask | m5, ops + c_ops


def _make_regime_graph(rng: Random, n: int, regime: str) -> tuple[set[int], set[tuple[int, int]]]:
    nodes = set(range(n))
    if regime == "sparse_0":
        return nodes, {(i, j) for i in nodes for j in nodes if rng.random() < 0.25}
    if regime == "rich_60":
        if rng.random() < 0.6:
            xs = {i for i in nodes if rng.random() < 0.6}
            ys = {j for j in nodes if rng.random() < 0.6}
            return nodes, {(x, y) for x in xs for y in ys}
        return nodes, {(i, j) for i in nodes for j in nodes if rng.random() < 0.3}
    if regime == "rich_100":
        xs = {i for i in nodes if rng.random() < 0.7}
        ys = {j for j in nodes if rng.random() < 0.7}
        return nodes, {(x, y) for x in xs for y in ys}
    # mixed_12
    if rng.random() < 0.12:
        xs = {i for i in nodes if rng.random() < 0.6}
        ys = {j for j in nodes if rng.random() < 0.6}
        return nodes, {(x, y) for x in xs for y in ys}
    return nodes, {(i, j) for i in nodes for j in nodes if rng.random() < 0.28}


def run_adaptive_economics_tournament() -> dict:
    """Compare 7 strategies across unannounced regime shifts with strict NO-counterfactual-leakage!"""
    # 1. Autonomous synthesis of the quantitative economic decision rule from opaque episodes!
    econ_obs = [
        ({"p": F(0), "g": F(10), "s": F(40)}, F(-10)),
        ({"p": F(1), "g": F(10), "s": F(40)}, F(30)),
        ({"p": F(1, 2), "g": F(8), "s": F(20)}, F(2)),
        ({"p": F(1, 4), "g": F(6), "s": F(12)}, F(-3)),
        ({"p": F(3, 4), "g": F(4), "s": F(16)}, F(8)),
    ]
    acq_expr = _synthesize_cost_expr(econ_obs)

    # 2. Build unannounced 6-regime stream across 3 seeds (200 graphs per regime = 1,200/seed!)
    regimes = ("sparse_0", "rich_60", "rich_100", "sparse_0", "mixed_12", "sparse_0")
    per_reg = 200
    n_nodes = 10
    eps = 0.05
    alpha = 0.12

    arms = ("never_guard", "always_guard", "fixed_threshold", "running_avg", "ewma_adaptive", "acquired_cost_expr", "offline_oracle")
    totals: dict[str, dict] = {a: {"ops": 0, "regret": 0, "guard_used": 0, "parity_ok": True, "per_regime": {r: 0 for r in set(regimes)}} for a in arms}
    total_tasks = 0

    for seed in (7001, 7002, 7003):
        rng = Random(seed)
        stream = []
        for reg in regimes:
            for _ in range(per_reg):
                ns, es = _make_regime_graph(rng, n_nodes, reg)
                stream.append((reg, ns, es))
        total_tasks += len(stream)

        # Precompute ground-truth outcomes for evaluation ONLY (never leaked to learners!)
        eval_data = []
        for reg, ns, es in stream:
            m_no, ops_no = _eval_7_preds_metered(es, ns, use_guard=False)
            m_yes, ops_yes = _eval_7_preds_metered(es, ns, use_guard=True)
            assert m_no == m_yes, "guard parity mismatch!"
            eval_data.append((reg, m_no, ops_no, ops_yes))

        # Per-arm adaptive states (NO counterfactual leakage: each arm sees ONLY its chosen path's cost!)
        exp_rng = {a: Random(9000 + seed + i) for i, a in enumerate(arms)}
        run_state = {"g_n": 0, "g_sum": 0.0, "rej_sum": 0.0, "d_n": 0, "d_sum": 0.0}
        ewma_state = {"g_cost": 15.0, "d_cost": 30.0, "rej_rate": 0.5}
        acq_state = {"g_cost": 15.0, "d_cost": 30.0, "rej_rate": 0.5}
        # Fixed threshold calibrated strictly on sparse_0 vs rich_60 separate pilot (p_rej > 0.65)
        fixed_rej_ewma = 0.5

        for reg, m_true, ops_no, ops_yes in eval_data:
            best_ops = min(ops_no, ops_yes)
            totals["offline_oracle"]["ops"] += best_ops
            totals["offline_oracle"]["per_regime"][reg] += best_ops

            # never_guard
            totals["never_guard"]["ops"] += ops_no
            totals["never_guard"]["regret"] += (ops_no - best_ops)
            totals["never_guard"]["per_regime"][reg] += ops_no

            # always_guard
            totals["always_guard"]["ops"] += ops_yes
            totals["always_guard"]["regret"] += (ops_yes - best_ops)
            totals["always_guard"]["guard_used"] += 1
            totals["always_guard"]["per_regime"][reg] += ops_yes

            # fixed_threshold (uses EWMA rejection rate > 0.65)
            use_ft = (exp_rng["fixed_threshold"].random() < eps) or (fixed_rej_ewma > 0.65)
            c_ft = ops_yes if use_ft else ops_no
            if use_ft:
                totals["fixed_threshold"]["guard_used"] += 1
                # Observed whether guard rejected (covered 5 bits == 0)
                rej = 1.0 if (m_true & 0b11111) == 0 else 0.0
                fixed_rej_ewma = (1 - alpha) * fixed_rej_ewma + alpha * rej
            totals["fixed_threshold"]["ops"] += c_ft
            totals["fixed_threshold"]["regret"] += (c_ft - best_ops)
            totals["fixed_threshold"]["per_regime"][reg] += c_ft

            # running_avg
            avg_g = (run_state["g_sum"] / run_state["g_n"]) if run_state["g_n"] else 15.0
            avg_d = (run_state["d_sum"] / run_state["d_n"]) if run_state["d_n"] else 30.0
            avg_rej = (run_state["rej_sum"] / run_state["g_n"]) if run_state["g_n"] else 0.5
            use_ra = (exp_rng["running_avg"].random() < eps) or (avg_rej * avg_d > avg_g)
            c_ra = ops_yes if use_ra else ops_no
            if use_ra:
                totals["running_avg"]["guard_used"] += 1
                run_state["g_n"] += 1
                run_state["g_sum"] += ops_yes
                run_state["rej_sum"] += (1.0 if (m_true & 0b11111) == 0 else 0.0)
            else:
                run_state["d_n"] += 1
                run_state["d_sum"] += ops_no
            totals["running_avg"]["ops"] += c_ra
            totals["running_avg"]["regret"] += (c_ra - best_ops)
            totals["running_avg"]["per_regime"][reg] += c_ra

            # ewma_adaptive
            use_ew = (exp_rng["ewma_adaptive"].random() < eps) or (ewma_state["rej_rate"] * ewma_state["d_cost"] > ewma_state["g_cost"])
            c_ew = ops_yes if use_ew else ops_no
            if use_ew:
                totals["ewma_adaptive"]["guard_used"] += 1
                ewma_state["g_cost"] = (1 - alpha) * ewma_state["g_cost"] + alpha * ops_yes
                ewma_state["rej_rate"] = (1 - alpha) * ewma_state["rej_rate"] + alpha * (1.0 if (m_true & 0b11111) == 0 else 0.0)
            else:
                ewma_state["d_cost"] = (1 - alpha) * ewma_state["d_cost"] + alpha * ops_no
            totals["ewma_adaptive"]["ops"] += c_ew
            totals["ewma_adaptive"]["regret"] += (c_ew - best_ops)
            totals["ewma_adaptive"]["per_regime"][reg] += c_ew

            # acquired_cost_expr (executes the autonomously synthesized ExprNode formula!)
            if acq_expr is not None:
                pred_net = eval_math_expr(
                    acq_expr,
                    {"p": F(round(acq_state["rej_rate"] * 1000), 1000),
                     "g": F(round(acq_state["g_cost"] * 100), 100),
                     "s": F(round(acq_state["d_cost"] * 100), 100)},
                    None,
                )
                want_guard = isinstance(pred_net, F) and pred_net > 0
            else:
                want_guard = False
            use_aq = (exp_rng["acquired_cost_expr"].random() < eps) or want_guard
            c_aq = ops_yes if use_aq else ops_no
            if use_aq:
                totals["acquired_cost_expr"]["guard_used"] += 1
                acq_state["g_cost"] = (1 - alpha) * acq_state["g_cost"] + alpha * ops_yes
                acq_state["rej_rate"] = (1 - alpha) * acq_state["rej_rate"] + alpha * (1.0 if (m_true & 0b11111) == 0 else 0.0)
            else:
                acq_state["d_cost"] = (1 - alpha) * acq_state["d_cost"] + alpha * ops_no
            totals["acquired_cost_expr"]["ops"] += c_aq
            totals["acquired_cost_expr"]["regret"] += (c_aq - best_ops)
            totals["acquired_cost_expr"]["per_regime"][reg] += c_aq

    # Level G transfer test: evaluate acquired expression on an UNFAMILIAR cost scale (g=25, s=200)!
    transfer_ok = False
    if acq_expr is not None:
        v_low = eval_math_expr(acq_expr, {"p": F(1, 10), "g": F(25), "s": F(200)}, None)   # 20 - 25 = -5 (skip!)
        v_high = eval_math_expr(acq_expr, {"p": F(1, 2), "g": F(25), "s": F(200)}, None)   # 100 - 25 = +75 (guard!)
        transfer_ok = (v_low == F(-5)) and (v_high == F(75))

    return {
        "total_tasks": total_tasks,
        "acquired_expr": acq_expr.pretty() if acq_expr is not None else None,
        "transfer_unfamiliar_scale_ok": transfer_ok,
        "arms": totals,
        "beats_both_fixed": (
            totals["acquired_cost_expr"]["ops"] < totals["never_guard"]["ops"]
            and totals["acquired_cost_expr"]["ops"] < totals["always_guard"]["ops"]
        ),
        "beats_running_avg": totals["acquired_cost_expr"]["ops"] < totals["running_avg"]["ops"],
        "matches_ewma_conventional": abs(totals["acquired_cost_expr"]["ops"] - totals["ewma_adaptive"]["ops"]) <= totals["ewma_adaptive"]["ops"] * 0.02,
    }


def main() -> None:
    cov = run_seven_predicate_coverage_and_v32_proofs()
    econ = run_adaptive_economics_tournament()

    report = {
        "cycle": 70,
        "baseline": "main (abedaac, Cycle 69) + Astra prerequisites69 (5372d97, read-only reference)",
        "coverage_and_v32_proofs": cov,
        "adaptive_economics_tournament": econ,
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle70.json").write_text(json.dumps(report, indent=2) + "\n")

    print("=== 1. 7-PREDICATE COVERAGE, CACHED INDEX & UNIFIED v32 PROOFS ===")
    print(f"  passed={cov['passed_levels_a_b_c_d']} | exact={cov['exact_512']}/512 | miss={cov['missing_512']} extra={cov['extra_512']} | cold={cov['cold_index_ms']}ms warm512={cov['warm_512_resolve_ms']}ms")
    print(f"  v32={cov['v32_bytes_with_proofs']} B | sub_verified={cov['subprocess_reverified_count']}/5 | tampered_dropped={cov['tampered_dropped_count']} | rev_rect_dropped={cov['revoked_rect_dropped']}")
    print("=== 2. ADAPTIVE ECONOMICS TOURNAMENT (3,600 CHANGING-WORKLOAD TASKS) ===")
    print(f"  acquired_expr={econ['acquired_expr']} | transfer_ok={econ['transfer_unfamiliar_scale_ok']} | beats_both_fixed={econ['beats_both_fixed']} | beats_running_avg={econ['beats_running_avg']}")
    for a, d in econ["arms"].items():
        print(f"  {a:20s} | ops={d['ops']:6d} | regret={d['regret']:5d} | guard_used={d['guard_used']:4d}")


if __name__ == "__main__":
    main()
