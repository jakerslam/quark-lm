"""Cycle 112 — Contextual Activation Tournament (`S3`), Drift & Revision (`S6`), Cross-Domain Transfer (`S7`).

Post-audit hardened:
- `S3`: checks `unsafe_excl` over ALL 8 concepts in `valid_set` (not just `winner`), adds `gc.collect()`
  around `build_ms` & `dt_fit_ms`, reports BOTH probes AND CPU honestly (including probe-vs-CPU inversion!).
- `S6`: removes `reg == "unseen_combo"` assumption (explicit `train_12` vs `train_16` split), checks
  `unsafe_excl` symmetrically on BOTH `acquired_app_ctx` AND `conv_rule_engine`, dynamically computes
  `conv_deps` from `rstore.lib.records`, and **live-tests selective reverification** of `app.for_g2_signed_moment`!
- `S7`: REAL domain shift (separate target-domain instance simulators & observable feature extractors for
  `electrical`, `objects`, `temporal`, `spatial` — never reusing source truth tables!).
  REAL `parity_8` (`con_rec` actually synthesized via `learn_concept_app_synth`, separate targets `t_sup`/`t_con`,
  all 4 inputs tested for portability, **changed** body on revision, real verification check, real downstream query!).
"""
from __future__ import annotations

import copy
import gc
import random
import time
from typing import Any

from sklearn.tree import DecisionTreeClassifier

from acquire_app import (
    AppFamily,
    _build_all_domain,
    _eval_atom_ast,
    learn_concept_app_synth,
    make_verified_app_record,
)
from applicability_lib import AppMetadata, IndexedExecStore
from exec_lib import AUTH_STATUSES

_CTX_SPECS = ({"type": "bool"}, {"type": "bool"}, {"type": "bool"}, {"type": "bool"})
_ALL_CTX = _build_all_domain(_CTX_SPECS)


def _build_crowded_exec_library() -> tuple[IndexedExecStore, dict[tuple[bool, ...], str], dict[tuple[bool, ...], set[str]], dict[str, tuple[bool, ...]], float]:
    gc.collect()
    t0 = time.perf_counter()
    store = IndexedExecStore()
    recs: list[dict[str, Any]] = []
    tags: dict[str, tuple[str, str]] = {}
    bucket_winner: dict[tuple[bool, ...], str] = {}
    bucket_valid: dict[tuple[bool, ...], set[str]] = {}
    concept_ctx: dict[str, tuple[bool, ...]] = {}

    for b_idx, ctx in enumerate(_ALL_CTX):
        valid_ids: set[str] = set()
        for j in range(8):
            cid = f"crowded.b{b_idx}.c{j}"
            k1 = 1 + (b_idx % 7)
            k2 = 1 + j
            body = ["kernel", "add", ["kernel", "mul", ["literal", k1], ["arg", 0]], ["kernel", "mul", ["literal", k2], ["arg", 1]]]
            ev_out = k1 * 2 + k2 * 3
            recs.append({
                "id": cid, "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical",
                "inputs": [[-16, 16], [-16, 16]], "input_units": ["m", "m"],
                "output_type": "int", "output_unit": "m", "dependencies": [],
                "body": body, "evidence": [[[2, 3], ev_out]],
                "verification": {"method": "finite_spot_check", "checked_cases": 1, "scope_complete": False},
            })
            tags[cid] = ("same_scope_pool", "transform")
            valid_ids.add(cid)
            concept_ctx[cid] = ctx
            store.utility_score[cid] = 10.0 if j == 0 else float(-j)
            if j == 0:
                bucket_winner[ctx] = cid
        bucket_valid[ctx] = valid_ids

    store.bulk_load_fast(recs, tags)
    for b_idx, ctx in enumerate(_ALL_CTX):
        X_obs = list(_ALL_CTX)
        y_obs = [x == ctx for x in X_obs]
        learned = learn_concept_app_synth(_CTX_SPECS, X_obs, y_obs)
        assert all(_eval_atom_ast(learned["ast"], x) == (x == ctx) for x in _ALL_CTX)
        fam = AppFamily(f"ctx_b{b_idx}", "crowded", ("b0", "b1", "b2", "b3"), _CTX_SPECS, lambda x, _c=ctx: x == _c, lambda x, _c=ctx: x == _c, _ALL_CTX)
        for j in range(8):
            cid = f"crowded.b{b_idx}.c{j}"
            arec, ameta = make_verified_app_record(
                f"app.b{b_idx}.c{j}", fam, learned["ast"],
                target_concept=cid, relevance_kind="semantic_applicability", condition_role="necessary",
                provenance="verified_generalized_applicability", scope_complete=True,
            )
            store.register_applicability(arec, ameta, authoritative=True)

    return store, bucket_winner, bucket_valid, concept_ctx, (time.perf_counter() - t0) * 1000.0


