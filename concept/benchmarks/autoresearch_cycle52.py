"""Quark Concept AutoResearch Cycle 52: Intelligence Extraction, Reconstruction, Specialization & Recombination.

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
Run: python3 -m concept.benchmarks.autoresearch_cycle52
"""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
from time import perf_counter

from concept.benchmarks.autoresearch_cycle50 import _samples_1d
from concept.benchmarks.autoresearch_cycle51 import _goal_select
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
from concept.tokens.extraction import (
    dependency_closure,
    extract_specialist,
    extract_to_budget,
    merge_specialist,
    request_from_master,
)
from concept.tokens.property_index import HierarchicalPropertyIndex
from concept.tokens.recursive_library import run_expression
from concept.tokens.requirements import BehavioralPostingIndex, OrgStrategyStore
from concept.tokens.unified_scheduler import UnifiedScheduler


def build_master_intelligence() -> tuple[ConsolidatingLearner, dict]:
    """Construct a diverse multi-family master intelligence with verified org strategy persisted in v32."""
    t0 = perf_counter()
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    ids: dict[str, str] = {}

    # Affine
    ids["aff_1"] = lr.promote("aff_1", E("ADD", (E("MUL", (2, x)), 3)), ("x",), _samples_1d(lambda v: 2 * v + 3)[5:])
    ids["aff_2"] = lr.promote("aff_2", E("SUB", (E("MUL", (3, x)), 1)), ("x",), _samples_1d(lambda v: 3 * v - 1)[5:])

    # Polynomial
    sq = lr.promote("poly_sq", E("MUL", (x, x)), ("x",), _samples_1d(lambda v: v * v)[5:])
    dbl = lr.promote("poly_dbl", E("ADD", (x, x)), ("x",), _samples_1d(lambda v: 2 * v)[5:])
    ids["poly_sq"], ids["poly_dbl"] = sq, dbl
    ids["poly_quad"] = lr.promote(
        "poly_quad",
        E("ADD", (E("CALL", (sq, x)), E("CALL", (dbl, x)))),
        ("x",), _samples_1d(lambda v: v * v + 2 * v)[5:],
    )
    ids["poly_sq_m1"] = lr.promote(
        "poly_sq_m1",
        E("SUB", (E("CALL", (sq, x)), 1)),
        ("x",), _samples_1d(lambda v: v * v - 1)[5:],
    )

    # Rational family (training k=11..16 + held-out k=41..48)
    for k in list(range(11, 17)) + list(range(41, 49)):
        rows = _samples_1d(lambda v, k=k: Fraction(1, v + k))
        ids[f"rat_{k}"] = lr.promote(f"rat_{k}", E("DIV", (1, E("ADD", (x, k)))), ("x",), rows[5:])

    # Nested composition with transitive dependency on rat_11
    ids["comp_rat_p1"] = lr.promote(
        "comp_rat_p1",
        E("ADD", (E("CALL", (ids["rat_11"], x)), 1)),
        ("x",), _samples_1d(lambda v: Fraction(1, v + 11) + 1)[5:],
    )

    # Boolean logic token (non-numeric cross-domain!)
    a, b = E("VAR", ("a",)), E("VAR", ("b",))
    logic_demos = [
        ({"a": False, "b": False}, False),
        ({"a": False, "b": True}, True),
        ({"a": True, "b": False}, True),
        ({"a": True, "b": True}, False),
    ]
    ids["logic_xor"] = lr.promote(
        "logic_xor",
        E("AND", (E("OR", (a, b)), E("NOT", (E("AND", (a, b)),)))),
        ("a", "b"), logic_demos, domain="logic",
    )

    # Passively acquire verified organizational strategy from ordinary episodes k=12,14,16
    # using the rational subset (so `x^2 - 1/(x+k)` discovers `x^2` and retrieves dormant `1/(x+k)`).
    org = OrgStrategyStore()
    rat_only, _ = extract_specialist(lr, [ids[f"rat_{k}"] for k in range(11, 17)], name="org_train_rat")
    pi = HierarchicalPropertyIndex(rat_only.graph.lib, rat_only.graph.domains)
    bpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
    bpi.build(rat_only.graph.lib, rat_only.graph.domains)
    for k in (12, 14, 16):
        rows = _samples_1d(lambda v, k=k: v * v - Fraction(1, v + k))
        deact = frozenset(set(pi.by_arity[1]) - set(_goal_select(pi, rows[:5])))
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            rat_only.graph.lib, rat_only.graph.domains, recent_reserve=0, diversity_activation=True,
            residual_join=True, memoize_calls=True, goal_directed_complement=True,
            property_index=pi, posting_index=bpi, req_driven_retrieval=True,
            dedupe_inverse=True, org_store=org,
        )
        expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=deact, resumable_activation=True)
        ok = expr is not None and all(eval_math_expr(expr, e, rat_only.graph.lib) == y for e, y in rows[5:])
        org.commit_observation(m.activation_stats.get("pending_org_observation"), verified=ok, ops_spent=w.spent())

    # Also verify Cycle 52 strict boundary: a failed held-out result MUST NOT promote a strategy!
    before_count = len(org.strategies)
    org.commit_observation({
        "kind": "residual_join_req", "domain": "number", "arity": 1,
        "context_tag": "unfit_or_general", "anchor": {"op": "ADD", "args": [{"op": "VAR", "args": ["x"]}, 1]},
        "op": "MUL", "side": 0,
    }, verified=False, ops_spent=50)
    boundary_rejected_unverified = (len(org.strategies) == before_count)

    lr.org_store = org
    raw = lr.serialize()
    meta = {
        "master_tokens": len(lr.graph.lib.tokens),
        "master_sources": len(lr.graph.sources),
        "master_bytes": len(raw.encode("utf-8")),
        "org_strategies": len(org.strategies),
        "org_unverified_rejected": boundary_rejected_unverified,
        "build_ms": round((perf_counter() - t0) * 1000.0, 2),
        "ids": ids,
    }
    return lr, meta


