"""Unified relational knowledge, `ExprNode` relational algebra, and discovery-vs-logical dependency revision.

Cycle 60 — Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.

Consolidates the validated findings from Cycles 58–59 into one compact production module:
  - `eval_rel_expr` / `subst_rel` / `synthesize_rel_properties` / `select_relevant_properties`:
    pure `ExprNode` relational algebra (`REL`, `ID`, `CONV`, `COMP`, `INTER`, `SUBSET`),
    ZERO predefined transitivity/symmetry detectors!
  - `RelationalPropertyStore`: persistent JSON store of acquired relational properties
    with episode-ID deduplication, strict epistemic status (`hypothesis | refuted | unknown`),
    and revision tracking.
  - `DependencyLedger`: explicitly separates:
      * **discovery dependencies** (`A --helped_discover--> B`): B survives if A is contradicted!
      * **logical justifications** (`A --logically_supports--> B`): B is reconsidered/invalidated
        ONLY if NO independent alternative justification or verification remains!
    Full JSON persistence and lossless revision reports.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.recursive_library import decode, encode


def eval_rel_expr(expr: E, env: dict[str, set[tuple[str, str]]], nodes: set[str]) -> set[tuple[str, str]] | bool:
    """Execute a pure `ExprNode` relational expression (`REL`, `ID`, `CONV`, `COMP`, `INTER`, `SUBSET`)."""
    op = expr.op
    if op == "REL":
        return set(env[expr.args[0]])
    if op == "ID":
        return {(n, n) for n in nodes}
    if op == "CONV":
        r = eval_rel_expr(expr.args[0], env, nodes)
        return {(b, a) for a, b in r}
    if op == "COMP":
        l = eval_rel_expr(expr.args[0], env, nodes)
        r = eval_rel_expr(expr.args[1], env, nodes)
        by_first: dict[str, list[str]] = {}
        for x, y in r:
            by_first.setdefault(x, []).append(y)
        out: set[tuple[str, str]] = set()
        for a, b in l:
            for c in by_first.get(b, ()):
                out.add((a, c))
        return out
    if op == "INTER":
        l = eval_rel_expr(expr.args[0], env, nodes)
        r = eval_rel_expr(expr.args[1], env, nodes)
        return l & r
    if op == "SUBSET":
        l = eval_rel_expr(expr.args[0], env, nodes)
        r = eval_rel_expr(expr.args[1], env, nodes)
        return l.issubset(r)
    raise ValueError(f"unknown_rel_op:{op}")


def subst_rel(expr: E, target_name: str, replacement: E) -> E:
    """Substitute all occurrences of `REL(target_name)` inside `expr`."""
    if expr.op == "REL" and expr.args[0] == target_name:
        return replacement
    return E(expr.op, tuple(subst_rel(a, target_name, replacement) if isinstance(a, E) else a for a in expr.args))


def _generic_rel_terms(rel_name: str = "R", max_depth: int = 1) -> list[E]:
    level0: list[E] = [E("REL", (rel_name,)), E("ID", ())]
    all_terms = list(level0)
    seen = {t.pretty() for t in all_terms}
    frontier = list(level0)
    for _ in range(max_depth):
        nxt: list[E] = []
        for t in frontier:
            if t.op not in ("CONV", "ID"):
                c = E("CONV", (t,))
                if c.pretty() not in seen:
                    seen.add(c.pretty())
                    nxt.append(c)
        cur_pool = list(all_terms)
        for a in cur_pool:
            for b in frontier:
                if a.op == "ID" or b.op == "ID":
                    continue
                comp = E("COMP", (a, b))
                if comp.pretty() not in seen:
                    seen.add(comp.pretty())
                    nxt.append(comp)
        all_terms.extend(nxt)
        frontier = nxt
    return all_terms


@dataclass
class AcquiredRelProperty:
    """First-class persistent relational property represented as an executable `ExprNode`."""
    prop_id: str
    expr: E
    role_var: str = "R"
    status: str = "hypothesis"  # "hypothesis" | "refuted" | "unknown"
    support_graphs: int = 0
    counterexamples: int = 0
    seen_episodes: set[str] = field(default_factory=set)
    provenance: str = "autonomous_synthesis"

    def to_dict(self) -> dict[str, Any]:
        return {
            "prop_id": self.prop_id,
            "expr": encode(self.expr),
            "role_var": self.role_var,
            "status": self.status,
            "support_graphs": self.support_graphs,
            "counterexamples": self.counterexamples,
            "seen_episodes": sorted(self.seen_episodes),
            "provenance": self.provenance,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AcquiredRelProperty":
        return cls(
            prop_id=data["prop_id"],
            expr=decode(data["expr"]),
            role_var=data.get("role_var", "R"),
            status=data.get("status", "hypothesis"),
            support_graphs=data.get("support_graphs", 0),
            counterexamples=data.get("counterexamples", 0),
            seen_episodes=set(data.get("seen_episodes", ())),
            provenance=data.get("provenance", "autonomous_synthesis"),
        )


class RelationalPropertyStore:
    """Persistent store for autonomously synthesized `ExprNode` relational properties."""

    def __init__(self) -> None:
        self.properties: dict[str, AcquiredRelProperty] = {}
        self.by_expr: dict[str, str] = {}

    def synthesize_and_add(
        self,
        pos_graphs: list[tuple[set[str], set[tuple[str, str]]]],
        neg_graphs: list[tuple[set[str], set[tuple[str, str]]]],
        *,
        rel_name: str = "R",
        max_depth: int = 1,
        episode_id: str | None = None,
    ) -> tuple[list[AcquiredRelProperty], int]:
        """Synthesize non-trivial `SUBSET(lhs, REL(rel_name))` properties with ZERO predefined detectors!"""
        target = E("REL", (rel_name,))
        tk = target.pretty()
        candidates = [
            E("SUBSET", (t, target))
            for t in _generic_rel_terms(rel_name, max_depth=max_depth)
            if t.pretty() != tk and t.op != "ID"
        ]
        added: list[AcquiredRelProperty] = []
        exams = 0
        for pred in candidates:
            exams += 1
            all_pos = all(eval_rel_expr(pred, {rel_name: es}, ns) for ns, es in pos_graphs)
            any_neg = any(not eval_rel_expr(pred, {rel_name: es}, ns) for ns, es in neg_graphs)
            if not (all_pos and any_neg):
                continue
            ek = pred.pretty()
            if ek in self.by_expr:
                existing = self.properties[self.by_expr[ek]]
                if episode_id is None or episode_id not in existing.seen_episodes:
                    existing.support_graphs += len(pos_graphs)
                    if episode_id is not None:
                        existing.seen_episodes.add(episode_id)
                added.append(existing)
                continue
            pid = f"relprop:{len(self.properties) + 1}"
            prop = AcquiredRelProperty(
                prop_id=pid, expr=pred, role_var=rel_name, status="hypothesis",
                support_graphs=len(pos_graphs),
                seen_episodes={episode_id} if episode_id is not None else set(),
            )
            self.properties[pid] = prop
            self.by_expr[ek] = pid
            added.append(prop)
        return added, exams

    def select_for_derived(
        self,
        target_rel_expr: E,
        pos_graphs: list[tuple[set[str], set[tuple[str, str]]]],
        neg_graphs: list[tuple[str, set[tuple[str, str]]]] | list[tuple[set[str], set[tuple[str, str]]]],
        *,
        input_rel_name: str = "B",
    ) -> tuple[list[AcquiredRelProperty], int]:
        """Autonomously select and test active acquired properties on a derived relationship (NO target ID!)."""
        active = [p for p in self.properties.values() if p.status == "hypothesis"]
        has_2hop = any(
            len(eval_rel_expr(E("COMP", (target_rel_expr, target_rel_expr)), {input_rel_name: es}, ns)) > 0
            for ns, es in pos_graphs[:2]
        )
        ordered = sorted(
            active,
            key=lambda p: (
                -(1 if (has_2hop and p.expr.args[0].op == "COMP") else 0),
                -(1 if p.expr.args[1].op == "REL" else 0),
                -p.support_graphs,
                p.prop_id,
            ),
        )
        matched: list[AcquiredRelProperty] = []
        exams = 0
        for p in ordered:
            inst = subst_rel(p.expr, p.role_var, target_rel_expr)
            exams += 1
            if all(eval_rel_expr(inst, {input_rel_name: es}, ns) for ns, es in pos_graphs) and any(
                not eval_rel_expr(inst, {input_rel_name: es}, ns) for ns, es in neg_graphs
            ):
                matched.append(p)
        return matched, exams

    def record_counterexample(self, prop_id: str, *, episode_id: str | None = None) -> bool:
        """Refute universal applicability of `prop_id` on contradictory evidence."""
        prop = self.properties.get(prop_id)
        if prop is None:
            return False
        if episode_id is not None and episode_id in prop.seen_episodes:
            return False
        if episode_id is not None:
            prop.seen_episodes.add(episode_id)
        prop.counterexamples += 1
        prop.status = "refuted"
        return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "properties": [p.to_dict() for p in sorted(self.properties.values(), key=lambda x: x.prop_id)],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RelationalPropertyStore":
        st = cls()
        for item in data.get("properties", ()):
            p = AcquiredRelProperty.from_dict(item)
            st.properties[p.prop_id] = p
            st.by_expr[p.expr.pretty()] = p.prop_id
        return st


class DependencyLedger:
    """Distinguishes **discovery provenance** from **logical justification** during revision!

    Invariants:
      - Discovery link `A --discovered--> B`: if A is contradicted, B is PRESERVED.
      - Logical link `A --supports--> B`: if A is contradicted, B is invalidated ONLY if B has
        no independent verification AND no alternative uncompromised logical justification.
      - Unrelated intelligence is ALWAYS preserved.
    """

    def __init__(self) -> None:
        self.items: dict[str, str] = {}  # item_id -> "valid" | "contradicted" | "invalidated"
        self.discovery_edges: dict[str, set[str]] = defaultdict(set)  # src -> {dst}
        self.execution_edges: dict[str, set[str]] = defaultdict(set)  # caller -> {callee}
        # conclusion -> list of set(premise_ids) (multiple independent conjunctive justifications!)
        self.justifications: dict[str, list[set[str]]] = defaultdict(list)
        self.independent_evidence: dict[str, set[str]] = defaultdict(set)

    def register(self, item_id: str, status: str = "valid") -> None:
        self.items[item_id] = status

    def record_discovery(self, helper_id: str, discovered_id: str) -> None:
        self.items.setdefault(helper_id, "valid")
        self.items.setdefault(discovered_id, "valid")
        self.discovery_edges[helper_id].add(discovered_id)

    def record_execution_dep(self, caller_id: str, callee_id: str) -> None:
        self.items.setdefault(caller_id, "valid")
        self.items.setdefault(callee_id, "valid")
        self.execution_edges[caller_id].add(callee_id)

    def record_logical_support(self, premises: list[str] | set[str], conclusion_id: str) -> None:
        for p in premises:
            self.items.setdefault(p, "valid")
        self.items.setdefault(conclusion_id, "valid")
        pset = set(premises)
        if pset not in self.justifications[conclusion_id]:
            self.justifications[conclusion_id].append(pset)

    def add_independent_evidence(self, item_id: str, evidence_id: str) -> None:
        self.items.setdefault(item_id, "valid")
        self.independent_evidence[item_id].add(evidence_id)

    def _compute_well_founded_grounding(self, contradicted: set[str]) -> set[str]:
        """Least-fixed-point grounding: cyclic justifications CANNOT manufacture independent support!"""
        grounded: set[str] = set()
        for iid in self.items:
            if iid in contradicted:
                continue
            jlist = self.justifications.get(iid)
            # Base axiom (no logical justifications) OR independently verified conclusion
            if not jlist or self.independent_evidence.get(iid):
                grounded.add(iid)
        changed = True
        while changed:
            changed = False
            for iid, jlist in self.justifications.items():
                if iid in grounded or iid in contradicted or not jlist:
                    continue
                if any(all(p in grounded for p in j) for j in jlist):
                    grounded.add(iid)
                    changed = True
        return grounded

    def _apply_grounding(self, contradicted_ids: list[str]) -> dict[str, list[str]]:
        contradicted = {iid for iid, st in self.items.items() if st == "contradicted"} | set(contradicted_ids)
        for iid in contradicted_ids:
            self.items[iid] = "contradicted"

        grounded = self._compute_well_founded_grounding(contradicted)
        invalidated: list[str] = []
        preserved_alt: list[str] = []
        preserved_indep: list[str] = []
        preserved_discovery: list[str] = []
        revalidated: list[str] = []

        for cid in sorted(contradicted_ids):
            for dst in sorted(self.discovery_edges.get(cid, ())):
                if dst in grounded and (
                    dst not in self.justifications or all(cid not in j for j in self.justifications[dst])
                ):
                    if dst not in preserved_discovery:
                        preserved_discovery.append(dst)

        for iid in sorted(self.items):
            if iid in contradicted:
                continue
            prev = self.items[iid]
            jlist = self.justifications.get(iid)
            if iid in grounded:
                self.items[iid] = "valid"
                if prev == "invalidated":
                    revalidated.append(iid)
                if jlist:
                    uses_bad = any(any(p not in grounded for p in j) for j in jlist)
                    if uses_bad:
                        has_grounded_alt = any(all(p in grounded for p in j) for j in jlist)
                        if has_grounded_alt:
                            preserved_alt.append(iid)
                        elif self.independent_evidence.get(iid):
                            preserved_indep.append(iid)
            else:
                self.items[iid] = "invalidated"
                invalidated.append(iid)

        unaffected = sorted(
            iid for iid, st in self.items.items()
            if st == "valid"
            and iid not in preserved_alt
            and iid not in preserved_indep
            and iid not in preserved_discovery
            and iid not in revalidated
        )
        return {
            "contradicted": sorted(contradicted_ids),
            "invalidated": sorted(invalidated),
            "preserved_alt_justification": sorted(preserved_alt),
            "preserved_independent_evidence": sorted(preserved_indep),
            "preserved_discovery_only": sorted(preserved_discovery),
            "revalidated": sorted(revalidated),
            "unaffected": unaffected,
        }

    def revise_on_contradiction(self, contradicted_id: str) -> dict[str, list[str]]:
        """Propagate contradiction via well-founded grounding (eliminates cyclic self-justification)."""
        return self._apply_grounding([contradicted_id])

    def revalidate(self, item_id: str | None = None) -> dict[str, list[str]]:
        """Restore `item_id` (if given) from contradicted state and recompute well-founded support."""
        if item_id is not None and item_id in self.items and self.items[item_id] == "contradicted":
            self.items[item_id] = "valid"
        return self._apply_grounding([])

    def to_dict(self) -> dict[str, Any]:
        return {
            "items": dict(self.items),
            "discovery_edges": {k: sorted(v) for k, v in sorted(self.discovery_edges.items())},
            "execution_edges": {k: sorted(v) for k, v in sorted(self.execution_edges.items())},
            "justifications": {k: [sorted(j) for j in v] for k, v in sorted(self.justifications.items())},
            "independent_evidence": {k: sorted(v) for k, v in sorted(self.independent_evidence.items())},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DependencyLedger":
        dl = cls()
        dl.items = dict(data.get("items", {}))
        for k, v in data.get("discovery_edges", {}).items():
            dl.discovery_edges[k] = set(v)
        for k, v in data.get("execution_edges", {}).items():
            dl.execution_edges[k] = set(v)
        for k, v in data.get("justifications", {}).items():
            dl.justifications[k] = [set(j) for j in v]
        for k, v in data.get("independent_evidence", {}).items():
            dl.independent_evidence[k] = set(v)
        return dl


# ---------------------------------------------------------------------------
# Cycle 61: Architectural Subtraction & Autonomous Requirement Dispatch
# Relational properties live as ordinary `CognitiveToken`s in `graph.lib`
# with `domain="relation"` — ZERO duplicate authoritative store required!
# ---------------------------------------------------------------------------

def sync_rel_store_to_lib(rel_store: RelationalPropertyStore, graph: Any) -> list[str]:
    """Migrate legacy `RelationalPropertyStore` entries into shared `graph.lib` (`domain='relation'`)."""
    from concept.tokens.cognitive_token_lib import CognitiveToken
    added: list[str] = []
    for p in sorted(rel_store.properties.values(), key=lambda x: x.prop_id):
        if p.prop_id in graph.lib.tokens:
            continue
        status = "refuted" if p.status == "refuted" else "validated"
        tok = CognitiveToken(
            immutable_id=p.prop_id,
            template=p.expr,
            param_names=(p.role_var,),
            provenance=p.provenance,
            epistemic_status=status,
            validation_count=p.support_graphs,
        )
        graph.lib.register(tok)
        graph.domains[p.prop_id] = "relation"
        added.append(p.prop_id)
    return added


def rel_tokens_in_lib(graph: Any, *, include_refuted: bool = False) -> list[Any]:
    """Return relational `CognitiveToken`s stored inside the unified `RecursiveLibrary`."""
    out = []
    for tid, tok in sorted(graph.lib.tokens.items()):
        if graph.domains.get(tid) != "relation":
            continue
        if not include_refuted and tok.epistemic_status == "refuted":
            continue
        out.append(tok)
    return out


def _promote_rel_token(
    learner: Any,
    expr: E,
    rel_name: str,
    support_graphs: int,
    episode_id: str | None = None,
) -> tuple[str, bool]:
    """Promote a relational property directly into `learner.graph.lib` as an ordinary `CognitiveToken`."""
    from concept.tokens.cognitive_token_lib import CognitiveToken
    from concept.tokens.recursive_library import digest
    ek = expr.pretty()
    for tok in rel_tokens_in_lib(learner.graph, include_refuted=True):
        if tok.template.pretty() == ek:
            if tok.epistemic_status != "refuted":
                tok.validation_count += support_graphs
            return tok.immutable_id, False
    tid = f"tok:rel:{digest((ek, rel_name))}"
    learner.graph.validate_tree(expr, "relation", {rel_name})
    tok = CognitiveToken(
        immutable_id=tid,
        template=expr,
        param_names=(rel_name,),
        provenance=f"autonomous_rel:{episode_id or 'stream'}",
        epistemic_status="validated",
        validation_count=support_graphs,
    )
    learner.graph.lib.register(tok)
    learner.graph.domains[tid] = "relation"
    learner.graph.record_acquisition(tid)
    if learner.dep_ledger is None:
        learner.dep_ledger = DependencyLedger()
    learner.dep_ledger.register(tid, "valid")
    return tid, True


def resolve_requirement(learner: Any, req: dict[str, Any]) -> dict[str, Any]:
    """Small, general, requirement-driven entry point over unified `ConsolidatingLearner`.

    The caller supplies **observations and an unresolved requirement**, NEVER a target token ID
    or which internal solver/reviser to call. Behavior emerges from the requirement shape:
      1. Contradictory observation (`counterexample_graphs`) -> automatically locates all
         validated relational tokens falsified by the observation, marks them `refuted`, and
         triggers well-founded `DependencyLedger` revision.
      2. Relational observation (`pos_graphs` / `neg_graphs`, optional `target_rel_expr`) ->
         checks existing validated relational tokens in `graph.lib` first (reusing without
         target IDs); returns `unknown` if evidence is insufficient; synthesizes and promotes
         new `CognitiveToken(domain='relation')` only when existing intelligence does not suffice.
      3. Functional observation (`demos`, `names`, optional `held`) -> delegates to existing
         `learner.solve()` and `learner.promote()` on the exact same `graph.lib` and `dep_ledger`.
    """
    if learner.dep_ledger is None:
        learner.dep_ledger = DependencyLedger()

    # 1. Contradictory / counterexample evidence -> auto-locate refuted tokens & revise!
    if "counterexample_graphs" in req:
        target_rel_expr = req.get("target_rel_expr")
        in_rel = req.get("input_rel_name", "R")
        c_graphs = req["counterexample_graphs"]
        refuted_ids: list[str] = []
        exams = 0
        for tok in rel_tokens_in_lib(learner.graph, include_refuted=False):
            role_var = tok.param_names[0] if tok.param_names else "R"
            inst = subst_rel(tok.template, role_var, target_rel_expr) if target_rel_expr is not None else tok.template
            if target_rel_expr is None and role_var != in_rel:
                inst = subst_rel(tok.template, role_var, E("REL", (in_rel,)))
            exams += 1
            if any(not eval_rel_expr(inst, {in_rel: es}, ns) for ns, es in c_graphs):
                tok.epistemic_status = "refuted"
                refuted_ids.append(tok.immutable_id)
        if not refuted_ids:
            return {"status": "no_contradiction", "refuted": [], "exams": exams}
        rev = learner.dep_ledger._apply_grounding(refuted_ids)
        return {"status": "revised", "refuted": refuted_ids, "revision": rev, "exams": exams}

    # 2. Relational requirement -> reuse existing tokens first, else synthesize into shared graph.lib!
    if "pos_graphs" in req or "neg_graphs" in req:
        pos_graphs = req.get("pos_graphs") or []
        neg_graphs = req.get("neg_graphs") or []
        if not pos_graphs or not neg_graphs:
            return {"status": "unknown", "reason": "insufficient_evidence", "exams": 0}
        target_rel_expr = req.get("target_rel_expr")
        in_rel = req.get("input_rel_name", "B" if target_rel_expr is not None else "R")
        claim_id = req.get("claim_id")
        episode_id = req.get("episode_id")

        active = rel_tokens_in_lib(learner.graph, include_refuted=False)
        has_2hop = False
        if active:
            probe_expr = target_rel_expr if target_rel_expr is not None else E("REL", (in_rel,))
            has_2hop = any(
                len(eval_rel_expr(E("COMP", (probe_expr, probe_expr)), {in_rel: es}, ns)) > 0
                for ns, es in pos_graphs[:2]
            )
        ordered = sorted(
            active,
            key=lambda t: (
                -(1 if (has_2hop and t.template.args[0].op == "COMP") else 0),
                -(1 if t.template.args[1].op == "REL" else 0),
                -t.validation_count,
                t.immutable_id,
            ),
        )
        exams = 0
        matched: list[Any] = []
        for tok in ordered:
            role_var = tok.param_names[0] if tok.param_names else "R"
            inst = subst_rel(tok.template, role_var, target_rel_expr) if target_rel_expr is not None else (
                subst_rel(tok.template, role_var, E("REL", (in_rel,))) if role_var != in_rel else tok.template
            )
            exams += 1
            if all(eval_rel_expr(inst, {in_rel: es}, ns) for ns, es in pos_graphs) and any(
                not eval_rel_expr(inst, {in_rel: es}, ns) for ns, es in neg_graphs
            ):
                matched.append(tok)
        if matched:
            chosen = matched[0]
            if claim_id:
                learner.dep_ledger.record_logical_support([chosen.immutable_id], claim_id)
            return {
                "status": "resolved_by_reuse",
                "token_id": chosen.immutable_id,
                "expr": chosen.template.pretty(),
                "matched_ids": [t.immutable_id for t in matched],
                "exams": exams,
            }

        # No existing property resolved the requirement -> synthesize from generic ExprNode algebra!
        target_name = in_rel
        synth_base = target_rel_expr if target_rel_expr is not None else E("REL", (target_name,))
        tk = synth_base.pretty()
        max_depth = req.get("max_depth", 1)
        cands = [
            E("SUBSET", (t, E("REL", ("R",))))
            for t in _generic_rel_terms("R", max_depth=max_depth)
            if t.pretty() != "REL('R')" and t.op != "ID"
        ]
        found: list[tuple[str, E]] = []
        for pred in cands:
            exams += 1
            inst = subst_rel(pred, "R", synth_base)
            if inst.args[0].pretty() == tk:
                continue
            if all(eval_rel_expr(inst, {target_name: es}, ns) for ns, es in pos_graphs) and any(
                not eval_rel_expr(inst, {target_name: es}, ns) for ns, es in neg_graphs
            ):
                tid, _ = _promote_rel_token(learner, pred, "R", len(pos_graphs), episode_id=episode_id)
                found.append((tid, pred))
        if found:
            tid0, expr0 = found[0]
            if claim_id:
                learner.dep_ledger.record_logical_support([tid0], claim_id)
            return {
                "status": "resolved_by_synthesis",
                "token_id": tid0,
                "expr": expr0.pretty(),
                "promoted_ids": [tid for tid, _ in found],
                "exams": exams,
            }
        return {"status": "unknown", "reason": "no_property_matched", "exams": exams}

    # 3. Functional (number / logic) requirement -> ordinary ConsolidatingLearner.solve + promote!
    if "demos" in req and "names" in req:
        domain = req.get("domain", "number")
        demos = req["demos"]
        names = req["names"]
        held = req.get("held")
        expr, work = learner.solve(demos, names, domain=domain, excluded=req.get("excluded", frozenset()))
        if expr is None:
            return {"status": "unknown", "reason": "search_exhausted", "work": work.spent()}
        if not held:
            return {"status": "resolved_unverified", "expr": expr.pretty(), "work": work.spent()}
        identity = req.get("identity") or f"auto:{domain}:{len(learner.graph.sources) + 1}"
        tid = learner.promote(identity, expr, names, held, domain=domain)
        if tid is None:
            return {"status": "resolved_by_reuse", "expr": expr.pretty(), "work": work.spent()}
        learner.dep_ledger.register(tid, "valid")
        return {"status": "resolved_by_synthesis", "token_id": tid, "expr": expr.pretty(), "work": work.spent()}

    return {"status": "unknown", "reason": "unrecognized_requirement"}
