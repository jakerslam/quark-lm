"""Dependency-complete intelligence extraction, budgeted deployment, demand-driven transfer & semantic-safe transactional merge.

Cycle 53 invariants:
  - Deep-copy isolation: extracted/merged specialists share zero mutable validation dicts or state.
  - Explicit incoming `id_map`: every imported template, dependency, source, and promotion event is
    rewritten through the verified incoming->staged ID map before commit.
  - Transitive conflict propagation: an incompatible colliding ID or missing dependency blocks ALL
    dependent tokens and sources from committing under altered semantics.
  - Honest transaction status: `committed_full | committed_partial | rejected`.
  - Explicit evidence policy: `evidence_complete | executable_only` (token-only exports declare `evidence_deficit`).

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
"""
from __future__ import annotations

import copy
from typing import Any, Callable, Iterable

from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
from concept.tokens.recursive_library import RecursiveLibrary, Source, references
from concept.tokens.requirements import BehavioralPostingIndex, OrgStrategy, OrgStrategyStore, RequirementStore


def _remap_expr(node: Any, id_map: dict[str, str]) -> Any:
    """Rewrite all CALL target IDs in `node` through `id_map`."""
    if isinstance(node, E):
        if node.op == "CALL" and node.args and isinstance(node.args[0], str):
            mapped_tid = id_map.get(node.args[0], node.args[0])
            new_args = (mapped_tid, *(_remap_expr(a, id_map) for a in node.args[1:]))
            return E("CALL", new_args)
        return E(node.op, tuple(_remap_expr(a, id_map) for a in node.args))
    return node


def _remap_deps(deps: Iterable[str], id_map: dict[str, str]) -> tuple[str, ...]:
    out = [id_map.get(d, d) if d.startswith("tok:") else d for d in deps]
    return tuple(dict.fromkeys(out))


def dependency_closure(
    graph: RecursiveLibrary,
    roots: Iterable[str],
    *,
    extra_exprs: Iterable[Any] = (),
) -> dict[str, Any]:
    """Compute exact transitive executable dependency closure across `tok.dependencies` & AST CALLs."""
    direct = list(dict.fromkeys(r for r in roots))
    for ex in extra_exprs:
        for ref in references(ex):
            if ref.startswith("tok:") and ref not in direct:
                direct.append(ref)

    visited: list[str] = []
    seen: set[str] = set()
    missing: list[str] = []
    ho_templates: list[str] = []
    domains: dict[str, int] = {}

    def _visit(tid: str) -> None:
        if tid in seen:
            return
        seen.add(tid)
        tok = graph.lib.tokens.get(tid)
        if tok is None:
            missing.append(tid)
            return
        deps = list(tok.dependencies) + [r for r in references(tok.template) if r.startswith("tok:")]
        for d in dict.fromkeys(deps):
            if d.startswith("tok:"):
                _visit(d)
        visited.append(tid)
        dom = graph.domains.get(tid, "unknown")
        domains[dom] = domains.get(dom, 0) + 1
        if any(t == "callable" for _, t in tok.template.variables_typed()):
            ho_templates.append(tid)

    for r in direct:
        _visit(r)

    return {
        "roots": direct,
        "closure": visited,
        "transitive_only": [t for t in visited if t not in direct],
        "missing": missing,
        "ho_templates": ho_templates,
        "domains": domains,
    }