def run_extraction_and_compression(master: ConsolidatingLearner, master_meta: dict) -> dict:
    """Gates 2, 3, 5: Specialist extraction, dependency closure, persistence & compression curve."""
    ids = master_meta["ids"]
    master_bytes = master_meta["master_bytes"]

    specs = {
        "poly": ([ids["poly_quad"], ids["poly_sq_m1"]], ["poly_quad", "poly_sq_m1"], True),
        "rational": ([ids["comp_rat_p1"], ids["rat_41"], ids["rat_42"]], ["comp_rat_p1"], True),
        "logic": ([ids["logic_xor"]], ["logic_xor"], False),
    }
    extracted = {}
    for name, (tids, sids, inc_org) in specs.items():
        spec, rep = extract_specialist(
            master, tids, target_sources=sids, include_evidence=True,
            include_org=inc_org, org_filter_domains={"number"} if inc_org else None, name=name,
        )
        # Verify v32 serialize/restore round-trip AND independent execution!
        restored = ConsolidatingLearner.restore(spec.serialize())
        exec_ok = True
        for sid in sids:
            if sid == "logic_xor":
                exec_ok = exec_ok and run_expression(E("CALL", (ids["logic_xor"], True, False)), {}, restored.graph.lib, "logic") is True
            else:
                orig_val = eval_math_expr(master.graph.sources[sid].original, {"x": Fraction(5)}, master.graph.lib)
                got_val = eval_math_expr(restored.graph.sources[sid].body, {"x": Fraction(5)}, restored.graph.lib)
                exec_ok = exec_ok and (orig_val == got_val)
        extracted[name] = {
            "retained_tokens": rep["retained_tokens"],
            "omitted_tokens": rep["omitted_tokens"],
            "transitive_deps": rep["closure"]["transitive_only"],
            "org_retained": rep["org_strategies_retained"],
            "bytes": rep["serialized_bytes"],
            "pct_of_master": round(100.0 * rep["serialized_bytes"] / master_bytes, 1),
            "restore_exec_ok": exec_ok,
            "org_persisted_ok": (not inc_org) or (restored.org_store is not None and len(restored.org_store.strategies) >= 1),
        }

    # Verify BehavioralPostingIndex invalidation (Gate / §52)
    bpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
    bpi.build(master.graph.lib, master.graph.domains)
    rat11 = ids["rat_11"]
    sig11 = tuple(eval_math_expr(E("CALL", (rat11, c)), {}, master.graph.lib) for c in (-3, -1, 1))
    before_hit, _ = bpi.lookup(sig11, (-3, -1, 1))
    bpi.invalidate_token(rat11)
    after_inv, _ = bpi.lookup(sig11, (-3, -1, 1))
    bpi.replace_token(rat11, master.graph.lib.tokens[rat11], master.graph.lib, "number")
    after_rep, _ = bpi.lookup(sig11, (-3, -1, 1))

    # Intellectual Compression Tournament across byte budgets (100%, 75%, 50%, 25%, 10%, 1%)
    priority = [ids["poly_sq"], ids["poly_dbl"], ids["aff_1"], ids["comp_rat_p1"], ids["rat_41"],
                ids["rat_42"], ids["rat_43"], ids["rat_44"], ids["poly_quad"], ids["poly_sq_m1"], ids["logic_xor"]]
    compression = []
    for pct in (100, 75, 50, 25, 10, 1):
        cap = int(master_bytes * pct / 100)
        bspec, brep = extract_to_budget(master, cap, priority, include_org=(pct >= 25), name=f"b_{pct}")
        compression.append({
            "target_pct": pct,
            "max_bytes": cap,
            "feasible": brep["feasible"],
            "actual_bytes": brep.get("serialized_bytes", 0),
            "retained_tokens": brep.get("retained_tokens", 0),
            "org_retained": brep.get("org_strategies_retained", 0),
        })

    return {
        "specialists": extracted,
        "posting_invalidation_ok": (rat11 in before_hit) and (rat11 not in after_inv) and (rat11 in after_rep),
        "compression_curve": compression,
    }


