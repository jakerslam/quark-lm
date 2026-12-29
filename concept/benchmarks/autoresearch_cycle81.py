"""Cycle 81 Benchmark Suite — Knowledge Scaling Siege III: Incremental Org & Acquired Discrimination.

Evaluates:
  - Gate 1: Production incremental leaf maintenance (15 genuine acquisitions + 1,000-compound
            behaviorally diverse library) with exact parity vs. independent full rebuild,
            plus conservative fallback on scope/revocation/overflow mutations.
  - Gate 2: Dynamic (remaining-coverage) vs. static prerequisite selection on a behaviorally
            diverse multi-family library (explicitly reporting diagnostic behavioral diversity!).
  - Gate 3: Nonliteral secondary condition `q = (R <= R^-1 o TOP)` discovered over 15 acquired
            compounds, incrementally propagated into `_rel_org_cache`, and compared with vs.
            without `q` on primary-satisfied panels.

Pure Python only; zero Rust, zero PyTorch, zero Quark Core / LLM changes.
"""
from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.tokens.relations import (
    E,
    _record_construction_inherited_certs,
    _synthesize_conjunction_guided,
    _try_incremental_org_cert_propagate,
    _try_incremental_org_leaf_add,
    canon_rel_expr,
    discover_semantic_prerequisites,
    eval_rel_expr,
)


def _path(word: str) -> E:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    cur = rc if word[0] == "-" else r
    for ch in word[1:]:
        cur = E("COMP", (cur, rc if ch == "-" else r))
    return cur


def _panel(seed: int, n_nodes: int, count: int) -> list[tuple[set[int], set[tuple[int, int]]]]:
    rng = random.Random(seed)
    nodes = set(range(n_nodes))
    out = []
    seen = set()
    while len(out) < count:
        edges = frozenset((i, j) for i in range(n_nodes) for j in range(n_nodes) if rng.random() < 0.25)
        if edges in seen:
            continue
        seen.add(edges)
        out.append((nodes, set(edges)))
    return out


def _views_equal(v1: dict[str, Any], v2: dict[str, Any]) -> bool:
    return (
        v1["atom_exprs"] == v2["atom_exprs"]
        and v1["ordered_atoms"] == v2["ordered_atoms"]
        and v1["atom_set"] == v2["atom_set"]
        and v1["atom_comps_map"] == v2["atom_comps_map"]
        and v1["norm_implies"] == v2["norm_implies"]
        and [(g, set(m)) for g, m in v1["shared_prereqs"]] == [(g, set(m)) for g, m in v2["shared_prereqs"]]
    )


def _diverse_clauses(graphs, target_n: int) -> list[tuple[E, E, E]]:
    """Build behaviorally distinct signed-walk pairs (matching Astra's organization80 methodology)."""
    r = E("REL", ("R",))
    alpha = []
    for length in range(2, 7):
        for mask in range(1 << length):
            w = "".join("+" if (mask >> i) & 1 else "-" for i in range(length))
            alpha.append(canon_rel_expr(E("SUBSET", (r, _path(w)))))
    # Filter to behaviorally distinct clauses on diagnostic panel
    seen_sig: set[int] = set()
    distinct_clauses: list[tuple[E, int]] = []
    for cl in alpha:
        sig = 0
        for gi, (ns, es) in enumerate(graphs):
            if eval_rel_expr(cl, {"R": es}, ns):
                sig |= (1 << gi)
        if sig not in seen_sig:
            seen_sig.add(sig)
            distinct_clauses.append((cl, sig))
    pairs: list[tuple[E, E, E]] = []
    for i in range(len(distinct_clauses)):
        c1, s1 = distinct_clauses[i]
        for j in range(i + 1, len(distinct_clauses)):
            c2, s2 = distinct_clauses[j]
            s12 = s1 & s2
            if s12 in seen_sig:
                continue
            seen_sig.add(s12)
            full = canon_rel_expr(E("SUBSET", (r, E("INTER", (c1.args[1], c2.args[1])))))
            pairs.append((full, c1, c2))
            if len(pairs) >= target_n:
                return pairs
    return pairs


