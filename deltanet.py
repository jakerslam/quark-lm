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
        chunk_size: int = 32,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Run causal Gated DeltaNet forward pass (chunked when contiguous, sequential fallback)."""
        batch_size, seq_len, _ = x.shape
        q = self.q_proj(x).view(batch_size, seq_len, self.n_head, self.head_dim)
        k = self.k_proj(x).view(batch_size, seq_len, self.n_head, self.head_dim)
        v = self.v_proj(x).view(batch_size, seq_len, self.n_head, self.head_dim)

        q = F.normalize(q, dim=-1, eps=1e-6)
        k = F.normalize(k, dim=-1, eps=1e-6)
        alpha = torch.sigmoid(self.alpha_proj(x))  # (B, T, H)
        beta = torch.sigmoid(self.beta_proj(x))    # (B, T, H)

        if state is None:
            S = x.new_zeros((batch_size, self.n_head, self.head_dim, self.head_dim))
        else:
            S = state

        # Use chunked WY formulation when no doc boundaries split chunks and seq_len > 1.
        if chunk_size > 1 and seq_len > 1 and doc_ids is None:
            y = self._chunked_forward(q, k, v, alpha, beta, S, chunk_size)
            y_out, S = y
        else:
            outputs = []
            for t in range(seq_len):
                qt = q[:, t]
                kt = k[:, t]
                vt = v[:, t]
                at = alpha[:, t].unsqueeze(-1).unsqueeze(-1)
                bt = beta[:, t].unsqueeze(-1)
                if doc_ids is not None and t > 0:
                    same_doc = (doc_ids[:, t] == doc_ids[:, t - 1]).view(batch_size, 1, 1, 1)
                    S = torch.where(same_doc, S, torch.zeros_like(S))
                S = at * S
                pred = torch.einsum("bhdk,bhd->bhk", S, kt)
                delta = (vt - pred) * bt
                S = S + torch.einsum("bhd,bhk->bhdk", kt, delta)
                yt = torch.einsum("bhdk,bhd->bhk", S, qt)
                outputs.append(yt)
            y_out = torch.stack(outputs, dim=1)

        y_out = self.out_norm(y_out).reshape(batch_size, seq_len, self.n_embd)
        return self.dropout(self.out_proj(y_out)), S

    @staticmethod
    def _chunked_forward(
        q: torch.Tensor,
        k: torch.Tensor,
        v: torch.Tensor,
        alpha: torch.Tensor,
        beta: torch.Tensor,
        S: torch.Tensor,
        chunk_size: int,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Exact chunked WY forward pass matching sequential delta-rule recurrence."""
        B, T, H, D = q.shape
        outputs = []
        for start in range(0, T, chunk_size):
            end = min(T, start + chunk_size)
            C = end - start
            qc = q[:, start:end].transpose(1, 2)        # (B, H, C, D)
            kc = k[:, start:end].transpose(1, 2)
            vc = v[:, start:end].transpose(1, 2)
            ac = alpha[:, start:end].transpose(1, 2)    # (B, H, C)
            bc = beta[:, start:end].transpose(1, 2)     # (B, H, C)

            # Cumulative log-decay g[t] = sum_{j<=t} log(alpha[j])
            log_a = torch.log(ac.clamp(min=1e-6))
            g = torch.cumsum(log_a, dim=-1)             # (B, H, C)
            # Decay ratio exp(g[i] - g[j]) for i >= j
            diff = g.unsqueeze(-1) - g.unsqueeze(-2)    # (B, H, C, C)
            tril_mask = torch.tril(torch.ones((C, C), dtype=torch.bool, device=q.device))
            strict_tril = torch.tril(torch.ones((C, C), dtype=torch.bool, device=q.device), diagonal=-1)
            decay_mat = torch.exp(diff.masked_fill(~tril_mask, -30.0)) * tril_mask

            # Strictly lower triangular system (I + M) U = rhs where M_{i,j} = b_i * decay(i,j) * (k_i . k_j)
            kk = torch.matmul(kc, kc.transpose(-1, -2)) * decay_mat
            M = (bc.unsqueeze(-1) * kk).masked_fill(~strict_tril, 0.0)
            eye = torch.eye(C, device=q.device, dtype=q.dtype)
            # Solve (I + M) * W_k = diag(b) * k, and (I + M) * U = diag(b) * v
            rhs_v = bc.unsqueeze(-1) * vc
            rhs_k = bc.unsqueeze(-1) * (kc * torch.exp(g).unsqueeze(-1))
            sys_mat = eye + M
            U = torch.linalg.solve_triangular(sys_mat, rhs_v, upper=False)
            W_k = torch.linalg.solve_triangular(sys_mat, rhs_k, upper=False)

            # Account for incoming state S: effective corrected values = U - W_k @ S
            S_pred = torch.matmul(W_k, S)               # (B, H, C, D)
            V_corr = U - S_pred                         # (B, H, C, D)

            # Inter-chunk output from initial state S + intra-chunk causal attention
            out_inter = torch.matmul(qc * torch.exp(g).unsqueeze(-1), S)
            qk = torch.matmul(qc, kc.transpose(-1, -2)) * decay_mat
            out_intra = torch.matmul(qk, V_corr)
            outputs.append((out_inter + out_intra).transpose(1, 2))

            # Update state S to end of chunk: S_new = exp(g[-1]) * S + sum_j exp(g[-1]-g[j]) * k_j^T V_corr_j
            end_decay = torch.exp(g[:, :, -1:] - g)     # (B, H, C)
            k_scaled = kc * end_decay.unsqueeze(-1)
            S = torch.exp(g[:, :, -1]).unsqueeze(-1).unsqueeze(-1) * S + torch.matmul(
                k_scaled.transpose(-1, -2), V_corr
            )
        return torch.cat(outputs, dim=1), S