def run_reconstruction_and_demand_retrieval(master: ConsolidatingLearner, master_meta: dict) -> dict:
    """Gates 6, 7, 8, 12: Local reconstruction (with vs without org) & demand-driven master retrieval."""
    ids = master_meta["ids"]
    # Extract small specialist keeping poly_sq + rat_41..46 ONLY (omitting composed x^2 - 1/(x+k)!)
    base_tids = [ids["poly_sq"]] + [ids[f"rat_{k}"] for k in range(41, 47)]
    spec_no_org, rep_no = extract_specialist(master, base_tids, include_org=False, name="recon_no_org")
    spec_org, rep_org = extract_specialist(master, base_tids, include_org=True, org_filter_domains={"number"}, name="recon_with_org")

    recon = {}
    for label, sp in (("without_org", spec_no_org), ("with_org", spec_org)):
        pi = HierarchicalPropertyIndex(sp.graph.lib, sp.graph.domains)
        bpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
        bpi.build(sp.graph.lib, sp.graph.domains)
        tot_ops = 0
        tot_ok = 0
        for k in (41, 43, 45):
            rows = _samples_1d(lambda v, k=k: v * v - Fraction(1, v + k))
            deact = frozenset(set(pi.by_arity[1]) - set(_goal_select(pi, rows[:5])))
            w = Work(400, 100000)
            sc = UnifiedScheduler(
                sp.graph.lib, sp.graph.domains, recent_reserve=0, diversity_activation=True,
                residual_join=True, memoize_calls=True, goal_directed_complement=True,
                property_index=pi, posting_index=bpi, req_driven_retrieval=True,
                dedupe_inverse=True, org_store=sp.org_store,
            )
            expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=deact, resumable_activation=True)
            ok = expr is not None and all(eval_math_expr(expr, e, sp.graph.lib) == y for e, y in rows[5:])
            tot_ops += w.spent()
            tot_ok += int(ok)
        recon[label] = {"verified": f"{tot_ok}/3", "ops": tot_ops, "bytes": len(sp.serialize().encode("utf-8"))}

    # Demand-driven conceptual request to master for omitted capability 1/(x+48) (NO privileged token ID!)
    master_bpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
    master_bpi.build(master.graph.lib, master.graph.domains)
    target_rows = _samples_1d(lambda v: Fraction(1, v + 48))
    envs = [e for e, _ in target_rows[:5]]
    wanted = tuple(y for _, y in target_rows[:5])
    sc_eval = UnifiedScheduler(master.graph.lib, master.graph.domains, memoize_calls=True)
    sc_eval._memo = {}
    mini, req_rep = request_from_master(
        master, wanted, envs=envs, var_name="x",
        posting_index=master_bpi, eval_fn=sc_eval._eval_expr,
    )
    imported_ok = False
    if mini is not None:
        merged, mrep = merge_specialist(spec_org, mini, source_name="demand_master")
        imported_ok = mrep["committed"] and any(
            eval_math_expr(E("CALL", (req_rep["matched_token"], Fraction(9))), {}, merged.graph.lib) == Fraction(1, 57)
            for _ in (0,)
        )

    return {
        "local_reconstruction": recon,
        "org_saved_ops": recon["without_org"]["ops"] - recon["with_org"]["ops"],
        "demand_retrieval": {
            "found": req_rep["found"],
            "package_bytes": req_rep.get("package_bytes", 0),
            "master_bytes": master_meta["master_bytes"],
            "ops": req_rep["ops"],
            "merged_and_verified": imported_ok,
        },
    }


