"""A small decoder-only transformer language model implemented in PyTorch."""

import math

import torch
from torch import nn
from torch.nn import functional as F

from deltanet import GatedDeltaNet
from modules import (
    AdaptiveRecurrenceGate,
    BlockAttentionResidual,
    ContentAttentionResidual,
    EngramMemory,
    HashedNGramEmbedding,
    ManifoldHyperConnection,
    RMSNorm,
    SmearGate,
    UNetSkipGate,
)


def precompute_rope_freqs(
    head_size: int, block_size: int, base: float = 10000.0
) -> tuple[torch.Tensor, torch.Tensor]:
    if head_size % 2 != 0:
        raise ValueError("head_size must be even for RoPE")
    inv_freq = 1.0 / (base ** (torch.arange(0, head_size, 2).float() / head_size))
    positions = torch.arange(block_size).float()
    angles = torch.outer(positions, inv_freq)
    return angles.cos(), angles.sin()


def apply_rope(
    x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor, rope_dim: int | None = None
) -> torch.Tensor:
    # x: (batch, n_head, seq_len, head_size)
    head_size = x.size(-1)
    dim = head_size if rope_dim is None else min(head_size, rope_dim)
    if dim <= 0:
        return x
    half = dim // 2
    cos_b = cos[:, :half].unsqueeze(0).unsqueeze(0).to(x.dtype)
    sin_b = sin[:, :half].unsqueeze(0).unsqueeze(0).to(x.dtype)
    x_rot = x[..., :dim]
    x_even = x_rot[..., 0::2]
    x_odd = x_rot[..., 1::2]
    rotated_even = x_even * cos_b - x_odd * sin_b
    rotated_odd = x_even * sin_b + x_odd * cos_b
    rot_out = torch.stack((rotated_even, rotated_odd), dim=-1).flatten(-2)
    if dim == head_size:
        return rot_out
    return torch.cat((rot_out, x[..., dim:]), dim=-1)


