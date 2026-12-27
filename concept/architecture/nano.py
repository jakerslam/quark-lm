"""Quark Nano: Unified micro-scale concept-native reasoning engine (AutoResearch Cycle 3).

Combines validated Cycle 1-2 mechanisms inside ONE persistent engine state:
  - Shared primitive & entity representations (Nano-scale factorized binding, dim=4..16)
  - Persistent reusable rule store (stable ID, preconditions, consequence, exceptions, provenance)
  - Exact deterministic operators (forward-chaining deduction with machine-verifiable proofs)
  - Variable query interface (same persistent engine answers multiple query types without retraining)
  - Epistemic truth outcomes (TRUE / FALSE / UNKNOWN / DISPUTED)
  - Full total-system resource accounting (neural params + registry bytes + rule bytes)
"""

from dataclasses import dataclass, field
import json
from typing import Any

import torch
from torch import nn

from concept.architecture.factorized import GeneralizedFactorizedConceptModel
from concept.ontology.addressing import SemanticAddressTree
from concept.ontology.schema import TruthStatus


@dataclass
class PersistentRule:
    rule_id: str
    name: str
    pos_preconditions: frozenset[str]
    neg_preconditions: frozenset[str] = field(default_factory=frozenset)
    exception_conditions: frozenset[str] = field(default_factory=frozenset)
    consequence: str = ""
    confidence: float = 1.0
    provenance: str = "acquired"
    version: int = 1

    def matches(self, facts: set[str] | frozenset[str]) -> bool:
        if not self.pos_preconditions.issubset(facts):
            return False
        if not self.neg_preconditions.isdisjoint(facts):
            return False
        if self.exception_conditions and self.exception_conditions.issubset(facts):
            return False
        return True

    def byte_size(self) -> int:
        return len(json.dumps({
            "id": self.rule_id,
            "name": self.name,
            "pos": sorted(self.pos_preconditions),
            "neg": sorted(self.neg_preconditions),
            "exc": sorted(self.exception_conditions),
            "out": self.consequence,
            "c": self.confidence,
            "v": self.version,
        }).encode("utf-8"))


@dataclass
class ProofStep:
    rule_id: str
    premises: tuple[str, ...]
    conclusion: str


@dataclass
class NanoReasoningResult:
    status: TruthStatus
    proof: tuple[ProofStep, ...] = ()
    derived_facts: frozenset[str] = field(default_factory=frozenset)
    steps_used: int = 0
    query_type: str = ""


