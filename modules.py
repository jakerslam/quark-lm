"""Phase 2/3 research modules for quark-lm with stateful incremental inference.

All compound-token modules (`HashedNGramEmbedding`, `EngramMemory`) maintain
explicit `prev_tokens` history state of length `(order - 1)` so full-sequence
training, chunked prefill, and single-token autoregressive decoding produce
numerically identical compound addresses and outputs.
"""

import torch
from torch import nn
from torch.nn import functional as F


class RMSNorm(nn.RMSNorm):
    """Drop-in RMSNorm that casts weight to activation dtype for fused bfloat16/fp16 AMP."""

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        w = self.weight.to(x.dtype) if self.weight is not None else None
        return F.rms_norm(x, self.normalized_shape, w, self.eps)


# Independent prime multiplier/offset tuples for multi-hash addressing.
HASH_FAMILIES: tuple[tuple[int, int, int], ...] = (
    (1000003, 1000033, 17),
    (1000037, 1000039, 53),
    (1000081, 1000099, 97),
    (1000117, 1000121, 139),
    (1000133, 1000151, 193),
    (1000159, 1000171, 251),
)


def compute_causal_ngram_hashes(
    token_ids: torch.Tensor,
    order: int,
    num_buckets: int,
    hash_index: int = 0,
    prev_tokens: torch.Tensor | None = None,
    doc_ids: torch.Tensor | None = None,
    prev_doc_ids: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor | None]:
    """Compute strictly causal n-gram hash addresses with explicit history state.

    Returns:
        buckets: (batch, seq_len) int64 bucket indices in [0, num_buckets)
        new_prev_tokens: (batch, order - 1) tail tokens for next incremental call
        new_prev_doc_ids: (batch, order - 1) tail doc IDs if doc_ids provided, else None
    """
    if order < 2:
        raise ValueError("n-gram order must be at least 2")
    batch_size, seq_len = token_ids.shape
    hist_len = order - 1
    p1, p2, offset = HASH_FAMILIES[hash_index % len(HASH_FAMILIES)]

    if prev_tokens is None:
        pad = torch.full((batch_size, hist_len), -1, dtype=torch.long, device=token_ids.device)
        full_tokens = torch.cat((pad, token_ids), dim=1)
    else:
        if prev_tokens.shape != (batch_size, hist_len):
            raise ValueError(f"expected prev_tokens shape {(batch_size, hist_len)}, got {tuple(prev_tokens.shape)}")
        full_tokens = torch.cat((prev_tokens, token_ids), dim=1)

    if doc_ids is not None:
        if prev_doc_ids is None:
            doc_pad = torch.full((batch_size, hist_len), -1, dtype=torch.long, device=token_ids.device)
            full_docs = torch.cat((doc_pad, doc_ids), dim=1)
        else:
            full_docs = torch.cat((prev_doc_ids, doc_ids), dim=1)
        cur_docs = full_docs[:, hist_len:]
    else:
        full_docs = None
        cur_docs = None

    # Mix each position t with its strictly causal window [t - (order - 1) .. t].
    # Any history slot that is padding (-1) or belongs to a different document is masked to 0.
    h = torch.full((batch_size, seq_len), offset, dtype=torch.long, device=token_ids.device)
    for shift in range(order):
        start = hist_len - shift
        tok_slice = full_tokens[:, start : start + seq_len]
        valid = tok_slice >= 0
        if full_docs is not None and cur_docs is not None:
            valid = valid & (full_docs[:, start : start + seq_len] == cur_docs)
        safe_tok = torch.where(valid, tok_slice + 1, torch.zeros_like(tok_slice))
        mult = p1 if (shift % 2 == 0) else p2
        h = (h * mult + safe_tok * (shift + 1)) % num_buckets

    new_prev_tokens = full_tokens[:, -hist_len:].detach()
    new_prev_doc_ids = full_docs[:, -hist_len:].detach() if full_docs is not None else None
    return h, new_prev_tokens, new_prev_doc_ids