class CausalSelfAttention(nn.Module):
    def __init__(
        self,
        n_embd: int,
        n_head: int,
        block_size: int,
        dropout: float,
        n_kv_head: int | None = None,
        use_qk_norm: bool = True,
        use_value_residual: bool = False,
        use_diff_attn: bool = False,
        use_gated_attn: bool = False,
        window_size: int | None = None,
        use_rope: bool = True,
        v_head_dim: int | None = None,
        use_xsa: bool = False,
        use_qk_gain: bool = False,
        rope_frac: float = 1.0,
    ):
        super().__init__()
        if n_embd % n_head != 0:
            raise ValueError("n_embd must be divisible by n_head")
        n_kv_head = n_head if n_kv_head is None else n_kv_head
        if n_head % n_kv_head != 0:
            raise ValueError("n_head must be divisible by n_kv_head")

        self.n_head = n_head
        self.n_kv_head = n_kv_head
        self.kv_repeats = n_head // n_kv_head
        self.head_size = n_embd // n_head
        self.v_head_dim = self.head_size if v_head_dim is None else v_head_dim
        self.use_qk_norm = use_qk_norm
        self.use_value_residual = use_value_residual
        self.use_diff_attn = use_diff_attn
        self.use_gated_attn = use_gated_attn
        self.window_size = window_size
        self.use_rope = use_rope
        self.use_xsa = use_xsa
        self.use_qk_gain = use_qk_gain
        self.rope_dim = int((self.head_size * rope_frac) // 2) * 2
        if use_diff_attn and self.head_size % 4 != 0:
            raise ValueError("head_size must be divisible by 4 for differential attention")
        self.q_proj = nn.Linear(n_embd, n_head * self.head_size, bias=False)
        self.k_proj = nn.Linear(n_embd, n_kv_head * self.head_size, bias=False)
        self.v_proj = nn.Linear(n_embd, n_kv_head * self.v_head_dim, bias=False)
        self.projection = nn.Linear(n_head * self.v_head_dim, n_embd, bias=False)
        if use_qk_norm:
            self.q_norm = RMSNorm(self.head_size)
            self.k_norm = RMSNorm(self.head_size)
        if use_qk_gain:
            self.q_gain = nn.Parameter(torch.ones(1, n_head, 1, 1))
            self.k_gain = nn.Parameter(torch.ones(1, n_kv_head, 1, 1))
        if use_value_residual:
            self.v_mix = nn.Parameter(torch.zeros(1, n_kv_head, 1, 1))
        if use_diff_attn:
            self.diff_lambda = nn.Parameter(torch.full((1, n_head, 1, 1), 0.1))
            self.diff_norm = RMSNorm(self.v_head_dim)
        if use_gated_attn:
            self.attn_gate = nn.Linear(n_embd, n_head * self.v_head_dim, bias=False)
        self.dropout = dropout
        self.residual_dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        rope_cos: torch.Tensor,
        rope_sin: torch.Tensor,
        kv_cache: tuple[torch.Tensor, torch.Tensor] | None = None,
        v_first: torch.Tensor | None = None,
        value_emb: torch.Tensor | None = None,
        doc_ids: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor], torch.Tensor]:
        batch_size, sequence_length, _ = x.shape
        q = self.q_proj(x).view(batch_size, sequence_length, self.n_head, self.head_size).transpose(1, 2)
        k = self.k_proj(x).view(batch_size, sequence_length, self.n_kv_head, self.head_size).transpose(1, 2)
        v = self.v_proj(x).view(batch_size, sequence_length, self.n_kv_head, self.v_head_dim).transpose(1, 2)

        if value_emb is not None:
            v = v + value_emb.view(batch_size, sequence_length, self.n_kv_head, self.v_head_dim).transpose(1, 2)

        if v_first is not None:
            alpha = torch.sigmoid(self.v_mix) if self.use_value_residual else 0.5
            v = (1.0 - alpha) * v + alpha * v_first
        v_out = v

        v_cur = v
        if self.use_qk_norm:
            q = self.q_norm(q)
            k = self.k_norm(k)
        if self.use_qk_gain:
            q = q * self.q_gain
            k = k * self.k_gain

        if self.use_rope:
            q = apply_rope(q, rope_cos, rope_sin, self.rope_dim)
            k = apply_rope(k, rope_cos, rope_sin, self.rope_dim)

        if kv_cache is not None:
            past_k, past_v = kv_cache
            k = torch.cat((past_k, k), dim=2)
            v = torch.cat((past_v, v), dim=2)
        if self.window_size is not None and k.size(2) > self.window_size and sequence_length == 1:
            k = k[:, :, -self.window_size :]
            v = v[:, :, -self.window_size :]
        if self.window_size is not None and k.size(2) > self.window_size:
            new_cache = (k[:, :, -self.window_size :], v[:, :, -self.window_size :])
        else:
            new_cache = (k, v)

        attn_mask = None
        if doc_ids is not None and sequence_length > 1:
            is_causal = False
            total_k = k.size(2)
            past_len = total_k - sequence_length
            q_pos = torch.arange(past_len, past_len + sequence_length, device=x.device).unsqueeze(1)
            k_pos = torch.arange(total_k, device=x.device).unsqueeze(0)
            causal = k_pos <= q_pos
            if self.window_size is not None:
                causal = causal & ((q_pos - k_pos) < self.window_size)
            same_doc = doc_ids[:, -sequence_length:].unsqueeze(2) == doc_ids[:, -total_k:].unsqueeze(1)
            attn_mask = (causal.unsqueeze(0) & same_doc).unsqueeze(1)
        elif self.window_size is not None and sequence_length > 1:
            is_causal = False
            past_len = k.size(2) - sequence_length
            q_pos = torch.arange(past_len, past_len + sequence_length, device=x.device).unsqueeze(1)
            k_pos = torch.arange(k.size(2), device=x.device).unsqueeze(0)
            attn_mask = (k_pos <= q_pos) & ((q_pos - k_pos) < self.window_size)
        elif kv_cache is None:
            is_causal = sequence_length > 1
        elif sequence_length > 1:
            is_causal = False
            past_len = k.size(2) - sequence_length
            q_pos = torch.arange(past_len, past_len + sequence_length, device=x.device).unsqueeze(1)
            k_pos = torch.arange(k.size(2), device=x.device).unsqueeze(0)
            attn_mask = k_pos <= q_pos
        else:
            is_causal = False

        if self.use_diff_attn:
            half = self.head_size // 2
            q1, q2 = q.split(half, dim=-1)
            k1, k2 = k.split(half, dim=-1)
            attn1 = F.scaled_dot_product_attention(
                q1, k1, v, attn_mask=attn_mask, dropout_p=self.dropout if self.training else 0.0,
                is_causal=is_causal, enable_gqa=self.kv_repeats > 1,
            )
            attn2 = F.scaled_dot_product_attention(
                q2, k2, v, attn_mask=attn_mask, dropout_p=self.dropout if self.training else 0.0,
                is_causal=is_causal, enable_gqa=self.kv_repeats > 1,
            )
            attended = self.diff_norm(attn1 - self.diff_lambda * attn2)
        else:
            attended = F.scaled_dot_product_attention(
                q,
                k,
                v,
                attn_mask=attn_mask,
                dropout_p=self.dropout if self.training else 0.0,
                is_causal=is_causal,
                enable_gqa=self.kv_repeats > 1,
            )

        if self.use_xsa:
            v_rep = v_cur.repeat_interleave(self.kv_repeats, dim=1) if self.kv_repeats > 1 else v_cur
            v_norm = F.normalize(v_rep, dim=-1, eps=1e-6)
            attended = attended - (attended * v_norm).sum(dim=-1, keepdim=True) * v_norm

        if self.use_gated_attn:
            gate = torch.sigmoid(
                self.attn_gate(x).view(batch_size, sequence_length, self.n_head, self.v_head_dim).transpose(1, 2)
            )
            attended = attended * gate

        attended = attended.transpose(1, 2).contiguous().view(batch_size, sequence_length, self.n_head * self.v_head_dim)
        return self.residual_dropout(self.projection(attended)), new_cache, v_out