class QuarkNano(nn.Module):
    """Unified persistent micro-scale reasoning engine (Nano-Lite <1K / Nano <10K params)."""

    def __init__(
        self,
        tree: SemanticAddressTree,
        uid_to_idx: dict[str, int],
        dim: int = 4,
        aggregator: str = "product",
    ):
        super().__init__()
        self.tree = tree
        self.uid_to_idx = dict(uid_to_idx)
        self.dim = dim

        # Shared Nano-scale factorized binding module (234 params at dim=4!)
        self.binder = GeneralizedFactorizedConceptModel(
            tree, uid_to_idx, dim=dim, aggregator=aggregator
        )

        # Persistent symbolic knowledge & rule store (cumulative across episodes!)
        self.rules: dict[str, PersistentRule] = {}
        self.taxonomy: dict[str, str] = {}            # child -> parent
        self.inherited_props: dict[str, set[str]] = {} # taxon -> inherited property set
        self.revision_log: list[dict[str, Any]] = []

    # ---- Episode / knowledge persistence APIs ----
    def register_rule(self, rule: PersistentRule) -> None:
        if rule.rule_id in self.rules:
            old = self.rules[rule.rule_id]
            rule.version = old.version + 1
            self.revision_log.append({
                "rule_id": rule.rule_id,
                "old_version": old.version,
                "new_version": rule.version,
                "reason": "knowledge_revision",
            })
        self.rules[rule.rule_id] = rule

    def revise_rule_add_exception(self, rule_id: str, exception_cond: str) -> None:
        if rule_id not in self.rules:
            raise KeyError(f"Unknown rule_id: {rule_id}")
        old = self.rules[rule_id]
        updated = PersistentRule(
            rule_id=old.rule_id,
            name=old.name,
            pos_preconditions=old.pos_preconditions,
            neg_preconditions=old.neg_preconditions,
            exception_conditions=old.exception_conditions | {exception_cond},
            consequence=old.consequence,
            confidence=old.confidence,
            provenance="revised",
            version=old.version + 1,
        )
        self.rules[rule_id] = updated
        self.revision_log.append({
            "rule_id": rule_id,
            "old_version": old.version,
            "new_version": updated.version,
            "added_exception": exception_cond,
        })

    def register_taxon(self, child: str, parent: str) -> None:
        self.taxonomy[child] = parent

    def register_taxon_property(self, taxon: str, prop: str) -> None:
        self.inherited_props.setdefault(taxon, set()).add(prop)

    def resolve_inherited_properties(self, entity_taxon: str) -> set[str]:
        props: set[str] = set()
        seen: set[str] = set()
        cur: str | None = entity_taxon
        while cur is not None and cur not in seen:
            seen.add(cur)
            props.update(self.inherited_props.get(cur, ()))
            cur = self.taxonomy.get(cur)
        return props

    # ---- Common query interface (no retraining to switch query types!) ----
    def query_binding(
        self,
        entity_prim_ids: torch.Tensor,
        query_prim_ids: torch.Tensor,
        query_mask: torch.Tensor | None = None,
        entity_mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        return self.binder(entity_prim_ids, query_prim_ids, query_mask=query_mask, entity_mask=entity_mask)

    def query_deduce(
        self,
        initial_facts: set[str] | frozenset[str],
        target_fact: str,
        max_steps: int = 32,
        negated_facts: set[str] | frozenset[str] = frozenset(),
    ) -> NanoReasoningResult:
        """Forward-chaining deduction using persistent acquired rules with verifiable proof."""
        facts = set(initial_facts)
        proof: list[ProofStep] = []
        steps = 0
        if target_fact in facts and target_fact in negated_facts:
            return NanoReasoningResult(TruthStatus.DISPUTED, tuple(proof), frozenset(facts), steps, "deduce")
        if target_fact in facts:
            return NanoReasoningResult(TruthStatus.TRUE, tuple(proof), frozenset(facts), steps, "deduce")

        for _ in range(max_steps):
            derived_any = False
            for rule in self.rules.values():
                if not rule.consequence or rule.consequence in facts:
                    continue
                if rule.matches(facts):
                    facts.add(rule.consequence)
                    proof.append(ProofStep(rule.rule_id, tuple(sorted(rule.pos_preconditions)), rule.consequence))
                    steps += 1
                    derived_any = True
                    if rule.consequence == target_fact:
                        status = TruthStatus.DISPUTED if target_fact in negated_facts else TruthStatus.TRUE
                        return NanoReasoningResult(status, tuple(proof), frozenset(facts), steps, "deduce")
            if not derived_any:
                break
        if target_fact in negated_facts:
            return NanoReasoningResult(TruthStatus.FALSE, tuple(proof), frozenset(facts), steps, "deduce")
        return NanoReasoningResult(TruthStatus.UNKNOWN, tuple(proof), frozenset(facts), steps, "deduce")

    def query_transitive_relation(
        self,
        edges: list[tuple[str, str, str]],  # (src, rel, dst)
        rel_type: str,
        src: str,
        dst: str,
        max_hops: int = 32,
    ) -> NanoReasoningResult:
        """Exact transitive closure query (e.g. `contains(A, C)` across arbitrary scenes)."""
        adj: dict[str, list[str]] = {}
        for u, r, v in edges:
            if r == rel_type:
                adj.setdefault(u, []).append(v)
        visited = {src}
        frontier = [src]
        parent: dict[str, str] = {}
        hops = 0
        while frontier and hops < max_hops:
            nxt: list[str] = []
            for u in frontier:
                for v in adj.get(u, ()):
                    if v == dst:
                        parent[v] = u
                        # Reconstruct verifiable proof chain
                        chain: list[ProofStep] = []
                        cur = dst
                        while cur in parent:
                            prev = parent[cur]
                            chain.append(ProofStep(f"rel:{rel_type}", (prev,), cur))
                            cur = prev
                        chain.reverse()
                        return NanoReasoningResult(TruthStatus.TRUE, tuple(chain), frozenset(visited | {dst}), hops + 1, "transitive")
                    if v not in visited:
                        visited.add(v)
                        parent[v] = u
                        nxt.append(v)
            frontier = nxt
            hops += 1
        return NanoReasoningResult(TruthStatus.FALSE, (), frozenset(visited), hops, "transitive")

    # ---- Total-system resource accounting ----
    def resource_report(self) -> dict[str, int]:
        trainable = sum(p.numel() for p in self.parameters() if p.requires_grad)
        frozen = sum(p.numel() for p in self.parameters() if not p.requires_grad)
        rule_bytes = sum(r.byte_size() for r in self.rules.values())
        tax_bytes = len(json.dumps({"tax": self.taxonomy, "props": {k: sorted(v) for k, v in self.inherited_props.items()}}).encode("utf-8"))
        neural_bytes = (trainable + frozen) * 4
        return {
            "trainable_neural_params": trainable,
            "frozen_neural_params": frozen,
            "neural_fp32_bytes": neural_bytes,
            "persistent_rules_count": len(self.rules),
            "persistent_rules_bytes": rule_bytes,
            "taxonomy_bytes": tax_bytes,
            "total_system_bytes": neural_bytes + rule_bytes + tax_bytes,
        }


def verify_proof(initial_facts: set[str], proof: tuple[ProofStep, ...], rules: dict[str, PersistentRule], target: str) -> bool:
    """Independent proof verifier checking every step against stored rules."""
    facts = set(initial_facts)
    for step in proof:
        if step.rule_id not in rules:
            return False
        rule = rules[step.rule_id]
        if not rule.matches(facts):
            return False
        if rule.consequence != step.conclusion:
            return False
        facts.add(step.conclusion)
    return target in facts