class HashedNGramEmbedding(nn.Module):
    """Stateful, low-rank-capable causal multi-hash bigram/trigram embedding."""

    def __init__(
        self,
        n_embd: int,
        num_buckets: int = 4099,  # prime table size reduces modular collisions
        orders: tuple[int, ...] = (2, 3),
        n_hashes: int = 2,
        rank: int | None = None,
    ):
        super().__init__()
        self.n_embd = n_embd
        self.num_buckets = num_buckets
        self.orders = orders
        self.max_order = max(orders)
        self.n_hashes = n_hashes
        self.rank = rank if rank is not None else n_embd
        total_tables = len(orders) * n_hashes
        self.tables = nn.ModuleList(
            [nn.Embedding(num_buckets, self.rank) for _ in range(total_tables)]
        )
        for tbl in self.tables:
            nn.init.normal_(tbl.weight, mean=0.0, std=0.02 / (total_tables**0.5))
        self.proj = nn.Linear(self.rank, n_embd, bias=False) if self.rank != n_embd else nn.Identity()
        self.gate = nn.Linear(n_embd, 1, bias=True)
        nn.init.zeros_(self.gate.weight)
        nn.init.constant_(self.gate.bias, -2.0)

    def forward(
        self,
        token_ids: torch.Tensor,
        x: torch.Tensor,
        state: tuple[torch.Tensor, torch.Tensor | None] | None = None,
        doc_ids: torch.Tensor | None = None,
        return_state: bool = False,
    ) -> torch.Tensor | tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor | None]]:
        prev_tokens, prev_doc_ids = (None, None) if state is None else state
        emb = x.new_zeros((x.size(0), x.size(1), self.rank))
        idx = 0
        # Track history for the largest order; slice tail for smaller orders.
        max_hist = self.max_order - 1
        new_prev_tokens = None
        new_prev_doc_ids = None
        for order in self.orders:
            sub_prev = prev_tokens[:, -(order - 1) :] if prev_tokens is not None else None
            sub_doc = prev_doc_ids[:, -(order - 1) :] if prev_doc_ids is not None else None
            for h_i in range(self.n_hashes):
                buckets, npt, npd = compute_causal_ngram_hashes(
                    token_ids,
                    order=order,
                    num_buckets=self.num_buckets,
                    hash_index=order * self.n_hashes + h_i,
                    prev_tokens=sub_prev,
                    doc_ids=doc_ids,
                    prev_doc_ids=sub_doc,
                )
                emb = emb + self.tables[idx](buckets)
                idx += 1
                if order == self.max_order and h_i == 0:
                    new_prev_tokens = npt
                    new_prev_doc_ids = npd
        if new_prev_tokens is None:
            pad = torch.full((token_ids.size(0), max_hist), -1, dtype=torch.long, device=token_ids.device)
            new_prev_tokens = pad
        gate = torch.sigmoid(self.gate(x))
        out = x + gate * self.proj(emb)
        if return_state:
            return out, (new_prev_tokens, new_prev_doc_ids)
        return out

    @torch.no_grad()
    def collision_rate(self, token_ids: torch.Tensor, order: int = 2, hash_index: int = 0) -> float:
        """Measure bucket collision rate using the exact forward hash function."""
        flat = token_ids.reshape(-1)
        if flat.numel() < order:
            return 0.0
        ngrams = list({tuple(flat[i : i + order].tolist()) for i in range(flat.numel() - order + 1)})
        if not ngrams:
            return 0.0
        batch = torch.tensor(ngrams, dtype=torch.long, device=token_ids.device)
        buckets, _, _ = compute_causal_ngram_hashes(
            batch, order=order, num_buckets=self.num_buckets, hash_index=hash_index
        )
        # Final token column holds the full order-length n-gram hash.
        final_buckets = buckets[:, -1].tolist()
        return 1.0 - (len(set(final_buckets)) / len(ngrams))