class FeedForward(nn.Module):
    """Feed-forward network supporting SwiGLU (default), ReLU^2, and MatFormer nesting."""

    def __init__(
        self,
        n_embd: int,
        dropout: float,
        act: str = "swiglu",
        hidden_dim: int | None = None,
        mult: float | None = None,
        nested_width_ratio: float = 1.0,
    ):
        super().__init__()
        if act not in ("swiglu", "relu2"):
            raise ValueError(f"unsupported ffn activation: {act}")
        self.act = act
        self.nested_width_ratio = nested_width_ratio
        if hidden_dim is None:
            if act == "swiglu":
                raw = int((8 * n_embd / 3) if mult is None else (mult * n_embd))
            else:
                raw = int((4 * n_embd) if mult is None else (mult * n_embd))
            hidden_dim = ((raw + 63) // 64) * 64
        self.hidden_dim = hidden_dim
        if act == "swiglu":
            self.gate_proj = nn.Linear(n_embd, hidden_dim, bias=False)
            self.up_proj = nn.Linear(n_embd, hidden_dim, bias=False)
            self.down_proj = nn.Linear(hidden_dim, n_embd, bias=False)
        else:
            self.up_proj = nn.Linear(n_embd, hidden_dim, bias=False)
            self.down_proj = nn.Linear(hidden_dim, n_embd, bias=False)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.nested_width_ratio < 1.0:
            w = max(1, int(self.hidden_dim * self.nested_width_ratio))
            up = F.linear(x, self.up_proj.weight[:w])
            if self.act == "swiglu":
                gate = F.silu(F.linear(x, self.gate_proj.weight[:w]))
                return self.dropout(F.linear(gate * up, self.down_proj.weight[:, :w]))
            return self.dropout(F.linear(F.relu(up).square(), self.down_proj.weight[:, :w]))
        if self.act == "swiglu":
            return self.dropout(self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x)))
        return self.dropout(self.down_proj(F.relu(self.up_proj(x)).square()))


class MoELayer(nn.Module):
    """Sparse Mixture-of-Experts layer with top-k routing and optional shared experts."""

    def __init__(
        self,
        n_embd: int,
        dropout: float,
        n_experts: int,
        top_k: int = 2,
        n_shared_experts: int = 0,
        ffn_act: str = "swiglu",
    ):
        super().__init__()
        if top_k < 1 or top_k > n_experts:
            raise ValueError("top_k must be between 1 and n_experts")
        self.n_experts = n_experts
        self.top_k = top_k
        self.router = nn.Linear(n_embd, n_experts, bias=False)
        self.experts = nn.ModuleList(
            [FeedForward(n_embd, dropout, act=ffn_act) for _ in range(n_experts)]
        )
        self.shared_experts = nn.ModuleList(
            [FeedForward(n_embd, dropout, act=ffn_act) for _ in range(n_shared_experts)]
        )
        self.aux_loss: torch.Tensor | None = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        orig_shape = x.shape
        flat_x = x.reshape(-1, orig_shape[-1])
        logits = self.router(flat_x)
        probs = F.softmax(logits, dim=-1)
        top_vals, top_idx = torch.topk(logits, self.top_k, dim=-1)
        if self.top_k == 1:
            # Preserve task-loss gradient through the router probability when top_k=1.
            top_weights = probs.gather(-1, top_idx)
        else:
            top_weights = F.softmax(top_vals, dim=-1)

        # Switch-style auxiliary load-balancing loss to prevent router collapse:
        # encourages uniform token routing across all experts.
        if self.training:
            one_hot = F.one_hot(top_idx, num_classes=self.n_experts).float()
            tokens_per_expert = one_hot.sum(dim=1).mean(dim=0) / self.top_k
            mean_prob_per_expert = probs.mean(dim=0)
            self.aux_loss = self.n_experts * torch.sum(tokens_per_expert * mean_prob_per_expert)
        else:
            self.aux_loss = None

        output = torch.zeros_like(flat_x)
        for expert_id, expert in enumerate(self.experts):
            mask = top_idx == expert_id
            if not mask.any():
                continue
            token_idx, slot_idx = torch.where(mask)
            expert_out = expert(flat_x[token_idx])
            output.index_add_(0, token_idx, expert_out * top_weights[token_idx, slot_idx].unsqueeze(-1))
        for shared in self.shared_experts:
            output = output + shared(flat_x)
        return output.reshape(orig_shape)


