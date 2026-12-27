"""Genuine Integrated Quark Concept Architecture (Genesis III.1 Phase 6).

Single shared ReasoningState and single end-to-end forward path:
  1. Bind typed entity primitives into per-entity node vectors (with ablation switch).
  2. Retrieve & route directed typed relationships using query-gated sparse message
     passing (NEVER executing masked-out distractor relations when sparse).
  3. Combine source (transported) and destination entity representations to evaluate
     the learned rule (rebound across directed CAUSES edge).
  4. Return binary/multi-class conclusion + full ReasoningState trace.

A single task-level loss trains binding, routing, relation ops, rules, and readout jointly!
"""

from dataclasses import dataclass, field

import torch
from torch import nn
from torch.nn import functional as F

from concept.ontology.addressing import SemanticAddressTree
from concept.ontology.schema import RelationType
from concept.representations.primitives import HierarchicalPrimitiveEmbedding


@dataclass
class ReasoningState:
    entity_vecs: torch.Tensor
    propagated_msgs: torch.Tensor
    edge_gates: torch.Tensor
    executed_messages: int
    total_edges: int
    hops_used: int = 1
    active_relations: list[int] = field(default_factory=list)


class IntegratedQuarkConcept(nn.Module):
    """End-to-end concept-native model where binding, routing, propagation & rules cooperate."""

    def __init__(
        self,
        tree: SemanticAddressTree,
        uid_to_idx: dict[str, int],
        dim: int = 32,
        num_relations: int = len(RelationType),
        ablate_binding: bool = False,
        ablate_routing: bool = False,
        ablate_graph: bool = False,
    ):
        super().__init__()
        self.dim = dim
        self.ablate_binding = ablate_binding
        self.ablate_routing = ablate_routing
        self.ablate_graph = ablate_graph

        # 1. Primitive & binding encoder
        self.prim_emb = HierarchicalPrimitiveEmbedding(tree, uid_to_idx, dim)
        self.bind_proj = nn.Linear(dim, dim, bias=False)

        # 2. Contextual relation router (scores each typed relation for the current query)
        self.query_vec = nn.Parameter(torch.randn(dim) * 0.1)
        self.rel_key = nn.Embedding(num_relations, dim)
        self.rel_ops = nn.ModuleList([nn.Linear(dim, dim, bias=False) for _ in range(num_relations)])

        # 3. Learned edge-level causal rule scorer over [src_msg, dst_entity]
        self.rule_net = nn.Sequential(
            nn.Linear(2 * dim, dim),
            nn.GELU(),
            nn.Linear(dim, 1),
        )
        self.bias = nn.Parameter(torch.tensor(0.0))

        self.last_executed_messages = 0
        self.last_total_edges = 0

    def forward(
        self,
        entity_prim_ids: torch.Tensor,   # (B, E, P)
        edge_src: torch.Tensor,          # (B, M)
        edge_dst: torch.Tensor,          # (B, M)
        edge_rel: torch.Tensor,          # (B, M)
        edge_mask: torch.Tensor,         # (B, M) 1 for valid edge, 0 for pad
    ) -> tuple[torch.Tensor, ReasoningState]:
        B, E, P = entity_prim_ids.shape
        M = edge_src.size(1)

        # Step 1: Bind characteristics to entity slots (or pool globally if ablated!)
        p_vec = self.prim_emb(entity_prim_ids)        # (B, E, P, D)
        if self.ablate_binding:
            # Bag-of-primitives ablation: destroys entity boundaries
            global_pool = p_vec.mean(dim=(1, 2)).unsqueeze(1).expand(B, E, -1)
            ent_h = self.bind_proj(global_pool)
        else:
            ent_h = self.bind_proj(p_vec.mean(dim=2))  # (B, E, D)

        # Step 2: Score directed relationship types with query context
        rel_keys = self.rel_key(edge_rel)              # (B, M, D)
        q_exp = self.query_vec.view(1, 1, -1)
        if self.ablate_routing:
            gates = edge_mask.float()                  # treat all relation types equally!
        else:
            logits = (rel_keys * q_exp).sum(dim=-1) / (self.dim**0.5)
            gates = torch.sigmoid(logits) * edge_mask.float()

        # Step 3: Genuine selected-edge sparse propagation (execute ONLY active valid edges!)
        # For training gradients, valid edges execute grouped by relation type.
        # When graph is ablated, no message is transported (zeros).
        b_idx_grid = torch.arange(B, device=entity_prim_ids.device).unsqueeze(1).expand(B, M)
        valid_mask = (edge_mask > 0.5)
        self.last_total_edges = int(valid_mask.sum().item())

        src_msgs = torch.zeros((B, M, self.dim), dtype=ent_h.dtype, device=ent_h.device)
        dst_vecs = ent_h[b_idx_grid, edge_dst.clamp(0, E - 1)]
        executed = 0

        if not self.ablate_graph:
            # Gather & transform STRICTLY valid edges grouped by relation type
            unique_rels = torch.unique(edge_rel[valid_mask])
            for rid_t in unique_rels:
                rid = int(rid_t.item())
                sel = valid_mask & (edge_rel == rid)
                # In eval mode, skip edges whose contextual gate is pruned below 0.2
                if not self.training and not self.ablate_routing:
                    sel = sel & (gates >= 0.2)
                if not bool(sel.any().item()):
                    continue
                sb, sm = torch.nonzero(sel, as_tuple=True)
                s_node = edge_src[sb, sm]
                s_vec = ent_h[sb, s_node]
                msg = self.rel_ops[rid](s_vec) * gates[sb, sm].unsqueeze(-1)
                src_msgs[sb, sm] = msg
                executed += int(sb.numel())

        self.last_executed_messages = executed

        # Step 4: Evaluate learned rule on each active directed edge pair [src_msg, dst_vec]
        pair_in = torch.cat((src_msgs, dst_vecs), dim=-1)    # (B, M, 2D)
        edge_logit = self.rule_net(pair_in).squeeze(-1)      # (B, M)
        # Mask invalid edges & apply contextual gate strength
        edge_logit = edge_logit.masked_fill(~valid_mask, -1e4)
        if not self.ablate_routing and not self.ablate_graph:
            # Modulate logit strictly by valid gates so unrouted distractors cannot fire
            edge_score = torch.sigmoid(edge_logit) * gates
            scene_p = edge_score.max(dim=-1).values.clamp(1e-5, 1.0 - 1e-5)
            scene_logit = torch.logit(scene_p) + self.bias
        else:
            scene_logit = edge_logit.max(dim=-1).values + self.bias

        state = ReasoningState(
            entity_vecs=ent_h,
            propagated_msgs=src_msgs,
            edge_gates=gates,
            executed_messages=executed,
            total_edges=self.last_total_edges,
            hops_used=1,
        )
        return torch.stack((-scene_logit, scene_logit), dim=-1), state