class EngramMemory(nn.Module):
    """Engram-inspired conditional memory with stateful compound addressing and gating."""

    def __init__(
        self,
        n_embd: int,
        mem_dim: int = 64,
        num_slots: int = 8191,  # prime table size
        orders: tuple[int, ...] = (2, 3),
        n_hashes: int = 1,
    ):
        super().__init__()
        self.num_slots = num_slots
        self.orders = orders
        self.max_order = max(orders)
        self.n_hashes = n_hashes
        total_banks = len(orders) * n_hashes
        self.banks = nn.ModuleList(
            [nn.Embedding(num_slots, mem_dim) for _ in range(total_banks)]
        )
        for bank in self.banks:
            nn.init.normal_(bank.weight, mean=0.0, std=0.02 / (total_banks**0.5))
        self.key_proj = nn.Linear(mem_dim, n_embd, bias=False)
        self.val_proj = nn.Linear(mem_dim, n_embd, bias=False)
        self.query_norm = RMSNorm(n_embd)
        self.key_norm = RMSNorm(n_embd)
        self.scale = n_embd**-0.5

    def forward(
        self,
        token_ids: torch.Tensor,
        x: torch.Tensor,
        state: tuple[torch.Tensor, torch.Tensor | None] | None = None,
        doc_ids: torch.Tensor | None = None,
        return_state: bool = False,
    ) -> torch.Tensor | tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor | None]]:
        prev_tokens, prev_doc_ids = (None, None) if state is None else state
        mem = x.new_zeros((x.size(0), x.size(1), self.key_proj.in_features))
        idx = 0
        new_prev_tokens = None
        new_prev_doc_ids = None
        for order in self.orders:
            sub_prev = prev_tokens[:, -(order - 1) :] if prev_tokens is not None else None
            sub_doc = prev_doc_ids[:, -(order - 1) :] if prev_doc_ids is not None else None
            for h_i in range(self.n_hashes):
                slots, npt, npd = compute_causal_ngram_hashes(
                    token_ids,
                    order=order,
                    num_buckets=self.num_slots,
                    hash_index=1 + order * self.n_hashes + h_i,
                    prev_tokens=sub_prev,
                    doc_ids=doc_ids,
                    prev_doc_ids=sub_doc,
                )
                mem = mem + self.banks[idx](slots)
                idx += 1
                if order == self.max_order and h_i == 0:
                    new_prev_tokens = npt
                    new_prev_doc_ids = npd
        q = self.query_norm(x)
        k = self.key_norm(self.key_proj(mem))
        gate = torch.sigmoid((q * k).sum(dim=-1, keepdim=True) * self.scale)
        out = x + gate * self.val_proj(mem)
        if return_state:
            return out, (new_prev_tokens, new_prev_doc_ids)
        return out


class ContentAttentionResidual(nn.Module):
    """Per-token content-dependent Attention Residuals over preceding layer outputs."""

    def __init__(self, n_embd: int):
        super().__init__()
        self.query = nn.Parameter(torch.zeros(n_embd))
        self.norm = RMSNorm(n_embd)
        self.scale = n_embd**-0.5

    def forward(self, history: list[torch.Tensor]) -> torch.Tensor:
        stacked = torch.stack(history, dim=2)
        keys = self.norm(stacked)
        scores = torch.einsum("btlc,c->btl", keys, self.query) * self.scale
        weights = F.softmax(scores, dim=-1).unsqueeze(-1)
        return (weights * stacked).sum(dim=2)


class UNetSkipGate(nn.Module):
    """Learned scalar or channel-wise skip connection between paired layers."""

    def __init__(self, n_embd: int, channel_wise: bool = True):
        super().__init__()
        shape = (1, 1, n_embd) if channel_wise else (1, 1, 1)
        self.alpha = nn.Parameter(torch.zeros(shape))

    def forward(self, x: torch.Tensor, skip: torch.Tensor) -> torch.Tensor:
        return x + self.alpha * skip