def run_specialist_learning_and_recombination(master: ConsolidatingLearner, master_meta: dict) -> dict:
    """Gates 9, 10, 11, 17: Independent specialist learning, conflict handling, rollback & cross-specialist composition."""
    base_snapshot = master.serialize()
    ids = master_meta["ids"]
    x = E("VAR", ("x",))

    spec_a, _ = extract_specialist(master, [ids["poly_sq"]], include_org=True, name="spec_A")
    spec_b, _ = extract_specialist(master, [ids["aff_1"]], include_org=False, name="spec_B")

    # Independent acquisitions (master MUST remain untouched!)
    rows_a = _samples_1d(lambda v: v * v + 7)
    tid_a = spec_a.promote("disc_a", E("ADD", (E("CALL", (ids["poly_sq"], x)), 7)), ("x",), rows_a[5:])
    rows_b = _samples_1d(lambda v: Fraction(1, v + 53))
    tid_b = spec_b.promote("disc_b", E("DIV", (1, E("ADD", (x, 53)))), ("x",), rows_b[5:])
    master_untouched = (tid_a not in master.graph.lib.tokens) and (tid_b not in master.graph.lib.tokens)

    # Forced-failure rollback test
    rolled_master, rb_rep = merge_specialist(master, spec_a, source_name="spec_A", force_fail_check=True)
    rollback_ok = (not rb_rep["committed"]) and rb_rep["rolled_back"] and (tid_a not in rolled_master.graph.lib.tokens)

    # Conflict test: inject incompatible implementation under existing ID `poly_sq`
    bad_spec, _ = extract_specialist(master, [ids["poly_sq"]], name="bad")
    bad_spec.graph.lib.tokens[ids["poly_sq"]].template = bad_spec.graph.intern(E("ADD", (x, 999)))
    _, conf_rep = merge_specialist(master, bad_spec, source_name="bad")
    conflict_preserved = any(c["kind"] == "token_id_conflict" for c in conf_rep["conflicts_preserved"])

    # Verified recombination of A and B into master!
    recomb, rep_a = merge_specialist(master, spec_a, source_name="spec_A")
    recomb, rep_b = merge_specialist(recomb, spec_b, source_name="spec_B")
    # Re-merge A again to verify deduplication (no double-import!)
    _, rep_a_dup = merge_specialist(recomb, spec_a, source_name="spec_A_dup")

    # Cross-specialist composition: solve y = (x^2 + 7) + 1/(x+53) on controls vs recombined master!
    cross_rows = _samples_1d(lambda v: (v * v + 7) + Fraction(1, v + 53))
    cross = {}
    for label, lr in (("master_before", master), ("spec_A_only", spec_a), ("spec_B_only", spec_b), ("recombined_master", recomb)):
        pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)
        bpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
        bpi.build(lr.graph.lib, lr.graph.domains)
        w = Work(400, 100000)
        sc = UnifiedScheduler(
            lr.graph.lib, lr.graph.domains, property_index=pi, posting_index=bpi,
            residual_join=True, req_driven_retrieval=True, goal_directed_complement=True,
            memoize_calls=True, dedupe_inverse=True,
        )
        expr, _ = sc.solve(cross_rows[:5], ("x",), work=w)
        ok = expr is not None and all(eval_math_expr(expr, e, lr.graph.lib) == y for e, y in cross_rows[5:])
        cross[label] = {"ok": ok, "ops": w.spent(), "evals": w.evaluated, "program": expr.pretty() if expr else None}

    return {
        "master_untouched_during_learning": master_untouched,
        "rollback_ok": rollback_ok,
        "conflict_preserved_ok": conflict_preserved,
        "merge_a_imported": len(rep_a["imported_tokens"]),
        "merge_b_imported": len(rep_b["imported_tokens"]),
        "remerge_a_deduped": len(rep_a_dup["imported_tokens"]) == 0,
        "cross_specialist_composition": cross,
    }


