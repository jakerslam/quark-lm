"""Dependency-complete intelligence extraction, budgeted deployment, demand-driven transfer & transactional merge.

Reuses existing canonical DAG (v32), ConsolidatingLearner, RecursiveLibrary, CognitiveToken,
BehavioralPostingIndex, and OrgStrategyStore — zero duplicated solver or serialization logic.

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
"""
from __future__ import annotations

from typing import Any, Callable, Iterable

from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work
from concept.tokens.recursive_library import RecursiveLibrary, Source, references
from concept.tokens.requirements import BehavioralPostingIndex, OrgStrategyStore, RequirementStore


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
        # Visit dependencies first (topological order: deps before dependents!)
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
    include_org: bool = False,
    org_filter_domains: set[str] | None = None,
    name: str = "specialist",
) -> tuple[ConsolidatingLearner, dict[str, Any]]:
    """Extract an isolated, dependency-complete specialist from `master` without sharing mutable state."""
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

    # Copy tokens in topological order, re-interning every template inside the specialist's own DAG
    for tid in dc["closure"]:
        mtok = mg.lib.tokens[tid]
        new_tpl = sg.intern(mtok.template)
        sg.lib.register(CognitiveToken(
            immutable_id=mtok.immutable_id,
            template=new_tpl,
            param_names=tuple(mtok.param_names),
            provenance=mtok.provenance,
            dependencies=tuple(mtok.dependencies),
            epistemic_status=mtok.epistemic_status,
            validation_count=mtok.validation_count,
        ))
        sg.domains[tid] = mg.domains.get(tid, "number")

    # Preserve filtered acquisition chronology
    sg.acquisition_order = [tid for tid in mg.acquisition_order if tid in retained_set]
    for tid in dc["closure"]:
        if tid not in sg.acquisition_order:
            sg.acquisition_order.append(tid)

    # Copy requested sources with closed references (and preserve original evidence if requested)
    for sid in src_ids:
        ms = mg.sources[sid]
        val = list(ms.validation) if include_evidence else []
        sg.sources[sid] = Source(
            body=sg.intern(ms.body),
            domain=ms.domain,
            provenance=ms.provenance,
            evidence=ms.evidence if include_evidence else 0,
            original=sg.intern(ms.original),
            validation=val,
        )

    issues = sg.lib.validate_integrity()
    if issues:
        raise ValueError(f"extracted_integrity_failure:{issues}")

    spec = ConsolidatingLearner(sg, incremental=master.incremental)
    # Preserve verified promotion events for retained sources/tokens (keeps Cycle 51 alias persistence!)
    for ev in master.events:
        if isinstance(ev, dict) and ev.get("kind") == "promoted":
            if ev.get("token") in retained_set and ev.get("source") in sg.sources:
                spec.events.append(dict(ev))
    spec.rebuild_implementations(incremental=master.incremental)

    org_retained = 0
    if include_org and master.org_store is not None:
        new_org = OrgStrategyStore()
        for k, strat in master.org_store.strategies.items():
            if org_filter_domains is not None and strat.domain not in org_filter_domains:
                continue
            from concept.tokens.requirements import OrgStrategy
            new_org.strategies[k] = OrgStrategy.from_dict(strat.to_dict())
            org_retained += 1
        spec.org_store = new_org

    ser_bytes = len(spec.serialize().encode("utf-8"))
    report = {
        "name": name,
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
    name: str = "budgeted",
) -> tuple[ConsolidatingLearner | None, dict[str, Any]]:
    """Greedily retain dependency-complete capabilities in priority order under a serialized v32 byte cap."""
    chosen: list[str] = []
    empty_spec, empty_rep = extract_specialist(master, (), include_org=include_org, name=name)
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
        cand_spec, cand_rep = extract_specialist(master, trial, include_org=include_org, name=name)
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
        "closure": best_rep["closure"],
    }