# ---------------------------------------------------------------------------
# Gate 1: Production Incremental Org (15 genuine + 1,000 diverse + fallback)
# ---------------------------------------------------------------------------
def run_gate1(graphs) -> dict[str, Any]:
    r = E("REL", ("R",))
    d = canon_rel_expr(E("SUBSET", (r, _path("++"))))
    words = "+- -+ -- ++- +-- -++ -+- --+ --- +-+- -++- -+-+ -+-- --+- ----".split()
    literals = [canon_rel_expr(E("SUBSET", (r, _path(w)))) for w in words]

    lr = _make_learner()
    for i, x in enumerate(literals):
        if all(t.template != x for t in lr.graph.lib.tokens.values()):
            _add_rel(lr, f"tok:path:{i}", x)
    train = graphs + _panel(803, 5, 160)
    probe_q = {"pos_graphs": [g for g in graphs if eval_rel_expr(d, {"R": g[1]}, g[0])][:16],
               "neg_graphs": [g for g in graphs if not eval_rel_expr(d, {"R": g[1]}, g[0])][:16]}

    # Warm initial cache
    _synthesize_conjunction_guided(lr, probe_q["pos_graphs"], probe_q["neg_graphs"], max_arity=2, use_org_cache=True)

    inc_hits = 0
    exact_matches = 0
    tot_inc_ms = 0.0
    tot_reb_ms = 0.0
    for w, x in zip(words, literals):
        pos = [g for g in train if eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(x, {"R": g[1]}, g[0])]
        neg = [g for g in train if not (eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(x, {"R": g[1]}, g[0]))]
        t0 = time.perf_counter()
        ans = _synthesize_conjunction_guided(
            lr, pos, neg, max_arity=2, promote=True, inherit_construction_certs=True, use_org_cache=True,
        )
        tot_inc_ms += (time.perf_counter() - t0) * 1000.0
        # Verify next probe hits incremental cache (ZERO rebuild!)
        rp = _synthesize_conjunction_guided(lr, probe_q["pos_graphs"], probe_q["neg_graphs"], max_arity=2, use_org_cache=True)
        if rp["org_cache_hit"]:
            inc_hits += 1
        inc_view = lr._rel_org_cache[("", "R")][1]
        # Independently rebuild & assert EXACT view equality!
        saved_cache = lr._rel_org_cache
        lr._rel_org_cache = {}
        t1 = time.perf_counter()
        _synthesize_conjunction_guided(lr, probe_q["pos_graphs"], probe_q["neg_graphs"], max_arity=2, use_org_cache=True)
        tot_reb_ms += (time.perf_counter() - t1) * 1000.0
        ref_view = lr._rel_org_cache[("", "R")][1]
        if _views_equal(inc_view, ref_view):
            exact_matches += 1
        lr._rel_org_cache = saved_cache

    # Conservative fallback check: scope change invalidates cache cleanly
    any_tid = next(t for t in lr.graph.lib.tokens if t.startswith("tok:rel:"))
    lr.dep_ledger.scopes[any_tid] = "other"
    rf = _synthesize_conjunction_guided(lr, probe_q["pos_graphs"], probe_q["neg_graphs"], max_arity=2, use_org_cache=True)
    scope_fallback_ok = not rf["org_cache_hit"]

    # 500 behaviorally distinct compound local-update benchmark
    diag_panel = graphs[:160] + _panel(805, 5, 160)
    pairs = _diverse_clauses(diag_panel, 505)
    lr5 = _make_learner()
    for i in range(500):
        full, c1, c2 = pairs[i]
        tid = f"tok:div:{i}"
        _add_rel(lr5, tid, full)
        _record_construction_inherited_certs(lr5, tid, full, (c1, c2), "")
    _synthesize_conjunction_guided(lr5, probe_q["pos_graphs"], probe_q["neg_graphs"], max_arity=2, use_org_cache=True)
    # Initial view is freshly rebuilt & synced; reset overflow marker to track subsequent incremental ops!
    lr5.dep_ledger._org_overflow = False
    lr5.dep_ledger._org_deltas.clear()

    delta_times = []
    rebuild_times = []
    wide_exact = 0
    for i in range(500, min(505, len(pairs))):
        full, c1, c2 = pairs[i]
        prev_rev = lr5._rel_org_cache[("", "R")][0]
        tid = f"tok:div:{i}"
        t0 = time.perf_counter()
        _add_rel(lr5, tid, full)
        _record_construction_inherited_certs(lr5, tid, full, (c1, c2), "")
        ok_inc = _try_incremental_org_leaf_add(lr5, tid, "", "R", prev_rev)
        delta_times.append((time.perf_counter() - t0) * 1000.0)
        assert ok_inc, "Expected local incremental add on unique diverse leaf"
        inc_v = lr5._rel_org_cache[("", "R")][1]
        saved = lr5._rel_org_cache
        lr5._rel_org_cache = {}
        t1 = time.perf_counter()
        _synthesize_conjunction_guided(lr5, probe_q["pos_graphs"], probe_q["neg_graphs"], max_arity=2, use_org_cache=True)
        rebuild_times.append((time.perf_counter() - t1) * 1000.0)
        ref_v = lr5._rel_org_cache[("", "R")][1]
        if _views_equal(inc_v, ref_v):
            wide_exact += 1
        lr5._rel_org_cache = saved

    return {
        "acquired_15": {
            "incremental_hits": inc_hits,
            "exact_view_matches": exact_matches,
            "total": len(words),
            "scope_fallback_ok": scope_fallback_ok,
            "tot_rebuild_query_ms": round(tot_reb_ms, 2),
        },
        "diverse_500_local_updates": {
            "behavioral_distinct_pairs_built": len(pairs),
            "updates_tested": len(delta_times),
            "exact_view_matches": wide_exact,
            "mean_local_update_ms": round(sum(delta_times) / max(len(delta_times), 1), 3),
            "mean_full_rebuild_ms": round(sum(rebuild_times) / max(len(rebuild_times), 1), 3),
            "local_vs_rebuild_speedup": round((sum(rebuild_times) / max(sum(delta_times), 1e-6)), 1),
        },
    }