def run_unified_activation_and_snowball(master: ConsolidatingLearner, master_meta: dict) -> dict:
    """Gates 13, 15: Unified activation (direct + org + req_driven) & combined continual stream."""
    # 1. Unified activation comparison on n=32 reciprocal suite
    lr = ConsolidatingLearner(incremental=True)
    x = E("VAR", ("x",))
    for k in range(41, 73):
        rows = _samples_1d(lambda v, k=k: Fraction(1, v + k))
        lr.promote(f"r_{k}", E("DIV", (1, E("ADD", (x, k)))), ("x",), rows[5:])
    pi = HierarchicalPropertyIndex(lr.graph.lib, lr.graph.domains)
    bpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
    bpi.build(lr.graph.lib, lr.graph.domains)
    org_json = json.dumps(master.org_store.to_dict())

    tasks = [
        ("same_sub", lambda v, k: v * v - Fraction(1, v + k)),
        ("changed_add", lambda v, k: v * v + Fraction(1, v + k)),
        ("easy_poly", lambda v, k: v * v + v),
        ("direct_recip", lambda v, k: Fraction(1, v + k)),
    ]
    all_ids = set(pi.by_arity[1])
    unified_out = {}
    for arm in ("A_all_active", "C_req_driven", "D_passive_org", "E_direct_req", "F_unified_direct_org_req"):
        local_org = OrgStrategyStore.from_dict(json.loads(org_json)) if arm in ("D_passive_org", "F_unified_direct_org_req") else None
        tot_ops = 0
        tot_ok = 0
        for tname, fn in tasks:
            for k in (41, 72):
                rows = _samples_1d(lambda v, fn=fn, k=k: fn(v, k), xs=(-3, -1, 1, 3, 7, 9, 13))
                deact = frozenset() if arm == "A_all_active" else frozenset(all_ids - set(_goal_select(pi, rows[:5])))
                w = Work(400, 100000)
                sc = UnifiedScheduler(
                    lr.graph.lib, lr.graph.domains, recent_reserve=0, diversity_activation=True,
                    residual_join=True, memoize_calls=True, goal_directed_complement=True,
                    property_index=pi,
                    posting_index=bpi if arm != "A_all_active" else None,
                    direct_probe=(arm in ("E_direct_req", "F_unified_direct_org_req")),
                    req_driven_retrieval=(arm != "A_all_active"),
                    dedupe_inverse=(arm != "A_all_active"),
                    org_store=local_org,
                )
                expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=deact, resumable_activation=(arm != "A_all_active"))
                ok = expr is not None and all(eval_math_expr(expr, e, lr.graph.lib) == y for e, y in rows[5:])
                if local_org is not None:
                    local_org.commit_observation(m.activation_stats.get("pending_org_observation"), verified=ok, ops_spent=w.spent())
                tot_ops += w.spent()
                tot_ok += int(ok)
        unified_out[arm] = {"verified": f"{tot_ok}/8", "ops": tot_ops}

    # 2. Combined 12-task original stream (single solve, now WITH org_store!)
    batches = [
        [lambda x: x * x + 2 * x, lambda x: x * x - 2 * x, lambda x: (x + 1) ** 2, lambda x: x * x - 1],
        [lambda x: x ** 3 + x, lambda x: 2 * x * x + 3, lambda x: x * x + 3 * x, lambda x: x * x - 3 * x + 1],
        [lambda x: x ** 4 + x * x, lambda x: (x ** 3 + x) ** 2, lambda x: 3 * x + 1, lambda x: Fraction(1, x + 2)],
    ]
    stream_out = {}
    for arm in ("A_all_active", "F_combined_org_direct_req"):
        t0 = perf_counter()
        slr = ConsolidatingLearner(incremental=True)
        slr.org_store = OrgStrategyStore() if arm != "A_all_active" else None
        spi = HierarchicalPropertyIndex()
        sbpi = BehavioralPostingIndex(coords=(-3, -1, 1), prefix_len=3)
        tot_ops = 0
        tot_ok = 0
        block_ops = []
        for bi, batch in enumerate(batches):
            bops = 0
            for ji, fn in enumerate(batch):
                rows = _samples_1d(fn)
                deact = frozenset() if arm == "A_all_active" else frozenset(set(spi.by_arity[1]) - set(_goal_select(spi, rows[:5])))
                w = Work(400, 100000)
                sc = UnifiedScheduler(
                    slr.graph.lib, slr.graph.domains, recent_reserve=0, diversity_activation=True,
                    residual_join=True, memoize_calls=True, goal_directed_complement=bool(spi.by_arity[1]),
                    property_index=spi,
                    posting_index=sbpi if arm != "A_all_active" else None,
                    direct_probe=(arm != "A_all_active"),
                    req_driven_retrieval=(arm != "A_all_active"),
                    dedupe_inverse=(arm != "A_all_active"),
                    org_store=slr.org_store,
                )
                expr, m = sc.solve(rows[:5], ("x",), work=w, deactivated=deact, resumable_activation=(arm != "A_all_active"))
                ok = expr is not None and all(eval_math_expr(expr, e, slr.graph.lib) == y for e, y in rows[5:])
                if slr.org_store is not None:
                    slr.org_store.commit_observation(m.activation_stats.get("pending_org_observation"), verified=ok, ops_spent=w.spent())
                if ok:
                    tot_ok += 1
                    tid = slr.promote(f"s{bi}_{ji}", expr, ("x",), rows[5:])
                    if tid and tid not in spi.by_arity[1]:
                        spi.add_token(tid, slr.graph.lib.tokens[tid], slr.graph.lib, "number")
                        sbpi.add_token(tid, slr.graph.lib.tokens[tid], slr.graph.lib, "number")
                bops += w.spent()
            block_ops.append(bops)
            tot_ops += bops
        stream_out[arm] = {
            "verified": f"{tot_ok}/12",
            "block_ops": block_ops,
            "search_ops": tot_ops,
            "lifecycle_ms": round((perf_counter() - t0) * 1000.0, 2),
        }

    return {"unified_n32": unified_out, "combined_stream_12": stream_out}