class BlockAttentionResidual(nn.Module):
    """Block Attention Residuals: pools depth representations per block to cut memory."""

    def __init__(self, n_embd: int, block_size: int = 2):
        super().__init__()
        self.block_size = max(1, block_size)
        self.query = nn.Parameter(torch.zeros(n_embd))
        self.norm = RMSNorm(n_embd)
        self.scale = n_embd**-0.5

    def forward(self, block_summaries: list[torch.Tensor]) -> torch.Tensor:
        stacked = torch.stack(block_summaries, dim=2)
        keys = self.norm(stacked)
        scores = torch.einsum("btlc,c->btl", keys, self.query) * self.scale
        weights = F.softmax(scores, dim=-1).unsqueeze(-1)
        return (weights * stacked).sum(dim=2)


def sinkhorn_knopp(logits: torch.Tensor, iters: int = 5) -> torch.Tensor:
    """Project positive matrix onto the Birkhoff polytope (doubly stochastic matrices)."""
    M = torch.exp(logits - logits.amax(dim=(-2, -1), keepdim=True))
    for _ in range(iters):
        M = M / (M.sum(dim=-1, keepdim=True) + 1e-8)
        M = M / (M.sum(dim=-2, keepdim=True) + 1e-8)
    return M


class ManifoldHyperConnection(nn.Module):
    """Multi-stream residual mixing supporting unconstrained, static, and Sinkhorn mHC."""

    def __init__(self, n_streams: int, mode: str = "mhc"):
        super().__init__()
        if n_streams < 1:
            raise ValueError("n_streams must be >= 1")
        if mode not in ("unconstrained", "static", "mhc"):
            raise ValueError(f"unsupported hc_mode: {mode}")
        self.n_streams = n_streams
        self.mode = mode
        # Initialize near-identity so stream mixing starts as standard parallel residuals.
        init_h = torch.eye(n_streams) * 4.0 if mode == "mhc" else torch.eye(n_streams)
        self.H_res = nn.Parameter(init_h)
        self.H_in = nn.Parameter(torch.full((n_streams,), 1.0 / n_streams))
        self.H_out = nn.Parameter(torch.ones(n_streams))

    def mixing_matrix(self) -> torch.Tensor:
        if self.mode == "mhc":
            return sinkhorn_knopp(self.H_res)
        if self.mode == "static":
            return F.softmax(self.H_res, dim=-1)
        return self.H_res

    def read_in(self, streams: torch.Tensor) -> torch.Tensor:
        # streams: (B, T, S, C) -> collapsed (B, T, C)
        w = F.softmax(self.H_in, dim=0) if self.mode != "unconstrained" else self.H_in
        return torch.einsum("s,btsc->btc", w, streams)

    def write_out(self, streams: torch.Tensor, branch_out: torch.Tensor) -> torch.Tensor:
        M = self.mixing_matrix()
        mixed = torch.einsum("ij,btjc->btic", M, streams)
        w_out = F.softmax(self.H_out, dim=0) if self.mode != "unconstrained" else self.H_out
        return mixed + torch.einsum("s,btc->btsc", w_out, branch_out)