def extract_specialist(
    master: ConsolidatingLearner,
    target_tokens: Iterable[str],
    *,
    target_sources: Iterable[str] = (),
    include_evidence: bool = True,
    evidence_policy: str | None = None,
    include_org: bool = False,
    org_filter_domains: set[str] | None = None,
    name: str = "specialist",
) -> tuple[ConsolidatingLearner, dict[str, Any]]:
    """Extract an isolated, dependency-complete specialist from `master` without sharing mutable state."""
    if evidence_policy is None:
        evidence_policy = "evidence_complete" if include_evidence else "executable_only"
    keep_ev = (evidence_policy == "evidence_complete")

    mg = master.graph
    src_ids = [s for s in dict.fromkeys(target_sources) if s in mg.sources]
    extra_exprs = []
    for sid in src_ids:
        src = mg.sources[sid]
        extra_exprs.append(src.body)
        extra_exprs.append(src.original)

    dc = dependency_closure(mg, target_tokens, extra_exprs=extra_exprs)
    if dc["missing"]:
        raise ValueError(f"missing_dependencies:{dc['missing']}")

    sg = RecursiveLibrary()
    retained_set = set(dc["closure"])

    for tid in dc["closure"]:
        mtok = mg.lib.tokens[tid]
        new_tpl = sg.intern(copy.deepcopy(mtok.template))
        sg.lib.register(CognitiveToken(
            immutable_id=mtok.immutable_id,
            template=new_tpl,
            param_names=tuple(mtok.param_names),
            provenance=mtok.provenance,
            dependencies=tuple(mtok.dependencies),
            epistemic_status=mtok.epistemic_status if keep_ev else "executable_only",
            validation_count=mtok.validation_count if keep_ev else 0,
        ))
        sg.domains[tid] = mg.domains.get(tid, "number")

    sg.acquisition_order = [tid for tid in mg.acquisition_order if tid in retained_set]
    for tid in dc["closure"]:
        if tid not in sg.acquisition_order:
            sg.acquisition_order.append(tid)

    # Deep-copy validation records so mutations in specialist NEVER leak into master (or vice versa)!
    for sid in src_ids:
        ms = mg.sources[sid]
        val = copy.deepcopy(ms.validation) if keep_ev and ms.validation is not None else []
        sg.sources[sid] = Source(
            body=sg.intern(copy.deepcopy(ms.body)),
            domain=ms.domain,
            provenance=ms.provenance,
            evidence=ms.evidence if keep_ev else 0,
            original=sg.intern(copy.deepcopy(ms.original)),
            validation=val,
        )

    issues = sg.lib.validate_integrity()
    if issues:
        raise ValueError(f"extracted_integrity_failure:{issues}")

    spec = ConsolidatingLearner(sg, incremental=master.incremental)
    for ev in master.events:
        if keep_ev and isinstance(ev, dict) and ev.get("kind") == "promoted":
            if ev.get("token") in retained_set and ev.get("source") in sg.sources:
                spec.events.append(copy.deepcopy(ev))
    spec.rebuild_implementations(incremental=master.incremental)

    org_retained = 0
    if include_org and master.org_store is not None:
        new_org = OrgStrategyStore()
        for k, strat in master.org_store.strategies.items():
            if org_filter_domains is not None and strat.domain not in org_filter_domains:
                continue
            new_org.strategies[k] = OrgStrategy.from_dict(copy.deepcopy(strat.to_dict()))
            org_retained += 1
        new_org.seen_episode_ids = set(master.org_store.seen_episode_ids)
        spec.org_store = new_org

    # Token-only extraction (zero sources retained while evidence requested) honestly flags evidence_deficit!
    evidence_deficit = (not keep_ev) or (bool(dc["closure"]) and len(src_ids) == 0)
    ser_bytes = len(spec.serialize().encode("utf-8"))
    report = {
        "name": name,
        "evidence_policy": evidence_policy,
        "evidence_deficit": evidence_deficit,
        "retained_tokens": len(dc["closure"]),
        "master_tokens": len(mg.lib.tokens),
        "omitted_tokens": len(mg.lib.tokens) - len(dc["closure"]),
        "retained_sources": len(src_ids),
        "org_strategies_retained": org_retained,
        "serialized_bytes": ser_bytes,
        "closure": dc,
    }
    return spec, report


def extract_to_budget(
    master: ConsolidatingLearner,
    max_bytes: int,
    priority_order: Iterable[str],
    *,
    include_org: bool = False,
    evidence_policy: str = "evidence_complete",
    name: str = "budgeted",
) -> tuple[ConsolidatingLearner | None, dict[str, Any]]:
    """Greedily retain dependency-complete capabilities in priority order under a serialized v32 byte cap."""
    chosen: list[str] = []
    empty_spec, empty_rep = extract_specialist(master, (), include_org=include_org, evidence_policy=evidence_policy, name=name)
    if empty_rep["serialized_bytes"] > max_bytes:
        return None, {
            "feasible": False,
            "max_bytes": max_bytes,
            "minimum_bytes": empty_rep["serialized_bytes"],
            "retained_tokens": 0,
        }
    best_spec, best_rep = empty_spec, empty_rep
    for tid in priority_order:
        if tid not in master.graph.lib.tokens or tid in chosen:
            continue
        trial = chosen + [tid]
        cand_spec, cand_rep = extract_specialist(master, trial, include_org=include_org, evidence_policy=evidence_policy, name=name)
        if cand_rep["serialized_bytes"] <= max_bytes:
            chosen = trial
            best_spec, best_rep = cand_spec, cand_rep
    return best_spec, {
        "feasible": True,
        "max_bytes": max_bytes,
        "serialized_bytes": best_rep["serialized_bytes"],
        "retained_tokens": best_rep["retained_tokens"],
        "master_tokens": len(master.graph.lib.tokens),
        "org_strategies_retained": best_rep["org_strategies_retained"],
        "evidence_policy": evidence_policy,
        "closure": best_rep["closure"],
    }


