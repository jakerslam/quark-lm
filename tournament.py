"""Empirical Architecture Tournament harness for quark-lm.

Supports controlled, parameter-matched language-modeling and synthetic-reasoning
tournaments with:
- Isolated batch RNG (identical training batches across all architectures)
- Deterministic multi-block validation coverage (up to 64 blocks)
- Multi-seed mean/std aggregation (--seeds)
- Recurrence-aware FLOP estimation
- Dedicated 7-variant ~6.58M memory-ablation suite (--suite memory_ablation)
- Dedicated synthetic reasoning tournament (--mode reasoning)
"""

import argparse
import hashlib
import json
import math
import statistics
import time
from pathlib import Path

import torch

from config import architecture_fingerprint, validate_config
from eval_reasoning import ReasoningExample, build_suite, evaluate_model
from model import GPTLanguageModel
from muon import configure_muon_optimizer
from param_solver import estimate_params
from profiles import build_memory_ablation_suite, build_profile_config
from tokenizer import BPETokenizer, load_tokenizer
from train import encode_with_cache, get_lr


PROJECT_DIR = Path(__file__).resolve().parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def sample_batch_starts(
    n_tokens: int, block_size: int, batch_size: int, steps: int, seed: int
) -> list[torch.Tensor]:
    """Pre-generate identical batch start indices independent of model init RNG."""
    gen = torch.Generator().manual_seed(seed + 999_999)
    max_start = max(1, n_tokens - block_size)
    return [torch.randint(0, max_start, (batch_size,), generator=gen) for _ in range(steps)]


