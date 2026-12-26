"""Architecture Tournament & standardized model tier benchmark for quark-lm."""

import argparse
import time

import torch

from model import GPTLanguageModel
from muon import configure_muon_optimizer


MODEL_TIERS: dict[str, dict] = {
    "nano": dict(n_embd=128, n_head=4, n_kv_head=2, n_layer=4, block_size=256),
    "micro": dict(n_embd=256, n_head=8, n_kv_head=2, n_layer=6, block_size=512),
    "mini": dict(n_embd=512, n_head=8, n_kv_head=2, n_layer=8, block_size=1024),
    "small": dict(n_embd=768, n_head=12, n_kv_head=4, n_layer=12, block_size=1024),
    "base": dict(n_embd=1024, n_head=16, n_kv_head=4, n_layer=24, block_size=2048),
}


def count_params(model: GPTLanguageModel) -> int:
    return sum(p.numel() for p in model.parameters())


def run_variant(
    name: str,
    model_kwargs: dict,
    optimizer_kind: str,
    steps: int,
    batch_size: int,
    seq_len: int,
    device: torch.device,
    seed: int = 1337,
) -> dict:
    torch.manual_seed(seed)
    model = GPTLanguageModel(**model_kwargs).to(device)
    if optimizer_kind == "muon":
        opt = configure_muon_optimizer(model, lr=3e-4, weight_decay=0.1)
    else:
        opt = torch.optim.AdamW(model.parameters(), lr=3e-4, betas=(0.9, 0.95), weight_decay=0.1)

    model.train()
    losses = []
    t0 = time.perf_counter()
    for _ in range(steps):
        x = torch.randint(0, model_kwargs["vocab_size"], (batch_size, seq_len), device=device)
        y = torch.roll(x, shifts=-1, dims=1)
        opt.zero_grad(set_to_none=True)
        _, loss = model(x, y)
        loss.backward()
        opt.step()
        losses.append(loss.item())
    elapsed = max(1e-6, time.perf_counter() - t0)
    tok_per_s = (steps * batch_size * seq_len) / elapsed
    return {
        "name": name,
        "params": count_params(model),
        "opt": optimizer_kind,
        "loss": losses[-1],
        "tok_per_s": tok_per_s,
        "seconds": elapsed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tier", choices=tuple(MODEL_TIERS), default="nano")
    parser.add_argument("--vocab-size", type=int, default=4096)
    parser.add_argument("--steps", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--seq-len", type=int, default=64)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()

    device = torch.device(args.device)
    base = {**MODEL_TIERS[args.tier], "vocab_size": args.vocab_size, "dropout": 0.0}
    variants = [
        ("baseline", {}, "adamw"),
        ("baseline+muon", {}, "muon"),
        ("gated_attn", {"use_gated_attn": True}, "adamw"),
        ("value_emb+resid_scale", {"use_value_emb": True, "use_resid_scale": True}, "adamw"),
        ("attn_resid+nope", {"use_attn_resid": True, "nope_every": 2}, "adamw"),
    ]

    print(f"Tournament tier={args.tier} device={device} steps={args.steps}")
    print(f"{'Variant':<24} {'Params':>10} {'Opt':>6} {'Loss':>8} {'tok/s':>10} {'Time':>7}")
    print("-" * 70)
    for name, overrides, opt_kind in variants:
        res = run_variant(
            name, {**base, **overrides}, opt_kind, args.steps, args.batch_size, args.seq_len, device
        )
        print(
            f"{res['name']:<24} {res['params']:>10,} {res['opt']:>6} "
            f"{res['loss']:>8.3f} {res['tok_per_s']:>10,.0f} {res['seconds']:>6.2f}s"
        )


if __name__ == "__main__":
    main()
