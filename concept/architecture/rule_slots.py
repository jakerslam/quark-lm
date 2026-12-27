"""Differentiable learnable conceptual rule slots (Genesis III Phase 2).

Supports monotonic conjunctive, signed conjunctive (positive + negated predicates),
disjunctive / DNF (OR of conjunctive clauses), and context-conditioned rule slots.
All variants support sparsity regularization and exact symbolic rule extraction.
"""

import torch
from torch import nn
from torch.nn import functional as F


VALID_RULE_MODES = ("monotonic", "signed", "dnf", "context_conditioned")


class DifferentiableRuleSlots(nn.Module):
    """Learnable logical rule bank over primitive presence vectors x in {0, 1}^V.

    Each query q owns R conjunctive rule clauses. For each primitive p in vocabulary V:
      - In "monotonic" mode: clause weight a_{q,r,p} = sigmoid(logits) in [0, 1]
          clause_r(x) = prod_p (1 - a_{q,r,p} * (1 - x_p))
      - In "signed" / "dnf" / "context_conditioned" modes:
          3-way softmax over {ignore, require_pos, require_neg} gives (w_ign, w_pos, w_neg)
          factor_p = 1 - w_pos * (1 - x_p) - w_neg * x_p
          clause_r(x) = prod_p factor_p
    Clauses combine via soft-OR: p_q(x) = 1 - prod_r (1 - g_{q,r} * clause_r(x)).
    """

    def __init__(
        self,
        num_prims: int,
        num_queries: int,
        num_clauses: int = 2,
        mode: str = "dnf",
        sharpness: float = 8.0,
    ):
        super().__init__()
        if mode not in VALID_RULE_MODES:
            raise ValueError(f"mode must be one of {VALID_RULE_MODES}")
        self.num_prims = num_prims
        self.num_queries = num_queries
        self.num_clauses = 1 if mode in ("monotonic", "signed") else num_clauses
        self.mode = mode
        self.sharpness = nn.Parameter(torch.tensor(float(sharpness)))
        self.bias = nn.Parameter(torch.zeros(num_queries))

        if mode == "monotonic":
            # Single logit per (Q, 1, V); initialized negative -> sparse prior (ignore)
            self.pos_logits = nn.Parameter(torch.full((num_queries, 1, num_prims), -1.5))
        else:
            # 3-way logits per (Q, R, V): [ignore, require_pos, require_neg]
            init = torch.zeros(num_queries, self.num_clauses, num_prims, 3)
            init[..., 0] = 1.5   # sparse prior toward ignoring irrelevant primitives
            init[..., 1] = -0.5
            init[..., 2] = -0.5
            self.tri_logits = nn.Parameter(init)

        if mode == "context_conditioned":
            self.ctx_gate = nn.Linear(num_prims, num_queries * self.num_clauses)
        else:
            self.clause_gate = nn.Parameter(torch.zeros(num_queries, self.num_clauses))

    def _predicate_probs(self) -> tuple[torch.Tensor, torch.Tensor]:
        """Return (w_pos, w_neg) each of shape (Q, R, V)."""
        if self.mode == "monotonic":
            w_pos = torch.sigmoid(self.pos_logits)
            w_neg = torch.zeros_like(w_pos)
            return w_pos, w_neg
        probs = F.softmax(self.tri_logits, dim=-1)
        return probs[..., 1], probs[..., 2]

    def forward_presence(
        self,
        prim_presence: torch.Tensor,   # (B, V) float in [0, 1]
        query_id: torch.Tensor,        # (B,) long
        context_presence: torch.Tensor | None = None,  # (B, V) optional
    ) -> torch.Tensor:
        """Compute binary logits (B, 2) for each (scene, query) pair."""
        w_pos, w_neg = self._predicate_probs()
        # Gather this batch's query rule parameters: (B, R, V)
        qp = w_pos[query_id]
        qn = w_neg[query_id]
        x = prim_presence.unsqueeze(1)  # (B, 1, V)

        # Log-space product for numerical stability across large primitive vocabularies
        # factor = 1 - qp*(1 - x) - qn*x, clamped safely away from 0
        factor = (1.0 - qp * (1.0 - x) - qn * x).clamp(min=1e-5, max=1.0)
        clause_score = torch.exp(torch.log(factor).sum(dim=-1))  # (B, R)

        if self.mode == "context_conditioned":
            ctx = context_presence if context_presence is not None else prim_presence
            all_gates = torch.sigmoid(self.ctx_gate(ctx)).view(-1, self.num_queries, self.num_clauses)
            idx = query_id.view(-1, 1, 1).expand(-1, 1, self.num_clauses)
            c_gate = all_gates.gather(1, idx).squeeze(1)  # (B, R)
        else:
            c_gate = torch.sigmoid(self.clause_gate[query_id])  # (B, R)

        active_clause = (c_gate * clause_score).clamp(0.0, 1.0 - 1e-5)
        if self.num_clauses == 1:
            prob = active_clause.squeeze(-1)
        else:
            # Soft-OR across clauses
            prob = 1.0 - (1.0 - active_clause).prod(dim=-1)

        logit = self.sharpness * (prob - 0.5) + self.bias[query_id]
        return torch.stack((-logit, logit), dim=-1)

    def forward(
        self,
        prim_ids: torch.Tensor,     # (B, P) long
        prim_mask: torch.Tensor,    # (B, P) float/bool
        query_id: torch.Tensor,     # (B,) long
    ) -> torch.Tensor:
        """Accept padded primitive ID lists compatible with Genesis I/II evaluators."""
        B = prim_ids.size(0)
        presence = torch.zeros((B, self.num_prims), device=prim_ids.device, dtype=torch.float32)
        presence.scatter_add_(1, prim_ids.clamp(min=0), prim_mask.float())
        presence = presence.clamp(0.0, 1.0)
        return self.forward_presence(presence, query_id)

    def sparsity_loss(self) -> torch.Tensor:
        """L1 sparsity penalty over active positive & negative predicate weights."""
        w_pos, w_neg = self._predicate_probs()
        return (w_pos + w_neg).sum() / (self.num_queries * self.num_clauses)

    def extract_rules(
        self,
        idx_to_uid: list[str],
        threshold: float = 0.5,
    ) -> dict[int, list[tuple[frozenset[str], frozenset[str]]]]:
        """Extract symbolic DNF rules: {query_id: [(pos_uids, neg_uids), ...]}."""
        w_pos, w_neg = self._predicate_probs()
        out: dict[int, list[tuple[frozenset[str], frozenset[str]]]] = {}
        with torch.no_grad():
            for q in range(self.num_queries):
                clauses: list[tuple[frozenset[str], frozenset[str]]] = []
                for r in range(self.num_clauses):
                    if self.mode != "context_conditioned":
                        if torch.sigmoid(self.clause_gate[q, r]).item() < 0.25:
                            continue
                    pos_set = frozenset(
                        idx_to_uid[i] for i in range(self.num_prims) if w_pos[q, r, i].item() >= threshold
                    )
                    neg_set = frozenset(
                        idx_to_uid[i] for i in range(self.num_prims) if w_neg[q, r, i].item() >= threshold
                    )
                    if pos_set or neg_set:
                        clauses.append((pos_set, neg_set))
                out[q] = clauses
        return out