class TransformerBlock(nn.Module):
    def __init__(
        self,
        n_embd: int,
        n_head: int,
        block_size: int,
        dropout: float,
        n_kv_head: int | None = None,
        use_qk_norm: bool = True,
        n_experts: int = 1,
        top_k_experts: int = 2,
        n_shared_experts: int = 0,
        ffn_act: str = "swiglu",
        use_post_norm: bool = False,
        use_value_residual: bool = False,
        use_diff_attn: bool = False,
        use_gated_attn: bool = False,
        use_resid_scale: bool = False,
        window_size: int | None = None,
        use_rope: bool = True,
        mixer_type: str = "attn",
        v_head_dim: int | None = None,
        ffn_hidden_dim: int | None = None,
        ffn_mult: float | None = None,
        nested_width_ratio: float = 1.0,
        shared_ffn_module: nn.Module | None = None,
        use_xsa: bool = False,
        use_qk_gain: bool = False,
        rope_frac: float = 1.0,
        use_parallel_resid: bool = False,
    ):
        super().__init__()
        if mixer_type not in ("attn", "deltanet"):
            raise ValueError(f"unsupported mixer_type: {mixer_type}")
        self.mixer_type = mixer_type
        self.use_parallel_resid = use_parallel_resid
        self.attention_norm = RMSNorm(n_embd)
        if mixer_type == "deltanet":
            self.attention = GatedDeltaNet(n_embd, n_head=n_head, dropout=dropout)
        else:
            self.attention = CausalSelfAttention(
                n_embd,
                n_head,
                block_size,
                dropout,
                n_kv_head,
                use_qk_norm,
                use_value_residual=use_value_residual,
                use_diff_attn=use_diff_attn,
                use_gated_attn=use_gated_attn,
                window_size=window_size,
                use_rope=use_rope,
                v_head_dim=v_head_dim,
                use_xsa=use_xsa,
                use_qk_gain=use_qk_gain,
                rope_frac=rope_frac,
            )
        self.attention_post_norm = RMSNorm(n_embd) if use_post_norm else None
        self.attn_resid_scale = nn.Parameter(torch.ones(1)) if use_resid_scale else None
        self.feed_forward_norm = RMSNorm(n_embd)
        if shared_ffn_module is not None:
            self.feed_forward = shared_ffn_module
        elif n_experts > 1:
            self.feed_forward = MoELayer(
                n_embd, dropout, n_experts, top_k_experts, n_shared_experts, ffn_act=ffn_act
            )
        else:
            self.feed_forward = FeedForward(
                n_embd,
                dropout,
                act=ffn_act,
                hidden_dim=ffn_hidden_dim,
                mult=ffn_mult,
                nested_width_ratio=nested_width_ratio,
            )
        self.feed_forward_post_norm = RMSNorm(n_embd) if use_post_norm else None
        self.ff_resid_scale = nn.Parameter(torch.ones(1)) if use_resid_scale else None

    def forward(
        self,
        x: torch.Tensor,
        rope_cos: torch.Tensor,
        rope_sin: torch.Tensor,
        kv_cache: tuple[torch.Tensor, torch.Tensor] | torch.Tensor | None = None,
        v_first: torch.Tensor | None = None,
        value_emb: torch.Tensor | None = None,
        doc_ids: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor] | torch.Tensor, torch.Tensor | None]:
        if self.mixer_type == "deltanet":
            attn_out, new_cache = self.attention(self.attention_norm(x), state=kv_cache, doc_ids=doc_ids)
            v_out = None
        else:
            attn_out, new_cache, v_out = self.attention(
                self.attention_norm(x), rope_cos, rope_sin, kv_cache, v_first, value_emb, doc_ids
            )
        if self.attention_post_norm is not None:
            attn_out = self.attention_post_norm(attn_out)
        if self.attn_resid_scale is not None:
            attn_out = attn_out * self.attn_resid_scale
        if self.use_parallel_resid:
            ff_out = self.feed_forward(self.feed_forward_norm(x))
            if self.feed_forward_post_norm is not None:
                ff_out = self.feed_forward_post_norm(ff_out)
            if self.ff_resid_scale is not None:
                ff_out = ff_out * self.ff_resid_scale
            return x + attn_out + ff_out, new_cache, v_out
        x = x + attn_out
        ff_out = self.feed_forward(self.feed_forward_norm(x))
        if self.feed_forward_post_norm is not None:
            ff_out = self.feed_forward_post_norm(ff_out)
        if self.ff_resid_scale is not None:
            ff_out = ff_out * self.ff_resid_scale
        return x + ff_out, new_cache, v_out


