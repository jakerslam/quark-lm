"""Numerically correct reference implementation of Gated DeltaNet (Yang et al., 2024).

Uses explicit recurrent state updates with learned input-dependent forget (alpha)
and write (beta) gates. Designed as a correctness-oriented reference before any
specialized chunkwise/fused kernels.
"""

import torch
from torch import nn
from torch.nn import functional as F


class GatedDeltaNet(nn.Module):
    """Causal linear-attention layer with delta-rule state updates and input gates."""

    def __init__(self, n_embd: int, n_head: int = 4, dropout: float = 0.0):
        super().__init__()
        if n_embd % n_head != 0:
            raise ValueError("n_embd must be divisible by n_head")
        self.n_embd = n_embd
        self.n_head = n_head
        self.head_dim = n_embd // n_head

        self.q_proj = nn.Linear(n_embd, n_embd, bias=False)
        self.k_proj = nn.Linear(n_embd, n_embd, bias=False)
        self.v_proj = nn.Linear(n_embd, n_embd, bias=False)
        self.alpha_proj = nn.Linear(n_embd, n_head, bias=True)
        self.beta_proj = nn.Linear(n_embd, n_head, bias=True)
        self.out_proj = nn.Linear(n_embd, n_embd, bias=False)
        self.out_norm = nn.RMSNorm(self.head_dim)
        self.dropout = nn.Dropout(dropout)

        # Bias alpha mildly positive so state decays gradually at init.
        nn.init.zeros_(self.alpha_proj.weight)
        nn.init.constant_(self.alpha_proj.bias, 2.0)
        nn.init.zeros_(self.beta_proj.weight)
        nn.init.zeros_(self.beta_proj.bias)

    def forward(
        self,
        x: torch.Tensor,
        state: torch.Tensor | None = None,
        doc_ids: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Run causal Gated DeltaNet forward pass.

        Args:
            x: (batch, seq_len, n_embd)
            state: optional recurrent state (batch, n_head, head_dim, head_dim)

        Returns:
            out: (batch, seq_len, n_embd)
            new_state: (batch, n_head, head_dim, head_dim)
        """
        batch_size, seq_len, _ = x.shape
        q = self.q_proj(x).view(batch_size, seq_len, self.n_head, self.head_dim)
        k = self.k_proj(x).view(batch_size, seq_len, self.n_head, self.head_dim)
        v = self.v_proj(x).view(batch_size, seq_len, self.n_head, self.head_dim)

        # L2-normalize q and k for stable delta-rule updates.
        q = F.normalize(q, dim=-1, eps=1e-6)
        k = F.normalize(k, dim=-1, eps=1e-6)
        alpha = torch.sigmoid(self.alpha_proj(x))  # (B, T, H)
        beta = torch.sigmoid(self.beta_proj(x))    # (B, T, H)

        if state is None:
            S = x.new_zeros((batch_size, self.n_head, self.head_dim, self.head_dim))
        else:
            S = state

        outputs = []
        for t in range(seq_len):
            qt = q[:, t]                                     # (B, H, D)
            kt = k[:, t]                                     # (B, H, D)
            vt = v[:, t]                                     # (B, H, D)
            at = alpha[:, t].unsqueeze(-1).unsqueeze(-1)     # (B, H, 1, 1)
            bt = beta[:, t].unsqueeze(-1)                    # (B, H, 1)

            # Decay previous memory state, resetting across document boundaries when doc_ids change.
            if doc_ids is not None and t > 0:
                same_doc = (doc_ids[:, t] == doc_ids[:, t - 1]).view(batch_size, 1, 1, 1)
                S = torch.where(same_doc, S, torch.zeros_like(S))
            S = at * S
            # Delta rule: predict current value from decayed state, write correction.
            pred = torch.einsum("bhdk,bhd->bhk", S, kt)
            delta = (vt - pred) * bt
            S = S + torch.einsum("bhd,bhk->bhdk", kt, delta)
            # Read out using query.
            yt = torch.einsum("bhdk,bhd->bhk", S, qt)
            outputs.append(yt)

        y = torch.stack(outputs, dim=1)  # (B, T, H, D)
        y = self.out_norm(y).reshape(batch_size, seq_len, self.n_embd)
        return self.dropout(self.out_proj(y)), S