def merge_specialist(
    master: ConsolidatingLearner,
    specialist: ConsolidatingLearner,
    *,
    source_name: str = "specialist",
    policy: str = "partial_safe",  # "partial_safe" | "strict_atomic"
    force_fail_check: bool = False,
) -> tuple[ConsolidatingLearner, dict[str, Any]]:
    """Transactionally merge `specialist` into `master` with explicit ID remapping & transitive conflict blocking.

    Invariants:
      - Never silently overwrites incompatible existing tokens or sources.
      - Never imports a dependent whose direct or transitive dependency collided or is missing.
      - Rewrites all CALLs and `dependencies` of imported tokens & sources through `id_map`.
      - Deep-copies all validation evidence so merged graphs share zero mutable state.
      - Status is honestly reported as `committed_full | committed_partial | rejected`.
    """
    staged = ConsolidatingLearner.restore(master.serialize(), incremental=master.incremental)
    sg = staged.graph
    ig = specialist.graph

    id_map: dict[str, str] = {}
    blocked_ids: set[str] = set()
    identical_skipped: list[str] = []
    equivalent_aliased: list[dict[str, str]] = []
    conflicts_preserved: list[dict[str, str]] = []
    imported_tokens: list[str] = []
    imported_sources: list[str] = []

    dc = dependency_closure(ig, list(ig.lib.tokens))
    for tid in dc["closure"]:
        itok = ig.lib.tokens[tid]
        idom = ig.domains.get(tid, "number")
        # Gather actual declared + AST token dependencies
        raw_deps = list(dict.fromkeys(
            d for d in (list(itok.dependencies) + list(references(itok.template)))
            if d.startswith("tok:")
        ))
        # Propagate transitive conflict/missing block FIRST so no dependent acquires altered semantics!
        bad_deps = [d for d in raw_deps if d in blocked_ids or d not in id_map]
        if bad_deps:
            blocked_ids.add(tid)
            conflicts_preserved.append({
                "kind": "transitive_dependency_conflict",
                "id": tid,
                "blocked_deps": ",".join(bad_deps),
                "source": source_name,
            })
            continue

        # Remap incoming template and dependencies through verified `id_map`!
        remapped_tpl = _remap_expr(copy.deepcopy(itok.template), id_map)
        remapped_deps = _remap_deps(itok.dependencies, id_map)

        if tid in sg.lib.tokens:
            mtok = sg.lib.tokens[tid]
            if (
                mtok.template == remapped_tpl
                and tuple(mtok.param_names) == tuple(itok.param_names)
                and sg.domains.get(tid) == idom
            ):
                id_map[tid] = tid
                identical_skipped.append(tid)
            else:
                # Colliding ID with incompatible semantics -> DO NOT map, block all dependents!
                blocked_ids.add(tid)
                conflicts_preserved.append({
                    "kind": "token_id_conflict",
                    "id": tid,
                    "source": source_name,
                })
            continue

        # Check canonical equivalence using the REMAPPED template!
        can_key = staged._canonical_dag_key(remapped_tpl, itok.param_names, idom) if staged.incremental else None
        existing_equiv = staged.implementations.get(can_key) if can_key is not None else None
        if existing_equiv is not None:
            id_map[tid] = existing_equiv
            equivalent_aliased.append({"incoming": tid, "existing": existing_equiv})
            continue

        # Double-check all remapped token deps exist in staged
        missing_deps = [d for d in remapped_deps if d.startswith("tok:") and d not in sg.lib.tokens]
        if missing_deps:
            blocked_ids.add(tid)
            conflicts_preserved.append({
                "kind": "missing_dependency",
                "id": tid,
                "missing": ",".join(missing_deps),
                "source": source_name,
            })
            continue

        sg.lib.register(CognitiveToken(
            immutable_id=tid,
            template=sg.intern(remapped_tpl),
            param_names=tuple(itok.param_names),
            provenance=f"merged:{source_name}:{itok.provenance}",
            dependencies=remapped_deps,
            epistemic_status=itok.epistemic_status,
            validation_count=itok.validation_count,
        ))
        sg.domains[tid] = idom
        sg.record_acquisition(tid)
        if can_key is not None:
            staged.implementations[can_key] = tid
        id_map[tid] = tid
        imported_tokens.append(tid)

    # Merge sources conservatively, remapping body & original through `id_map` and deep-copying evidence!
    for sid, isrc in ig.sources.items():
        refs = [r for r in (list(references(isrc.body)) + list(references(isrc.original))) if r.startswith("tok:")]
        bad_refs = [r for r in dict.fromkeys(refs) if r in blocked_ids or r not in id_map]
        if bad_refs:
            conflicts_preserved.append({
                "kind": "source_dependency_conflict",
                "id": sid,
                "blocked_deps": ",".join(bad_refs),
                "source": source_name,
            })
            continue
        remapped_body = _remap_expr(copy.deepcopy(isrc.body), id_map)
        remapped_orig = _remap_expr(copy.deepcopy(isrc.original), id_map)
        if sid in sg.sources:
            msrc = sg.sources[sid]
            if msrc.original == remapped_orig and msrc.domain == isrc.domain:
                continue
            conflicts_preserved.append({"kind": "source_label_conflict", "id": sid, "source": source_name})
            continue
        sg.sources[sid] = Source(
            body=sg.intern(remapped_body),
            domain=isrc.domain,
            provenance=f"merged:{source_name}:{isrc.provenance}",
            evidence=isrc.evidence,
            original=sg.intern(remapped_orig),
            validation=copy.deepcopy(isrc.validation) if isrc.validation is not None else None,
        )
        imported_sources.append(sid)

    # Merge compatible OrgStrategyStore strategies conservatively (deduplicating episode IDs!)
    org_imported = 0
    org_conflicts = 0
    if specialist.org_store is not None:
        if staged.org_store is None:
            staged.org_store = OrgStrategyStore()
        staged.org_store.seen_episode_ids.update(specialist.org_store.seen_episode_ids)
        for k, strat in specialist.org_store.strategies.items():
            if k not in staged.org_store.strategies:
                staged.org_store.strategies[k] = OrgStrategy.from_dict(copy.deepcopy(strat.to_dict()))
                org_imported += 1
            else:
                cur = staged.org_store.strategies[k]
                if cur.epistemic_status != strat.epistemic_status:
                    org_conflicts += 1

    issues = sg.lib.validate_integrity()
    strict_reject = (policy == "strict_atomic" and bool(conflicts_preserved))
    if force_fail_check or issues or strict_reject:
        reason = (
            "forced_failure" if force_fail_check
            else ("strict_atomic_conflict" if strict_reject else f"integrity_failure:{issues}")
        )
        return master, {
            "status": "rejected",
            "committed": False,
            "rolled_back": True,
            "reason": reason,
            "id_map": {},
            "imported_tokens": [],
            "imported_sources": [],
            "conflicts_preserved": conflicts_preserved,
            "blocked_ids": sorted(blocked_ids),
        }

    status = "committed_partial" if conflicts_preserved else "committed_full"
    staged.events.append({
        "kind": "merged_specialist",
        "source": source_name,
        "status": status,
        "imported_tokens": list(imported_tokens),
        "equivalent_aliased": len(equivalent_aliased),
        "conflicts_preserved": len(conflicts_preserved),
        "id_map_size": len(id_map),
    })
    staged.refresh()
    staged.rebuild_implementations(incremental=staged.incremental)
    return staged, {
        "status": status,
        "committed": True,
        "rolled_back": False,
        "id_map": id_map,
        "blocked_ids": sorted(blocked_ids),
        "imported_tokens": imported_tokens,
        "imported_sources": imported_sources,
        "identical_skipped": identical_skipped,
        "equivalent_aliased": equivalent_aliased,
        "conflicts_preserved": conflicts_preserved,
        "org_strategies_imported": org_imported,
        "org_conflicts": org_conflicts,
    }