class GPTLanguageModel(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        block_size: int = 128,
        n_embd: int = 128,
        n_head: int = 4,
        n_layer: int = 4,
        dropout: float = 0.1,
        n_kv_head: int | None = None,
        n_recur: int = 1,
        use_qk_norm: bool = True,
        n_experts: int = 1,
        top_k_experts: int = 2,
        moe_aux_weight: float = 0.01,
        use_mtp: bool = False,
        mtp_weight: float = 0.3,
        use_value_residual: bool = False,
        n_shared_experts: int = 0,
        ffn_act: str = "swiglu",
        use_post_norm: bool = False,
        logit_softcap: float = 0.0,
        use_diff_attn: bool = False,
        use_gated_attn: bool = False,
        use_resid_scale: bool = False,
        use_value_emb: bool = False,
        window_size: int | None = None,
        nope_every: int = 0,
        use_attn_resid: bool = False,
        use_ngram_emb: bool = False,
        use_engram: bool = False,
        use_content_attn_resid: bool = False,
        use_unet_skip: bool = False,
        layer_schedule: list[int] | None = None,
        mixer_types: list[str] | None = None,
        ngram_buckets: int = 4099,
        ngram_rank: int | None = None,
        engram_slots: int = 8191,
        engram_dim: int = 64,
        emb_rank: int | None = None,
        untied_lm_head: bool = False,
        v_head_dim: int | None = None,
        ffn_mult: float | None = None,
        ffn_dims: list[int] | None = None,
        shared_ffn: bool = False,
        nested_width_ratio: float = 1.0,
        window_sizes: list[int | None] | None = None,
        use_block_attn_resid: bool = False,
        attn_resid_block_size: int = 2,
        n_streams: int = 1,
        hc_mode: str = "mhc",
        use_adaptive_recur: bool = False,
        max_recur_steps: int = 4,
        reset_doc_positions: bool = False,
        use_smear_gate: bool = False,
        use_xsa: bool = False,
        use_qk_gain: bool = False,
        rope_frac: float = 1.0,
        use_parallel_resid: bool = False,
        init_mode: str = "normal",
    ):
        super().__init__()
        if n_recur < 1:
            raise ValueError("n_recur must be at least 1")
        if layer_schedule is not None:
            if not layer_schedule or any(i < 0 or i >= n_layer for i in layer_schedule):
                raise ValueError(f"layer_schedule entries must be in [0, {n_layer - 1}]")
            self.layer_schedule = list(layer_schedule)
        else:
            self.layer_schedule = list(range(n_layer)) * n_recur
        if mixer_types is not None and len(mixer_types) != n_layer:
            raise ValueError(f"mixer_types must have length n_layer={n_layer}")
        if ffn_dims is not None and len(ffn_dims) != n_layer:
            raise ValueError(f"ffn_dims must have length n_layer={n_layer}")
        if window_sizes is not None and len(window_sizes) != n_layer:
            raise ValueError(f"window_sizes must have length n_layer={n_layer}")
        self.mixer_types = list(mixer_types) if mixer_types is not None else ["attn"] * n_layer
        self.block_size = block_size
        self.n_recur = n_recur
        self.moe_aux_weight = moe_aux_weight
        self.use_mtp = use_mtp
        self.mtp_weight = mtp_weight
        self.use_value_residual = use_value_residual
        self.logit_softcap = logit_softcap
        self.use_value_emb = use_value_emb
        self.use_attn_resid = use_attn_resid
        self.use_ngram_emb = use_ngram_emb
        self.use_engram = use_engram
        self.use_content_attn_resid = use_content_attn_resid
        self.use_block_attn_resid = use_block_attn_resid
        self.attn_resid_block_size = max(1, attn_resid_block_size)
        self.use_unet_skip = use_unet_skip
        self.n_streams = n_streams
        self.use_adaptive_recur = use_adaptive_recur
        self.max_recur_steps = max(1, max_recur_steps)
        self.reset_doc_positions = reset_doc_positions
        eff_kv_head = n_head if n_kv_head is None else n_kv_head
        eff_v_dim = (n_embd // n_head) if v_head_dim is None else v_head_dim
        if emb_rank is not None:
            self.token_embedding = nn.Embedding(vocab_size, emb_rank)
            self.emb_proj = nn.Linear(emb_rank, n_embd, bias=False)
        else:
            self.token_embedding = nn.Embedding(vocab_size, n_embd)
            self.emb_proj = None
        self.ngram_embedding = (
            HashedNGramEmbedding(n_embd, num_buckets=ngram_buckets, rank=ngram_rank)
            if use_ngram_emb
            else None
        )
        self.smear_gate = SmearGate(n_embd) if use_smear_gate else None
        self.engram_memory = (
            EngramMemory(n_embd, mem_dim=engram_dim, num_slots=engram_slots)
            if use_engram
            else None
        )
        self.value_embedding = (
            nn.Embedding(vocab_size, eff_kv_head * eff_v_dim) if use_value_emb else None
        )
        shared_ffn_mod = None
        if shared_ffn and n_experts == 1:
            shared_ffn_mod = FeedForward(
                n_embd,
                dropout,
                act=ffn_act,
                hidden_dim=ffn_dims[0] if ffn_dims else None,
                mult=ffn_mult,
                nested_width_ratio=nested_width_ratio,
            )
        self.blocks = nn.ModuleList(
            [
                TransformerBlock(
                    n_embd,
                    n_head,
                    block_size,
                    dropout,
                    n_kv_head,
                    use_qk_norm,
                    n_experts,
                    top_k_experts,
                    n_shared_experts=n_shared_experts,
                    ffn_act=ffn_act,
                    use_post_norm=use_post_norm,
                    use_value_residual=use_value_residual,
                    use_diff_attn=use_diff_attn,
                    use_gated_attn=use_gated_attn,
                    use_resid_scale=use_resid_scale,
                    window_size=window_sizes[i] if window_sizes is not None else window_size,
                    use_rope=not (nope_every > 0 and (i + 1) % nope_every == 0),
                    mixer_type=self.mixer_types[i],
                    v_head_dim=v_head_dim,
                    ffn_hidden_dim=ffn_dims[i] if ffn_dims is not None else None,
                    ffn_mult=ffn_mult,
                    nested_width_ratio=nested_width_ratio,
                    shared_ffn_module=shared_ffn_mod,
                    use_xsa=use_xsa,
                    use_qk_gain=use_qk_gain,
                    rope_frac=rope_frac,
                    use_parallel_resid=use_parallel_resid,
                )
                for i in range(n_layer)
            ]
        )
        n_steps = len(self.layer_schedule)
        if use_attn_resid:
            # Per-step learnable weights over all previous layer representations (incl. embedding).
            self.attn_resid_weights = nn.ParameterList(
                [nn.Parameter(torch.zeros(step + 1)) for step in range(n_steps)]
            )
        if use_content_attn_resid:
            self.content_attn_resids = nn.ModuleList(
                [ContentAttentionResidual(n_embd) for _ in range(n_steps)]
            )
        if use_block_attn_resid:
            self.block_attn_resids = nn.ModuleList(
                [BlockAttentionResidual(n_embd, block_size=attn_resid_block_size) for _ in range(n_steps)]
            )
        if use_unet_skip:
            half_layers = n_steps // 2
            self.unet_skip_gates = nn.ModuleList(
                [UNetSkipGate(n_embd, channel_wise=True) for _ in range(half_layers)]
            )
        if n_streams > 1:
            self.hyper_conns = nn.ModuleList(
                [ManifoldHyperConnection(n_streams, mode=hc_mode) for _ in range(n_steps)]
            )
        if use_adaptive_recur:
            self.adaptive_gate = AdaptiveRecurrenceGate(n_embd)
        rope_cos, rope_sin = precompute_rope_freqs(n_embd // n_head, block_size)
        self.register_buffer("rope_cos", rope_cos, persistent=False)
        self.register_buffer("rope_sin", rope_sin, persistent=False)
        self.final_norm = RMSNorm(n_embd)
        if untied_lm_head or emb_rank is not None:
            if untied_lm_head and emb_rank is not None:
                self.lm_head_proj = nn.Linear(n_embd, emb_rank, bias=False)
                self.language_model_head = nn.Linear(emb_rank, vocab_size, bias=False)
            elif emb_rank is not None:
                self.lm_head_proj = nn.Linear(n_embd, emb_rank, bias=False)
                self.language_model_head = nn.Linear(emb_rank, vocab_size, bias=False)
                self.language_model_head.weight = self.token_embedding.weight
            else:
                self.lm_head_proj = None
                self.language_model_head = nn.Linear(n_embd, vocab_size, bias=False)
        else:
            self.lm_head_proj = None
            self.language_model_head = nn.Linear(n_embd, vocab_size, bias=False)
            self.language_model_head.weight = self.token_embedding.weight
        if use_mtp:
            self.mtp_head = nn.Linear(n_embd, vocab_size, bias=False)
        self.apply(self._initialize_weights)
        if init_mode == "orthogonal":
            for block in self.blocks:
                for _, mod in block.named_modules():
                    if isinstance(mod, nn.Linear) and min(mod.weight.shape) > 1:
                        nn.init.orthogonal_(mod.weight)
        # Scale residual output projections by 1 / sqrt(2 * effective_layers)
        # to keep residual stream variance stable as depth grows.
        resid_std = 0.02 / math.sqrt(2 * len(self.layer_schedule))
        for block in self.blocks:
            out_proj = (
                block.attention.out_proj
                if block.mixer_type == "deltanet"
                else block.attention.projection
            )
            nn.init.normal_(out_proj.weight, mean=0.0, std=resid_std)
            if isinstance(block.feed_forward, MoELayer):
                for expert in block.feed_forward.experts:
                    nn.init.normal_(expert.down_proj.weight, mean=0.0, std=resid_std)
                for shared in block.feed_forward.shared_experts:
                    nn.init.normal_(shared.down_proj.weight, mean=0.0, std=resid_std)
            else:
                nn.init.normal_(block.feed_forward.down_proj.weight, mean=0.0, std=resid_std)

    @staticmethod
    def _initialize_weights(module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def set_nested_width(self, ratio: float) -> None:
        """Set MatFormer nested FFN width ratio across all dense FeedForward layers."""
        for block in self.blocks:
            if isinstance(block.feed_forward, FeedForward):
                block.feed_forward.nested_width_ratio = ratio

    def forward(
        self,
        token_ids: torch.Tensor,
        targets: torch.Tensor | None = None,
        kv_caches: list | None = None,
        pos_offset: int = 0,
        doc_ids: torch.Tensor | None = None,
        compound_state: dict | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        _, sequence_length = token_ids.shape
        if pos_offset + sequence_length > self.block_size:
            raise ValueError(f"sequence length exceeds context size {self.block_size}")

        x = self.token_embedding(token_ids)
        if self.emb_proj is not None:
            x = self.emb_proj(x)
        if self.smear_gate is not None:
            smear_in = compound_state.get("smear") if compound_state is not None else None
            x, new_smear = self.smear_gate(
                x, state=smear_in, doc_ids=doc_ids, return_state=True
            )
            if compound_state is not None:
                compound_state["smear"] = new_smear
        if self.ngram_embedding is not None:
            ngram_in = compound_state.get("ngram") if compound_state is not None else None
            x, new_ngram = self.ngram_embedding(
                token_ids, x, state=ngram_in, doc_ids=doc_ids, return_state=True
            )
            if compound_state is not None:
                compound_state["ngram"] = new_ngram
        value_emb = self.value_embedding(token_ids) if self.value_embedding is not None else None
        rope_cos = self.rope_cos[pos_offset : pos_offset + sequence_length]
        rope_sin = self.rope_sin[pos_offset : pos_offset + sequence_length]
        v_first: torch.Tensor | None = None
        use_history = self.use_attn_resid or self.use_content_attn_resid or self.use_block_attn_resid
        layer_history: list[torch.Tensor] | None = [x] if use_history else None
        block_summaries: list[torch.Tensor] = [x] if self.use_block_attn_resid else []
        collected_aux_losses: list[torch.Tensor] = []
        n_steps = len(self.layer_schedule)
        half_steps = n_steps // 2
        encoder_skips: list[torch.Tensor] = []
        streams = x.unsqueeze(2).expand(-1, -1, self.n_streams, -1).contiguous() if self.n_streams > 1 else None
        ponder_loss: torch.Tensor | None = None

        for step_idx, layer_idx in enumerate(self.layer_schedule):
            block = self.blocks[layer_idx]
            if streams is not None:
                x = self.hyper_conns[step_idx].read_in(streams)
            elif layer_history is not None:
                if self.use_content_attn_resid:
                    x = self.content_attn_resids[step_idx](layer_history)
                elif self.use_block_attn_resid:
                    x = self.block_attn_resids[step_idx](block_summaries)
                elif self.use_attn_resid:
                    weights = F.softmax(self.attn_resid_weights[step_idx], dim=0)
                    x = sum(w * h for w, h in zip(weights, layer_history))
            if self.use_unet_skip and step_idx >= n_steps - half_steps:
                skip_idx = n_steps - 1 - step_idx
                x = self.unet_skip_gates[skip_idx](x, encoder_skips[skip_idx])
            cache = None if kv_caches is None else kv_caches[step_idx]
            x_out, new_cache, v_out = block(
                x,
                rope_cos,
                rope_sin,
                cache,
                v_first if self.use_value_residual else None,
                value_emb,
                doc_ids,
            )
            if streams is not None:
                streams = self.hyper_conns[step_idx].write_out(streams, x_out - x)
                x = self.hyper_conns[step_idx].read_in(streams)
            else:
                x = x_out
            if self.engram_memory is not None and step_idx == 0:
                engram_in = compound_state.get("engram") if compound_state is not None else None
                x, new_engram = self.engram_memory(
                    token_ids, x, state=engram_in, doc_ids=doc_ids, return_state=True
                )
                if compound_state is not None:
                    compound_state["engram"] = new_engram
            if self.use_unet_skip and step_idx < half_steps:
                encoder_skips.append(x)
            if (
                self.moe_aux_weight > 0
                and self.training
                and isinstance(block.feed_forward, MoELayer)
                and block.feed_forward.aux_loss is not None
            ):
                collected_aux_losses.append(block.feed_forward.aux_loss)
            if layer_history is not None:
                layer_history.append(x)
                if self.use_block_attn_resid and (step_idx + 1) % self.attn_resid_block_size == 0:
                    start_b = max(0, len(layer_history) - self.attn_resid_block_size)
                    block_summaries.append(sum(layer_history[start_b:]) / (len(layer_history) - start_b))
            if self.use_value_residual and v_first is None and v_out is not None:
                v_first = v_out
            if kv_caches is not None:
                kv_caches[step_idx] = new_cache

        if self.use_adaptive_recur and kv_caches is None:
            # Causal tokenwise adaptive halting over the final transformer block.
            halt_acc = x.new_zeros((x.size(0), x.size(1), 1))
            y_acc = torch.zeros_like(x)
            ponder_sum = x.new_zeros(())
            cur_x = x
            core_blk = self.blocks[-1]
            for r_step in range(self.max_recur_steps):
                p = self.adaptive_gate(cur_x)
                is_last = r_step == self.max_recur_steps - 1
                weight = (1.0 - halt_acc) if is_last else torch.minimum(p, 1.0 - halt_acc)
                cur_x, _, _ = core_blk(cur_x, rope_cos, rope_sin, None, None, value_emb, doc_ids)
                y_acc = y_acc + weight * cur_x
                halt_acc = halt_acc + weight
                ponder_sum = ponder_sum + (1.0 - halt_acc).mean()
            x = y_acc
            ponder_loss = 0.01 * ponder_sum

        hidden = self.final_norm(x)
        head_in = self.lm_head_proj(hidden) if self.lm_head_proj is not None else hidden
        logits = self.language_model_head(head_in)
        if self.logit_softcap > 0:
            logits = self.logit_softcap * torch.tanh(logits / self.logit_softcap)

        loss = None
        if targets is not None:
            flat_targets = targets.reshape(-1)
            valid_count = (flat_targets != -100).sum()
            if valid_count == 0:
                loss = logits.sum() * 0.0
            else:
                loss = F.cross_entropy(
                    logits.reshape(-1, logits.size(-1)), flat_targets, ignore_index=-100
                )
            if self.use_mtp and self.training and hidden.size(1) > 1:
                mtp_logits = self.mtp_head(hidden[:, :-1, :])
                mtp_targets = targets[:, 1:]
                if doc_ids is not None and doc_ids.size(1) == targets.size(1):
                    # Mask MTP targets that cross document boundaries.
                    cross_doc = doc_ids[:, 1:] != doc_ids[:, :-1]
                    mtp_targets = mtp_targets.masked_fill(cross_doc, -100)
                flat_mtp = mtp_targets.reshape(-1)
                if (flat_mtp != -100).any():
                    mtp_loss = F.cross_entropy(
                        mtp_logits.reshape(-1, mtp_logits.size(-1)),
                        flat_mtp,
                        ignore_index=-100,
                    )
                    loss = loss + self.mtp_weight * mtp_loss
            if collected_aux_losses:
                loss = loss + self.moe_aux_weight * (
                    sum(collected_aux_losses) / len(collected_aux_losses)
                )
            if ponder_loss is not None and self.training:
                loss = loss + ponder_loss
        return logits, loss

    @torch.no_grad()
    def generate(
        self,
        token_ids: torch.Tensor,
        max_new_tokens: int,
        temperature: float = 0.8,
        top_k: int | None = 40,
    ) -> torch.Tensor:
        if temperature <= 0:
            raise ValueError("temperature must be greater than zero")

        context = token_ids[:, -self.block_size :]
        kv_caches: list = [None] * len(self.layer_schedule)
        compound_state: dict = {}
        logits, _ = self(
            context, kv_caches=kv_caches, pos_offset=0, compound_state=compound_state
        )
        pos_offset = context.size(1)

        for _ in range(max_new_tokens):
            next_logits = logits[:, -1, :] / temperature
            if top_k is not None:
                k = min(top_k, next_logits.size(-1))
                threshold = torch.topk(next_logits, k).values[:, [-1]]
                next_logits = next_logits.masked_fill(next_logits < threshold, float("-inf"))
            probabilities = F.softmax(next_logits, dim=-1)
            next_token = torch.multinomial(probabilities, num_samples=1)
            token_ids = torch.cat((token_ids, next_token), dim=1)

            if pos_offset >= self.block_size:
                context = token_ids[:, -self.block_size :]
                kv_caches = [None] * len(self.layer_schedule)
                compound_state = {}
                logits, _ = self(
                    context, kv_caches=kv_caches, pos_offset=0, compound_state=compound_state
                )
                pos_offset = context.size(1)
            else:
                logits, _ = self(
                    next_token,
                    kv_caches=kv_caches,
                    pos_offset=pos_offset,
                    compound_state=compound_state,
                )
                pos_offset += 1
        return token_ids

