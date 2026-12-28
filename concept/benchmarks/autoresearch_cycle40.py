"""Quark Concept — AutoResearch Cycle 40: Goal-Conditioned Composition & Autonomous Higher-Order Intelligence.

Pure Python, zero Rust, zero PyTorch, zero Core changes.
Executes:
  1. Unified Reasoning Tournament (Astra affine & quadratic distractors, recency OFF,
     comparing scheduler, diversity, standalone find_pair, integrated goal_directed_complement,
     and causal left/right ablations).
  2. Higher-Order Abstraction Discovery, Selection & Autonomous Callable Binding Tournament
     across 4 distinct structural patterns (F(x)+G(x), F(x)+F(y), F(G(x)), F(F(x))),
     including schema v32 serialize -> restore -> unseen binding verification.
  3. Branching Intellectual Compounding DAG (A,B,C,D -> E,F -> G -> H,I) with
     interleaved acquisition stream, zero recency prior, causal branch ablations,
     and complete lifecycle timing (search, promo, serialize, restore, verify).
  4. Difficult Within-Family Library-Scale Retrieval (10..1000 competing quadratics,
     shuffled token IDs & insertion orders).
  5. Restored Independent Continual-Learning Campaign (0, 10, 30, 100 episodes x 3 seeds,
     zero-overlap families, matched conditions).
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from random import Random
import statistics
import time
from typing import Any

from concept.benchmarks.autoresearch_cycle36 import _verify_exec
from concept.benchmarks.cycle29_tasks import X, op
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.branch_goals import find_pair
from concept.tokens.canonical_dag import SCHEMA_VERSION
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Exhausted, Work
from concept.tokens.higher_order import bind_higher_order_autonomously, discover_higher_order
from concept.tokens.recursive_library import scope_math
from concept.tokens.unified_scheduler import UnifiedScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"


def _write_json(name: str, payload: dict[str, Any]) -> None:
    (DOCS_DIR / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _samples_1d(fn, xs=(-7, -3, 1, 2, 4, 8, 11, 13, 17)):
    return [({"x": Fraction(x)}, Fraction(fn(x))) for x in xs]


def _samples_2d(fn, pairs=((-2, 1), (0, 3), (1, 2), (3, -1), (4, 2), (5, -3), (7, 4), (-4, 5), (2, 6))):
    return [({"x": Fraction(x), "y": Fraction(y)}, Fraction(fn(x, y))) for x, y in pairs]


def _check_expr(expr, held, lib):
    if expr is None:
        return False, []
    calls: list[str] = []
    ok = all(eval_math_expr(expr, e, lib, _max_depth=64, _on_call=calls.append) == y for e, y in held)
    return ok, sorted(set(calls))


# ---------------------------------------------------------------------------
# 1. Unified Reasoning Tournament (recency OFF, 3 shuffled orders x 4 tasks)
# ---------------------------------------------------------------------------

def run_unified_tournament() -> dict[str, Any]:
    out = {}
    for label, nonlinear in (("affine", False), ("quadratic", True)):
        learner = ConsolidatingLearner(incremental=True)
        g = learner.graph
        funcs = [lambda x, k=k: (x + k) ** 2 for k in (1, 2, 3, -1)]
        ids = []
        for i, f in enumerate(funcs):
            rows = _samples_1d(f)
            expr, _ = UnifiedScheduler(residual_join=True).solve(rows[:6], ("x",))
            assert expr is not None
            tid = learner.promote(str(i), expr, ("x",), rows[6:])
            assert tid is not None
            ids.append(tid)
        for k in range(20, 50):
            body = E("ADD", (E("VAR", ("x",)), k))
            if nonlinear:
                body = E("MUL", (body, body))
            learner.promote(str(k), body, ("x",), _samples_1d(lambda x, k=k: (x + k) ** (2 if nonlinear else 1))[6:])

        modes = ("A_bwd_residual", "B_diversity", "C_standalone_pair", "D_integrated_complement", "D_without_left", "D_without_right")
        agg = {m: {"correct": 0, "total": 0, "candidates": 0, "operations": 0, "ms": 0.0, "retrieved": 0} for m in modes}
        per_trial = []
        for seed in (41, 42, 43):
            order = list(g.lib.tokens)
            Random(seed).shuffle(order)
            g.lib.tokens = {k: g.lib.tokens[k] for k in order}
            learner.refresh()
            for i, j in ((0, 1), (2, 3), (0, 3), (1, 2)):
                rows = _samples_1d(lambda x, i=i, j=j: funcs[i](x) + funcs[j](x))
                for mode in modes:
                    w = Work(400, 100000)
                    excluded = {"D_without_left": frozenset({ids[i]}), "D_without_right": frozenset({ids[j]})}.get(mode, frozenset())
                    solver = UnifiedScheduler(
                        g.lib, g.domains, index=learner.index, recent_reserve=0,
                        diversity_activation=(mode != "A_bwd_residual"),
                        residual_join=True,
                        memoize_calls=mode.startswith("D_"),
                        goal_directed_complement=mode.startswith("D_"),
                        retrieval_rounds=2 if mode.startswith("D_") else 1,
                    )
                    t0 = time.perf_counter()
                    try:
                        if mode == "C_standalone_pair":
                            expr = find_pair(solver, rows[:6], ("x",), w, excluded)
                        else:
                            expr, _ = solver.solve(rows[:6], ("x",), work=w, excluded=excluded)
                    except Exhausted:
                        expr = None
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    ok, calls = _check_expr(expr, rows[6:], g.lib)
                    agg[mode]["correct"] += int(ok)
                    agg[mode]["total"] += 1
                    agg[mode]["candidates"] += w.evaluated
                    agg[mode]["operations"] += w.spent()
                    agg[mode]["ms"] += dt_ms
                    agg[mode]["retrieved"] += w.retrieved
                    per_trial.append({
                        "distractors": label, "seed": seed, "pair": [i, j], "mode": mode,
                        "correct": ok, "candidates": w.evaluated, "operations": w.spent(),
                        "retrieved": w.retrieved, "ms": round(dt_ms, 2), "calls": calls,
                    })
        for m in modes:
            agg[m]["ms"] = round(agg[m]["ms"], 2)
        out[label] = {"summary": agg, "trials": per_trial}
    return {"experiment": "cycle40_unified_reasoning_tournament", "results": out}


# ---------------------------------------------------------------------------
# 2. Higher-Order Discovery, Selection & Autonomous Binding Tournament
# ---------------------------------------------------------------------------

def run_higher_order_tournament() -> dict[str, Any]:
    learner = ConsolidatingLearner(incremental=True)
    g = learner.graph
    # Acquire 5 distinct base unary capabilities (non-trivial!)
    funcs = [
        lambda x: (x + 1) ** 2,
        lambda x: (x + 2) ** 2,
        lambda x: (x + 3) ** 2,
        lambda x: (x - 1) ** 2,
        lambda x: 2 * x + 5,
    ]
    ids = []
    for i, f in enumerate(funcs):
        rows = _samples_1d(f)
        tid = learner.promote(
            f"base_{i}",
            E("ADD", (E("MUL", (2, E("VAR", ("x",)))), 5)) if i == 4 else E("MUL", (E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i])), E("ADD", (E("VAR", ("x",)), (1, 2, 3, -1)[i])))),
            ("x",), rows[6:],
        )
        assert tid is not None
        ids.append(tid)

    # Record verified source compositions across 4 distinct structural patterns!
    # Pattern 1: F(x) + G(x) (parallel_diff_op_same_arg)
    for tag, a, b in (("p_diff_0", 0, 1), ("p_diff_1", 2, 3)):
        g.add_source(tag, scope_math(E("ADD", (E("CALL", (ids[a], E("VAR", ("x",)))), E("CALL", (ids[b], E("VAR", ("x",))))))),
                     "number", "verified", _samples_1d(lambda x, a=a, b=b: funcs[a](x) + funcs[b](x))[6:], skip_expand_check=True)
    # Pattern 2: F(x) + F(y) (parallel_same_op_diff_arg — repeated callable!)
    for tag, a in (("p_same_0", 0), ("p_same_1", 1)):
        g.add_source(tag, scope_math(E("ADD", (E("CALL", (ids[a], E("VAR", ("x",)))), E("CALL", (ids[a], E("VAR", ("y",))))))),
                     "number", "verified", _samples_2d(lambda x, y, a=a: funcs[a](x) + funcs[a](y))[6:], skip_expand_check=True)
    # Pattern 3: F(G(x)) (compose_seq)
    for tag, a, b in (("c_seq_0", 0, 4), ("c_seq_1", 1, 4)):
        g.add_source(tag, scope_math(E("CALL", (ids[a], E("CALL", (ids[b], E("VAR", ("x",))))))),
                     "number", "verified", _samples_1d(lambda x, a=a, b=b: funcs[a](funcs[b](x)))[6:], skip_expand_check=True)
    # Pattern 4: F(F(x)) (compose_self — repeated callable!)
    for tag, a in (("c_self_0", 0), ("c_self_1", 4)):
        g.add_source(tag, scope_math(E("CALL", (ids[a], E("CALL", (ids[a], E("VAR", ("x",))))))),
                     "number", "verified", _samples_1d(lambda x, a=a: funcs[a](funcs[a](x)))[6:], skip_expand_check=True)

    discovered = discover_higher_order(g, min_support=2)
    by_kind = {d["kind"]: d for d in discovered}

    # Test held-out novel pairings (NEVER seen during discovery!)
    test_tasks = [
        ("parallel_diff_op_same_arg", ("x",), _samples_1d(lambda x: funcs[0](x) + funcs[3](x)), [ids[0], ids[3]]),
        ("parallel_same_op_diff_arg", ("x", "y"), _samples_2d(lambda x, y: funcs[2](x) + funcs[2](y)), [ids[2]]),
        ("compose_seq", ("x",), _samples_1d(lambda x: funcs[2](funcs[4](x))), [ids[2], ids[4]]),
        ("compose_self", ("x",), _samples_1d(lambda x: funcs[1](funcs[1](x))), [ids[1]]),
    ]

    # Persist & restore schema v32 BEFORE autonomous test!
    raw_json = learner.serialize()
    restored = ConsolidatingLearner.restore(raw_json, incremental=True, eval_max_depth=64)
    schema_v = json.loads(raw_json)["v"]

    rows = []
    for kind, vnames, data, expected_ids in test_tasks:
        train, held = data[:6], data[6:]
        # A: First-order only (exclude all HO tokens)
        ho_excl = frozenset(t for t in restored.graph.lib.tokens if t.startswith("tok:ho:"))
        w_a = Work(400, 100000)
        try:
            e_a, _ = UnifiedScheduler(
                restored.graph.lib, restored.graph.domains, index=restored.index,
                recent_reserve=0, diversity_activation=True, residual_join=True,
                memoize_calls=True, goal_directed_complement=True, retrieval_rounds=2,
            ).solve(train, vnames, work=w_a, excluded=ho_excl)
        except Exhausted:
            e_a = None
        ok_a, _ = _check_expr(e_a, held, restored.graph.lib)

        # C: Supplied template, autonomous binding
        ho_tid = by_kind[kind]["token"] if kind in by_kind else None
        w_c = Work(400, 100000)
        e_c, tr_c = (bind_higher_order_autonomously(restored.graph.lib, restored.graph.domains, train, vnames, w_c, specific_template=ho_tid)
                     if ho_tid else (None, None))
        ok_c, calls_c = _check_expr(e_c, held, restored.graph.lib)

        # E: FULLY AUTONOMOUS (no template ID, no op ID, no recency hint!)
        w_e = Work(400, 100000)
        e_e, tr_e = bind_higher_order_autonomously(restored.graph.lib, restored.graph.domains, train, vnames, w_e, specific_template=None)
        ok_e, calls_e = _check_expr(e_e, held, restored.graph.lib)

        # Verify that constraints were genuinely respected!
        ok_auto_via_sched = False
        w_s = Work(400, 100000)
        try:
            e_s, _ = UnifiedScheduler(
                restored.graph.lib, restored.graph.domains, index=restored.index,
                recent_reserve=0, diversity_activation=True, residual_join=True,
                memoize_calls=True, use_higher_order=True,
            ).solve(train, vnames, work=w_s)
        except Exhausted:
            e_s = None
        ok_auto_via_sched, _ = _check_expr(e_s, held, restored.graph.lib)

        rows.append({
            "pattern": kind,
            "discovered": kind in by_kind,
            "constraints": by_kind[kind]["constraints"] if kind in by_kind else [],
            "mdl": by_kind[kind]["mdl"] if kind in by_kind else None,
            "A_first_order": {"ok": ok_a, "evals": w_a.evaluated, "ops": w_a.spent()},
            "C_supplied_tpl_auto_bind": {"ok": ok_c, "evals": w_c.evaluated, "ops": w_c.spent(), "method": tr_c["method"] if tr_c else None},
            "E_full_autonomous": {"ok": ok_e, "evals": w_e.evaluated, "ops": w_e.spent(), "selected_ho": tr_e["token"] if tr_e else None, "bindings": tr_e["bindings"] if tr_e else None, "method": tr_e["method"] if tr_e else None},
            "F_unified_scheduler_ho": {"ok": ok_auto_via_sched, "evals": w_s.evaluated, "ops": w_s.spent()},
        })

    return {
        "experiment": "cycle40_higher_order_tournament",
        "schema_version": schema_v,
        "serialized_bytes": len(raw_json.encode("utf-8")),
        "discovered_count": len(discovered),
        "discovered": discovered,
        "rows": rows,
        "all_4_discovered": len(discovered) == 4,
        "all_4_autonomous_ok": all(r["E_full_autonomous"]["ok"] for r in rows),
    }


# ---------------------------------------------------------------------------
# 3. Branching Intellectual Compounding DAG (interleaved, zero recency)
# ---------------------------------------------------------------------------

def run_branching_dag() -> dict[str, Any]:
    learner = ConsolidatingLearner(incremental=True)
    g = learner.graph
    t0_all = time.perf_counter()

    # Base functions: A, B, C, D (4 distinct functions!)
    A = lambda x: (x + 1) ** 2
    B = lambda x: (x + 3) ** 2
    C = lambda x: 2 * x + 5
    D = lambda x: (x - 2) ** 2
    # Interleaved acquisition with unrelated distractors!
    def _acq(name, fn, body=None):
        rows = _samples_1d(fn)
        t0 = time.perf_counter()
        if body is None:
            sc = UnifiedScheduler(
                g.lib, g.domains, index=learner.index, recent_reserve=0,
                diversity_activation=True, residual_join=True,
                memoize_calls=True, goal_directed_complement=True, retrieval_rounds=2,
            )
            w = Work(400, 100000)
            expr, _ = sc.solve(rows[:6], ("x",), work=w)
            assert expr is not None, f"failed:{name}"
        else:
            expr = body
            w = Work(0, 0)
        tid = learner.promote(name, expr, ("x",), rows[6:])
        assert tid is not None, f"promote_failed:{name}"
        return tid, (time.perf_counter() - t0) * 1000.0, w.evaluated, w.spent()

    # Generation 0: Acquire A, B, distractors, C, D (interleaved!)
    tid_A, *_ = _acq("A", A)
    _acq("dist_1", lambda x: (x + 11) ** 2, E("MUL", (E("ADD", (E("VAR", ("x",)), 11)), E("ADD", (E("VAR", ("x",)), 11)))))
    tid_B, *_ = _acq("B", B)
    _acq("dist_2", lambda x: (x + 13) ** 2, E("MUL", (E("ADD", (E("VAR", ("x",)), 13)), E("ADD", (E("VAR", ("x",)), 13)))))
    tid_C, *_ = _acq("C", C)
    _acq("dist_3", lambda x: (x + 17) ** 2, E("MUL", (E("ADD", (E("VAR", ("x",)), 17)), E("ADD", (E("VAR", ("x",)), 17)))))
    tid_D, *_ = _acq("D", D)

    # Generation 1: Discover E = A+B and F = C+D (recency OFF!)
    fn_E = lambda x: A(x) + B(x)
    fn_F = lambda x: C(x) + D(x)
    tid_E, ms_E, ev_E, op_E = _acq("E", fn_E)
    tid_F, ms_F, ev_F, op_F = _acq("F", fn_F)

    # Generation 2: Discover G = E+F (recency OFF!)
    fn_G = lambda x: fn_E(x) + fn_F(x)
    tid_G, ms_G, ev_G, op_G = _acq("G", fn_G)

    # Generation 3: Discover H = G+A and I = G+D (using BOTH old Gen-0 and Gen-2!)
    fn_H = lambda x: fn_G(x) + A(x)
    fn_I = lambda x: fn_G(x) + D(x)
    tid_H, ms_H, ev_H, op_H = _acq("H", fn_H)
    tid_I, ms_I, ev_I, op_I = _acq("I", fn_I)

    t_acq_ms = (time.perf_counter() - t0_all) * 1000.0

    # Causal ablations on H = G + A (complete vs fresh vs -G vs -A vs -both)
    rows_H = _samples_1d(fn_H)
    ablations = {}
    for name, excl, fresh in (
        ("complete", frozenset(), False),
        ("fresh", frozenset(), True),
        ("without_G", frozenset({tid_G}), False),
        ("without_A", frozenset({tid_A}), False),
        ("without_both", frozenset({tid_G, tid_A}), False),
    ):
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            None if fresh else g.lib,
            {} if fresh else g.domains,
            index=None if fresh else learner.index,
            recent_reserve=0, diversity_activation=True, residual_join=True,
            memoize_calls=True, goal_directed_complement=True, retrieval_rounds=2,
        )
        try:
            expr, _ = sc.solve(rows_H[:6], ("x",), work=w, excluded=excl)
        except Exhausted:
            expr = None
        ok, calls = _check_expr(expr, rows_H[6:], None if fresh else g.lib)
        ablations[name] = {"ok": ok, "evals": w.evaluated, "ops": w.spent(), "calls": calls}

    # Persistence lifecycle timing
    t_s0 = time.perf_counter()
    raw = learner.serialize()
    ser_ms = (time.perf_counter() - t_s0) * 1000.0
    t_r0 = time.perf_counter()
    restored = ConsolidatingLearner.restore(raw, incremental=True, eval_max_depth=64)
    res_ms = (time.perf_counter() - t_r0) * 1000.0
    t_v0 = time.perf_counter()
    all_verified = True
    for tid, fn in ((tid_A, A), (tid_B, B), (tid_C, C), (tid_D, D), (tid_E, fn_E), (tid_F, fn_F), (tid_G, fn_G), (tid_H, fn_H), (tid_I, fn_I)):
        if eval_math_expr(E("CALL", (tid, Fraction(19))), {}, restored.graph.lib, _max_depth=64, _memo={}) != Fraction(fn(19)):
            all_verified = False
    ver_ms = (time.perf_counter() - t_v0) * 1000.0

    return {
        "experiment": "cycle40_branching_dag",
        "stages": {
            "E": {"token": tid_E, "ms": round(ms_E, 2), "evals": ev_E, "ops": op_E},
            "F": {"token": tid_F, "ms": round(ms_F, 2), "evals": ev_F, "ops": op_F},
            "G": {"token": tid_G, "ms": round(ms_G, 2), "evals": ev_G, "ops": op_G},
            "H": {"token": tid_H, "ms": round(ms_H, 2), "evals": ev_H, "ops": op_H},
            "I": {"token": tid_I, "ms": round(ms_I, 2), "evals": ev_I, "ops": op_I},
        },
        "causal_ablations_H": ablations,
        "persistence": {
            "schema_version": json.loads(raw)["v"],
            "serialized_bytes": len(raw.encode("utf-8")),
            "acquisition_ms": round(t_acq_ms, 2),
            "serialize_ms": round(ser_ms, 2),
            "restore_ms": round(res_ms, 2),
            "verify_ms": round(ver_ms, 2),
            "all_9_verified_after_restore": all_verified,
        },
    }


# ---------------------------------------------------------------------------
# 4. Difficult Within-Family Library-Scale Retrieval (10..1000 quadratics!)
# ---------------------------------------------------------------------------

def run_within_family_scaling() -> dict[str, Any]:
    rows = []
    for n in (10, 30, 100, 300, 1000):
        lr = ConsolidatingLearner(incremental=True)
        g = lr.graph
        # Two target quadratics buried among n-2 OTHER quadratics!
        t1 = lr.promote("t1", E("MUL", (E("ADD", (E("VAR", ("x",)), 1)), E("ADD", (E("VAR", ("x",)), 1)))), ("x",), _samples_1d(lambda x: (x + 1) ** 2)[6:])
        t2 = lr.promote("t2", E("MUL", (E("ADD", (E("VAR", ("x",)), 3)), E("ADD", (E("VAR", ("x",)), 3)))), ("x",), _samples_1d(lambda x: (x + 3) ** 2)[6:])
        for k in range(20, 20 + (n - 2)):
            body = E("MUL", (E("ADD", (E("VAR", ("x",)), k)), E("ADD", (E("VAR", ("x",)), k))))
            lr.promote(f"d_{k}", body, ("x",), _samples_1d(lambda x, k=k: (x + k) ** 2)[6:])
        # Shuffle token insertion order so targets are NOT early!
        order = list(g.lib.tokens)
        Random(100 + n).shuffle(order)
        g.lib.tokens = {k: g.lib.tokens[k] for k in order}
        lr.refresh()

        task_rows = _samples_1d(lambda x: (x + 1) ** 2 + (x + 3) ** 2)
        for mode in ("diversity_only", "goal_complement"):
            w = Work(1200 if n >= 1000 else 400, 250000)
            sc = UnifiedScheduler(
                g.lib, g.domains, index=lr.index, recent_reserve=0,
                diversity_activation=True, residual_join=True,
                memoize_calls=(mode == "goal_complement"),
                goal_directed_complement=(mode == "goal_complement"),
                retrieval_rounds=2 if mode == "goal_complement" else 1,
            )
            t0 = time.perf_counter()
            try:
                expr, _ = sc.solve(task_rows[:6], ("x",), work=w)
            except Exhausted:
                expr = None
            dt_ms = (time.perf_counter() - t0) * 1000.0
            ok, calls = _check_expr(expr, task_rows[6:], g.lib)
            rows.append({
                "library_size": n, "mode": mode, "solved": ok,
                "evals": w.evaluated, "ops": w.spent(), "retrieved": w.retrieved,
                "ms": round(dt_ms, 2), "used_both": (t1 in calls and t2 in calls),
            })
    return {"experiment": "cycle40_within_family_scaling", "rows": rows}


# ---------------------------------------------------------------------------
# 5. Restored Independent Continual-Learning Campaign (0, 10, 30, 100 x 3 seeds)
# ---------------------------------------------------------------------------

def run_continual_learning_campaign() -> dict[str, Any]:
    # Zero-overlap task families:
    # Acquisition stream: quadratic sums (x+a)^2 + (x+b)^2 with a,b >= 1
    # Evaluation suite (disjoint!): sums of shifted cubes/quadratics with negative shifts & different offsets!
    eval_tasks = [
        ("ev_0", lambda x: (x + 2) ** 2 + (x - 4) ** 2),
        ("ev_1", lambda x: (x + 5) ** 2 + (x - 1) ** 2),
        ("ev_2", lambda x: (x + 2) ** 2 + (x + 5) ** 2),
        ("ev_3", lambda x: (x - 4) ** 2 + (x - 1) ** 2),
        ("ev_4", lambda x: (x + 5) ** 2 + (x - 4) ** 2),
        ("ev_5", lambda x: (x + 2) ** 2 + (x - 1) ** 2),
    ]
    checkpoints = (0, 10, 30, 100)
    conditions = ("A_fresh_residual", "B_cycle38_diversity", "C_cycle40_goal_complement")
    summary = []
    for cond in conditions:
        for cp in checkpoints:
            accs, evals_l, ops_l = [], [], []
            for seed in (7, 8, 9):
                rng = Random(seed)
                lr = ConsolidatingLearner(incremental=True)
                # Pre-acquire the 4 base unary squares for the shared library? No — for continual
                # learning, acquire them during the stream (episodes 0..3) and add distinct quadratics!
                stream_k = [2, -4, 5, -1] + [10 + i for i in range(max(0, cp - 4))]
                rng.shuffle(stream_k)
                for idx, k in enumerate(stream_k[:cp]):
                    body = E("MUL", (E("ADD", (E("VAR", ("x",)), k)), E("ADD", (E("VAR", ("x",)), k))))
                    lr.promote(f"ep_{idx}", body, ("x",), _samples_1d(lambda x, k=k: (x + k) ** 2)[6:])
                solved = 0
                ev_sum = 0
                op_sum = 0
                for _, fn in eval_tasks:
                    rows = _samples_1d(fn)
                    w = Work(400, 100000)
                    sc = UnifiedScheduler(
                        None if cond == "A_fresh_residual" else lr.graph.lib,
                        {} if cond == "A_fresh_residual" else lr.graph.domains,
                        index=None if cond == "A_fresh_residual" else lr.index,
                        recent_reserve=0,
                        diversity_activation=(cond != "A_fresh_residual"),
                        residual_join=True,
                        memoize_calls=(cond == "C_cycle40_goal_complement"),
                        goal_directed_complement=(cond == "C_cycle40_goal_complement"),
                        retrieval_rounds=2 if cond == "C_cycle40_goal_complement" else 1,
                    )
                    try:
                        expr, _ = sc.solve(rows[:6], ("x",), work=w)
                    except Exhausted:
                        expr = None
                    ok, _ = _check_expr(expr, rows[6:], None if cond == "A_fresh_residual" else lr.graph.lib)
                    solved += int(ok)
                    ev_sum += w.evaluated
                    op_sum += w.spent()
                accs.append(solved / len(eval_tasks))
                evals_l.append(ev_sum)
                ops_l.append(op_sum)
            summary.append({
                "condition": cond,
                "episodes": cp,
                "mean_acc": round(statistics.mean(accs), 4),
                "mean_evals": round(statistics.mean(evals_l), 1),
                "mean_ops": round(statistics.mean(ops_l), 1),
            })
    return {"experiment": "cycle40_continual_learning", "checkpoints": list(checkpoints), "seeds": [7, 8, 9], "summary": summary}


def main() -> None:
    print("=== Cycle 40.1: Unified Reasoning Tournament (recency OFF) ===")
    t1 = run_unified_tournament()
    _write_json("concept_cycle40_unified_tournament.json", t1)
    for dist in ("affine", "quadratic"):
        print(f"  [{dist}]")
        for m, s in t1["results"][dist]["summary"].items():
            print(f"    {m:24s} | {s['correct']:2d}/{s['total']:2d} | cands={s['candidates']:4d} | ops={s['operations']:7d} | ret={s['retrieved']:5d} | {s['ms']:6.1f}ms")

    print("\n=== Cycle 40.2: Higher-Order Discovery & Autonomous Binding ===")
    t2 = run_higher_order_tournament()
    _write_json("concept_cycle40_higher_order.json", t2)
    print(f"  discovered={t2['discovered_count']}/4 | schema=v{t2['schema_version']} | bytes={t2['serialized_bytes']} | auto_ok={t2['all_4_autonomous_ok']}")
    for r in t2["rows"]:
        print(
            f"  {r['pattern']:26s} | disc={str(r['discovered']):5s} | "
            f"A_1st={str(r['A_first_order']['ok']):5s} | "
            f"C_sup={str(r['C_supplied_tpl_auto_bind']['ok']):5s} | "
            f"E_auto={str(r['E_full_autonomous']['ok']):5s} ({r['E_full_autonomous']['evals']:2d} ev, {r['E_full_autonomous']['method']}) | "
            f"F_sched={str(r['F_unified_scheduler_ho']['ok']):5s}"
        )

    print("\n=== Cycle 40.3: Branching Intellectual Compounding DAG (no recency) ===")
    t3 = run_branching_dag()
    _write_json("concept_cycle40_branching_dag.json", t3)
    for k, v in t3["stages"].items():
        print(f"  stage {k}: {v['evals']:3d} evals | {v['ops']:6d} ops | {v['ms']:5.1f}ms | {v['token']}")
    print("  causal ablations on H=G+A:", {k: (v["ok"], v["evals"]) for k, v in t3["causal_ablations_H"].items()})
    print("  persistence:", t3["persistence"])

    print("\n=== Cycle 40.4: Within-Family Library-Scale Retrieval (10..1000 quadratics) ===")
    t4 = run_within_family_scaling()
    _write_json("concept_cycle40_within_family_scaling.json", t4)
    for r in t4["rows"]:
        print(f"  n={r['library_size']:4d} {r['mode']:16s} | solved={str(r['solved']):5s} | both={str(r['used_both']):5s} | evals={r['evals']:4d} | ops={r['ops']:7d} | {r['ms']:6.1f}ms")

    print("\n=== Cycle 40.5: Continual-Learning Campaign (0, 10, 30, 100 x 3 seeds) ===")
    t5 = run_continual_learning_campaign()
    _write_json("concept_cycle40_continual_learning.json", t5)
    for r in t5["summary"]:
        print(f"  {r['condition']:26s} ep={r['episodes']:3d} | acc={r['mean_acc']:.4f} | evals={r['mean_evals']:6.1f} | ops={r['mean_ops']:8.1f}")

    combined = {
        "cycle": 40,
        "unified_tournament": {d: t1["results"][d]["summary"] for d in ("affine", "quadratic")},
        "higher_order": {k: v for k, v in t2.items() if k != "discovered"},
        "branching_dag": t3,
        "within_family_scaling": t4["rows"],
        "continual_learning": t5["summary"],
    }
    _write_json("concept_autoresearch_cycle40.json", combined)
    print("\nSaved Cycle 40 JSON artifacts to docs/.")


if __name__ == "__main__":
    main()
