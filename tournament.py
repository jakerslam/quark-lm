"""Empirical Architecture Tournament harness for quark-lm.

Evaluates parameter-matched / compute-tracked Quark profiles on fixed real-text
validation splits (WikiText-2 / WikiText-103 / FineWeb-Edu) and the synthetic
reasoning suite, logging dataset/tokenizer hashes, bpb, FLOPs, and wall-clock time.
"""

import argparse
import hashlib
import json
import math
import time
from pathlib import Path

import torch

from config import architecture_fingerprint
from eval_reasoning import build_suite, evaluate_model
from model import GPTLanguageModel
from muon import configure_muon_optimizer
from param_solver import estimate_params
from profiles import build_profile_config
from tokenizer import BPETokenizer, load_tokenizer
from train import encode_with_cache, get_lr


PROJECT_DIR = Path(__file__).resolve().parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def run_profile_experiment(
    profile: str,
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    val_bytes: int,
    tokenizer: BPETokenizer,
    steps: int,
    batch_size: int,
    block_size: int,
    n_embd: int,
    n_head: int,
    n_kv_head: int,
    n_layer: int,
    optimizer_kind: str,
    device: torch.device,
    seed: int = 1337,
    lr: float = 3e-4,
    use_amp: bool = False,
) -> dict:
    torch.manual_seed(seed)
    cfg = build_profile_config(
        profile,
        vocab_size=tokenizer.vocab_size,
        block_size=block_size,
        n_embd=n_embd,
        n_head=n_head,
        n_kv_head=n_kv_head,
        n_layer=n_layer,
        dropout=0.0,
    )
    info = estimate_params(cfg)
    model = GPTLanguageModel(**cfg).to(device)
    if optimizer_kind == "muon":
        opt = configure_muon_optimizer(model, lr=lr, weight_decay=0.1)
    else:
        opt = torch.optim.AdamW(model.parameters(), lr=lr, betas=(0.9, 0.95), weight_decay=0.1)

    model.train()
    if device.type == "mps":
        torch.mps.synchronize()
    elif device.type == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()

    amp_enabled = use_amp and device.type in ("cuda", "mps")
    warmup_steps = min(50, max(1, steps // 10))
    for step_idx in range(1, steps + 1):
        step_lr = get_lr(step_idx, steps, lr, warmup_steps)
        for group in opt.param_groups:
            scale = group.get("muon_lr_scale", 1.0) if group.get("kind") == "muon" else 1.0
            group["lr"] = step_lr * scale
        starts = torch.randint(len(train_tokens) - block_size, (batch_size,))
        x = torch.stack([train_tokens[s : s + block_size] for s in starts.tolist()]).to(device)
        y = torch.stack([train_tokens[s + 1 : s + block_size + 1] for s in starts.tolist()]).to(device)
        opt.zero_grad(set_to_none=True)
        if amp_enabled:
            with torch.autocast(device_type=device.type, dtype=torch.bfloat16):
                _, loss = model(x, y)
        else:
            _, loss = model(x, y)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

    if device.type == "mps":
        torch.mps.synchronize()
    elif device.type == "cuda":
        torch.cuda.synchronize()
    elapsed = max(1e-6, time.perf_counter() - t0)

    model.eval()
    val_losses = []
    with torch.no_grad():
        for i in range(0, min(len(val_tokens) - block_size, 8 * block_size), block_size):
            x = val_tokens[i : i + block_size].unsqueeze(0).to(device)
            y = val_tokens[i + 1 : i + block_size + 1].unsqueeze(0).to(device)
            _, vloss = model(x, y)
            val_losses.append(vloss.item())
    val_loss = sum(val_losses) / max(1, len(val_losses))
    val_bpb = (val_loss / math.log(2.0)) * (len(val_tokens) / max(1, val_bytes))

    reasoning = evaluate_model(model, tokenizer, device, max_new_tokens=4, examples=build_suite(seed=seed)[:24])
    avg_reasoning = sum(reasoning.values()) / max(1, len(reasoning))
    trained_tokens = steps * batch_size * block_size

    return {
        "profile": profile,
        "fingerprint": architecture_fingerprint(cfg),
        "optimizer": optimizer_kind,
        "total_params": sum(p.numel() for p in model.parameters()),
        "analytical_params": info["total"],
        "active_params": info["active_per_token"],
        "effective_depth": info["effective_depth"],
        "est_train_flops": trained_tokens * info["flops_per_token_train"],
        "train_tokens": trained_tokens,
        "val_loss": round(val_loss, 4),
        "val_bpb": round(val_bpb, 4),
        "reasoning_acc": round(avg_reasoning, 4),
        "tok_per_s": round(trained_tokens / elapsed, 1),
        "seconds": round(elapsed, 2),
        "seed": seed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-data", type=Path, default=PROJECT_DIR / "data/wikitext/wiki.train.raw")
    parser.add_argument("--val-data", type=Path, default=PROJECT_DIR / "data/wikitext/wiki.valid.raw")
    parser.add_argument("--profiles", nargs="+", default=["reference", "efficient", "memory", "hybrid", "multistream"])
    parser.add_argument("--optimizer", choices=("adamw", "muon"), default="muon")
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--block-size", type=int, default=128)
    parser.add_argument("--n-embd", type=int, default=128)
    parser.add_argument("--n-head", type=int, default=4)
    parser.add_argument("--n-kv-head", type=int, default=2)
    parser.add_argument("--n-layer", type=int, default=4)
    parser.add_argument("--vocab-size", type=int, default=1024)
    parser.add_argument("--max-train-chars", type=int, default=None, help="optional char cap for quick CPU smoke runs")
    parser.add_argument("--tokenizer-from", type=Path, default=None, help="reuse tokenizer from checkpoint for instant cached tokens")
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--amp", action="store_true", help="enable bfloat16 mixed precision on cuda/mps")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()

    train_text = args.train_data.read_text(encoding="utf-8")
    val_text = args.val_data.read_text(encoding="utf-8")
    if args.tokenizer_from is not None:
        ckpt = torch.load(args.tokenizer_from, map_location="cpu", weights_only=True)
        tokenizer = load_tokenizer(ckpt["tokenizer"])
        cache_dir = PROJECT_DIR / "data" / ".cache"
        train_tokens = encode_with_cache([args.train_data], train_text, tokenizer, cache_dir)
        val_tokens = encode_with_cache([args.val_data], val_text, tokenizer, cache_dir)
    elif args.max_train_chars is not None:
        train_text = train_text[: args.max_train_chars]
        val_text = val_text[: max(10_000, args.max_train_chars // 5)]
        tokenizer = BPETokenizer.train(train_text, vocab_size=args.vocab_size, byte_fallback=True)
        train_tokens = torch.tensor(tokenizer.encode(train_text), dtype=torch.long)
        val_tokens = torch.tensor(tokenizer.encode(val_text), dtype=torch.long)
    else:
        tokenizer = BPETokenizer.train(train_text, vocab_size=args.vocab_size, byte_fallback=True)
        cache_dir = PROJECT_DIR / "data" / ".cache"
        train_tokens = encode_with_cache([args.train_data], train_text, tokenizer, cache_dir)
        val_tokens = encode_with_cache([args.val_data], val_text, tokenizer, cache_dir)
    val_bytes = len(val_text.encode("utf-8"))
    device = torch.device(args.device)

    results = []
    print(f"Dataset train={sha256_file(args.train_data)} val={sha256_file(args.val_data)} | device={device}")
    print(f"{'Profile':<14} {'Params':>9} {'Active':>9} {'ValLoss':>8} {'ValBPB':>7} {'Reas':>6} {'tok/s':>8} {'Time':>6}")
    print("-" * 74)
    for prof in args.profiles:
        r = run_profile_experiment(
            prof,
            train_tokens,
            val_tokens,
            val_bytes,
            tokenizer,
            args.steps,
            args.batch_size,
            args.block_size,
            args.n_embd,
            args.n_head,
            args.n_kv_head,
            args.n_layer,
            args.optimizer,
            device,
            args.seed,
            lr=args.lr,
            use_amp=args.amp,
        )
        results.append(r)
        print(
            f"{r['profile']:<14} {r['total_params']:>9,} {r['active_params']:>9,} "
            f"{r['val_loss']:>8.3f} {r['val_bpb']:>7.3f} {r['reasoning_acc']:>6.3f} "
            f"{r['tok_per_s']:>8,.0f} {r['seconds']:>5.2f}s"
        )
    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"Saved results to {args.out_json}")


if __name__ == "__main__":
    main()