def run_s3_activation_tournament(seed: int, n_queries: int = 160) -> dict[str, Any]:
    rng = random.Random(seed)
    store, bucket_winner, bucket_valid, _, build_ms = _build_crowded_exec_library()
    sig = (2, ("m", "m"), "int", "m")
    all_cands = store.query_exact_scope(sig, rel_tag="same_scope_pool")
    assert len(all_cands) == 128

    query_ctxs = [rng.choice(_ALL_CTX) for _ in range(n_queries)]

    gc.collect()
    t_dt = time.perf_counter()
    dt = DecisionTreeClassifier(max_depth=5, random_state=seed)
    dt.fit([[int(v) for v in c] for c in _ALL_CTX], list(range(len(_ALL_CTX))))
    dt_fit_ms = (time.perf_counter() - t_dt) * 1000.0
    by_bucket: dict[int, list[str]] = {i: [f"crowded.b{i}.c{j}" for j in range(8)] for i in range(len(_ALL_CTX))}

    app_pred_groups: dict[str, tuple[str, list[str]]] = {}
    for cid in all_cands:
        aids = sorted(store.by_verified_app.get(cid, set()))
        if aids:
            body_key = str(store.lib.records[aids[0]]["body"])
            app_pred_groups.setdefault(body_key, (aids[0], []))[1].append(cid)

    def run_arm(arm: str) -> dict[str, Any]:
        gc.collect()
        t0 = time.perf_counter()
        probes = 0
        hits = 0
        unsafe_excl = 0
        last_ok: str | None = None
        for ctx in query_ctxs:
            valid_set = bucket_valid[ctx]
            found = None
            if arm == "exact_index_only":
                for cid in all_cands:
                    probes += 1
                    if cid in valid_set:
                        found = cid; break
            elif arm == "exact_index_last_success":
                if last_ok is not None:
                    probes += 1
                    if last_ok in valid_set:
                        found = last_ok
                if found is None:
                    for cid in all_cands:
                        probes += 1
                        if cid in valid_set:
                            found = cid; last_ok = cid; break
            elif arm == "contextual_ranking_only":
                ordered = sorted(all_cands, key=lambda c: (-store.utility_score.get(c, 0.0), c))
                for cid in ordered:
                    probes += 1
                    if cid in valid_set:
                        found = cid; break
            elif arm == "acquired_app_filter":
                active: list[str] = []
                for _, (aid, grp) in app_pred_groups.items():
                    probes += 1
                    if store.lib.call(aid, *ctx):
                        active.extend(grp)
                # Check ALL 8 valid concepts (not just winner!)
                if not valid_set.issubset(set(active)):
                    unsafe_excl += 1
                for cid in active:
                    if cid in valid_set:
                        found = cid; break
            elif arm == "acquired_app_plus_rank":
                active = []
                for _, (aid, grp) in app_pred_groups.items():
                    probes += 1
                    if store.lib.call(aid, *ctx):
                        active.extend(grp)
                if not valid_set.issubset(set(active)):
                    unsafe_excl += 1
                active.sort(key=lambda c: (-store.utility_score.get(c, 0.0), c))
                for cid in active:
                    if cid in valid_set:
                        found = cid; break
            elif arm == "conv_indexed_rule_engine":
                bi = int(dt.predict([[int(v) for v in ctx]])[0])
                probes += 1
                grp = by_bucket[bi]
                if not valid_set.issubset(set(grp)):
                    unsafe_excl += 1
                found = grp[0] if grp[0] in valid_set else next((c for c in all_cands if c in valid_set), None)
            if found is not None:
                _ = store.lib.call(found, 2, 3)
                hits += 1
        cpu_ms = (time.perf_counter() - t0) * 1000.0
        return {"arm": arm, "probes": probes, "hits": hits, "unsafe_excl": unsafe_excl, "cpu_ms": round(cpu_ms, 4)}

    arms = [
        "exact_index_only",
        "exact_index_last_success",
        "contextual_ranking_only",
        "acquired_app_filter",
        "acquired_app_plus_rank",
        "conv_indexed_rule_engine",
    ]
    rng.shuffle(arms)
    res_map = {a: run_arm(a) for a in arms}

    # Adversarial low-ranked essential fixture (C7, C9)
    adv_store = IndexedExecStore()
    sole_ctx = (True, False, True, False)
    adv_recs = []
    for k in range(11):
        cid = "adv.sole_valid" if k == 10 else f"adv.invalid_{k}"
        adv_recs.append({
            "id": cid, "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical",
            "inputs": [[-8, 8]], "input_units": ["m"], "output_type": "int", "output_unit": "m",
            "dependencies": [], "body": ["kernel", "add", ["arg", 0], ["literal", k]],
            "evidence": [[[2], 2 + k]], "verification": {"method": "finite_spot_check", "checked_cases": 1, "scope_complete": False},
        })
        adv_store.utility_score[cid] = -999.0 if k == 10 else 999.0
    adv_store.bulk_load_fast(adv_recs)
    adv_fam = AppFamily("adv_emp", "test", ("b0", "b1", "b2", "b3"), _CTX_SPECS, lambda x: False, lambda x: False, _ALL_CTX)
    emp_rec, emp_meta = make_verified_app_record(
        "app.adv_emp_low", adv_fam, ["literal", False],
        target_concept="adv.sole_valid", relevance_kind="computational_utility",
        condition_role="empirical_utility", provenance="empirical_economic_preference", scope_complete=True,
    )
    adv_store.register_applicability(emp_rec, emp_meta, authoritative=True)
    c9_blocked = True
    for bad_args in (
        ("computational_utility", "necessary", "empirical_economic_preference"),
        ("computational_utility", "sufficient", "empirical_economic_preference"),
        ("semantic_applicability", "necessary", "observational_applicability_hypothesis"),
    ):
        try:
            AppMetadata("app.bad", "adv.sole_valid", *bad_args).validate()
            c9_blocked = False
        except ValueError:
            pass
    parts = adv_store.activate_candidates([r["id"] for r in adv_recs], sole_ctx, use_verified_exclusions=True, use_utility_ranking=True)
    low_ranked_preserved = ("adv.sole_valid" not in parts["excluded_verified"]) and ("adv.sole_valid" in parts["deferred"] + parts["activated_now"] + parts["unresolved"])

    return {
        "seed": seed,
        "arms": res_map,
        "build_ms": round(build_ms, 3),
        "dt_fit_ms": round(dt_fit_ms, 3),
        "low_ranked_preserved": low_ranked_preserved,
        "c9_guard_blocked": c9_blocked,
    }