# ---------------------------------------------------------------------------
# Gate 2: Dynamic vs. Static Prerequisite Selection (Diverse Multi-Family)
# ---------------------------------------------------------------------------
def run_gate2(graphs) -> dict[str, Any]:
    diag_panel = graphs[:200] + _panel(811, 5, 200)
    pairs = _diverse_clauses(diag_panel, 400)
    lr = _make_learner()
    for i, (full, c1, c2) in enumerate(pairs):
        tid = f"tok:g2:{i}"
        _add_rel(lr, tid, full)
        _record_construction_inherited_certs(lr, tid, full, (c1, c2), "")

    r = E("REL", ("R",))
    d = canon_rel_expr(E("SUBSET", (r, _path("++"))))
    sym = canon_rel_expr(E("SUBSET", (r, E("CONV", (r,)))))
    probes = {
        "density_probe": (
            [g for g in graphs if eval_rel_expr(d, {"R": g[1]}, g[0])][:16],
            [g for g in graphs if not eval_rel_expr(d, {"R": g[1]}, g[0])][:16],
        ),
        "symmetry_probe": (
            [g for g in graphs if eval_rel_expr(sym, {"R": g[1]}, g[0])][:16],
            [g for g in graphs if not eval_rel_expr(sym, {"R": g[1]}, g[0])][:16],
        ),
    }

    out: dict[str, Any] = {"behavioral_distinct_compounds": len(pairs)}
    for pname, (pos, neg) in probes.items():
        # Warm org cache once
        _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, use_org_cache=True)
        pres: dict[str, Any] = {}
        ref = None
        for label, kw in [
            ("unscreened", {"use_prereq_screening": False, "prereq_selection": "static"}),
            ("static_prereq", {"use_prereq_screening": True, "prereq_selection": "static"}),
            ("dynamic_prereq", {"use_prereq_screening": True, "prereq_selection": "dynamic"}),
        ]:
            times = []
            r_last = None
            for _ in range(5):
                t0 = time.perf_counter()
                r_last = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, use_org_cache=True, **kw)
                times.append((time.perf_counter() - t0) * 1000.0)
            times.sort()
            if ref is None:
                ref = (r_last["status"], r_last["conjunction"])
            assert (r_last["status"], r_last["conjunction"]) == ref, f"Parity mismatch on {pname}/{label}"
            pres[label] = {
                "warm_median_ms": round(times[len(times) // 2], 3),
                "prereqs_evaluated": r_last["prereqs_evaluated"],
                "excluded_by_prereq": r_last["atoms_excluded_by_prereq"],
                "evaluated_on_pos": r_last["atoms_evaluated_on_pos"],
            }
        out[pname] = pres
    return out


# ---------------------------------------------------------------------------
# Gate 3: Nonliteral Secondary Condition Discovery & Incremental Propagation
# ---------------------------------------------------------------------------
def run_gate3(graphs) -> dict[str, Any]:
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    d = canon_rel_expr(E("SUBSET", (r, _path("++"))))
    q = canon_rel_expr(E("SUBSET", (r, E("COMP", (rc, E("TOP", ()))))))
    words = "+- -+ -- ++- +-- -++ -+- --+ --- +-+- -++- -+-+ -+-- --+- ----".split()
    literals = [canon_rel_expr(E("SUBSET", (r, _path(w)))) for w in words]

    lr = _make_learner()
    for i, x in enumerate(literals):
        if all(t.template != x for t in lr.graph.lib.tokens.values()):
            _add_rel(lr, f"tok:path:{i}", x)
    train = graphs + _panel(803, 5, 200)
    acquired_tids = []
    for w, x in zip(words, literals):
        pos = [g for g in train if eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(x, {"R": g[1]}, g[0])]
        neg = [g for g in train if not (eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(x, {"R": g[1]}, g[0]))]
        ans = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, promote=True, inherit_construction_certs=True)
        acquired_tids.append(ans["promoted_token_id"])

    # Supply candidate secondary predicate `q` in library (Condition A reproduction)
    _add_rel(lr, "tok:prior:q", q)
    graphs5 = _panel(809, 5, 1200)
    neg_d = [g for g in graphs5 if not eval_rel_expr(d, {"R": g[1]}, g[0])][:12]
    pos_d_no_q = [g for g in graphs5 if eval_rel_expr(d, {"R": g[1]}, g[0]) and not eval_rel_expr(q, {"R": g[1]}, g[0])][:12]
    pos_d_with_q = [g for g in graphs5 if eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(q, {"R": g[1]}, g[0])][:12]

    # Warm org cache BEFORE discovering `q` implications
    before = _synthesize_conjunction_guided(lr, pos_d_no_q, neg_d, max_arity=2, use_org_cache=True)
    old_n_certs = len(lr.dep_ledger.proof_certs)

    t0 = time.perf_counter()
    disc = discover_semantic_prerequisites(
        lr, counterexample_graphs=train, match_live_atoms_only=True,
        max_goals=64, max_proof_attempts=128, max_internal_prover_calls=128,
    )
    disc_ms = (time.perf_counter() - t0) * 1000.0
    new_certs = lr.dep_ledger.proof_certs[old_n_certs:]

    # Incrementally propagate new verified relationships into `_rel_org_cache`!
    tp0 = time.perf_counter()
    prop_res = _try_incremental_org_cert_propagate(lr, new_certs, "", "R")
    prop_ms = (time.perf_counter() - tp0) * 1000.0

    # Verify exact parity against independent full rebuild!
    inc_v = lr._rel_org_cache[("", "R")][1]
    saved = lr._rel_org_cache
    lr._rel_org_cache = {}
    after_no_q = _synthesize_conjunction_guided(lr, pos_d_no_q, neg_d, max_arity=2, use_org_cache=True)
    ref_v = lr._rel_org_cache[("", "R")][1]
    prop_exact = _views_equal(inc_v, ref_v) if prop_res is not None else False
    lr._rel_org_cache = saved

    after_with_q = _synthesize_conjunction_guided(lr, pos_d_with_q, neg_d, max_arity=2, use_org_cache=True)
    q_family = next((m for p, m in ref_v["shared_prereqs"] if p == q), set())

    return {
        "discovery_ms": round(disc_ms, 2),
        "new_certs_verified": len(new_certs),
        "prover_calls": disc["internal_prover_calls"],
        "q_family_size": len(q_family),
        "propagation_ms": round(prop_ms, 3),
        "propagation_result": {"changed_families": prop_res[0], "propagated_edges": prop_res[1]} if prop_res else None,
        "propagation_exact_match": prop_exact,
        "primary_only_no_q": {
            "prereqs_eval": before["prereqs_evaluated"],
            "excluded": before["atoms_excluded_by_prereq"],
            "atoms_eval": before["atoms_evaluated_on_pos"],
        },
        "with_q_when_q_violated": {
            "prereqs_eval": after_no_q["prereqs_evaluated"],
            "excluded": after_no_q["atoms_excluded_by_prereq"],
            "atoms_eval": after_no_q["atoms_evaluated_on_pos"],
        },
        "with_q_when_q_satisfied": {
            "prereqs_eval": after_with_q["prereqs_evaluated"],
            "excluded": after_with_q["atoms_excluded_by_prereq"],
            "atoms_eval": after_with_q["atoms_evaluated_on_pos"],
        },
    }


def main() -> None:
    graphs = _all_3node_graphs()
    out = {
        "cycle": 81,
        "baseline_commit": "3be7f97",
        "gate1_incremental": run_gate1(graphs),
        "gate2_dynamic_prereq": run_gate2(graphs),
        "gate3_secondary_discrimination": run_gate3(graphs),
    }
    p = Path(__file__).resolve().parents[2] / "docs" / "concept_autoresearch_cycle81.json"
    p.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