def rule_recovery_metrics(
    extracted: dict[int, list[tuple[frozenset[str], frozenset[str]]]],
    gold_rules: dict[int, list[tuple[frozenset[str], frozenset[str]]]],
) -> dict:
    """Compute predicate precision/recall/F1, exact rule equivalence, and complexity."""
    tp = fp = fn = exact_matches = 0
    total_pred_terms = 0
    for q, g_clauses in gold_rules.items():
        p_clauses = extracted.get(q, [])
        g_norm = frozenset(g_clauses)
        p_norm = frozenset(p_clauses)
        if g_norm == p_norm:
            exact_matches += 1
        g_lits = {(u, True) for pos, _ in g_clauses for u in pos} | {(u, False) for _, neg in g_clauses for u in neg}
        p_lits = {(u, True) for pos, _ in p_clauses for u in pos} | {(u, False) for _, neg in p_clauses for u in neg}
        tp += len(g_lits & p_lits)
        fp += len(p_lits - g_lits)
        fn += len(g_lits - p_lits)
        total_pred_terms += len(p_lits)
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = 2 * prec * rec / max(1e-9, prec + rec)
    return {
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "exact_rule_rate": round(exact_matches / max(1, len(gold_rules)), 4),
        "avg_active_literals": round(total_pred_terms / max(1, len(gold_rules)), 2),
    }
