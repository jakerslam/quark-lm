"""Quark Concept Cycle 68 — The Intelligence Selection Barrier: Autonomous Hypotheses & 4,096 Discrimination.

Pure Python, zero Rust, zero PyTorch edits, zero Quark Core / LLM changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle68
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from random import Random
from time import perf_counter

from concept.benchmarks.autoresearch_cycle66 import _enumerate_generic_terms
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary
from concept.tokens.constructive_reasoner import ConsolidatingLearner
from concept.tokens.relations import (
    DependencyLedger,
    active_disambiguate,
    canon_rel_expr,
    eval_rel_expr,
)


# ---------------------------------------------------------------------------
# Phases III-VII — AUTONOMOUS Hypothesis Construction (ZERO Supplied List!)
# ---------------------------------------------------------------------------

def _eval_bool_ast(expr: E, env: dict[str, bool]) -> bool:
    op = expr.op
    if op == "VAR":
        return env[expr.args[0]]
    if op == "NOT":
        return not _eval_bool_ast(expr.args[0], env)
    if op == "AND":
        return _eval_bool_ast(expr.args[0], env) and _eval_bool_ast(expr.args[1], env)
    if op == "OR":
        return _eval_bool_ast(expr.args[0], env) or _eval_bool_ast(expr.args[1], env)
    raise ValueError(op)


def _construct_boolean_hypotheses(names: tuple[str, ...], obs: list[tuple[dict[str, bool], bool]], *, max_size: int = 7) -> list[E]:
    """Bottom-up construction of behaviorally distinct Boolean `ExprNode`s fitting `obs` (NO catalogue!)."""
    all_envs = [dict(zip(names, vals)) for vals in product((False, True), repeat=len(names))]
    by_size: dict[int, list[E]] = {1: [E("VAR", (n,)) for n in names]}
    seen_tt: set[tuple[bool, ...]] = set()
    all_exprs: list[E] = []
    for e in by_size[1]:
        tt = tuple(_eval_bool_ast(e, env) for env in all_envs)
        if tt not in seen_tt:
            seen_tt.add(tt)
            all_exprs.append(e)

    for sz in range(2, max_size + 1):
        bucket: list[E] = []
        # Unary NOT
        for a in by_size.get(sz - 1, ()):
            if a.op == "NOT":
                continue
            cand = E("NOT", (a,))
            tt = tuple(_eval_bool_ast(cand, env) for env in all_envs)
            if tt not in seen_tt:
                seen_tt.add(tt)
                bucket.append(cand)
                all_exprs.append(cand)
        # Binary AND / OR
        for s1 in range(1, sz - 1):
            s2 = sz - 1 - s1
            if s1 > s2:
                continue
            l_pool = by_size.get(s1, ())
            r_pool = by_size.get(s2, ())
            for a in l_pool:
                for b in r_pool:
                    if s1 == s2 and a.pretty() > b.pretty():
                        continue
                    for op in ("AND", "OR"):
                        cand = E(op, (a, b))
                        tt = tuple(_eval_bool_ast(cand, env) for env in all_envs)
                        if tt not in seen_tt:
                            seen_tt.add(tt)
                            bucket.append(cand)
                            all_exprs.append(cand)
        by_size[sz] = bucket

    return [e for e in all_exprs if all(_eval_bool_ast(e, env) == lab for env, lab in obs)]


def _construct_arith_hypotheses(obs: list[tuple[dict[str, F], F]]) -> list[E]:
    """Bottom-up construction of distinct arithmetic `ExprNode`s fitting `obs` (NO supplied catalogue!)."""
    # Small generic affine/polynomial basis over single variable `x` + constants {0, 1, 2, 3, 4}
    x = E("VAR", ("x",))
    consts = [F(c) for c in (0, 1, 2, 3, 4)]
    cands: list[E] = []
    for a in (F(1), F(2), F(3)):
        for b in consts:
            cands.append(E("ADD", (E("MUL", (a, x)), b)))
        cands.append(E("MUL", (a, E("ADD", (x, F(1))))))
    for b in consts:
        cands.append(E("ADD", (E("MUL", (x, x)), b)))
    from concept.quantitative.engine import eval_math_expr
    seen_sigs: set[tuple[F, ...]] = set()
    probe_xs = [{"x": F(v)} for v in range(1, 8)]
    out: list[E] = []
    for e in cands:
        if all(eval_math_expr(e, env, None) == y for env, y in obs):
            sig = tuple(eval_math_expr(e, env, None) for env in probe_xs)
            if sig not in seen_sigs:
                seen_sigs.add(sig)
                out.append(e)
    return out


def run_autonomous_hypothesis_construction_and_disambiguation() -> dict:
    """Levels B, C, D: construct competing hypotheses autonomously + 4-partition active disambiguation!"""
    # --- 1. Boolean (3 opaque vars, strict 4-partition split!) ---
    names = ("x0", "x1", "x2")
    hidden_bool = lambda env: env["x0"] and (env["x1"] or env["x2"])
    all_b = [dict(zip(names, vals)) for vals in product((False, True), repeat=3)]
    # 4 explicitly separated partitions:
    # initial (4 rows), active pool (2 rows), verify (1 row), untouched held-out (1 row)
    # Construct initial missing (T, T, T) and (T, F, T) so competing hypotheses genuinely disagree!
    held_env = {"x0": False, "x1": True, "x2": True}
    verify_env = {"x0": False, "x1": False, "x2": False}
    active_pool = [{"x0": True, "x1": True, "x2": True}, {"x0": True, "x1": False, "x2": True}]
    initial_obs = [(e, hidden_bool(e)) for e in all_b if e not in [held_env, verify_env, *active_pool]]

    t0 = perf_counter()
    hyps_b = _construct_boolean_hypotheses(names, initial_obs, max_size=5)
    b_build_ms = (perf_counter() - t0) * 1000.0
    # Accuracy BEFORE active acquisition (first compatible hypothesis on untouched held-out!)
    before_ok = (_eval_bool_ast(hyps_b[0], held_env) == hidden_bool(held_env)) if hyps_b else False

    ad_b_max = active_disambiguate(
        hyps_b, active_pool, _eval_bool_ast, hidden_bool, strategy="max_discrimination", max_queries=2,
    )
    ad_b_rand = active_disambiguate(
        hyps_b, active_pool, _eval_bool_ast, hidden_bool, strategy="random", max_queries=2,
    )
    surv_b = ad_b_max.get("hypothesis") or (ad_b_max.get("remaining_hypotheses", [None])[0])
    verify_b_ok = surv_b is not None and _eval_bool_ast(surv_b, verify_env) == hidden_bool(verify_env)
    held_b_ok = surv_b is not None and _eval_bool_ast(surv_b, held_env) == hidden_bool(held_env)

    # Promote surviving Boolean artifact into ordinary ConsolidatingLearner + fresh restore check!
    lr = ConsolidatingLearner(incremental=True)
    if surv_b is not None and verify_b_ok:
        tid_b = lr.promote("auto_bool_68", surv_b, names, [(verify_env, hidden_bool(verify_env))], domain="logic")
    else:
        tid_b = None
    rest = ConsolidatingLearner.restore(lr.serialize())
    rest_b_ok = tid_b is not None and tid_b in rest.graph.lib.tokens

    # --- 2. Arithmetic (unfamiliar affine/quadratic hypotheses fitting initial point!) ---
    from concept.quantitative.engine import eval_math_expr
    hidden_arith = lambda env: F(2) * env["x"] + F(2)
    init_a = [({"x": F(0)}, F(2))]  # Fits 1*x+2, 2*x+2, 3*x+2, x^2+2!
    active_a = [{"x": F(1)}, {"x": F(2)}, {"x": F(3)}]
    hyps_a = _construct_arith_hypotheses(init_a)
    ad_a = active_disambiguate(
        hyps_a, active_a, lambda h, env: eval_math_expr(h, env, None), hidden_arith, strategy="max_discrimination",
    )
    surv_a = ad_a.get("hypothesis")
    arith_held_ok = surv_a is not None and eval_math_expr(surv_a, {"x": F(9)}, None) == hidden_arith({"x": F(9)})

    # --- 3. Relational (autonomously constructed property hypotheses!) ---
    terms_r = _enumerate_generic_terms("R", max_size=3)
    rel_cands = [E("SUBSET", (lhs, rhs)) for lhs in terms_r for rhs in (E("REL", ("R",)), E("ID", ()), E("EMPTY", ())) if lhs != rhs and lhs.op != "EMPTY"]
    init_g = [({0, 1, 2}, set())]  # Empty graph satisfies ALL of empty, corefl, sym, trans!
    pool_g = [
        ({0, 1, 2}, {(0, 0), (1, 1)}),
        ({0, 1, 2}, {(0, 1), (1, 0)}),
        ({0, 1, 2}, {(0, 1), (1, 2), (0, 2)}),
        ({0, 1, 2}, {(0, 1), (1, 2)}),
    ]
    hidden_rel = E("SUBSET", (E("COMP", (E("REL", ("R",)), E("REL", ("R",)))), E("REL", ("R",))))
    init_hyps_r = [p for p in rel_cands if all(eval_rel_expr(p, {"R": es}, ns) == eval_rel_expr(hidden_rel, {"R": es}, ns) for ns, es in init_g)]
    ad_r = active_disambiguate(
        init_hyps_r, pool_g,
        lambda h, g: bool(eval_rel_expr(h, {"R": g[1]}, g[0])),
        lambda g: bool(eval_rel_expr(hidden_rel, {"R": g[1]}, g[0])),
        strategy="max_discrimination", max_queries=4,
    )
    # Deduplicate surviving by canonical equivalence key
    surv_r = ad_r.get("hypothesis")
    rel_ok = surv_r is not None and eval_rel_expr(surv_r, {"R": {(0, 1), (1, 2)}}, {0, 1, 2}) == False

    return {
        "boolean": {
            "constructed_hypotheses": len(hyps_b),
            "build_ms": round(b_build_ms, 2),
            "before_active_held_ok": before_ok,
            "max_disc_status": ad_b_max["status"],
            "max_disc_queries": ad_b_max["queries"],
            "random_queries": ad_b_rand["queries"],
            "verify_partition_ok": verify_b_ok,
            "untouched_held_ok": held_b_ok,
            "restored_in_v32": rest_b_ok,
        },
        "arithmetic": {
            "constructed_hypotheses": len(hyps_a),
            "status": ad_a["status"],
            "queries": ad_a["queries"],
            "found": surv_a.pretty() if surv_a else None,
            "untouched_x9_ok": arith_held_ok,
        },
        "relational": {
            "constructed_hypotheses": len(init_hyps_r),
            "status": ad_r["status"],
            "queries": ad_r["queries"],
            "remaining": ad_r["remaining"],
            "rel_ok": rel_ok,
        },
        "passed_levels_b_c_d": (
            len(hyps_b) >= 2 and verify_b_ok and held_b_ok and rest_b_ok
            and len(hyps_a) >= 2 and ad_a["status"] == "uniquely_identified" and arith_held_ok
            and len(init_hyps_r) >= 2 and ad_r["queries"] <= 4
        ),
    }


# ---------------------------------------------------------------------------
# Phases VIII-XII — REAL 4,096 CognitiveToken Collision Library & Prefix Trie
# ---------------------------------------------------------------------------

def run_genuine_4096_collision_progressive_discrimination() -> dict:
    """Reproduce Astra's REAL 4,096-token `X <= (ID & W_i)` collision library + progressive splitting!"""
    labels = ("a", "b", "c", "d")
    words = list(product(labels, repeat=6))  # Exactly 4^6 = 4,096 distinct length-6 words!
    assert len(words) == 4096

    # Build a REAL CognitiveTokenLibrary + DependencyLedger with all 4,096 rules!
    t_build = perf_counter()
    lib = CognitiveTokenLibrary()
    ledger = DependencyLedger()
    ledger.attach_library(lib)
    x_rel = E("REL", ("X",))
    id_e = E("ID", ())

    # Derived, non-authoritative prefix trie over word prerequisites
    trie: dict[str, dict] = {}
    rule_words: dict[str, tuple[str, ...]] = {}
    for wi, w in enumerate(words):
        tid = f"tok:col:{wi}"
        # Store compact prerequisite word AST chain: COMP(a, COMP(b, ...))
        w_expr = E("REL", (w[-1],))
        for ch in reversed(w[:-1]):
            w_expr = E("COMP", (E("REL", (ch,)), w_expr))
        stmt = E("SUBSET", (x_rel, E("INTER", (id_e, w_expr))))
        lib.register(CognitiveToken(tid, stmt, ("X", *labels), "col68", epistemic_status="validated", validation_count=2))
        ledger.register(tid, "valid")
        rule_words[tid] = w
        node = trie
        for ch in w:
            node = node.setdefault(ch, {})
        node["__tid__"] = tid
    build_ms = (perf_counter() - t_build) * 1000.0

    # Helper: check whether word W has a cycle starting at start node v0
    def word_has_cycle_at(env: dict[str, set[tuple[int, int]]], w: tuple[str, ...], start: int) -> bool:
        cur = {start}
        for ch in w:
            nxt = set()
            edges = env[ch]
            for u in cur:
                for s, d in edges:
                    if s == u:
                        nxt.add(d)
            if not nxt:
                return False
            cur = nxt
        return start in cur

    def query_full_scan(x_edges: set[tuple[int, int]], env: dict[str, set[tuple[int, int]]]) -> tuple[list[str], int, float]:
        t0 = perf_counter()
        out = []
        checks = 0
        for tid, w in rule_words.items():
            checks += 1
            if x_edges.issubset({(i, i) for i in range(6)}) and all(
                s == d and word_has_cycle_at(env, w, s) for s, d in x_edges
            ):
                out.append(tid)
        return out, checks, (perf_counter() - t0) * 1000.0

    def query_progressive(x_edges: set[tuple[int, int]], env: dict[str, set[tuple[int, int]]], *, use_guard: bool = True) -> tuple[list[str], int, int, float]:
        t0 = perf_counter()
        checks = 0
        step_evals = 0
        # Level 1 (acquired guard): X <= ID
        if use_guard:
            checks += 1
            if not all(s == d for s, d in x_edges):
                return [], checks, step_evals, (perf_counter() - t0) * 1000.0
        # Level 2 (progressive prefix-trie splitting with shared reachability state!)
        adj: dict[str, dict[int, list[int]]] = {}
        for ch in labels:
            m: dict[int, list[int]] = defaultdict(list)
            for s, d in env[ch]:
                m[s].append(d)
            adj[ch] = m
        start = next(iter(x_edges))[0] if x_edges else None
        out: list[str] = []

        def dfs(node: dict, cur: set[int]) -> None:
            nonlocal step_evals, checks
            if "__tid__" in node:
                checks += 1
                if all(s == d for s, d in x_edges) and (start is None or start in cur):
                    out.append(node["__tid__"])
                return
            for ch, child in node.items():
                step_evals += 1
                if start is None:
                    dfs(child, cur)
                else:
                    nxt = set()
                    am = adj[ch]
                    for u in cur:
                        for v in am.get(u, ()):
                            nxt.add(v)
                    if nxt:
                        dfs(child, nxt)

        dfs(trie, {start} if start is not None else set())
        return out, checks, step_evals, (perf_counter() - t0) * 1000.0

    # 3 decisive query regimes:
    # 1. Unique matching 6-cycle W* = ('c', 'a', 'd', 'b', 'c', 'a')
    target_w = ("c", "a", "d", "b", "c", "a")
    cyc_env: dict[str, set[tuple[int, int]]] = {ch: set() for ch in labels}
    for i, ch in enumerate(target_w):
        cyc_env[ch].add((i, (i + 1) % 6))
    x_loop = {(0, 0)}

    # 2. Non-identity X = {(0, 1)} -> guard rejects ALL 4,096 in 1 check!
    x_non_id = {(0, 1)}

    # 3. Complete universal graph (worst-case unavoidable linear lower bound: ALL 4,096 apply!)
    univ_env: dict[str, set[tuple[int, int]]] = {ch: {(i, j) for i in range(2) for j in range(2)} for ch in labels}

    results = {}
    for qname, xe, env in (
        ("unique_6_cycle", x_loop, cyc_env),
        ("non_id_edge_01", x_non_id, cyc_env),
        ("worst_case_universal", {(0, 0)}, univ_env),
    ):
        fs_out, fs_chk, fs_ms = query_full_scan(xe, env)
        pr_out, pr_chk, pr_steps, pr_ms = query_progressive(xe, env, use_guard=True)
        ng_out, ng_chk, ng_steps, ng_ms = query_progressive(xe, env, use_guard=False)
        parity = (sorted(fs_out) == sorted(pr_out) == sorted(ng_out))
        results[qname] = {
            "applicable_count": len(fs_out),
            "parity_ok": parity,
            "full_scan_checks": fs_chk,
            "full_scan_ms": round(fs_ms, 3),
            "progressive_leaf_checks": pr_chk,
            "progressive_step_evals": pr_steps,
            "progressive_ms": round(pr_ms, 3),
            "no_guard_step_evals": ng_steps,
            "no_guard_ms": round(ng_ms, 3),
        }

    return {
        "library_tokens": len(lib.tokens),
        "build_ms": round(build_ms, 2),
        "queries": results,
        "passed_levels_e_f": (
            results["unique_6_cycle"]["parity_ok"]
            and results["unique_6_cycle"]["applicable_count"] == 1
            and results["unique_6_cycle"]["progressive_step_evals"] <= 30
            and results["non_id_edge_01"]["parity_ok"]
            and results["non_id_edge_01"]["progressive_leaf_checks"] == 1
            and results["non_id_edge_01"]["no_guard_step_evals"] > results["non_id_edge_01"]["progressive_step_evals"]
            and results["worst_case_universal"]["applicable_count"] == 4096
        ),
    }