def request_from_master(
    master: ConsolidatingLearner,
    wanted_values: tuple[Any, ...],
    *,
    envs: list[dict[str, Any]],
    var_name: str,
    posting_index: BehavioralPostingIndex,
    eval_fn: Callable,
    domain: str = "number",
    arity: int = 1,
    excluded: frozenset[str] = frozenset(),
    allow_coord_fallback: bool = False,
) -> tuple[ConsolidatingLearner | None, dict[str, Any]]:
    """Demand-driven conceptual requirement request to `master` (NO privileged token ID!)."""
    rs = RequirementStore(revision=posting_index.version)
    w = Work(400, 100000)
    found, req = rs.resolve(
        wanted_values, domain=domain, arity=arity, envs=envs, var_name=var_name,
        lib=master.graph.lib, domains=master.graph.domains, posting_index=posting_index,
        work=w, eval_fn=eval_fn, cost_fn=lambda ex: 2,
        excluded=excluded, allow_coord_fallback=allow_coord_fallback,
    )
    if not found:
        return None, {"found": False, "reason": req.failure_reason, "requirement": req.to_summary(), "ops": w.spent()}
    expr = found[0].expr
    matched_tid = str(expr.args[0])
    mini, rep = extract_specialist(master, [matched_tid], include_evidence=True, name="demand_import")
    return mini, {
        "found": True,
        "matched_token": matched_tid,
        "requirement": req.to_summary(),
        "ops": w.spent(),
        "package_bytes": rep["serialized_bytes"],
        "closure": rep["closure"],
    }
