"""Cycle 82 Benchmark Suite — Knowledge Scaling Siege IV: Autonomous Acquisition of Distinctions.

Evaluates:
  - Gate 2 (Condition B — Retrieved distinction): autonomous selection from a library containing
    `q = (R <= R^-1 o TOP)` plus irrelevant, redundant, and weak predicates (NO target ID supplied).
  - Gate 3 (Condition C — Missing distinction): `q` is REMOVED completely from the library;
    Concept enumerates generic Tarski goals (`_enumerate_candidate_goals(..., include_rel_lhs=True)`),
    ranks strictly from operational observations, independently verifies `A => cand` via `verify_proof()`,
    promotes the winning distinction as an ordinary `CognitiveToken`, propagates incrementally,
    verifies fresh subprocess v32 restore, and runs causal ablations!
  - Gate 4: Sustained lifecycle economics charging FULL Condition C discovery + verification +
    promotion + propagation + query costs across a 128-request stream.

Pure Python only; zero Rust, zero PyTorch, zero Quark Core / LLM changes.
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from concept.benchmarks.autoresearch_cycle77 import _all_3node_graphs, _make_learner
from concept.benchmarks.autoresearch_cycle79 import _add_rel
from concept.benchmarks.autoresearch_cycle81 import _panel, _path
from concept.tokens.relations import (
    E,
    ProofStep,
    _enumerate_candidate_goals,
    _graph_signatures,
    _rel_ast_size,
    _synthesize_conjunction_guided,
    _try_incremental_org_cert_propagate,
    canon_rel_expr,
    derive_implication_proof,
    eval_rel_expr,
    verify_proof,
)


def _setup_acquired_15(graphs):
    """Acquire 15 compounds via ordinary synthesis (NO `q` in library!)."""
    r = E("REL", ("R",))
    d = canon_rel_expr(E("SUBSET", (r, _path("++"))))
    words = "+- -+ -- ++- +-- -++ -+- --+ --- +-+- -++- -+-+ -+-- --+- ----".split()
    literals = [canon_rel_expr(E("SUBSET", (r, _path(w)))) for w in words]

    lr = _make_learner()
    for i, x in enumerate(literals):
        if all(t.template != x for t in lr.graph.lib.tokens.values()):
            _add_rel(lr, f"tok:path:{i}", x)
    train = graphs + _panel(803, 5, 200)
    acq_tids = []
    for w, x in zip(words, literals):
        pos = [g for g in train if eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(x, {"R": g[1]}, g[0])]
        neg = [g for g in train if not (eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(x, {"R": g[1]}, g[0]))]
        ans = _synthesize_conjunction_guided(lr, pos, neg, max_arity=2, promote=True, inherit_construction_certs=True)
        acq_tids.append(ans["promoted_token_id"])
    return lr, d, train, acq_tids


def _autonomous_select_and_verify(
    lr: Any,
    candidates: list[E],
    train: list[tuple[set[int], set[tuple[int, int]]]],
    *,
    policy: str = "info_gain",
    max_candidates: int = 6,
    max_prover_calls: int = 80,
    promote_winner: bool = False,
    rng_seed: int = 8201,
) -> dict[str, Any]:
    """Select and independently verify organizing distinctions WITHOUT researcher target designation."""
    t0 = time.perf_counter()
    lib = lr.graph.lib
    ledger = lr.dep_ledger
    live_toks = [
        (tid, canon_rel_expr(lib.tokens[tid].template))
        for tid in sorted(lib.tokens)
        if lr.graph.domains.get(tid) == "relation"
        and ledger.scopes.get(tid, "") == ""
        and len(lib.tokens[tid].param_names) == 1
        and lib.authorized(tid)
    ]
    tok_exprs = {ct for _, ct in live_toks}
    existing_shared = {
        p for p, m in (lr._rel_org_cache.get(("", "R"), (None, {}))[1].get("shared_prereqs", ()))
        if len(m) >= 2
    }

    # Pack observation signatures once for all live tokens + candidate distinctions
    universe = (1 << len(train)) - 1
    sigs = _graph_signatures([ct for _, ct in live_toks] + candidates, train, "R", {})
    tok_bits = {tid: sigs[ct] for tid, ct in live_toks}

    scored: list[tuple[float, E, int, int]] = []
    for c in candidates:
        cv = sigs[c]
        if cv == 0 or cv == universe:
            continue
        if c in existing_shared:
            continue
        missing = universe ^ cv
        est_cov = sum(1 for tid, ct in live_toks if ct != c and not (tok_bits[tid] & missing))
        est_rej = missing.bit_count()
        if est_cov < 2 or est_rej == 0:
            continue
        if policy == "smallest":
            score = -float(_rel_ast_size(c))
        elif policy == "info_gain":
            # Pure unsupervised operational score: implied surviving count * rejection count / AST size
            score = (est_cov * est_rej) / max(_rel_ast_size(c), 1)
        else:
            score = 0.0
        scored.append((score, c, est_cov, est_rej))

    if policy == "random":
        random.Random(rng_seed).shuffle(scored)
    elif policy == "exhaustive":
        pass
    else:
        scored.sort(key=lambda item: (-item[0], _rel_ast_size(item[1]), item[1].pretty()))

    chosen_cands = scored[:max_candidates] if policy != "exhaustive" else scored
    prover_calls = 0
    verified_by_cand: list[dict[str, Any]] = []
    old_n_certs = len(ledger.proof_certs)
    promoted_ids: list[str] = []

    for sc, cand, est_cov, est_rej in chosen_cands:
        if prover_calls >= max_prover_calls:
            break
        missing = universe ^ sigs[cand]
        eligible = [(tid, ct) for tid, ct in live_toks if ct != cand and not (tok_bits[tid] & missing)]
        proved_tids: list[str] = []
        proved_pfs: list[tuple[str, list[ProofStep]]] = []
        for tid, ct in eligible:
            if prover_calls >= max_prover_calls:
                break
            prover_calls += 1
            pf = derive_implication_proof(ct, cand, max_steps=200)
            if pf is not None:
                ok, _ = verify_proof(ct, cand, pf)
                if ok:
                    proved_tids.append(tid)
                    proved_pfs.append((tid, pf))
        if len(proved_tids) >= 2:
            # Record verified certs (and optionally promote missing organizing concept!)
            for tid, pf in proved_pfs:
                ledger.record_proof_cert(tid, cand, pf, verify_proof, scope="")
            if promote_winner and cand not in tok_exprs:
                from concept.tokens.recursive_library import digest
                ptid = "tok:org:" + digest((cand.pretty(), "R"))
                if ptid not in lib.tokens:
                    _add_rel(lr, ptid, cand)
                    promoted_ids.append(ptid)
            verified_by_cand.append({
                "expr": cand.pretty(),
                "score": round(sc, 2),
                "est_cov": est_cov,
                "est_rej": est_rej,
                "verified_members": len(proved_tids),
                "newly_promoted": cand not in tok_exprs,
            })
            if policy in ("info_gain", "smallest") and verified_by_cand:
                # Found a verified organizing distinction; stop early rather than scanning all!
                break

    new_certs = ledger.proof_certs[old_n_certs:]
    prop_ms = 0.0
    prop_res = None
    if new_certs and ("", "R") in getattr(lr, "_rel_org_cache", {}):
        tp0 = time.perf_counter()
        prop_res = _try_incremental_org_cert_propagate(lr, new_certs, "", "R")
        prop_ms = (time.perf_counter() - tp0) * 1000.0
        if prop_res is None:
            lr._rel_org_cache.pop(("", "R"), None)

    total_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "policy": policy,
        "total_ms": round(total_ms, 2),
        "candidates_total": len(candidates),
        "candidates_scored": len(scored),
        "prover_calls": prover_calls,
        "new_certs": len(new_certs),
        "promoted_org_tokens": promoted_ids,
        "propagation_ms": round(prop_ms, 3),
        "discovered": verified_by_cand,
    }


def run_condition_b(graphs) -> dict[str, Any]:
    """Condition B: `q` exists in library alongside distractors; NO target ID supplied."""
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    q = canon_rel_expr(E("SUBSET", (r, E("COMP", (rc, E("TOP", ()))))))
    distractors = [
        canon_rel_expr(E("SUBSET", (r, E("COMP", (E("TOP", ()), rc))))),
        canon_rel_expr(E("SUBSET", (E("COMP", (r, rc)), E("ID", ())))),
        canon_rel_expr(E("SUBSET", (E("COMP", (rc, r)), E("ID", ())))),
        canon_rel_expr(E("SUBSET", (E("COMP", (r, r)), E("ID", ())))),
    ]
    out: dict[str, Any] = {}
    for pol in ("random", "smallest", "info_gain", "exhaustive"):
        lr, d, train, _ = _setup_acquired_15(graphs)
        _add_rel(lr, "tok:cand:q", q)
        for i, dc in enumerate(distractors):
            _add_rel(lr, f"tok:cand:d{i}", dc)
        cands = [q] + distractors
        res = _autonomous_select_and_verify(lr, cands, train, policy=pol, max_candidates=5, max_prover_calls=80)
        res["selected_q"] = any(x["expr"] == q.pretty() for x in res["discovered"])
        out[pol] = res
    return out


def run_condition_c_and_economics(graphs) -> dict[str, Any]:
    """Condition C: `q` is COMPLETELY ABSENT from library; autonomous acquisition from generic grammar!"""
    r = E("REL", ("R",))
    rc = E("CONV", (r,))
    q = canon_rel_expr(E("SUBSET", (r, E("COMP", (rc, E("TOP", ()))))))

    lr, d, train, _ = _setup_acquired_15(graphs)
    assert all(canon_rel_expr(t.template) != q for t in lr.graph.lib.tokens.values()), "q must NOT be in library!"

    graphs5 = _panel(809, 5, 1600)
    neg_d = [g for g in graphs5 if not eval_rel_expr(d, {"R": g[1]}, g[0])]
    pos_no_q = [g for g in graphs5 if eval_rel_expr(d, {"R": g[1]}, g[0]) and not eval_rel_expr(q, {"R": g[1]}, g[0])]
    pos_with_q = [g for g in graphs5 if eval_rel_expr(d, {"R": g[1]}, g[0]) and eval_rel_expr(q, {"R": g[1]}, g[0])]

    # Warm baseline org cache BEFORE autonomous discovery
    before = _synthesize_conjunction_guided(lr, pos_no_q[:12], neg_d[:12], max_arity=2, use_org_cache=True)

    # Generic foundational grammar ONLY — ZERO target predicate supplied!
    generic_cands = _enumerate_candidate_goals("R", max_size=4, include_rel_lhs=True)
    # Remove trivial duplicates of already-known tokens (leave q eligible — it's NOT in lib!)
    existing_toks = {canon_rel_expr(t.template) for t in lr.graph.lib.tokens.values() if lr.graph.domains.get(t.immutable_id) == "relation"}
    novel_cands = [c for c in generic_cands if c not in existing_toks]

    acq_res = _autonomous_select_and_verify(
        lr, novel_cands, train, policy="info_gain", max_candidates=6, max_prover_calls=80, promote_winner=True,
    )

    after_no_q = _synthesize_conjunction_guided(lr, pos_no_q[:12], neg_d[:12], max_arity=2, use_org_cache=True)

    # Subprocess v32 restore check: promoted org token & all certs survive with 0 dropped!
    snap = lr.serialize()
    code = (
        "import json, sys\n"
        "from concept.benchmarks.autoresearch_cycle77 import _make_learner\n"
        "from concept.tokens.relations import verify_proof, ProofStep\n"
        "lr = _make_learner().restore(sys.stdin.read())\n"
        "res = lr.dep_ledger.verify_proof_certs(verify_proof, ProofStep)\n"
        "org_toks = [t for t in lr.graph.lib.tokens if t.startswith('tok:org:')]\n"
        "print(json.dumps({'valid': len(res['valid_premises']), 'dropped': len(res['dropped']), 'org_toks': org_toks}))\n"
    )
    sub_res = json.loads(subprocess.check_output([sys.executable, "-c", code], input=snap, text=True))

    # Sustained 128-query economics comparison (baseline vs. autonomous org charging FULL acq_res["total_ms"]!)
    lr_base, _, _, _ = _setup_acquired_15(graphs)
    _synthesize_conjunction_guided(lr_base, pos_no_q[:12], neg_d[:12], max_arity=2, use_org_cache=True)
    stream = []
    for i in range(128):
        b = (i % 10) * 10
        if i % 2 == 0:
            stream.append((pos_no_q[b:b + 12], neg_d[b:b + 12]))
        else:
            stream.append((pos_with_q[b:b + 12], neg_d[b:b + 12]))

    cum_base = 0.0
    cum_acq = acq_res["total_ms"]
    be_req = None
    prereqs_base = 0
    prereqs_acq = 0
    evals_base = 0
    evals_acq = 0
    for idx, (pq, nq) in enumerate(stream):
        t0 = time.perf_counter()
        rb = _synthesize_conjunction_guided(lr_base, pq, nq, max_arity=2, use_org_cache=True)
        cum_base += (time.perf_counter() - t0) * 1000.0
        prereqs_base += rb["prereqs_evaluated"]
        evals_base += rb["atoms_evaluated_on_pos"]

        t1 = time.perf_counter()
        ra = _synthesize_conjunction_guided(lr, pq, nq, max_arity=2, use_org_cache=True)
        cum_acq += (time.perf_counter() - t1) * 1000.0
        prereqs_acq += ra["prereqs_evaluated"]
        evals_acq += ra["atoms_evaluated_on_pos"]
        if be_req is None and cum_acq < cum_base:
            be_req = idx + 1

    # Causal ablation: remove the newly acquired certs -> prereqs return to baseline!
    lr_abl = _make_learner().restore(snap)
    if acq_res["discovered"]:
        disc_expr = acq_res["discovered"][0]["expr"]
        # Drop any cert whose goal matches the newly acquired distinction
        from concept.tokens.recursive_library import decode
        lr_abl.dep_ledger.proof_certs = [
            c for c in lr_abl.dep_ledger.proof_certs
            if canon_rel_expr(decode(c["goal"])).pretty() != disc_expr
        ]
        lr_abl.dep_ledger._bump_rev()
    abl_no_q = _synthesize_conjunction_guided(lr_abl, pos_no_q[:12], neg_d[:12], max_arity=2, use_org_cache=True)

    return {
        "condition_c_acquisition": acq_res,
        "before_on_q_violated": {"prereqs": before["prereqs_evaluated"], "excluded": before["atoms_excluded_by_prereq"], "evals": before["atoms_evaluated_on_pos"]},
        "after_on_q_violated": {"prereqs": after_no_q["prereqs_evaluated"], "excluded": after_no_q["atoms_excluded_by_prereq"], "evals": after_no_q["atoms_evaluated_on_pos"]},
        "ablation_certs_removed": {"prereqs": abl_no_q["prereqs_evaluated"], "excluded": abl_no_q["atoms_excluded_by_prereq"], "evals": abl_no_q["atoms_evaluated_on_pos"]},
        "subprocess_restore": sub_res,
        "sustained_128_economics": {
            "baseline_ms": round(cum_base, 2),
            "acquired_incl_discovery_ms": round(cum_acq, 2),
            "baseline_prereqs": prereqs_base,
            "acquired_prereqs": prereqs_acq,
            "baseline_evals": evals_base,
            "acquired_evals": evals_acq,
            "break_even_req": be_req,
        },
    }


def main() -> None:
    graphs = _all_3node_graphs()
    out = {
        "cycle": 82,
        "baseline_commit": "8a9c3c6",
        "gate2_condition_b_retrieved": run_condition_b(graphs),
        "gate3_and_4_condition_c_missing": run_condition_c_and_economics(graphs),
    }
    p = Path(__file__).resolve().parents[2] / "docs" / "concept_autoresearch_cycle82.json"
    p.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