class SmearGate(nn.Module):
    """Causal neighboring-token embedding blending with explicit incremental state."""

    def __init__(self, n_embd: int, channel_wise: bool = True):
        super().__init__()
        out_dim = n_embd if channel_wise else 1
        self.gate_proj = nn.Linear(n_embd, out_dim, bias=True)
        nn.init.zeros_(self.gate_proj.weight)
        # Identity-preserving init: start mostly on current token embedding.
        nn.init.constant_(self.gate_proj.bias, -3.0)

    def forward(
        self,
        x: torch.Tensor,
        state: tuple[torch.Tensor, torch.Tensor | None] | None = None,
        doc_ids: torch.Tensor | None = None,
        return_state: bool = False,
    ) -> torch.Tensor | tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor | None]]:
        B, T, C = x.shape
        prev_emb, prev_doc = (None, None) if state is None else state
        if prev_emb is None:
            prev = torch.cat((x.new_zeros((B, 1, C)), x[:, :-1]), dim=1)
        else:
            prev = torch.cat((prev_emb, x[:, :-1]), dim=1)
        if doc_ids is not None:
            if prev_doc is None:
                pdoc = torch.cat((torch.full((B, 1), -1, dtype=doc_ids.dtype, device=doc_ids.device), doc_ids[:, :-1]), dim=1)
            else:
                pdoc = torch.cat((prev_doc, doc_ids[:, :-1]), dim=1)
            same_doc = (pdoc == doc_ids).unsqueeze(-1)
            prev = torch.where(same_doc, prev, torch.zeros_like(prev))
            new_doc = doc_ids[:, -1:].detach()
        else:
            new_doc = None
        gate = torch.sigmoid(self.gate_proj(x))
        out = (1.0 - gate) * x + gate * prev
        if return_state:
            return out, (x[:, -1:].detach(), new_doc)
        return out


class AdaptiveRecurrenceGate(nn.Module):
    """Strictly causal per-token halting gate for Adaptive Computation / MoR."""

    def __init__(self, n_embd: int):
        super().__init__()
        self.halt_proj = nn.Linear(n_embd, 1, bias=True)
        nn.init.zeros_(self.halt_proj.weight)
        # Mild negative bias encourages taking multiple recurrence steps initially.
        nn.init.constant_(self.halt_proj.bias, -1.0)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Causal tokenwise halt probability in (0, 1) with shape (B, T, 1).
        return torch.sigmoid(self.halt_proj(x))


class TernaryLinear(nn.Module):
    """BitNet b1.58-style absmean ternary linear layer with straight-through estimator."""

    def __init__(self, in_features: int, out_features: int, bias: bool = False):
        super().__init__()
        self.weight = nn.Parameter(torch.empty(out_features, in_features))
        nn.init.normal_(self.weight, mean=0.0, std=0.02)
        self.bias = nn.Parameter(torch.zeros(out_features)) if bias else None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        scale = self.weight.abs().mean().clamp(min=1e-6)
        w_q = torch.clamp(torch.round(self.weight / scale), -1.0, 1.0) * scale
        # Straight-through estimator preserves gradients to FP32 master weights.
        w_ste = self.weight + (w_q - self.weight).detach()
        return F.linear(x, w_ste, self.bias)


class JEPALatentPredictor(nn.Module):
    """Causal JEPA latent predictor predicting t+horizon hidden states with stop-grad targets."""

    def __init__(self, n_embd: int, horizon: int = 1):
        super().__init__()
        self.horizon = horizon
        self.predictor = nn.Sequential(
            nn.Linear(n_embd, n_embd, bias=False),
            nn.SiLU(),
            nn.Linear(n_embd, n_embd, bias=False),
        )

    def forward(self, hidden: torch.Tensor) -> torch.Tensor:
        if hidden.size(1) <= self.horizon:
            return hidden.sum() * 0.0
        ctx = hidden[:, : -self.horizon]
        target = hidden[:, self.horizon :].detach()
        pred = F.normalize(self.predictor(ctx), dim=-1, eps=1e-6)
        tgt_norm = F.normalize(target, dim=-1, eps=1e-6)
        pred_loss = (pred - tgt_norm).pow(2).sum(dim=-1).mean()
        # Mild std anti-collapse regularizer across batch/sequence
        std = pred.reshape(-1, pred.size(-1)).std(dim=0)
        var_loss = F.relu(0.1 - std).mean()
        return pred_loss + 0.1 * var_loss

