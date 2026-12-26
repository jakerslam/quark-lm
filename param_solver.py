"""Parameter-budget solver for standardized quark-lm model tiers."""

import argparse

from model import GPTLanguageModel


TIERS = {
    "nano": 500_000,
    "micro": 5_000_000,
    "mini": 40_000_000,
    "small": 125_000_000,
    "base": 400_000_000,
}


def param_breakdown(model: GPTLanguageModel) -> dict[str, int]:
    total = sum(p.numel() for p in model.parameters())
    emb = model.token_embedding.weight.numel()
    attn = sum(p.numel() for b in model.blocks for p in b.attention.parameters())
    ffn = sum(p.numel() for b in model.blocks for p in b.feed_forward.parameters())
    return {"total": total, "embedding": emb, "attention": attn, "ffn": ffn}


def solve_config(
    target_params: int,
    vocab_size: int = 4096,
    n_layer: int = 6,
    head_dim: int = 32,
    kv_ratio: int = 2,
    block_size: int = 512,
) -> tuple[dict, dict[str, int]]:
    best_cfg = None
    best_info = None
    best_err = float("inf")
    # Search multiples of max(head_dim, 64) for clean hardware alignment.
    step = max(head_dim, 64)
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
        }
        model = GPTLanguageModel(**cfg)
        info = param_breakdown(model)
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
    args = parser.parse_args()

    target = TIERS[args.tier] if args.tier else args.target_params
    cfg, info = solve_config(target, vocab_size=args.vocab_size, n_layer=args.n_layer, head_dim=args.head_dim)
    print(f"Target params: {target:,}")
    print(f"Matched config: {cfg}")
    print(
        f"Actual total: {info['total']:,} | emb: {info['embedding']:,} | "
        f"attn: {info['attention']:,} | ffn: {info['ffn']:,}"
    )


if __name__ == "__main__":
    main()