def run_config_experiment(
    name: str,
    cfg: dict,
    train_tokens: torch.Tensor,
    val_tokens: torch.Tensor,
    val_bytes: int,
    batch_starts: list[torch.Tensor],
    tokenizer: BPETokenizer,
    optimizer_kind: str,
    device: torch.device,
    seed: int = 1337,
    lr: float = 3e-4,
    use_amp: bool = False,
    val_blocks: int = 64,
) -> dict:
    cfg = validate_config(cfg)
    torch.manual_seed(seed)
    info = estimate_params(cfg)
    model = GPTLanguageModel(**cfg).to(device)
    if optimizer_kind == "muon":
        opt = configure_muon_optimizer(model, lr=lr, weight_decay=0.1)
    else:
        opt = torch.optim.AdamW(model.parameters(), lr=lr, betas=(0.9, 0.95), weight_decay=0.1)

    steps = len(batch_starts)
    block_size = cfg["block_size"]
    batch_size = batch_starts[0].numel()
    model.train()
    if device.type == "mps":
        torch.mps.synchronize()
    elif device.type == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()

    amp_enabled = use_amp and device.type in ("cuda", "mps")
    warmup_steps = min(50, max(1, steps // 10))
    for step_idx, starts in enumerate(batch_starts, start=1):
        step_lr = get_lr(step_idx, steps, lr, warmup_steps)
        for group in opt.param_groups:
            scale = group.get("muon_lr_scale", 1.0) if group.get("kind") == "muon" else 1.0
            group["lr"] = step_lr * scale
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

    # Deterministic strided validation coverage across val_tokens
    model.eval()
    max_val_start = max(1, len(val_tokens) - block_size)
    n_eval = min(val_blocks, max(1, max_val_start // block_size))
    stride = max(1, max_val_start // n_eval)
    val_losses = []
    with torch.no_grad():
        for i in range(0, min(max_val_start, n_eval * stride), stride):
            x = val_tokens[i : i + block_size].unsqueeze(0).to(device)
            y = val_tokens[i + 1 : i + block_size + 1].unsqueeze(0).to(device)
            _, vloss = model(x, y)
            val_losses.append(vloss.item())
    val_loss = sum(val_losses) / max(1, len(val_losses))
    val_bpb = (val_loss / math.log(2.0)) * (len(val_tokens) / max(1, val_bytes))

    trained_tokens = steps * batch_size * block_size
    return {
        "profile": name,
        "fingerprint": architecture_fingerprint(cfg),
        "optimizer": optimizer_kind,
        "total_params": sum(p.numel() for p in model.parameters()),
        "analytical_params": info["total"],
        "active_params": info["active_per_token"],
        "effective_depth": info["effective_depth"],
        "est_train_flops": trained_tokens * info["flops_per_token_train"],
        "train_tokens": trained_tokens,
        "val_blocks_evaluated": len(val_losses),
        "val_loss": round(val_loss, 4),
        "val_bpb": round(val_bpb, 4),
        "tok_per_s": round(trained_tokens / elapsed, 1),
        "seconds": round(elapsed, 2),
        "seed": seed,
    }


def _pack_reasoning_batches(
    examples: list[ReasoningExample], tokenizer: BPETokenizer, block_size: int
) -> list[tuple[torch.Tensor, torch.Tensor]]:
    rows = []
    for ex in examples:
        prompt_ids = tokenizer.encode(ex.prompt)
        ans_ids = tokenizer.encode(f" {ex.answer}\n")
        seq = (prompt_ids + ans_ids)[-(block_size + 1) :]
        if len(seq) < 2:
            continue
        x = torch.tensor(seq[:-1], dtype=torch.long)
        y = torch.tensor(seq[1:], dtype=torch.long)
        y[: max(0, len(prompt_ids) - 1)] = -100
        rows.append((x, y))
    return rows


def run_reasoning_experiment(
    name: str,
    cfg: dict,
    train_examples: list[ReasoningExample],
    ood_examples: list[ReasoningExample],
    tokenizer: BPETokenizer,
    steps: int,
    batch_size: int,
    optimizer_kind: str,
    device: torch.device,
    seed: int,
    lr: float,
) -> dict:
    cfg = validate_config(cfg)
    torch.manual_seed(seed)
    model = GPTLanguageModel(**cfg).to(device)
    if optimizer_kind == "muon":
        opt = configure_muon_optimizer(model, lr=lr, weight_decay=0.05)
    else:
        opt = torch.optim.AdamW(model.parameters(), lr=lr, betas=(0.9, 0.95), weight_decay=0.05)

    encoded = _pack_reasoning_batches(train_examples, tokenizer, cfg["block_size"])
    gen = torch.Generator().manual_seed(seed + 777_777)
    t0 = time.perf_counter()
    model.train()
    for step_idx in range(1, steps + 1):
        idxs = torch.randint(0, len(encoded), (batch_size,), generator=gen).tolist()
        max_len = max(encoded[i][0].numel() for i in idxs)
        bx = torch.zeros((batch_size, max_len), dtype=torch.long, device=device)
        by = torch.full((batch_size, max_len), -100, dtype=torch.long, device=device)
        for row_i, ex_i in enumerate(idxs):
            xi, yi = encoded[ex_i]
            bx[row_i, : xi.numel()] = xi
            by[row_i, : yi.numel()] = yi
        opt.zero_grad(set_to_none=True)
        _, loss = model(bx, by)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    elapsed = max(1e-6, time.perf_counter() - t0)

    train_scores = evaluate_model(model, tokenizer, device, max_new_tokens=None, examples=train_examples)
    ood_scores = evaluate_model(model, tokenizer, device, max_new_tokens=None, examples=ood_examples)
    return {
        "profile": name,
        "total_params": sum(p.numel() for p in model.parameters()),
        "train_acc": round(sum(train_scores.values()) / max(1, len(train_scores)), 4),
        "ood_acc": round(sum(ood_scores.values()) / max(1, len(ood_scores)), 4),
        "seconds": round(elapsed, 2),
        "seed": seed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("lm", "reasoning"), default="lm")
    parser.add_argument("--suite", choices=("profiles", "memory_ablation", "golf"), default="profiles")
    parser.add_argument("--train-data", type=Path, default=PROJECT_DIR / "data/wikitext/wiki.train.raw")
    parser.add_argument("--val-data", type=Path, default=PROJECT_DIR / "data/wikitext/wiki.valid.raw")
    parser.add_argument("--profiles", nargs="+", default=["reference", "efficient", "recurrent", "memory", "hybrid", "multistream"])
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
    parser.add_argument("--tokenizer-from", type=Path, default=None, help="reuse tokenizer from checkpoint")
    parser.add_argument("--val-blocks", type=int, default=64)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--amp", action="store_true", help="enable bfloat16 mixed precision on cuda/mps")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--seeds", nargs="+", type=int, default=[1337])
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()

    device = torch.device(args.device)
    if args.mode == "reasoning":
        suite_ex = build_suite(seed=args.seeds[0])
        train_ex = [e for e in suite_ex if e.split == "train"]
        ood_ex = [e for e in suite_ex if e.split == "ood"]
        corpus = "\n".join(f"{e.prompt} {e.answer}" for e in train_ex)
        tokenizer = BPETokenizer.train(corpus, vocab_size=min(args.vocab_size, 512), byte_fallback=True)
        configs = (
            build_memory_ablation_suite(vocab_size=tokenizer.vocab_size, block_size=args.block_size, dropout=0.0)
            if args.suite == "memory_ablation"
            else {
                p: build_profile_config(
                    p, vocab_size=tokenizer.vocab_size, block_size=args.block_size,
                    n_embd=args.n_embd, n_head=args.n_head, n_kv_head=args.n_kv_head,
                    n_layer=args.n_layer, dropout=0.0,
                )
                for p in args.profiles
            }
        )
        print(f"Reasoning Tournament | train={len(train_ex)} ood={len(ood_ex)} | device={device}")
        print(f"{'Profile':<22} {'Params':>9} {'TrainAcc':>9} {'OODAcc':>8} {'Time':>6}")
        print("-" * 60)
        results = []
        for name, cfg in configs.items():
            r = run_reasoning_experiment(
                name, cfg, train_ex, ood_ex, tokenizer, args.steps, args.batch_size,
                args.optimizer, device, args.seeds[0], args.lr,
            )
            results.append(r)
            print(f"{r['profile']:<22} {r['total_params']:>9,} {r['train_acc']:>9.3f} {r['ood_acc']:>8.3f} {r['seconds']:>5.2f}s")
        if args.out_json is not None:
            args.out_json.parent.mkdir(parents=True, exist_ok=True)
            args.out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
        return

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

    if args.suite == "golf":
        base = dict(
            vocab_size=tokenizer.vocab_size, block_size=args.block_size, n_embd=args.n_embd,
            n_head=args.n_head, n_kv_head=args.n_kv_head, n_layer=args.n_layer, dropout=0.0,
        )
        configs = {
            "reference": base,
            "smear_gate": {**base, "use_smear_gate": True},
            "xsa": {**base, "use_xsa": True},
            "qk_gain": {**base, "use_qk_gain": True},
            "partial_rope_0.5": {**base, "rope_frac": 0.5},
            "parallel_resid": {**base, "use_parallel_resid": True},
            "golf_combined": build_profile_config(
                "golf", vocab_size=tokenizer.vocab_size, block_size=args.block_size,
                n_embd=args.n_embd, n_head=args.n_head, n_kv_head=args.n_kv_head,
                n_layer=args.n_layer, dropout=0.0,
            ),
        }
    elif args.suite == "memory_ablation":
        configs = build_memory_ablation_suite(vocab_size=tokenizer.vocab_size, block_size=args.block_size, dropout=0.0)
    else:
        configs = {
            p: build_profile_config(
                p, vocab_size=tokenizer.vocab_size, block_size=args.block_size,
                n_embd=args.n_embd, n_head=args.n_head, n_kv_head=args.n_kv_head,
                n_layer=args.n_layer, dropout=0.0,
            )
            for p in args.profiles
        }

    all_results = []
    print(f"Dataset train={sha256_file(args.train_data)} val={sha256_file(args.val_data)} | seeds={args.seeds} | device={device}")
    print(f"{'Profile':<22} {'Params':>9} {'ValLoss':>8} {'ValBPB':>12} {'tok/s':>8} {'Time':>6}")
    print("-" * 72)
    for name, cfg in configs.items():
        seed_runs = []
        for seed in args.seeds:
            starts = sample_batch_starts(len(train_tokens), args.block_size, args.batch_size, args.steps, seed)
            res = run_config_experiment(
                name, cfg, train_tokens, val_tokens, val_bytes, starts, tokenizer,
                args.optimizer, device, seed=seed, lr=args.lr, use_amp=args.amp, val_blocks=args.val_blocks,
            )
            seed_runs.append(res)
            all_results.append(res)
        bpbs = [r["val_bpb"] for r in seed_runs]
        losses = [r["val_loss"] for r in seed_runs]
        mean_bpb = statistics.mean(bpbs)
        std_bpb = statistics.pstdev(bpbs) if len(bpbs) > 1 else 0.0
        bpb_str = f"{mean_bpb:.3f}±{std_bpb:.3f}" if len(bpbs) > 1 else f"{mean_bpb:.3f}"
        print(
            f"{name:<22} {seed_runs[0]['total_params']:>9,} {statistics.mean(losses):>8.3f} "
            f"{bpb_str:>12} {statistics.mean(r['tok_per_s'] for r in seed_runs):>8,.0f} "
            f"{sum(r['seconds'] for r in seed_runs):>5.1f}s"
        )

    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(all_results, indent=2), encoding="utf-8")
        print(f"Saved results to {args.out_json}")


if __name__ == "__main__":
    main()
