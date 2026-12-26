"""Official-style Parameter Golf evaluation & artifact-size adapter."""

import argparse
import math
from pathlib import Path

import torch
from torch.nn import functional as F

from config import migrate_checkpoint_config
from model import GPTLanguageModel
from quantize import dequantize_state_dict, quantize_state_dict, serialized_size_bytes
from tokenizer import load_tokenizer


@torch.no_grad()
def evaluate_sliding_window_bpb(
    model: GPTLanguageModel,
    val_tokens: torch.Tensor,
    val_bytes: int,
    stride: int,
    device: torch.device,
) -> dict[str, float]:
    """Evaluate exact token-weighted NLL and BPB using sliding context windows."""
    model.eval()
    block_size = model.block_size
    n = val_tokens.numel()
    total_nll = 0.0
    total_tokens = 0
    prev_end = 0
    for start in range(0, n - 1, stride):
        end = min(n, start + block_size + 1)
        seq = val_tokens[start:end]
        if seq.numel() < 2:
            break
        x = seq[:-1].unsqueeze(0).to(device)
        y = seq[1:].unsqueeze(0).to(device)
        logits, _ = model(x)
        # Only score tokens beyond prev_end so each token is scored once with maximum context.
        keep_from = max(0, prev_end - start)
        if keep_from < y.size(1):
            sub_logits = logits[:, keep_from:]
            sub_y = y[:, keep_from:]
            nll = F.cross_entropy(
                sub_logits.reshape(-1, sub_logits.size(-1)),
                sub_y.reshape(-1),
                reduction="sum",
            ).item()
            total_nll += nll
            total_tokens += sub_y.numel()
        prev_end = end - 1
        if end == n:
            break

    avg_nll = total_nll / max(1, total_tokens)
    bpb = (avg_nll / math.log(2.0)) * (total_tokens / max(1, val_bytes))
    return {"val_loss": avg_nll, "val_bpb": bpb, "scored_tokens": total_tokens, "val_bytes": val_bytes}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--val-data", type=Path, required=True)
    parser.add_argument("--stride", type=int, default=256)
    parser.add_argument("--quant-bits", choices=(0, 4, 8), type=int, default=0)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()

    ckpt = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    tokenizer = load_tokenizer(ckpt["tokenizer"])
    cfg = migrate_checkpoint_config(ckpt["model_config"])
    model = GPTLanguageModel(**cfg)
    state = ckpt["model_state"]
    if args.quant_bits in (4, 8):
        qstate = quantize_state_dict(state, bits=args.quant_bits)
        artifact_bytes = serialized_size_bytes({"model_config": cfg, "model_state": qstate, "tokenizer": ckpt["tokenizer"]})
        state = dequantize_state_dict(qstate)
    else:
        artifact_bytes = serialized_size_bytes({"model_config": cfg, "model_state": state, "tokenizer": ckpt["tokenizer"]})
    model.load_state_dict(state)
    device = torch.device(args.device)
    model.to(device)

    val_text = args.val_data.read_text(encoding="utf-8")
    val_tokens = torch.tensor(tokenizer.encode(val_text), dtype=torch.long)
    res = evaluate_sliding_window_bpb(model, val_tokens, len(val_text.encode("utf-8")), args.stride, device)
    print(
        f"Checkpoint={args.checkpoint} bits={args.quant_bits or 32} | "
        f"artifact={artifact_bytes / (1024*1024):.2f}MB | "
        f"scored={res['scored_tokens']:,} toks | "
        f"val_loss={res['val_loss']:.4f} | val_bpb={res['val_bpb']:.4f}"
    )


if __name__ == "__main__":
    main()
