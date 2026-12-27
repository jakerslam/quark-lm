"""Versioned Quark-LM architecture profiles for controlled experiments.

Each profile returns a clean `model_config` dict compatible with
`GPTLanguageModel(**cfg)` so architectures can be compared systematically
without juggling dozens of ad-hoc boolean flags.
"""

from typing import Any


QUARK_PROFILES: dict[str, dict[str, Any]] = {
    "reference": {
        "description": "Conventional dense transformer control (GQA + QK-Norm + RoPE + SwiGLU).",
        "overrides": {},
    },
    "efficient": {
        "description": "Validated efficiency stack: Gated Attention + Value Embeddings + Residual Scaling.",
        "overrides": {
            "use_gated_attn": True,
            "use_value_emb": True,
            "use_resid_scale": True,
        },
    },
    "deep": {
        "description": "Depth-optimized configuration with factorized embeddings and narrower width.",
        "overrides": {
            "use_gated_attn": True,
            "use_resid_scale": True,
        },
    },
    "multistream": {
        "description": "Manifold-Constrained Hyper-Connections (4 residual streams via Sinkhorn-Knopp).",
        "overrides": {
            "use_gated_attn": True,
            "n_streams": 4,
            "hc_mode": "mhc",
        },
    },
    "recurrent": {
        "description": "Unique input/output layers with a shared recurrent middle core.",
        "overrides": {
            "use_gated_attn": True,
            "use_resid_scale": True,
        },
    },
    "memory": {
        "description": "Dense core paired with low-rank hashed N-gram embeddings and Engram conditional memory.",
        "overrides": {
            "use_ngram_emb": True,
            "use_engram": True,
            "ngram_buckets": 2053,
            "engram_slots": 4099,
            "engram_dim": 64,
        },
    },
    "efficient_memory": {
        "description": "Combined MPS tournament winners: Gated Attn + Value Emb + Resid Scale + Hashed N-gram + Engram.",
        "overrides": {
            "use_gated_attn": True,
            "use_value_emb": True,
            "use_resid_scale": True,
            "use_ngram_emb": True,
            "use_engram": True,
            "ngram_buckets": 2053,
            "engram_slots": 4099,
            "engram_dim": 64,
        },
    },
    "v5": {
        "description": "Campaign VI Pareto-optimal V5 winner: Parallel Residual + XSA + Hashed N-gram + Engram (6.58M unique params).",
        "overrides": {
            "use_parallel_resid": True,
            "use_xsa": True,
            "use_ngram_emb": True,
            "use_engram": True,
            "ngram_buckets": 2053,
            "engram_slots": 4099,
            "engram_dim": 64,
        },
    },
    "golf": {
        "description": "Parameter Golf candidate: SmearGate + XSA + Gated Attn + QK-Gain + Partial RoPE + BigramHash + Engram.",
        "overrides": {
            "use_smear_gate": True,
            "use_xsa": True,
            "use_gated_attn": True,
            "use_qk_gain": True,
            "use_resid_scale": True,
            "rope_frac": 0.5,
            "use_ngram_emb": True,
            "use_engram": True,
            "ngram_buckets": 2053,
            "engram_slots": 4099,
            "engram_dim": 64,
        },
    },
    "hybrid": {
        "description": "Alternating Gated DeltaNet recurrent mixers and conventional GQA attention.",
        "overrides": {
            "use_gated_attn": True,
            "use_resid_scale": True,
        },
    },
    "experimental": {
        "description": "Sandbox combining Content Attention Residuals, U-Net skips, Value Embeddings, and softcap.",
        "overrides": {
            "use_gated_attn": True,
            "use_value_emb": True,
            "use_resid_scale": True,
            "use_content_attn_resid": True,
            "use_unet_skip": True,
            "logit_softcap": 30.0,
        },
    },
}