def main() -> None:
    master, master_meta = build_master_intelligence()
    ext_comp = run_extraction_and_compression(master, master_meta)
    recon = run_reconstruction_and_demand_retrieval(master, master_meta)
    recomb = run_specialist_learning_and_recombination(master, master_meta)
    uni_snow = run_unified_activation_and_snowball(master, master_meta)

    report = {
        "cycle": 52,
        "master": {k: v for k, v in master_meta.items() if k != "ids"},
        "extraction_and_compression": ext_comp,
        "reconstruction_and_demand": recon,
        "specialist_recombination": recomb,
        "unified_and_snowball": uni_snow,
    }
    docs = Path("docs")
    docs.mkdir(exist_ok=True)
    (docs / "concept_autoresearch_cycle52.json").write_text(json.dumps(report, indent=2) + "\n")
    (docs / "concept_cycle52_extraction.json").write_text(json.dumps(ext_comp["specialists"], indent=2) + "\n")
    (docs / "concept_cycle52_compression.json").write_text(json.dumps(ext_comp["compression_curve"], indent=2) + "\n")
    (docs / "concept_cycle52_reconstruction.json").write_text(json.dumps(recon, indent=2) + "\n")
    (docs / "concept_cycle52_recombination.json").write_text(json.dumps(recomb, indent=2) + "\n")
    (docs / "concept_cycle52_snowball.json").write_text(json.dumps(uni_snow, indent=2) + "\n")

    print(f"=== MASTER === tokens={master_meta['master_tokens']} bytes={master_meta['master_bytes']} org={master_meta['org_strategies']} unverified_rejected={master_meta['org_unverified_rejected']}")
    print("=== SPECIALISTS ===")
    for k, v in ext_comp["specialists"].items():
        print(f"  {k:9s} | tok={v['retained_tokens']:2d}/{master_meta['master_tokens']} | {v['bytes']:4d} B ({v['pct_of_master']:4.1f}%) | org={v['org_retained']} | exec={v['restore_exec_ok']} | persist_org={v['org_persisted_ok']}")
    print(f"  posting_invalidation_ok={ext_comp['posting_invalidation_ok']}")
    print("=== COMPRESSION CURVE ===")
    for row in ext_comp["compression_curve"]:
        print(f"  {row['target_pct']:3d}% (cap={row['max_bytes']:4d} B) | feasible={str(row['feasible']):5s} | tok={row['retained_tokens']:2d} | {row['actual_bytes']:4d} B")
    print("=== RECONSTRUCTION & DEMAND RETRIEVAL ===")
    print(f"  without_org={recon['local_reconstruction']['without_org']} | with_org={recon['local_reconstruction']['with_org']} | saved={recon['org_saved_ops']} ops")
    print(f"  demand_retrieval={recon['demand_retrieval']}")
    print("=== SPECIALIST LEARNING & RECOMBINATION ===")
    print(f"  untouched={recomb['master_untouched_during_learning']} | rollback={recomb['rollback_ok']} | conflict={recomb['conflict_preserved_ok']} | dedup={recomb['remerge_a_deduped']}")
    for k, v in recomb["cross_specialist_composition"].items():
        print(f"  cross[{k:18s}]: ok={v['ok']} ops={v['ops']}")
    print("=== UNIFIED ACTIVATION (n=32) ===")
    for k, v in uni_snow["unified_n32"].items():
        print(f"  {k:26s} | {v['verified']} | ops={v['ops']}")
    print("=== COMBINED STREAM (12 tasks) ===")
    for k, v in uni_snow["combined_stream_12"].items():
        print(f"  {k:26s} | {v['verified']} | ops={v['search_ops']} {v['block_ops']} | {v['lifecycle_ms']} ms")


if __name__ == "__main__":
    main()