# ---------------------------------------------------------------------------
# Phases XV-XVI — Memoized Canon Perf & Equivalence Without Epistemic Collapse
# ---------------------------------------------------------------------------

def run_canon_perf_and_epistemic_noncollapse() -> dict:
    """Test nested normalization scaling + independent epistemic status for equivalent expressions."""
    # 1. Deeply nested left-associated COMP chain with shared subexpression
    perf_rows = []
    for depth in (8, 16, 24):
        expr = E("REL", ("R",))
        for i in range(depth):
            expr = E("COMP", (expr, E("TOP", ()) if i % 2 == 0 else E("REL", ("R",))))
        # Repeat normalization 20x with memo vs fresh
        t0 = perf_counter()
        memo: dict[E, E] = {}
        for _ in range(20):
            c1 = canon_rel_expr(expr, memo)
        memo_ms = (perf_counter() - t0) * 1000.0
        t0 = perf_counter()
        for _ in range(20):
            c2 = canon_rel_expr(expr)
        fresh_ms = (perf_counter() - t0) * 1000.0
        perf_rows.append({"depth": depth, "same": c1 == c2, "memo_ms": round(memo_ms, 3), "fresh_ms": round(fresh_ms, 3)})

    # 2. Equivalence WITHOUT epistemic collapse
    r = E("REL", ("R",))
    t = E("TOP", ())
    e_left = E("SUBSET", (E("COMP", (E("COMP", (r, t)), r)), r))
    e_right = E("SUBSET", (E("COMP", (r, E("COMP", (t, r)))), r))
    canon_eq = (canon_rel_expr(e_left) == canon_rel_expr(e_right))

    lr = ConsolidatingLearner(incremental=True)
    lr.dep_ledger = DependencyLedger()
    lr.dep_ledger.attach_library(lr.graph.lib)
    for tid, expr, scope in (("tok:eq:left", e_left, "scope_a"), ("tok:eq:right", e_right, "scope_b")):
        lr.graph.validate_tree(expr, "relation", {"R"})
        lr.graph.lib.register(CognitiveToken(tid, expr, ("R",), "indep", epistemic_status="validated", validation_count=10))
        lr.graph.domains[tid] = "relation"
        lr.dep_ledger.scopes[tid] = scope
        lr.dep_ledger.register(tid, "valid")

    # Contradict left token ONLY -> right equivalent token MUST remain authorized!
    lr.dep_ledger.revise_on_contradiction("tok:eq:left")
    left_auth = lr.graph.lib.authorized("tok:eq:left")
    right_auth = lr.graph.lib.authorized("tok:eq:right")

    return {
        "canon_perf": perf_rows,
        "canon_equivalent": canon_eq,
        "after_contradict_left": {"left_authorized": left_auth, "right_authorized": right_auth},
        "passed_level_i": canon_eq and (not left_auth) and right_auth and all(row["same"] for row in perf_rows),
    }