def build_profile_config(
    profile: str,
    vocab_size: int = 4096,
    block_size: int = 512,
    n_embd: int = 256,
    n_head: int = 8,
    n_kv_head: int = 4,
    n_layer: int = 6,
    dropout: float = 0.1,
) -> dict[str, Any]:
    if profile not in QUARK_PROFILES:
        raise ValueError(f"unknown profile {profile!r}; choose from {sorted(QUARK_PROFILES)}")
    cfg: dict[str, Any] = {
        "vocab_size": vocab_size,
        "block_size": block_size,
        "n_embd": n_embd,
        "n_head": n_head,
        "n_kv_head": n_kv_head,
        "n_layer": n_layer,
        "dropout": dropout,
        **QUARK_PROFILES[profile]["overrides"],
    }
    if profile == "recurrent" and n_layer >= 4:
        # Input layer 0 -> repeat middle layers twice -> output layer (n_layer - 1).
        mid = list(range(1, n_layer - 1))
        cfg["layer_schedule"] = [0, *mid, *mid, n_layer - 1]
    if profile == "hybrid":
        cfg["mixer_types"] = ["deltanet" if i % 2 == 0 else "attn" for i in range(n_layer)]
    if profile in ("memory", "efficient_memory", "golf"):
        cfg["ngram_rank"] = max(32, n_embd // 4)
    if profile == "deep":
        cfg["emb_rank"] = max(32, n_embd // 4)
        cfg["n_layer"] = max(n_layer, 8)
    return cfg


def count_module_params(model) -> dict[str, int]:
    """Separate dense computational params from conditional memory/compound params."""
    total = sum(p.numel() for p in model.parameters())
    emb = model.token_embedding.weight.numel()
    ngram = sum(p.numel() for p in model.ngram_embedding.parameters()) if getattr(model, "ngram_embedding", None) is not None else 0
    engram = sum(p.numel() for p in model.engram_memory.parameters()) if getattr(model, "engram_memory", None) is not None else 0
    memory = ngram + engram
    return {
        "total": total,
        "dense_compute": total - memory,
        "embedding": emb,
        "ngram_memory": ngram,
        "engram_memory": engram,
        "unique_layers": len(model.blocks),
        "effective_depth": len(getattr(model, "layer_schedule", model.blocks)),
    }


def build_memory_ablation_suite(
    vocab_size: int = 4096,
    block_size: int = 512,
    dropout: float = 0.0,
) -> dict[str, dict[str, Any]]:
    """Build the 7 ~6.58M parameter-matched variants (A..G) to isolate memory gains."""
    base = dict(vocab_size=vocab_size, block_size=block_size, n_embd=256, n_head=8, n_kv_head=4, n_layer=6, dropout=dropout)
    return {
        "A_reference_wide": {**base, "ffn_mult": 3.75},
        "B_ref_ngram": {**base, "use_ngram_emb": True, "ngram_buckets": 4099, "ngram_rank": 64},
        "C_ref_engram": {**base, "use_engram": True, "engram_slots": 8191, "engram_dim": 64},
        "D_ref_memory": {
            **base,
            "use_ngram_emb": True,
            "ngram_buckets": 2053,
            "ngram_rank": 64,
            "use_engram": True,
            "engram_slots": 4099,
            "engram_dim": 64,
        },
        "E_larger_dense": {**base, "n_layer": 8, "ffn_mult": 2.4},
        "F_memory_recurrent": {
            **base,
            "use_ngram_emb": True,
            "ngram_buckets": 2053,
            "ngram_rank": 64,
            "use_engram": True,
            "engram_slots": 4099,
            "engram_dim": 64,
            "layer_schedule": [0, 1, 2, 3, 2, 3, 4, 5],
        },
        "G_factorized_memory": {
            **base,
            "emb_rank": 64,
            "use_ngram_emb": True,
            "ngram_buckets": 2053,
            "ngram_rank": 64,
            "use_engram": True,
            "engram_slots": 10243,
            "engram_dim": 64,
        },
    }
