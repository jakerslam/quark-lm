"""Genuine contextual sparse graph execution (Genesis III.1 Phase 2).

Separates candidate retrieval, scoring, per-example edge selection, and execution:
  1. Indexed CSR-like adjacency retrieves candidate edges strictly around active nodes.
  2. Router scores ONLY retrieved candidates (plus persistent structural prior).
  3. Per-example top-k selects flat sparse (batch_idx, edge_idx, gate) pairs — different
     examples in the same batch can activate completely different pathways.
  4. Relation operators execute STRICTLY on the selected (batch, edge) pairs. Inactive
     edges are NEVER gathered or transformed.

All execution counters are incremented where computation actually executes and are
independently verifiable via forward hooks on `self.rel_ops`.
"""

from dataclasses import dataclass

import torch
from torch import nn

from concept.connectivity.edges import EdgeLifecycle, TypedEdge
from concept.ontology.schema import RelationType


@dataclass
class ExecutionCounters:
    total_stored_edges: int = 0
    candidate_edges_retrieved: int = 0
    candidate_edges_scored: int = 0
    selected_edges: int = 0
    executed_edge_messages: int = 0
    executed_relation_operator_calls: int = 0
    executed_batch_edge_pairs: int = 0
    active_nodes: int = 0


class AdjacencyIndex:
    """CSR-style outgoing & incoming adjacency lists for O(|neighborhood|) retrieval."""

    def __init__(self, num_nodes: int, edges: list[TypedEdge]):
        self.num_nodes = num_nodes
        self.out_adj: list[list[int]] = [[] for _ in range(num_nodes)]
        self.in_adj: list[list[int]] = [[] for _ in range(num_nodes)]
        for ei, e in enumerate(edges):
            if 0 <= e.src_idx < num_nodes:
                self.out_adj[e.src_idx].append(ei)
            if 0 <= e.dst_idx < num_nodes:
                self.in_adj[e.dst_idx].append(ei)

    def retrieve_incident(self, active_nodes: set[int], direction: str = "both") -> list[int]:
        seen: set[int] = set()
        out: list[int] = []
        for u in active_nodes:
            if not (0 <= u < self.num_nodes):
                continue
            lists = []
            if direction in ("out", "both"):
                lists.append(self.out_adj[u])
            if direction in ("in", "both"):
                lists.append(self.in_adj[u])
            for lst in lists:
                for ei in lst:
                    if ei not in seen:
                        seen.add(ei)
                        out.append(ei)
        return out