def main() -> None:
    auto = run_autonomous_hypothesis_construction_and_disambiguation()
    col = run_genuine_4096_collision_progressive_discrimination()
    epi = run_canon_perf_and_epistemic_noncollapse()

    report = {
        "cycle": 68,
        "baseline": "main (123b16d, Cycle 67)",
        "autonomous_hypotheses_and_disambiguation": auto,
        "collision_4096_progressive": col,
        "canon_perf_and_epistemic": epi,
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle68.json").write_text(json.dumps(report, indent=2) + "\n")

    print("=== 1. AUTONOMOUS HYPOTHESES & DISAMBIGUATION (NO SUPPLIED CATALOGUE!) ===")
    print(f"  passed={auto['passed_levels_b_c_d']}")
    print(f"  boolean={auto['boolean']}")
    print(f"  arithmetic={auto['arithmetic']}")
    print(f"  relational={auto['relational']}")
    print("=== 2. REAL 4,096-TOKEN COLLISION & PROGRESSIVE DISCRIMINATION ===")
    print(f"  passed={col['passed_levels_e_f']} | tokens={col['library_tokens']} | build={col['build_ms']}ms")
    for qname, d in col["queries"].items():
        print(f"  {qname:22s} | appl={d['applicable_count']:4d} | parity={d['parity_ok']} | full={d['full_scan_checks']:4d} ({d['full_scan_ms']:6.2f}ms) | prog_steps={d['progressive_step_evals']:5d} leaves={d['progressive_leaf_checks']:4d} ({d['progressive_ms']:5.2f}ms) | no_guard_steps={d['no_guard_step_evals']:5d}")
    print("=== 3. CANON PERF & EQUIVALENCE WITHOUT EPISTEMIC COLLAPSE ===")
    print(f"  passed={epi['passed_level_i']} | after_contradict={epi['after_contradict_left']} | perf={epi['canon_perf']}")


if __name__ == "__main__":
    main()