def merge_specialist(
    master: ConsolidatingLearner,
    specialist: ConsolidatingLearner,
    *,
    source_name: str = "specialist",
    force_fail_check: bool = False,
) -> tuple[ConsolidatingLearner, dict[str, Any]]:
    """Transactionally merge `specialist` discoveries into `master` with atomic rollback on failure.

    Never silently overwrites incompatible existing tokens or sources!
    Deduplicates equivalent implementations by canonical signature and preserves provenance.
    """
    # Stage onto an isolated clone so `master` is NEVER partially mutated on failure!
    staged = ConsolidatingLearner.restore(master.serialize(), incremental=master.incremental)
    sg = staged.graph
    ig = specialist.graph

    identical_skipped: list[str] = []
    equivalent_aliased: list[dict[str, str]] = []
    conflicts_preserved: list[dict[str, str]] = []
    imported_tokens: list[str] = []
    imported_sources: list[str] = []

    # Topological order over specialist tokens so dependencies import before dependents
    dc = dependency_closure(ig, list(ig.lib.tokens))
    for tid in dc["closure"]:
        itok = ig.lib.tokens[tid]
        idom = ig.domains.get(tid, "number")
        if tid in sg.lib.tokens:
            mtok = sg.lib.tokens[tid]
            if mtok.template == itok.template and tuple(mtok.param_names) == tuple(itok.param_names) and sg.domains.get(tid) == idom:
                identical_skipped.append(tid)
            else:
                # Same ID, incompatible implementation -> preserve master, log conflict!
                conflicts_preserved.append({"kind": "token_id_conflict", "id": tid, "source": source_name})
            continue
        # Check canonical implementation equivalence (avoid duplicating identical function under a new ID!)
        can_key = staged._canonical_dag_key(itok.template, itok.param_names, idom) if staged.incremental else None
        existing_equiv = staged.implementations.get(can_key) if can_key is not None else None
        if existing_equiv is not None:
            equivalent_aliased.append({"incoming": tid, "existing": existing_equiv})
            continue
        # Verify all token dependencies are present in staged (after earlier topological imports!)
        missing_deps = [d for d in itok.dependencies if d.startswith("tok:") and d not in sg.lib.tokens]
        if missing_deps:
            conflicts_preserved.append({"kind": "missing_dependency", "id": tid, "missing": ",".join(missing_deps)})
            continue
        sg.lib.register(CognitiveToken(
            immutable_id=tid,
            template=sg.intern(itok.template),
            param_names=tuple(itok.param_names),
            provenance=f"merged:{source_name}:{itok.provenance}",
            dependencies=tuple(itok.dependencies),
            epistemic_status=itok.epistemic_status,
            validation_count=itok.validation_count,
        ))
        sg.domains[tid] = idom
        sg.record_acquisition(tid)
        if can_key is not None:
            staged.implementations[can_key] = tid
        imported_tokens.append(tid)

    # Merge sources conservatively (same label with different semantics -> conflict preserved!)
    for sid, isrc in ig.sources.items():
        if sid in sg.sources:
            msrc = sg.sources[sid]
            if msrc.original == isrc.original and msrc.domain == isrc.domain:
                continue
            conflicts_preserved.append({"kind": "source_label_conflict", "id": sid, "source": source_name})
            continue
        refs = [r for r in references(isrc.body) if r.startswith("tok:")]
        if any(r not in sg.lib.tokens for r in refs):
            conflicts_preserved.append({"kind": "source_missing_dep", "id": sid, "source": source_name})
            continue
        sg.sources[sid] = Source(
            body=sg.intern(isrc.body),
            domain=isrc.domain,
            provenance=f"merged:{source_name}:{isrc.provenance}",
            evidence=isrc.evidence,
            original=sg.intern(isrc.original),
            validation=list(isrc.validation) if isrc.validation is not None else None,
        )
        imported_sources.append(sid)

    # Merge compatible OrgStrategyStore strategies conservatively (never double-count identical evidence!)
    org_imported = 0
    org_conflicts = 0
    if specialist.org_store is not None:
        if staged.org_store is None:
            staged.org_store = OrgStrategyStore()
        for k, strat in specialist.org_store.strategies.items():
            if k not in staged.org_store.strategies:
                from concept.tokens.requirements import OrgStrategy
                staged.org_store.strategies[k] = OrgStrategy.from_dict(strat.to_dict())
                org_imported += 1
            else:
                cur = staged.org_store.strategies[k]
                if cur.epistemic_status != strat.epistemic_status:
                    org_conflicts += 1

    # Commit transaction ONLY if integrity passes (and no forced failure test triggered!)
    issues = sg.lib.validate_integrity()
    if force_fail_check or issues:
        return master, {
            "committed": False,
            "rolled_back": True,
            "reason": "forced_failure" if force_fail_check else f"integrity_failure:{issues}",
            "imported_tokens": [],
            "conflicts_preserved": conflicts_preserved,
        }

    staged.events.append({
        "kind": "merged_specialist",
        "source": source_name,
        "imported_tokens": list(imported_tokens),
        "equivalent_aliased": len(equivalent_aliased),
        "conflicts_preserved": len(conflicts_preserved),
    })
    staged.refresh()
    staged.rebuild_implementations(incremental=staged.incremental)
    return staged, {
        "committed": True,
        "rolled_back": False,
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
    """Demand-driven conceptual requirement request to `master` (NO privileged token ID!).

    Returns a dependency-complete mini-package containing only the matched capability + dependencies.
    """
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