class GenuineSparseGraph(nn.Module):
    """Sparse contextual white-matter graph where inactive edges are never executed."""

    def __init__(
        self,
        num_nodes: int,
        dim: int,
        edges: list[TypedEdge],
        num_relations: int = len(RelationType),
        context_dim: int | None = None,
    ):
        super().__init__()
        self.num_nodes = num_nodes
        self.dim = dim
        self.edges = list(edges)
        self.rel_names = list(RelationType)
        self.rel_to_id = {r: i for i, r in enumerate(self.rel_names)}
        self.adj_index = AdjacencyIndex(num_nodes, self.edges)

        n_e = len(self.edges)
        self.register_buffer("src_idx", torch.tensor([e.src_idx for e in self.edges], dtype=torch.long))
        self.register_buffer("dst_idx", torch.tensor([e.dst_idx for e in self.edges], dtype=torch.long))
        self.register_buffer("rel_idx", torch.tensor([self.rel_to_id[e.relation] for e in self.edges], dtype=torch.long))

        # Persistent structural prior (slow white-matter strength)
        self.transmission_weight = nn.Parameter(torch.ones(n_e))
        self.activation_logit = nn.Parameter(torch.zeros(n_e))

        # Shared relation-type operators
        self.rel_ops = nn.ModuleList([nn.Linear(dim, dim, bias=False) for _ in range(num_relations)])
        for op in self.rel_ops:
            nn.init.normal_(op.weight, mean=0.0, std=0.05)

        # Temporary query-dependent routing
        c_dim = context_dim or dim
        self.query_proj = nn.Linear(c_dim, dim, bias=False)
        self.edge_key_emb = nn.Parameter(torch.randn(n_e, dim) * 0.1)

        self.last_counters = ExecutionCounters(total_stored_edges=n_e)

    def _alive_filter(self, cand_list: list[int], device: torch.device) -> torch.Tensor:
        alive = [ei for ei in cand_list if self.edges[ei].lifecycle != EdgeLifecycle.PRUNED]
        return torch.tensor(alive, dtype=torch.long, device=device)

    def retrieve_candidates(
        self,
        active_nodes: set[int] | None,
        device: torch.device,
        direction: str = "out",
    ) -> torch.Tensor:
        if active_nodes is None:
            raw = list(range(len(self.edges)))
        else:
            raw = self.adj_index.retrieve_incident(active_nodes, direction=direction)
        return self._alive_filter(raw, device)

    def execute_selected_only(
        self,
        node_states: torch.Tensor,   # (B, N, D)
        b_idx: torch.Tensor,         # (K,) batch indices of selected pairs
        e_idx: torch.Tensor,         # (K,) edge indices of selected pairs
        gates: torch.Tensor,         # (K,) multiplicative gate weights (with grad if training)
        counters: ExecutionCounters,
    ) -> torch.Tensor:
        """Transform ONLY the selected (batch, edge) pairs grouped by relation type."""
        B, N, D = node_states.shape
        K = int(e_idx.numel())
        if K == 0:
            return node_states

        s_idx = self.src_idx[e_idx]
        d_idx = self.dst_idx[e_idx]
        r_idx = self.rel_idx[e_idx]
        w = self.transmission_weight[e_idx] * gates  # (K,)

        # Flat scatter-add buffer: (B*N, D)
        delta_flat = torch.zeros((B * N, D), dtype=node_states.dtype, device=node_states.device)
        flat_dst = b_idx * N + d_idx

        unique_rels = torch.unique(r_idx)
        for rid_t in unique_rels:
            rid = int(rid_t.item())
            mask = r_idx == rid
            sub_b = b_idx[mask]
            sub_s = s_idx[mask]
            sub_dst = flat_dst[mask]
            sub_w = w[mask].unsqueeze(-1)

            # Gather ONLY selected source vectors (no dense matmul over inactive edges!)
            src_vecs = node_states[sub_b, sub_s, :]          # (k_r, D)
            msg = self.rel_ops[rid](src_vecs) * sub_w        # (k_r, D)
            delta_flat.index_add_(0, sub_dst, msg)

            k_r = int(sub_b.numel())
            counters.executed_edge_messages += k_r
            counters.executed_batch_edge_pairs += k_r
            counters.executed_relation_operator_calls += 1

        return node_states + delta_flat.view(B, N, D)

    def forward_sparse(
        self,
        node_states: torch.Tensor,              # (B, N, D)
        query_context: torch.Tensor,            # (B, C)
        top_k: int | None = None,
        active_nodes: set[int] | None = None,
        direction: str = "out",
    ) -> tuple[torch.Tensor, ExecutionCounters]:
        """Genuine per-example sparse contextual propagation (inference & straight-through train).

        Only retrieved candidate edges are scored, and ONLY selected top-k (batch, edge)
        pairs ever pass through `self.rel_ops`.
        """
        B, N, D = node_states.shape
        device = node_states.device
        counters = ExecutionCounters(
            total_stored_edges=len(self.edges),
            active_nodes=len(active_nodes) if active_nodes is not None else N,
        )

        cand_idx = self.retrieve_candidates(active_nodes, device=device, direction=direction)
        C = int(cand_idx.numel())
        counters.candidate_edges_retrieved = C
        if C == 0 or (top_k is not None and top_k <= 0):
            self.last_counters = counters
            return node_states, counters

        # Score ONLY retrieved candidates against each example's query context: (B, C)
        q = self.query_proj(query_context)  # (B, D)
        cand_keys = self.edge_key_emb[cand_idx]  # (C, D)
        rel_scores = torch.einsum("bd,cd->bc", q, cand_keys) / (D**0.5)
        scores = rel_scores + self.activation_logit[cand_idx].unsqueeze(0)
        counters.candidate_edges_scored = B * C

        if top_k is not None and top_k < C:
            k = top_k
            top_vals, top_pos = torch.topk(scores, k, dim=-1)  # (B, k)
            sel_edges = cand_idx[top_pos].reshape(-1)          # (B*k,)
            sel_gates = torch.sigmoid(top_vals).reshape(-1)    # (B*k,)
            sel_b = torch.arange(B, device=device).unsqueeze(1).expand(B, k).reshape(-1)
        else:
            k = C
            sel_edges = cand_idx.unsqueeze(0).expand(B, C).reshape(-1)
            sel_gates = torch.sigmoid(scores).reshape(-1)
            sel_b = torch.arange(B, device=device).unsqueeze(1).expand(B, C).reshape(-1)

        counters.selected_edges = int(sel_edges.numel())
        out = self.execute_selected_only(node_states, sel_b, sel_edges, sel_gates, counters)
        self.last_counters = counters
        return out, counters

    def forward_masked_dense_ref(
        self,
        node_states: torch.Tensor,
        query_context: torch.Tensor,
        top_k: int | None = None,
        active_nodes: set[int] | None = None,
        direction: str = "out",
    ) -> torch.Tensor:
        """Masked-dense reference strictly for verifying numerical equivalence."""
        B, N, D = node_states.shape
        device = node_states.device
        cand_idx = self.retrieve_candidates(active_nodes, device=device, direction=direction)
        C = int(cand_idx.numel())
        if C == 0 or (top_k is not None and top_k <= 0):
            return node_states

        q = self.query_proj(query_context)
        cand_keys = self.edge_key_emb[cand_idx]
        scores = torch.einsum("bd,cd->bc", q, cand_keys) / (D**0.5) + self.activation_logit[cand_idx].unsqueeze(0)
        soft_g = torch.sigmoid(scores)
        if top_k is not None and top_k < C:
            top_pos = torch.topk(scores, top_k, dim=-1).indices
            mask = torch.zeros_like(soft_g).scatter_(1, top_pos, 1.0)
            gates = soft_g * mask
        else:
            gates = soft_g

        delta = torch.zeros_like(node_states)
        for ci, ei in enumerate(cand_idx.tolist()):
            s = int(self.src_idx[ei].item())
            d = int(self.dst_idx[ei].item())
            r = int(self.rel_idx[ei].item())
            w = self.transmission_weight[ei] * gates[:, ci].unsqueeze(-1)
            msg = self.rel_ops[r](node_states[:, s, :]) * w
            delta[:, d, :] = delta[:, d, :] + msg
        return node_states + delta

    def prune_below(self, threshold: float = 0.05) -> int:
        pruned = 0
        with torch.no_grad():
            for i, e in enumerate(self.edges):
                if e.lifecycle == EdgeLifecycle.PRUNED:
                    continue
                eff = abs(self.transmission_weight[i].item()) * torch.sigmoid(self.activation_logit[i]).item()
                if eff < threshold:
                    e.lifecycle = EdgeLifecycle.PRUNED
                    pruned += 1
        return pruned
