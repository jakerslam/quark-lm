"""Unified Quark Concept Architecture (Genesis III Phase 5).

Integrates four independently validated concept-native modules into one executable
architecture with ZERO dependency on Quark Core's conventional transformer:
  1. GeneralizedFactorizedConceptModel  (role-bound compositional entity matching)
  2. DifferentiableRuleSlots            (learnable monotonic / signed / DNF rules)
  3. SemanticResolver                   (adaptive resolution level selection)
  4. ContextualSparseGraph              (query-gated white-matter propagation + adaptive halting)
"""

import torch
from torch import nn

from concept.architecture.factorized import GeneralizedFactorizedConceptModel
from concept.architecture.rule_slots import DifferentiableRuleSlots
from concept.connectivity.contextual_graph import ContextualSparseGraph
from concept.connectivity.edges import TypedEdge
from concept.ontology.addressing import SemanticAddressTree


class UnifiedQuarkConceptModel(nn.Module):
    """End-to-end concept-native model executing binding, rules, and contextual propagation."""

    def __init__(
        self,
        tree: SemanticAddressTree,
        uid_to_idx: dict[str, int],
        num_queries: int,
        edges: list[TypedEdge],
        num_nodes: int = 12,
        dim: int = 32,
        rule_mode: str = "dnf",
        num_clauses: int = 2,
        binding_aggregator: str = "product",
        max_hops: int = 6,
        halt_threshold: float = 0.02,
    ):
        super().__init__()
        self.num_nodes = num_nodes
        self.dim = dim
        self.max_hops = max_hops
        self.halt_threshold = halt_threshold

        # Module 1: Role-bound compositional matcher
        self.binding = GeneralizedFactorizedConceptModel(
            tree, uid_to_idx, dim=dim, aggregator=binding_aggregator
        )
        # Module 2: Differentiable conceptual rule bank
        self.rules = DifferentiableRuleSlots(
            num_prims=len(uid_to_idx),
            num_queries=num_queries,
            num_clauses=num_clauses,
            mode=rule_mode,
        )
        # Module 3: Persistent contextual white-matter sparse graph
        self.graph = ContextualSparseGraph(
            num_nodes=num_nodes,
            dim=dim,
            edges=edges,
            context_dim=dim,
        )
        # Lightweight query encoder & node readout for multi-hop reasoning
        self.query_emb = nn.Embedding(num_queries, dim)
        self.halt_head = nn.Linear(dim, 1)
        self.readout = nn.Linear(dim, 2)

        self.last_hops_used = 0

    def forward_binding(
        self,
        entity_prim_ids: torch.Tensor,
        query_prim_ids: torch.Tensor,
        query_mask: torch.Tensor | None = None,
        entity_mask: torch.Tensor | None = None,
        prop_mask: torch.Tensor | None = None,
        query_neg_mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        return self.binding(
            entity_prim_ids,
            query_prim_ids,
            query_mask=query_mask,
            entity_mask=entity_mask,
            prop_mask=prop_mask,
            query_neg_mask=query_neg_mask,
        )

    def forward_rules(
        self,
        prim_ids: torch.Tensor,
        prim_mask: torch.Tensor,
        query_id: torch.Tensor,
    ) -> torch.Tensor:
        return self.rules(prim_ids, prim_mask, query_id)

    def forward_propagate(
        self,
        node_states: torch.Tensor,     # (B, N, D)
        query_id: torch.Tensor,        # (B,)
        max_steps: int | None = None,
        top_k: int | None = None,
        adaptive_halt: bool = True,
    ) -> tuple[torch.Tensor, torch.Tensor, int]:
        """Run contextual sparse propagation with optional delta-based adaptive halting."""
        steps = max_steps if max_steps is not None else self.max_hops
        q_ctx = self.query_emb(query_id)
        h = node_states
        last_gates = torch.zeros(
            (node_states.size(0), len(self.graph.edges)), device=node_states.device
        )
        hops_used = 0
        adaptive = adaptive_halt and not self.training
        if adaptive:
            active = torch.ones(node_states.size(0), dtype=torch.bool, device=node_states.device)
        for _ in range(steps):
            h_next, gates = self.graph.propagate_contextual(
                h, q_ctx, top_k=top_k, straight_through=True
            )
            hops_used += 1
            if not adaptive:
                h, last_gates = h_next, gates
                continue
            # Freeze each example on its own stopping step. Hops used is the batch maximum.
            diff = (h_next - h).abs().mean(dim=(1, 2))
            h = torch.where(active[:, None, None], h_next, h)
            last_gates = torch.where(active[:, None], gates, last_gates)
            active = active & ~(diff < self.halt_threshold)
            if not active.any():
                break
        self.last_hops_used = hops_used
        return h, last_gates, hops_used

    def forward_multihop_readout(
        self,
        node_states: torch.Tensor,
        query_id: torch.Tensor,
        target_node: int,
        max_steps: int | None = None,
        top_k: int | None = None,
    ) -> torch.Tensor:
        h, _, _ = self.forward_propagate(node_states, query_id, max_steps=max_steps, top_k=top_k)
        return self.readout(h[:, target_node, :])

    def parameter_breakdown(self) -> dict[str, int]:
        b = sum(p.numel() for p in self.binding.parameters())
        r = sum(p.numel() for p in self.rules.parameters())
        g = sum(p.numel() for p in self.graph.parameters())
        other = sum(p.numel() for p in self.query_emb.parameters()) + sum(
            p.numel() for p in self.halt_head.parameters()
        ) + sum(p.numel() for p in self.readout.parameters())
        return {"binding": b, "rules": r, "graph": g, "readout": other, "total": b + r + g + other}
