"""Validated configuration schema, JSON/YAML loader, and fingerprints for quark-lm."""

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from profiles import QUARK_PROFILES, build_profile_config


@dataclass
class QuarkConfig:
    vocab_size: int = 4096
    block_size: int = 512
    n_embd: int = 256
    n_head: int = 8
    n_kv_head: int | None = None
    n_layer: int = 6
    n_recur: int = 1
    dropout: float = 0.1
    use_qk_norm: bool = True
    n_experts: int = 1
    top_k_experts: int = 2
    moe_aux_weight: float = 0.01
    n_shared_experts: int = 0
    ffn_act: str = "swiglu"
    ffn_mult: float | None = None
    ffn_dims: list[int] | None = None
    shared_ffn: bool = False
    nested_width_ratio: float = 1.0
    use_mtp: bool = False
    mtp_weight: float = 0.3
    use_value_residual: bool = False
    use_post_norm: bool = False
    logit_softcap: float = 0.0
    use_diff_attn: bool = False
    use_gated_attn: bool = False
    use_resid_scale: bool = False
    use_value_emb: bool = False
    emb_rank: int | None = None
    untied_lm_head: bool = False
    v_head_dim: int | None = None
    window_size: int | None = None
    window_sizes: list[int | None] | None = None
    nope_every: int = 0
    use_attn_resid: bool = False
    use_content_attn_resid: bool = False
    use_block_attn_resid: bool = False
    attn_resid_block_size: int = 2
    use_unet_skip: bool = False
    use_ngram_emb: bool = False
    ngram_buckets: int = 4099
    ngram_rank: int | None = None
    use_engram: bool = False
    engram_slots: int = 8191
    engram_dim: int = 64
    layer_schedule: list[int] | None = None
    mixer_types: list[str] | None = None
    n_streams: int = 1
    hc_mode: str = "mhc"
    use_adaptive_recur: bool = False
    max_recur_steps: int = 4
    reset_doc_positions: bool = False
    use_smear_gate: bool = False
    use_xsa: bool = False
    use_qk_gain: bool = False
    rope_frac: float = 1.0
    use_parallel_resid: bool = False
    init_mode: str = "normal"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_config(cfg: dict[str, Any]) -> dict[str, Any]:
    """Validate architecture constraints and migrate legacy fields safely."""
    merged = {**QuarkConfig().to_dict(), **cfg}
    if merged["n_kv_head"] is None:
        merged["n_kv_head"] = merged["n_head"]
    if merged["n_embd"] % merged["n_head"] != 0:
        raise ValueError(f"n_embd ({merged['n_embd']}) must be divisible by n_head ({merged['n_head']})")
    if merged["n_head"] % merged["n_kv_head"] != 0:
        raise ValueError(f"n_head ({merged['n_head']}) must be divisible by n_kv_head ({merged['n_kv_head']})")
    if merged["ffn_act"] not in ("swiglu", "relu2"):
        raise ValueError(f"unsupported ffn_act: {merged['ffn_act']}")
    if not (0.0 < merged["nested_width_ratio"] <= 1.0):
        raise ValueError("nested_width_ratio must be in (0, 1]")
    if merged["n_streams"] < 1:
        raise ValueError("n_streams must be >= 1")
    if merged["hc_mode"] not in ("unconstrained", "static", "mhc"):
        raise ValueError(f"unsupported hc_mode: {merged['hc_mode']}")
    if merged["use_diff_attn"] and (merged["n_embd"] // merged["n_head"]) % 4 != 0:
        raise ValueError("head_size must be divisible by 4 when use_diff_attn=True")
    if merged["ffn_dims"] is not None and len(merged["ffn_dims"]) != merged["n_layer"]:
        raise ValueError("ffn_dims length must equal n_layer")
    if merged["window_sizes"] is not None and len(merged["window_sizes"]) != merged["n_layer"]:
        raise ValueError("window_sizes length must equal n_layer")
    if merged["mixer_types"] is not None and len(merged["mixer_types"]) != merged["n_layer"]:
        raise ValueError("mixer_types length must equal n_layer")
    return merged


def migrate_checkpoint_config(ckpt_cfg: dict[str, Any]) -> dict[str, Any]:
    """Migrate older checkpoint model_config dicts forward without breaking defaults."""
    base = QuarkConfig(
        vocab_size=ckpt_cfg["vocab_size"],
        block_size=ckpt_cfg["block_size"],
        n_embd=ckpt_cfg["n_embd"],
        n_head=ckpt_cfg["n_head"],
        n_kv_head=ckpt_cfg.get("n_kv_head", ckpt_cfg["n_head"]),
        n_layer=ckpt_cfg["n_layer"],
    ).to_dict()
    base.update(ckpt_cfg)
    return base


def architecture_fingerprint(cfg: dict[str, Any]) -> str:
    canonical = json.dumps(validate_config(cfg), sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def load_config_file(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".yaml", ".yml"):
        try:
            import yaml
        except ImportError as exc:
            raise SystemExit("Install PyYAML to load .yaml configs, or use .json") from exc
        raw = yaml.safe_load(text)
    else:
        raw = json.loads(text)
    if "profile" in raw:
        profile = raw.pop("profile")
        base = build_profile_config(profile)
        base.update(raw)
        raw = base
    return validate_config(raw)
