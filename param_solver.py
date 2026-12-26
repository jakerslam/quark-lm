"""Analytical architecture-aware parameter and FLOP budget solver."""

import argparse
from typing import Any

from config import validate_config


TIERS = {
    "nano": 500_000,
    "micro": 5_000_000,
    "mini": 40_000_000,
    "small": 125_000_000,
    "base": 400_000_000,
}


def _swiglu_hidden_dim(n_embd: int, mult: float | None = None) -> int:
    raw = int((8 * n_embd / 3) if mult is None else (mult * n_embd))
    return ((raw + 63) // 64) * 64


def _relu2_hidden_dim(n_embd: int, mult: float | None = None) -> int:
    raw = int((4 * n_embd) if mult is None else (mult * n_embd))
    return ((raw + 63) // 64) * 64


def estimate_params(cfg: dict[str, Any]) -> dict[str, int]:
    """Analytically compute exact parameter counts without allocating weights."""
    c = validate_config(cfg)
    V = c["vocab_size"]
    C = c["n_embd"]
    H = c["n_head"]
    Hkv = c["n_kv_head"]
    L = c["n_layer"]
    head_dim = C // H
    v_dim = c["v_head_dim"] or head_dim
    schedule = c["layer_schedule"] or (list(range(L)) * c["n_recur"])
    n_steps = len(schedule)

    # Token embeddings + optional factorization + optional untied head
    if c["emb_rank"] is not None:
        R = c["emb_rank"]
        emb_params = V * R + R * C
        head_params = R * C + (V * R if c["untied_lm_head"] else 0)
    else:
        emb_params = V * C
        head_params = (V * C) if c["untied_lm_head"] else 0

    val_emb_params = (V * Hkv * v_dim) if c["use_value_emb"] else 0
    mtp_params = (V * C) if c["use_mtp"] else 0

    ngram_params = 0
    if c["use_ngram_emb"]:
        nr = c["ngram_rank"] or C
        ngram_params = 4 * c["ngram_buckets"] * nr + (nr * C if nr != C else 0) + (C + 1)
    smear_params = (C * C + C) if c["use_smear_gate"] else 0

    engram_params = 0
    if c["use_engram"]:
        ed = c["engram_dim"]
        engram_params = 2 * c["engram_slots"] * ed + 2 * ed * C + 2 * C

    attn_total = 0
    ffn_total = 0
    active_ffn_total = 0
    norm_total = C  # final_norm
    mixer_types = c["mixer_types"] or ["attn"] * L
    ffn_dims = c["ffn_dims"]

    for i in range(L):
        norm_total += 2 * C
        if c["use_post_norm"]:
            norm_total += 2 * C
        if c["use_resid_scale"]:
            norm_total += 2
        if mixer_types[i] == "deltanet":
            # q,k,v,out projections + alpha,beta gates + out_norm
            attn_total += 4 * C * C + 2 * (C * H + H) + head_dim
        else:
            q_dim = H * head_dim
            kv_dim = Hkv * head_dim
            vv_dim = Hkv * v_dim
            v_out_dim = H * v_dim
            attn_total += C * q_dim + C * kv_dim + C * vv_dim + v_out_dim * C
            if c["use_qk_norm"]:
                attn_total += 2 * head_dim
            if c["use_qk_gain"]:
                attn_total += H + Hkv
            if c["use_value_residual"]:
                attn_total += Hkv
            if c["use_diff_attn"]:
                attn_total += H + head_dim
            if c["use_gated_attn"]:
                attn_total += C * v_out_dim

        # FFN
        if c["shared_ffn"] and i > 0:
            continue
        if ffn_dims is not None:
            hd = ffn_dims[i]
        elif c["ffn_act"] == "swiglu":
            hd = _swiglu_hidden_dim(C, c["ffn_mult"])
        else:
            hd = _relu2_hidden_dim(C, c["ffn_mult"])
        per_expert = (3 * C * hd) if c["ffn_act"] == "swiglu" else (2 * C * hd)
        if c["n_experts"] > 1:
            n_exp = c["n_experts"]
            n_sh = c["n_shared_experts"]
            ffn_i = C * n_exp + (n_exp + n_sh) * per_expert
            active_i = C * n_exp + (min(c["top_k_experts"], n_exp) + n_sh) * per_expert
        else:
            ffn_i = per_expert
            active_i = per_expert
        ffn_total += ffn_i
        active_ffn_total += active_i

    resid_extra = 0
    if c["use_attn_resid"]:
        resid_extra += sum(s + 1 for s in range(n_steps))
    if c["use_content_attn_resid"]:
        resid_extra += n_steps * 2 * C
    if c["use_unet_skip"]:
        resid_extra += (n_steps // 2) * C
    if c["n_streams"] > 1:
        S = c["n_streams"]
        resid_extra += n_steps * (S * S + 2 * S)
    if c["use_adaptive_recur"]:
        resid_extra += C + 1

    total = (
        emb_params
        + head_params
        + val_emb_params
        + mtp_params
        + ngram_params
        + smear_params
        + engram_params
        + attn_total
        + ffn_total
        + norm_total
        + resid_extra
    )
    active_per_token = total - (ffn_total - active_ffn_total)
    # Recurrence-aware active compute FLOPs per token (6 * active_block_flops * effective_depth + head + attn)
    non_block_params = emb_params + head_params + val_emb_params + mtp_params + ngram_params + engram_params
    block_active_params = max(0, active_per_token - non_block_params)
    depth_ratio = n_steps / max(1, L)
    # Approximate 6 * active_block_params * depth_ratio + 6 * head_output + 12 * H * head_dim * seq_len + memory projections
    mem_proj_flops = 6 * ((2 * c["engram_dim"] * C if c["use_engram"] else 0) + ((c["ngram_rank"] or C) * C if c["use_ngram_emb"] else 0))
    attn_seq_flops = 12 * n_steps * C * c["block_size"]
    flops_per_token_train = int(
        6 * (block_active_params * depth_ratio + head_params + emb_params)
        + mem_proj_flops
        + attn_seq_flops
    )
    return {
        "total": total,
        "active_per_token": active_per_token,
        "embedding": emb_params + head_params + val_emb_params,
        "memory": ngram_params + engram_params,
        "attention": attn_total,
        "ffn": ffn_total,
        "unique_layers": L,
        "effective_depth": n_steps,
        "flops_per_token_train": flops_per_token_train,
        "serialized_mb_fp32": round(total * 4 / (1024 * 1024), 2),
        "serialized_mb_int4": round(total * 0.5 / (1024 * 1024), 2),
    }


def solve_config(
    target_params: int,
    vocab_size: int = 4096,
    n_layer: int = 6,
    head_dim: int = 32,
    kv_ratio: int = 2,
    block_size: int = 512,
    **overrides: Any,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Find a hardware-aligned config closest to target_params using analytical counting."""
    best_cfg: dict[str, Any] = {}
    best_info: dict[str, int] = {}
    best_err = float("inf")
    step = max(head_dim, 32)
    for n_embd in range(step, 2049, step):
        n_head = max(1, n_embd // head_dim)
        n_kv_head = max(1, n_head // kv_ratio)
        while n_head % n_kv_head != 0:
            n_kv_head -= 1
        cfg = {
            "vocab_size": vocab_size,
            "block_size": block_size,
            "n_embd": n_embd,
            "n_head": n_head,
            "n_kv_head": n_kv_head,
            "n_layer": n_layer,
            **overrides,
        }
        info = estimate_params(cfg)
        err = abs(info["total"] - target_params)
        if err < best_err:
            best_err = err
            best_cfg = cfg
            best_info = info
        if info["total"] > target_params * 1.5:
            break
    return best_cfg, best_info


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tier", choices=tuple(TIERS), default=None)
    parser.add_argument("--target-params", type=int, default=5_000_000)
    parser.add_argument("--vocab-size", type=int, default=4096)
    parser.add_argument("--n-layer", type=int, default=6)
    parser.add_argument("--head-dim", type=int, default=32)
    parser.add_argument("--emb-rank", type=int, default=None)
    args = parser.parse_args()

    target = TIERS[args.tier] if args.tier else args.target_params
    extra = {"emb_rank": args.emb_rank} if args.emb_rank else {}
    cfg, info = solve_config(
        target, vocab_size=args.vocab_size, n_layer=args.n_layer, head_dim=args.head_dim, **extra
    )
    print(f"Target params: {target:,}")
    print(f"Matched config: {cfg}")
    print(
        f"Analytical total: {info['total']:,} | active: {info['active_per_token']:,} | "
        f"emb: {info['embedding']:,} | attn: {info['attention']:,} | ffn: {info['ffn']:,} | "
        f"fp32: {info['serialized_mb_fp32']}MB | int4: {info['serialized_mb_int4']}MB"
    )


if __name__ == "__main__":
    main()
