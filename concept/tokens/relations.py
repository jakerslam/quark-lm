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
        # conclusion -> list of frozenset(premise_ids) (multiple independent justifications allowed!)
        self.justifications: dict[str, list[set[str]]] = defaultdict(list)
        self.independent_evidence: dict[str, set[str]] = defaultdict(set)

    def register(self, item_id: str, status: str = "valid") -> None:
        self.items[item_id] = status

    def record_discovery(self, helper_id: str, discovered_id: str) -> None:
        self.items.setdefault(helper_id, "valid")
        self.items.setdefault(discovered_id, "valid")
        self.discovery_edges[helper_id].add(discovered_id)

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

    def revise_on_contradiction(self, contradicted_id: str) -> dict[str, list[str]]:
        """Propagate contradiction ONLY through unsupported logical dependencies!"""
        self.items[contradicted_id] = "contradicted"
        invalidated: list[str] = []
        preserved_alt: list[str] = []
        preserved_indep: list[str] = []
        preserved_discovery: list[str] = []

        # Collect discovery-only descendants for explicit reporting
        for dst in sorted(self.discovery_edges.get(contradicted_id, ())):
            if dst not in self.justifications or all(contradicted_id not in j for j in self.justifications[dst]):
                preserved_discovery.append(dst)

        # Iterative fixed-point revision over logical justifications
        changed = True
        while changed:
            changed = False
            for cid, jlist in sorted(self.justifications.items()):
                if self.items.get(cid) in ("contradicted", "invalidated"):
                    continue
                if not jlist:
                    continue
                uses_bad = any(
                    any(self.items.get(p) in ("contradicted", "invalidated") for p in j)
                    for j in jlist
                )
                if not uses_bad:
                    continue
                # Check if an uncompromised alternative justification exists
                has_good_just = any(
                    all(self.items.get(p) == "valid" for p in j)
                    for j in jlist
                )
                if has_good_just:
                    if cid not in preserved_alt:
                        preserved_alt.append(cid)
                    continue
                # Check if independently verified regardless of its original premise!
                if self.independent_evidence.get(cid):
                    if cid not in preserved_indep:
                        preserved_indep.append(cid)
                    continue
                # No valid justification and no independent evidence -> invalidate!
                self.items[cid] = "invalidated"
                invalidated.append(cid)
                changed = True

        unaffected = sorted(
            iid for iid, st in self.items.items()
            if st == "valid" and iid not in preserved_alt and iid not in preserved_indep and iid not in preserved_discovery
        )
        return {
            "contradicted": [contradicted_id],
            "invalidated": sorted(invalidated),
            "preserved_alt_justification": sorted(preserved_alt),
            "preserved_independent_evidence": sorted(preserved_indep),
            "preserved_discovery_only": sorted(preserved_discovery),
            "unaffected": unaffected,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "items": dict(self.items),
            "discovery_edges": {k: sorted(v) for k, v in sorted(self.discovery_edges.items())},
            "justifications": {k: [sorted(j) for j in v] for k, v in sorted(self.justifications.items())},
            "independent_evidence": {k: sorted(v) for k, v in sorted(self.independent_evidence.items())},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DependencyLedger":
        dl = cls()
        dl.items = dict(data.get("items", {}))
        for k, v in data.get("discovery_edges", {}).items():
            dl.discovery_edges[k] = set(v)
        for k, v in data.get("justifications", {}).items():
            dl.justifications[k] = [set(j) for j in v]
        for k, v in data.get("independent_evidence", {}).items():
            dl.independent_evidence[k] = set(v)
        return dl