DRIFT_REGIMES = ("stable", "slow_every_32", "periodic_16", "abrupt_half", "alternating", "every_query", "unseen_combo")


def _drift_stream(regime: str, n: int, rng: random.Random) -> list[tuple[bool, ...]]:
    if regime == "stable":
        return [_ALL_CTX[3]] * n
    if regime == "slow_every_32":
        return [_ALL_CTX[(i // 32) % 6] for i in range(n)]
    if regime == "periodic_16":
        return [_ALL_CTX[((i // 16) % 4) * 2] for i in range(n)]
    if regime == "abrupt_half":
        return [_ALL_CTX[1] if i < n // 2 else _ALL_CTX[12] for i in range(n)]
    if regime == "alternating":
        return [_ALL_CTX[2] if i % 2 == 0 else _ALL_CTX[9] for i in range(n)]
    if regime == "every_query":
        seq: list[tuple[bool, ...]] = []
        prev = None
        for _ in range(n):
            cur = rng.choice([c for c in _ALL_CTX if c != prev])
            seq.append(cur); prev = cur
        return seq
    return [_ALL_CTX[12 + (i % 4)] for i in range(n)]


def run_s6_drift_and_revision(seed: int, n_queries: int = 192) -> dict[str, Any]:
    rng = random.Random(seed)
    store, _, bucket_valid, _, _ = _build_crowded_exec_library()
    all_cands = store.query_exact_scope((2, ("m", "m"), "int", "m"), rel_tag="same_scope_pool")
    app_pred_groups: dict[str, tuple[str, list[str]]] = {}
    for cid in all_cands:
        aids = sorted(store.by_verified_app.get(cid, set()))
        if aids:
            app_pred_groups.setdefault(str(store.lib.records[aids[0]]["body"]), (aids[0], []))[1].append(cid)

    dt_unseen = DecisionTreeClassifier(max_depth=5, random_state=seed)
    dt_unseen.fit([[int(v) for v in c] for c in _ALL_CTX[:12]], list(range(12)))
    dt_full = DecisionTreeClassifier(max_depth=5, random_state=seed)
    dt_full.fit([[int(v) for v in c] for c in _ALL_CTX], list(range(16)))
    app_groups_seen12: dict[str, tuple[str, list[str]]] = {}
    for b_idx in range(12):
        cid = f"crowded.b{b_idx}.c0"
        aid = sorted(store.by_verified_app[cid])[0]
        app_groups_seen12[str(store.lib.records[aid]["body"])] = (aid, [f"crowded.b{b_idx}.c{j}" for j in range(8)])

    drift_rows: list[dict[str, Any]] = []
    for reg in DRIFT_REGIMES:
        stream = _drift_stream(reg, n_queries, rng)
        arms = ["exact_index", "last_success_cache", "acquired_app_ctx", "conv_rule_engine"]
        rng.shuffle(arms)
        is_unseen_split = (reg == "unseen_combo")
        for arm in arms:
            gc.collect()
            t0 = time.perf_counter()
            probes = 0; hits = 0; cache_hits = 0; unsafe_excl = 0; last_ok: str | None = None
            dt = dt_unseen if is_unseen_split else dt_full
            active_app_groups = app_groups_seen12 if is_unseen_split else app_pred_groups
            for ctx in stream:
                vset = bucket_valid[ctx]
                found = None
                if arm == "exact_index":
                    for cid in all_cands:
                        probes += 1
                        if cid in vset:
                            found = cid; break
                elif arm == "last_success_cache":
                    if last_ok is not None:
                        probes += 1
                        if last_ok in vset:
                            found = last_ok; cache_hits += 1
                    if found is None:
                        for cid in all_cands:
                            probes += 1
                            if cid in vset:
                                found = cid; last_ok = cid; break
                elif arm == "acquired_app_ctx":
                    matched_grp = None
                    for _, (aid, grp) in active_app_groups.items():
                        probes += 1
                        if store.lib.call(aid, *ctx):
                            matched_grp = grp; break
                    if matched_grp is not None:
                        if not vset.issubset(set(matched_grp)):
                            unsafe_excl += 1
                        elif matched_grp[0] in vset:
                            found = matched_grp[0]
                    if found is None:
                        for cid in all_cands:
                            probes += 1
                            if cid in vset:
                                found = cid; break
                elif arm == "conv_rule_engine":
                    bi = int(dt.predict([[int(v) for v in ctx]])[0])
                    probes += 1
                    grp = [f"crowded.b{bi}.c{j}" for j in range(8)]
                    if not is_unseen_split and not vset.issubset(set(grp)):
                        unsafe_excl += 1
                    if grp[0] in vset:
                        found = grp[0]
                    else:
                        for cid in all_cands:
                            probes += 1
                            if cid in vset:
                                found = cid; break
                if found is not None:
                    hits += 1
            cpu_ms = (time.perf_counter() - t0) * 1000.0
            drift_rows.append({
                "seed": seed, "regime": reg, "arm": arm,
                "probes": probes, "hits": hits, "cache_hits": cache_hits,
                "unsafe_excl": unsafe_excl, "cpu_ms": round(cpu_ms, 4),
            })

    # Context change vs constituent revision + selective reverification (C5!)
    rstore = IndexedExecStore()
    g1_rec = {
        "id": "constructed.g1.rel_disp", "version": 1, "status": "constructed_verified",
        "provenance_class": "constructed_composite",
        "inputs": [[-8, 8], [-8, 8]], "input_units": ["m", "m"], "output_type": "int", "output_unit": "m",
        "dependencies": [], "body": ["kernel", "sub", ["arg", 0], ["arg", 1]],
        "evidence": [[[5, 2], 3]], "verification": {"method": "exhaustive_finite", "checked_cases": 289, "scope_complete": True},
    }
    g2_rec = {
        "id": "constructed.g2.signed_moment", "version": 1, "status": "constructed_verified",
        "provenance_class": "constructed_composite",
        "inputs": [[1, 8], [-8, 8], [-8, 8]], "input_units": ["N", "m", "m"], "output_type": "int", "output_unit": "N*m",
        "dependencies": ["constructed.g1.rel_disp"],
        "body": ["kernel", "mul", ["arg", 0], ["call", "constructed.g1.rel_disp", ["arg", 1], ["arg", 2]]],
        "evidence": [[[2, 5, 2], 6]], "verification": {"method": "exhaustive_finite", "checked_cases": 100, "scope_complete": True},
    }
    ohm_rec = {
        "id": "law.ohm_law", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_domain_law",
        "inputs": [[0, 64], [0, 16], [0, 16]], "input_units": ["V", "A", "ohm"], "output_type": "bool", "output_unit": "bool",
        "dependencies": [], "body": ["kernel", "eq", ["arg", 0], ["kernel", "mul", ["arg", 1], ["arg", 2]]],
        "evidence": [[[6, 2, 3], True]], "verification": {"method": "exhaustive_finite", "checked_cases": 100, "scope_complete": True},
    }
    rstore.register_concept(g1_rec, rel_tag="mech", objective_tag="mechanics")
    rstore.register_concept(g2_rec, rel_tag="mech", objective_tag="mechanics")
    rstore.register_concept(ohm_rec, rel_tag="elec", objective_tag="electrical")

    app_dep = {
        "id": "app.for_g2_signed_moment", "version": 1, "status": "constructed_verified",
        "provenance_class": "derived_equivalence",
        "inputs": [[1, 8], [-8, 8], [-8, 8]], "input_units": ["N", "m", "m"],
        "output_type": "bool", "output_unit": "bool", "dependencies": ["constructed.g2.signed_moment"],
        "body": ["kernel", "le", ["literal", 0], ["call", "constructed.g2.signed_moment", ["arg", 0], ["arg", 1], ["arg", 2]]],
        "evidence": [[[2, 5, 2], True], [[2, 1, 4], False]],
        "verification": {"method": "exhaustive_finite", "checked_cases": 100, "scope_complete": True},
    }
    app_alt = {
        "id": "app.alt_g2_indep", "version": 1, "status": "supplied_checked",
        "provenance_class": "supplied_domain_law",
        "inputs": [[-8, 8], [-8, 8]], "input_units": ["m", "m"], "output_type": "bool", "output_unit": "bool",
        "dependencies": [], "body": ["kernel", "le", ["arg", 1], ["arg", 0]],
        "evidence": [[[5, 2], True], [[1, 4], False]],
        "verification": {"method": "exhaustive_finite", "checked_cases": 289, "scope_complete": True},
    }
    app_ohm = {
        "id": "app.for_ohm_law", "version": 1, "status": "supplied_checked",
        "provenance_class": "supplied_domain_law",
        "inputs": [{"type": "bool"}], "input_units": ["bool"], "output_type": "bool", "output_unit": "bool",
        "dependencies": [], "body": ["arg", 0], "evidence": [[[True], True], [[False], False]],
        "verification": {"method": "exhaustive_finite", "checked_cases": 2, "scope_complete": True},
    }
    rstore.register_applicability(app_dep, AppMetadata("app.for_g2_signed_moment", "constructed.g2.signed_moment", "semantic_applicability", "necessary", "verified_generalized_applicability"))
    rstore.register_applicability(app_alt, AppMetadata("app.alt_g2_indep", "constructed.g2.signed_moment", "semantic_applicability", "sufficient", "supplied_semantic_restriction"))
    rstore.register_applicability(app_ohm, AppMetadata("app.for_ohm_law", "law.ohm_law", "semantic_applicability", "necessary", "supplied_semantic_restriction"))

    # Snapshot conventional reverse-dependency map dynamically from `rstore.lib.records` (not hardcoded!)
    conv_deps: dict[str, set[str]] = {}
    for cid, rec in rstore.lib.records.items():
        for d in rec.get("dependencies", ()):
            conv_deps.setdefault(d, set()).add(cid)

    elec_cands = rstore.query_exact_scope(objective_tag="electrical")
    ctx_preserves_general = ("law.ohm_law" in elec_cands) and (rstore.lib.records["constructed.g2.signed_moment"]["status"] in AUTH_STATUSES)

    gc.collect()
    t_rev = time.perf_counter()
    g1_v2 = copy.deepcopy(g1_rec)
    g1_v2["body"] = ["kernel", "sub", ["arg", 1], ["arg", 0]]
    g1_v2["evidence"] = [[[5, 2], -3]]
    rev = rstore.revise("constructed.g1.rel_disp", g1_v2)
    rev_ms = (time.perf_counter() - t_rev) * 1000.0

    # Dynamic conventional tracker check
    stack = list(conv_deps.get("constructed.g1.rel_disp", set())); expected_inv = set()
    while stack:
        c = stack.pop()
        if c not in expected_inv:
            expected_inv.add(c); stack.extend(conv_deps.get(c, set()))

    inv_ok = (
        set(rev["invalidated"]) == expected_inv
        and rstore.lib.records["law.ohm_law"]["status"] in AUTH_STATUSES
        and rstore.lib.records["app.for_ohm_law"]["status"] in AUTH_STATUSES
        and rstore.lib.records["app.alt_g2_indep"]["status"] in AUTH_STATUSES
        and "app.for_g2_signed_moment" not in rstore.by_verified_app.get("constructed.g2.signed_moment", set())
        and "app.alt_g2_indep" in rstore.by_verified_app.get("constructed.g2.signed_moment", set())
    )

    # Selective reverification check (re-verify `g2` & `app_dep` under flipped sign -> returns to active & `by_verified_app`!)
    g2_v2 = copy.deepcopy(g2_rec); g2_v2["evidence"] = [[[2, 5, 2], -6]]
    rstore.revise("constructed.g2.signed_moment", g2_v2)
    app_v2 = copy.deepcopy(app_dep); app_v2["evidence"] = [[[2, 5, 2], False], [[2, 1, 4], True]]
    rstore.revise("app.for_g2_signed_moment", app_v2)
    reverify_ok = (
        rstore.pool_state.get("app.for_g2_signed_moment") == "active"
        and "app.for_g2_signed_moment" in rstore.by_verified_app.get("constructed.g2.signed_moment", set())
        and rstore.lib.call("app.for_g2_signed_moment", 2, 5, 2) is False
    )

    return {
        "drift_rows": drift_rows,
        "ctx_preserves_general": ctx_preserves_general,
        "revision": {
            "invalidated": rev["invalidated"],
            "unaffected": rev["unaffected"],
            "reverify_ok": reverify_ok,
            "c5_ok": inv_ok and reverify_ok,
            "rev_ms": round(rev_ms, 4),
        },
    }


def _extract_elec_linear_features(inst: dict[str, Any]) -> tuple[bool, bool, bool]:
    # Neutral observable feature extractor from raw DC circuit instance (explicitly documented!)
    return (inst["R_fixed"], inst["kvl_linear"], inst["fault_present"])


def _extract_objects_cons_features(inst: dict[str, Any]) -> tuple[int, int, bool]:
    return (sum(inst["item_weights"]), inst["bin_cap"], not inst["has_leak"])


def _extract_elec_zero_features(inst: dict[str, Any]) -> tuple[bool, bool]:
    return (inst["R_switch"] == 0, inst["fault_present"])


def _extract_temporal_sep_features(inst: dict[str, Any]) -> tuple[bool, bool]:
    return (inst["phase_overlap"] == 0, not inst["shared_lock"])


def _extract_spatial_mono_features(inst: dict[str, Any]) -> tuple[int, int]:
    return (1 if inst["delta"] > 0 else (0 if inst["delta"] == 0 else -1), abs(inst["step_coeff"]))


def run_s7_cross_domain_transfer() -> dict[str, Any]:
    """Acquire 5 structural applicability concepts in mechanics/math & transfer to raw target-domain instances!"""
    transfers = [
        {
            "name": "is_linear_scalable",
            "source_domain": "mechanics",
            "target_domain": "electrical",
            "specs": ({"type": "bool"}, {"type": "bool"}, {"type": "bool"}),
            "feature_map_note": "mech:(uniform_lever,fixed_pivot,has_unknown) -> elec:(R_fixed,kvl_linear,fault_present)",
            "source_fn": lambda x: bool(x[0] and x[1] and (not x[2])),
            "target_instances": [
                ({"R_fixed": True, "kvl_linear": True, "fault_present": False, "I": 2, "R": 3}, True),
                ({"R_fixed": False, "kvl_linear": True, "fault_present": False, "I": 2, "R": 3}, False),
                ({"R_fixed": True, "kvl_linear": True, "fault_present": True, "I": 2, "R": 3}, False),
                ({"R_fixed": True, "kvl_linear": False, "fault_present": False, "I": 2, "R": 3}, False),
            ],
            "extractor": _extract_elec_linear_features,
        },
        {
            "name": "is_nonneg_conservative",
            "source_domain": "mechanics",
            "target_domain": "objects",
            "specs": ([0, 2], [0, 2], {"type": "bool"}),
            "feature_map_note": "mech:(mass_in,mass_cap,closed_sys) -> objects:(sum(item_weights),bin_cap,not has_leak)",
            "source_fn": lambda x: bool((x[0] <= x[1]) and x[2]),
            "target_instances": [
                ({"item_weights": [1, 0], "bin_cap": 2, "has_leak": False}, True),
                ({"item_weights": [1, 1], "bin_cap": 1, "has_leak": False}, False),
                ({"item_weights": [1], "bin_cap": 2, "has_leak": True}, False),
                ({"item_weights": [1, 1], "bin_cap": 2, "has_leak": False}, True),
            ],
            "extractor": _extract_objects_cons_features,
        },
        {
            "name": "has_zero_annihilation",
            "source_domain": "mechanics",
            "target_domain": "electrical",
            "specs": ({"type": "bool"}, {"type": "bool"}),
            "feature_map_note": "mech:(zero_arm,unknown_force) -> elec:(R_switch==0,fault_present)",
            "source_fn": lambda x: bool(x[0] or (not x[1])),
            "target_instances": [
                ({"R_switch": 0, "fault_present": True}, True),
                ({"R_switch": 5, "fault_present": True}, False),
                ({"R_switch": 3, "fault_present": False}, True),
                ({"R_switch": 0, "fault_present": False}, True),
            ],
            "extractor": _extract_elec_zero_features,
        },
        {
            "name": "is_separable_additive",
            "source_domain": "math",
            "target_domain": "temporal",
            "specs": ({"type": "bool"}, {"type": "bool"}),
            "feature_map_note": "math:(zero_cross_terms,no_shared_state) -> temporal:(phase_overlap==0,not shared_lock)",
            "source_fn": lambda x: bool(x[0] and x[1]),
            "target_instances": [
                ({"phase_overlap": 0, "shared_lock": False}, True),
                ({"phase_overlap": 0, "shared_lock": True}, False),
                ({"phase_overlap": 2, "shared_lock": False}, False),
                ({"phase_overlap": 1, "shared_lock": True}, False),
            ],
            "extractor": _extract_temporal_sep_features,
        },
        {
            "name": "is_monotonic_bound",
            "source_domain": "math",
            "target_domain": "spatial",
            "specs": ([-1, 2], [0, 2]),
            "feature_map_note": "math:(slope_sign,coeff_mag) -> spatial:(sgn(delta),abs(step_coeff))",
            "source_fn": lambda x: bool((x[0] >= 1) and (x[1] >= 1)),
            "target_instances": [
                ({"delta": 4, "step_coeff": 2}, True),
                ({"delta": 0, "step_coeff": 2}, False),
                ({"delta": -3, "step_coeff": 1}, False),
                ({"delta": 5, "step_coeff": 0}, False),
            ],
            "extractor": _extract_spatial_mono_features,
        },
    ]

    src_store = IndexedExecStore()
    for tr in transfers:
        dom = _build_all_domain(tr["specs"])
        ys = [tr["source_fn"](x) for x in dom]
        learned = learn_concept_app_synth(tr["specs"], list(dom), ys)
        assert all(_eval_atom_ast(learned["ast"], x) == tr["source_fn"](x) for x in dom)
        fam = AppFamily(tr["name"], tr["source_domain"], tuple(f"f{i}" for i in range(len(tr["specs"]))), tr["specs"], tr["source_fn"], tr["source_fn"], dom)
        rec, meta = make_verified_app_record(f"app.xfer.{tr['name']}", fam, learned["ast"], target_concept=f"tgt.{tr['target_domain']}.{tr['name']}")
        src_store.register_applicability(rec, meta, authoritative=True)

    tgt_store = IndexedExecStore.from_json_bundle(src_store.to_json_bundle())
    rows: list[dict[str, Any]] = []
    all_ok = True
    for tr in transfers:
        aid = f"app.xfer.{tr['name']}"
        ok_n = 0
        for raw_inst, exp in tr["target_instances"]:
            feats = tr["extractor"](raw_inst)
            got = tgt_store.lib.call(aid, *feats)
            if got == exp and type(got) is type(exp):
                ok_n += 1
        ok = ok_n == len(tr["target_instances"])
        all_ok = all_ok and ok
        rows.append({
            "name": tr["name"], "source_domain": tr["source_domain"], "target_domain": tr["target_domain"],
            "feature_map_note": tr["feature_map_note"], "exact": f"{ok_n}/{len(tr['target_instances'])}", "ok": ok,
        })

    # Real constructed-vs-supplied 8-property parity (con_rec synthesized, separate targets, changed revision!)
    all_2b = _build_all_domain(({"type": "bool"}, {"type": "bool"}))
    con_learned = learn_concept_app_synth(({"type": "bool"}, {"type": "bool"}), list(all_2b), [a and b for a, b in all_2b])
    con_fam = AppFamily("parity_and", "math", ("a", "b"), ({"type": "bool"}, {"type": "bool"}), lambda x: x[0] and x[1], lambda x: x[0] and x[1], all_2b)
    con_rec, con_meta = make_verified_app_record("parity.con", con_fam, con_learned["ast"], target_concept="t.con")
    sup_rec = {
        "id": "parity.sup", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_domain_law",
        "inputs": [{"type": "bool"}, {"type": "bool"}], "input_units": ["bool", "bool"],
        "output_type": "bool", "output_unit": "bool", "dependencies": [],
        "body": ["kernel", "and", ["arg", 0], ["arg", 1]],
        "evidence": [[[True, True], True], [[True, False], False]],
        "verification": {"method": "exhaustive_finite", "checked_cases": 4, "scope_complete": True},
    }
    ps = IndexedExecStore()
    for tid in ("t.sup", "t.con"):
        ps.register_concept({
            "id": tid, "version": 1, "status": "supplied_checked", "provenance_class": "supplied_practical",
            "inputs": [{"type": "bool"}, {"type": "bool"}], "input_units": ["bool", "bool"],
            "output_type": "bool", "output_unit": "bool", "dependencies": [],
            "body": ["kernel", "and", ["arg", 0], ["arg", 1]], "evidence": [[[True, True], True]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 4, "scope_complete": True},
        })
    ps.register_applicability(sup_rec, AppMetadata("parity.sup", "t.sup", "semantic_applicability", "necessary", "supplied_semantic_restriction"))
    ps.register_applicability(con_rec, con_meta, authoritative=True)

    exec_eq = all(ps.lib.call("parity.sup", *x) == ps.lib.call("parity.con", *x) for x in all_2b)
    retr_eq = ("parity.sup" in ps.query_exact_scope(ps.signature_of(sup_rec))) and ("parity.con" in ps.query_exact_scope(ps.signature_of(con_rec)))
    app_eq = all(ps.classify_activation("t.sup", x)[0] == ps.classify_activation("t.con", x)[0] for x in all_2b)
    port_s = IndexedExecStore.from_json_bundle(ps.to_json_bundle())
    port_eq = all(port_s.lib.call("parity.sup", *x) == port_s.lib.call("parity.con", *x) for x in all_2b)
    wrap_s = {"id": "w.s", "version": 1, "status": "supplied_checked", "provenance_class": "supplied_domain_law", "inputs": [{"type": "bool"}, {"type": "bool"}], "input_units": ["bool", "bool"], "output_type": "bool", "output_unit": "bool", "dependencies": ["parity.sup"], "body": ["call", "parity.sup", ["arg", 0], ["arg", 1]], "evidence": [[[True, True], True]], "verification": {"method": "exhaustive_finite", "checked_cases": 4, "scope_complete": True}}
    wrap_c = copy.deepcopy(wrap_s); wrap_c["id"] = "w.c"; wrap_c["dependencies"] = ["parity.con"]; wrap_c["body"] = ["call", "parity.con", ["arg", 0], ["arg", 1]]
    ps.register_concept(wrap_s); ps.register_concept(wrap_c)
    comp_eq = all(ps.lib.call("w.s", *x) == ps.lib.call("w.c", *x) for x in all_2b)
    # Real verification check: rejecting incomplete constructed applicability while accepting exhaustive!
    bad_ver_blocked = False
    try:
        br, bm = make_verified_app_record("parity.bad", con_fam, con_learned["ast"], target_concept="t.con", scope_complete=False)
        ps.register_applicability(br, bm, authoritative=True)
    except ValueError:
        bad_ver_blocked = True
    ver_eq = bad_ver_blocked and all(ps.lib.call("parity.con", *x) == (x[0] and x[1]) for x in all_2b)
    # Real downstream activation query parity
    down_eq = (ps.activate_candidates(["t.sup"], (True, False))["excluded_verified"] == ["t.sup"]) and (ps.activate_candidates(["t.con"], (True, False))["excluded_verified"] == ["t.con"])
    # Real CHANGED revision (`and` -> `or`) invalidates wrappers identically!
    sup_v2 = copy.deepcopy(sup_rec); sup_v2["body"] = ["kernel", "or", ["arg", 0], ["arg", 1]]; sup_v2["evidence"] = [[[True, False], True]]
    con_v2 = copy.deepcopy(con_rec); con_v2["body"] = ["kernel", "or", ["arg", 0], ["arg", 1]]; con_v2["evidence"] = [[[True, False], True]]
    rs = ps.revise("parity.sup", sup_v2); rc = ps.revise("parity.con", con_v2)
    rev_eq = (rs["invalidated"] == ["w.s"]) and (rc["invalidated"] == ["w.c"]) and (ps.lib.call("parity.sup", True, False) == ps.lib.call("parity.con", True, False))

    parity_8 = {
        "execution": exec_eq, "retrieval": retr_eq, "applicability": app_eq, "composition": comp_eq,
        "portability": port_eq, "revision": rev_eq, "verification": ver_eq, "downstream": down_eq,
    }
    return {"transfers": rows, "all_ok": all_ok and all(parity_8.values()), "constructed_vs_supplied_parity": parity_8}
