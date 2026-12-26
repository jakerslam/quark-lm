"""Train a tiny decoder-only language model from random initialization."""

import argparse
import hashlib
import json
import math
import time
from pathlib import Path

import torch

from config import architecture_fingerprint, load_config_file, migrate_checkpoint_config, validate_config
from ema import ExponentialMovingAverage, StochasticWeightAveraging
from model import GPTLanguageModel
from muon import configure_muon_optimizer, set_muon_momentum
from profiles import QUARK_PROFILES, build_profile_config
from tokenizer import BPETokenizer, load_tokenizer


PROJECT_DIR = Path(__file__).resolve().parent


def choose_device(requested: str) -> torch.device:
    if requested != "auto":
        return torch.device(requested)
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def get_batch(
    data: torch.Tensor, batch_size: int, block_size: int, device: torch.device
) -> tuple[torch.Tensor, torch.Tensor]:
    starts = torch.randint(len(data) - block_size, (batch_size,))
    x = torch.stack([data[start : start + block_size] for start in starts.tolist()])
    y = torch.stack([data[start + 1 : start + block_size + 1] for start in starts.tolist()])
    return x.to(device), y.to(device)


def pack_documents(
    doc_tokens: list[list[int]], block_size: int
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Pack variable-length documents into fixed blocks with explicit doc_ids and boundary masking."""
    x_rows, y_rows, doc_rows = [], [], []
    cur_tok: list[int] = []
    cur_doc: list[int] = []
    for doc_idx, toks in enumerate(doc_tokens):
        if len(toks) < 2:
            continue
        for pos, tok in enumerate(toks):
            cur_tok.append(tok)
            cur_doc.append(doc_idx)
            if len(cur_tok) == block_size + 1:
                x = cur_tok[:-1]
                y = cur_tok[1:]
                d_x = cur_doc[:-1]
                d_y = cur_doc[1:]
                y_masked = [
                    tgt if dx == dy else -100 for tgt, dx, dy in zip(y, d_x, d_y)
                ]
                x_rows.append(x)
                y_rows.append(y_masked)
                doc_rows.append(d_x)
                cur_tok = [cur_tok[-1]]
                cur_doc = [cur_doc[-1]]
    if not x_rows:
        raise ValueError("Not enough tokens to build even one packed document block.")
    return (
        torch.tensor(x_rows, dtype=torch.long),
        torch.tensor(y_rows, dtype=torch.long),
        torch.tensor(doc_rows, dtype=torch.long),
    )


@torch.no_grad()
def estimate_loss(
    model: GPTLanguageModel,
    train_data: torch.Tensor,
    val_data: torch.Tensor,
    batch_size: int,
    block_size: int,
    eval_iters: int,
    device: torch.device,
    deterministic_val: bool = False,
    full_val: bool = False,
) -> dict[str, float]:
    model.eval()
    results = {}
    # Training estimate (fixed deterministic seed if deterministic_val)
    train_losses = []
    for i in range(eval_iters):
        x, y = get_batch(train_data, batch_size, block_size, device)
        _, loss = model(x, y)
        train_losses.append(loss.item())
    results["train"] = sum(train_losses) / len(train_losses)

    # Validation estimate: random, deterministic strided, or full held-out token-weighted
    if full_val or deterministic_val:
        max_start = max(1, len(val_data) - block_size)
        if full_val:
            starts = list(range(0, max_start, block_size))
        else:
            n_blocks = min(eval_iters * batch_size, max(1, max_start // block_size))
            stride = max(1, max_start // n_blocks)
            starts = list(range(0, min(max_start, n_blocks * stride), stride))
        total_nll = 0.0
        total_toks = 0
        for s in starts:
            x = val_data[s : s + block_size].unsqueeze(0).to(device)
            y = val_data[s + 1 : s + block_size + 1].unsqueeze(0).to(device)
            _, loss = model(x, y)
            total_nll += loss.item() * y.numel()
            total_toks += y.numel()
        results["val"] = total_nll / max(1, total_toks)
        results["val_tokens_eval"] = total_toks
    else:
        val_losses = []
        for _ in range(eval_iters):
            x, y = get_batch(val_data, batch_size, block_size, device)
            _, loss = model(x, y)
            val_losses.append(loss.item())
        results["val"] = sum(val_losses) / len(val_losses)
        results["val_tokens_eval"] = eval_iters * batch_size * block_size
    model.train()
    return results


def configure_optimizer(
    model: GPTLanguageModel, lr: float, weight_decay: float
) -> torch.optim.AdamW:
    decay_params = [p for p in model.parameters() if p.requires_grad and p.ndim >= 2]
    nodecay_params = [p for p in model.parameters() if p.requires_grad and p.ndim < 2]
    param_groups = [
        {"params": decay_params, "weight_decay": weight_decay},
        {"params": nodecay_params, "weight_decay": 0.0},
    ]
    return torch.optim.AdamW(param_groups, lr=lr, betas=(0.9, 0.95))


def get_lr(
    step: int,
    total_steps: int,
    max_lr: float,
    warmup_steps: int,
    schedule: str = "cosine",
) -> float:
    min_lr = max_lr * 0.1
    if warmup_steps > 0 and step <= warmup_steps:
        return max_lr * step / warmup_steps
    if total_steps <= warmup_steps:
        return max_lr
    progress = min(1.0, max(0.0, (step - warmup_steps) / max(1, total_steps - warmup_steps)))
    if schedule == "linear_warmdown":
        return min_lr + (max_lr - min_lr) * (1.0 - progress)
    if schedule == "wsd":
        # Hold peak LR for first 80% of post-warmup steps, then linear decay over final 20%.
        if progress < 0.8:
            return max_lr
        decay_p = (progress - 0.8) / 0.2
        return min_lr + (max_lr - min_lr) * (1.0 - decay_p)
    cosine = 0.5 * (1.0 + math.cos(math.pi * progress))
    return min_lr + (max_lr - min_lr) * cosine


def cache_key(paths: list[Path], tokenizer: BPETokenizer) -> str:
    h = hashlib.sha256()
    for p in paths:
        stat = p.stat()
        h.update(f"{p.resolve()}:{stat.st_size}:{stat.st_mtime_ns}\n".encode("utf-8"))
    tok_payload = json.dumps(tokenizer.to_dict(), sort_keys=True, ensure_ascii=False)
    h.update(tok_payload.encode("utf-8"))
    return h.hexdigest()[:16]


def encode_with_cache(
    paths: list[Path], text: str, tokenizer: BPETokenizer, cache_dir: Path
) -> torch.Tensor:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / f"tokens-{cache_key(paths, tokenizer)}.pt"
    if cache_path.exists():
        print(f"Loaded cached tokens from {cache_path}")
        return torch.load(cache_path, map_location="cpu", weights_only=True)
    tokens = torch.tensor(tokenizer.encode(text), dtype=torch.long)
    torch.save(tokens, cache_path)
    print(f"Cached {len(tokens):,} tokens to {cache_path}")
    return tokens


def save_checkpoint(
    path: Path,
    model: GPTLanguageModel,
    model_config: dict,
    tokenizer: BPETokenizer,
    step: int,
    val_loss: float,
    optimizer: torch.optim.Optimizer | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    state = {key: value.detach().cpu() for key, value in model.state_dict().items()}
    payload = {
        "model_config": model_config,
        "model_state": state,
        "tokenizer": tokenizer.to_dict(),
        "step": step,
        "val_loss": val_loss,
    }
    if optimizer is not None:
        payload["optimizer_state"] = optimizer.state_dict()
    torch.save(payload, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, action="append", help="training text; repeat for multiple files")
    parser.add_argument("--val-data", type=Path, default=PROJECT_DIR / "data/wikitext/wiki.valid.raw")
    parser.add_argument("--output", type=Path, default=PROJECT_DIR / "artifacts/mixed-pretrain.pt")
    parser.add_argument("--resume", type=Path, default=None, help="checkpoint to resume pretraining from")
    parser.add_argument("--steps", type=int, default=3000)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--block-size", type=int, default=1024)
    parser.add_argument("--n-embd", type=int, default=192)
    parser.add_argument("--n-head", type=int, default=6)
    parser.add_argument("--n-kv-head", type=int, default=None, help="KV heads for GQA (defaults to --n-head)")
    parser.add_argument("--n-layer", type=int, default=4)
    parser.add_argument("--n-recur", type=int, default=1, help="repeat the layer stack N times (weight sharing)")
    parser.add_argument("--n-experts", type=int, default=1, help="number of SwiGLU experts per layer (>1 enables MoE)")
    parser.add_argument("--top-k-experts", type=int, default=2, help="active experts per token for MoE")
    parser.add_argument("--use-mtp", action="store_true", help="enable Multi-Token Prediction auxiliary head")
    parser.add_argument("--use-value-residual", action="store_true", help="mix layer 0 values into deeper layers")
    parser.add_argument("--n-shared-experts", type=int, default=0, help="always-active shared experts for MoE")
    parser.add_argument("--ffn-act", choices=("swiglu", "relu2"), default="swiglu", help="FFN activation")
    parser.add_argument("--use-post-norm", action="store_true", help="apply RMSNorm before residual add (sandwich norm)")
    parser.add_argument("--logit-softcap", type=float, default=0.0, help="Gemma-2 style soft-cap for final logits (0 disables)")
    parser.add_argument("--use-diff-attn", action="store_true", help="enable Differential Attention")
    parser.add_argument("--use-gated-attn", action="store_true", help="enable Qwen-style Gated Attention")
    parser.add_argument("--use-resid-scale", action="store_true", help="enable learnable per-layer residual scaling")
    parser.add_argument("--use-value-emb", action="store_true", help="inject learned value embeddings into attention")
    parser.add_argument("--window-size", type=int, default=None, help="sliding-window attention span (None = full causal)")
    parser.add_argument("--nope-every", type=int, default=0, help="skip RoPE on every K-th layer (0 = all RoPE)")
    parser.add_argument("--use-attn-resid", action="store_true", help="enable static learnable Attention Residuals")
    parser.add_argument("--use-ngram-emb", action="store_true", help="enable causal hashed n-gram embeddings")
    parser.add_argument("--use-engram", action="store_true", help="enable Engram-inspired conditional memory")
    parser.add_argument("--use-content-attn-resid", action="store_true", help="enable content-dependent Attention Residuals")
    parser.add_argument("--use-unet-skip", action="store_true", help="enable symmetric U-Net depth skip gates")
    parser.add_argument("--config", type=Path, default=None, help="JSON/YAML QuarkConfig file")
    parser.add_argument("--profile", choices=tuple(QUARK_PROFILES), default=None, help="versioned Quark architecture profile")
    parser.add_argument("--emb-rank", type=int, default=None, help="factorized embedding rank (None = full n_embd)")
    parser.add_argument("--untied-lm-head", action="store_true", help="untie input embedding and output LM head")
    parser.add_argument("--n-streams", type=int, default=1, help="number of residual streams (mHC when >1)")
    parser.add_argument("--hc-mode", choices=("unconstrained", "static", "mhc"), default="mhc")
    parser.add_argument("--use-block-attn-resid", action="store_true", help="enable Block Attention Residuals")
    parser.add_argument("--use-adaptive-recur", action="store_true", help="enable causal ACT/MoR adaptive recurrence")
    parser.add_argument("--use-smear-gate", action="store_true", help="enable SmearGate causal embedding blending")
    parser.add_argument("--use-xsa", action="store_true", help="enable Exclusive Self Attention")
    parser.add_argument("--use-qk-gain", action="store_true", help="enable per-head learned QK scaling")
    parser.add_argument("--rope-frac", type=float, default=1.0, help="fraction of head dims rotated by RoPE")
    parser.add_argument("--use-parallel-resid", action="store_true", help="enable parallel attention+FFN residuals")
    parser.add_argument("--init-mode", choices=("normal", "orthogonal"), default="normal", help="weight init mode")
    parser.add_argument("--lr-schedule", choices=("cosine", "wsd", "linear_warmdown"), default="cosine")
    parser.add_argument("--ema-decay", type=float, default=0.0, help="EMA shadow weight decay (0 disables)")
    parser.add_argument("--swa-start", type=int, default=0, help="step to begin SWA averaging (0 disables)")
    parser.add_argument("--muon-momentum-warmup", type=int, default=0, help="steps to warm Muon momentum 0.85->0.95")
    parser.add_argument("--embed-lr-scale", type=float, default=1.0)
    parser.add_argument("--head-lr-scale", type=float, default=1.0)
    parser.add_argument("--memory-lr-scale", type=float, default=1.0)
    parser.add_argument("--nested-width-ratio", type=float, default=1.0, help="MatFormer nested FFN width ratio")
    parser.add_argument("--pack-docs", action="store_true", help="pack documents with explicit doc_ids and boundary masking")
    parser.add_argument("--optimizer", choices=("adamw", "muon"), default="adamw", help="optimizer choice")
    parser.add_argument("--muon-weight-decay", type=float, default=0.0, help="decoupled weight decay for Muon params")
    parser.add_argument("--reset-optimizer", action="store_true", help="do not restore optimizer_state on --resume")
    parser.add_argument("--no-byte-fallback", action="store_true", help="disable UTF-8 byte fallback tokens for new BPE tokenizers")
    parser.add_argument("--no-qk-norm", action="store_true", help="disable QK-Norm in attention")
    parser.add_argument("--amp", action="store_true", help="enable bfloat16 mixed precision on cuda/mps")
    parser.add_argument("--vocab-size", type=int, default=4096)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--weight-decay", type=float, default=0.1)
    parser.add_argument("--grad-accum", type=int, default=1, help="micro-batches per optimizer step")
    parser.add_argument("--warmup-steps", type=int, default=200)
    parser.add_argument("--grad-clip", type=float, default=1.0)
    parser.add_argument("--eval-interval", type=int, default=200)
    parser.add_argument("--eval-iters", type=int, default=25)
    parser.add_argument("--deterministic-val", action="store_true", help="evaluate fixed strided validation blocks")
    parser.add_argument("--full-val", action="store_true", help="evaluate full validation corpus (token-weighted)")
    parser.add_argument("--progressive-context", action="store_true", help="grow context length 128->256->512->block_size")
    parser.add_argument("--progressive-recur", action="store_true", help="grow recurrence n_recur progressively 1->N")
    parser.add_argument("--use-caseops", action="store_true", help="enable lossless CaseOps capitalization tokenization")
    parser.add_argument("--device", choices=("auto", "mps", "cuda", "cpu"), default="auto")
    parser.add_argument("--seed", type=int, default=1337)
    args = parser.parse_args()

    data_paths = args.data or [
        PROJECT_DIR / "data/shakespeare_complete.txt",
        PROJECT_DIR / "data/wikitext/wiki.train.raw",
    ]
    missing_paths = [path for path in [*data_paths, args.val_data] if not path.exists()]
    if missing_paths:
        formatted = "\n".join(f"  {path}" for path in missing_paths)
        raise SystemExit(f"Training text not found:\n{formatted}\nRun `python3 download_data.py` first.")

    torch.manual_seed(args.seed)
    device = choose_device(args.device)
    text = "\n\n".join(path.read_text(encoding="utf-8") for path in data_paths)
    validation_text = args.val_data.read_text(encoding="utf-8")

    if args.resume is not None:
        if not args.resume.exists():
            raise SystemExit(f"Checkpoint not found: {args.resume}")
        checkpoint = torch.load(args.resume, map_location="cpu", weights_only=True)
        tokenizer = load_tokenizer(checkpoint["tokenizer"])
        model_config = migrate_checkpoint_config(checkpoint["model_config"])
        model = GPTLanguageModel(**checkpoint["model_config"])
        model.load_state_dict(checkpoint["model_state"])
        model.to(device)
        if args.optimizer == "muon":
            optimizer = configure_muon_optimizer(
                model,
                args.learning_rate,
                args.weight_decay,
                muon_weight_decay=args.muon_weight_decay,
                embed_lr_scale=args.embed_lr_scale,
                head_lr_scale=args.head_lr_scale,
                memory_lr_scale=args.memory_lr_scale,
            )
        else:
            optimizer = configure_optimizer(model, args.learning_rate, args.weight_decay)
        if "optimizer_state" in checkpoint and not args.reset_optimizer:
            try:
                optimizer.load_state_dict(checkpoint["optimizer_state"])
                for group in optimizer.param_groups:
                    scale = group.get("muon_lr_scale", 1.0) if group.get("kind") == "muon" else 1.0
                    group["lr"] = args.learning_rate * scale
            except (ValueError, KeyError) as exc:
                print(f"Warning: skipping incompatible optimizer_state ({exc})")
        start_step = checkpoint.get("step", 0) + 1
        best_val_loss = checkpoint.get("val_loss", math.inf)
        block_size = model_config["block_size"]
    else:
        tokenizer = BPETokenizer.train(
            text, vocab_size=args.vocab_size, byte_fallback=not args.no_byte_fallback, use_caseops=args.use_caseops
        )
        if args.config is not None:
            model_config = load_config_file(args.config)
            model_config["vocab_size"] = tokenizer.vocab_size
        elif args.profile is not None:
            model_config = build_profile_config(
                args.profile,
                vocab_size=tokenizer.vocab_size,
                block_size=args.block_size,
                n_embd=args.n_embd,
                n_head=args.n_head,
                n_kv_head=args.n_kv_head if args.n_kv_head is not None else args.n_head,
                n_layer=args.n_layer,
                dropout=args.dropout,
            )
        else:
            model_config = validate_config(
                {
                    "vocab_size": tokenizer.vocab_size,
                    "block_size": args.block_size,
                    "n_embd": args.n_embd,
                    "n_head": args.n_head,
                    "n_kv_head": args.n_kv_head if args.n_kv_head is not None else args.n_head,
                    "n_layer": args.n_layer,
                    "n_recur": args.n_recur,
                    "use_qk_norm": not args.no_qk_norm,
                    "n_experts": args.n_experts,
                    "top_k_experts": args.top_k_experts,
                    "use_mtp": args.use_mtp,
                    "use_value_residual": args.use_value_residual,
                    "n_shared_experts": args.n_shared_experts,
                    "ffn_act": args.ffn_act,
                    "use_post_norm": args.use_post_norm,
                    "logit_softcap": args.logit_softcap,
                    "use_diff_attn": args.use_diff_attn,
                    "use_gated_attn": args.use_gated_attn,
                    "use_resid_scale": args.use_resid_scale,
                    "use_value_emb": args.use_value_emb,
                    "window_size": args.window_size,
                    "nope_every": args.nope_every,
                    "use_attn_resid": args.use_attn_resid,
                    "use_ngram_emb": args.use_ngram_emb,
                    "use_engram": args.use_engram,
                    "use_content_attn_resid": args.use_content_attn_resid,
                    "use_block_attn_resid": args.use_block_attn_resid,
                    "use_unet_skip": args.use_unet_skip,
                    "emb_rank": args.emb_rank,
                    "untied_lm_head": args.untied_lm_head,
                    "n_streams": args.n_streams,
                    "hc_mode": args.hc_mode,
                    "use_adaptive_recur": args.use_adaptive_recur,
                    "nested_width_ratio": args.nested_width_ratio,
                    "use_smear_gate": args.use_smear_gate,
                    "use_xsa": args.use_xsa,
                    "use_qk_gain": args.use_qk_gain,
                    "rope_frac": args.rope_frac,
                    "use_parallel_resid": args.use_parallel_resid,
                    "init_mode": args.init_mode,
                    "dropout": args.dropout,
                }
            )
        print(f"Architecture fingerprint: {architecture_fingerprint(model_config)}")
        model = GPTLanguageModel(**model_config).to(device)
        if args.optimizer == "muon":
            optimizer = configure_muon_optimizer(
                model,
                args.learning_rate,
                args.weight_decay,
                muon_weight_decay=args.muon_weight_decay,
                embed_lr_scale=args.embed_lr_scale,
                head_lr_scale=args.head_lr_scale,
                memory_lr_scale=args.memory_lr_scale,
            )
        else:
            optimizer = configure_optimizer(model, args.learning_rate, args.weight_decay)
        start_step = 1
        best_val_loss = math.inf
        block_size = args.block_size

    cache_dir = PROJECT_DIR / "data" / ".cache"
    train_data = encode_with_cache(data_paths, text, tokenizer, cache_dir)
    val_data = encode_with_cache([args.val_data], validation_text, tokenizer, cache_dir)
    if min(len(train_data), len(val_data)) <= block_size:
        raise SystemExit("The text file is too short for this block size.")

    end_step = start_step + args.steps - 1
    print(f"Device: {device}")
    print(f"Parameters: {sum(parameter.numel() for parameter in model.parameters()):,}")
    print(f"Training text: {len(text):,} characters, {len(train_data):,} tokens")
    print(f"Validation text: {len(validation_text):,} characters, {len(val_data):,} tokens")
    print(f"BPE vocabulary: {tokenizer.vocab_size}")
    if args.resume is not None:
        print(f"Resuming from {args.resume} at step {start_step - 1:,} (best val loss {best_val_loss:.3f})")
    print(f"Training for {args.steps:,} steps ({start_step:,} to {end_step:,})")

    val_bytes = len(validation_text.encode("utf-8"))
    val_tokens_per_byte = len(val_data) / max(1, val_bytes)
    use_amp = args.amp and device.type in ("cuda", "mps")
    warmup_steps = min(args.warmup_steps, max(0, args.steps // 5))
    t0 = time.perf_counter()
    tokens_per_step = args.batch_size * block_size * args.grad_accum
    ema = ExponentialMovingAverage(model, decay=args.ema_decay) if args.ema_decay > 0 else None
    swa = StochasticWeightAveraging() if args.swa_start > 0 else None
    for step in range(start_step, end_step + 1):
        rel_step = step - start_step + 1
        progress = rel_step / max(1, args.steps)
        cur_block = block_size
        if args.progressive_context and block_size >= 256:
            if progress < 0.25:
                cur_block = min(block_size, 128)
            elif progress < 0.55:
                cur_block = min(block_size, 256)
        if args.progressive_recur and model_config["n_layer"] >= 4:
            n_l = model_config["n_layer"]
            mid = list(range(1, n_l - 1))
            if progress < 0.33:
                model.layer_schedule = list(range(n_l))
            elif progress < 0.66:
                model.layer_schedule = [0, *mid, *mid, n_l - 1]
            else:
                model.layer_schedule = [0, *mid, *mid, *mid, n_l - 1]
        lr = get_lr(rel_step, args.steps, args.learning_rate, warmup_steps, schedule=args.lr_schedule)
        if args.optimizer == "muon" and args.muon_momentum_warmup > 0:
            set_muon_momentum(optimizer, rel_step, warmup_steps=args.muon_momentum_warmup)
        for group in optimizer.param_groups:
            scale = group.get("lr_scale", group.get("muon_lr_scale", 1.0) if group.get("kind") == "muon" else 1.0)
            group["lr"] = lr * scale

        optimizer.zero_grad(set_to_none=True)
        for _ in range(args.grad_accum):
            x, y = get_batch(train_data, args.batch_size, cur_block, device)
            if use_amp:
                with torch.autocast(device_type=device.type, dtype=torch.bfloat16):
                    _, loss = model(x, y)
            else:
                _, loss = model(x, y)
            (loss / args.grad_accum).backward()
        if args.grad_clip > 0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
        optimizer.step()
        if ema is not None:
            ema.update(model, rel_step)
        if swa is not None and rel_step >= args.swa_start and rel_step % 25 == 0:
            swa.update(model)

        if step == start_step or step % args.eval_interval == 0 or step == end_step:
            losses = estimate_loss(
                model,
                train_data,
                val_data,
                args.batch_size,
                block_size,
                args.eval_iters,
                device,
                deterministic_val=args.deterministic_val,
                full_val=args.full_val,
            )
            elapsed = max(1e-6, time.perf_counter() - t0)
            steps_done = step - start_step + 1
            tok_per_s = (steps_done * tokens_per_step) / elapsed
            steps_left = end_step - step
            eta_s = steps_left * (elapsed / steps_done)
            eta_min, eta_sec = divmod(int(eta_s), 60)
            val_bpb = (losses["val"] / math.log(2.0)) * val_tokens_per_byte
            print(
                f"step {step:>5}/{end_step} | lr {lr:.2e} | "
                f"train loss {losses['train']:.3f} | val loss {losses['val']:.3f} | "
                f"bpb {val_bpb:.3f} | {tok_per_s:,.0f} tok/s | ETA {eta_min}m{eta_sec:02d}s"
            )
            if losses["val"] < best_val_loss:
                best_val_loss = losses["val"]
                save_checkpoint(
                    args.output, model, model_config, tokenizer, step, best_val_loss, optimizer
                )

    print(f"Saved model to {args.output}")
    if ema is not None and ema.updates > 0:
        ema.apply_to(model)
        ema_losses = estimate_loss(
            model, train_data, val_data, args.batch_size, block_size, args.eval_iters, device
        )
        ema_path = args.output.with_name(f"{args.output.stem}-ema{args.output.suffix}")
        save_checkpoint(ema_path, model, model_config, tokenizer, end_step, ema_losses["val"])
        print(f"EMA val loss: {ema_losses['val']:.3f} -> saved to {ema_path}")
        ema.restore(model)
    if swa is not None and swa.count > 0:
        swa.apply_to(model)
        swa_losses = estimate_loss(
            model, train_data, val_data, args.batch_size, block_size, args.eval_iters, device
        )
        swa_path = args.output.with_name(f"{args.output.stem}-swa{args.output.suffix}")
        save_checkpoint(swa_path, model, model_config, tokenizer, end_step, swa_losses["val"])
        print(f"SWA val loss: {swa_losses['val']:.3f} -> saved to {swa_path}")


if __name__ == "__main__":
    main()

