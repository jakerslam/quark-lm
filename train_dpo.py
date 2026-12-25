"""Direct Preference Optimization (DPO) for post-SFT alignment.

Expects a JSONL file where each line has:
    {"prompt": "...", "chosen": "...", "rejected": "..."}
"""

import argparse
import copy
import json
import random
from pathlib import Path

import torch
from torch.nn import functional as F

from model import GPTLanguageModel
from tokenizer import load_tokenizer
from train import choose_device


PROJECT_DIR = Path(__file__).resolve().parent


def encode_pair(
    row: dict, tokenizer, block_size: int
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor] | None:
    prompt = tokenizer.encode(f"User: {row['prompt']}\nAssistant:")
    chosen = tokenizer.encode(f" {row['chosen'].strip()}\n")
    rejected = tokenizer.encode(f" {row['rejected'].strip()}\n")
    max_resp = block_size // 2
    chosen = chosen[:max_resp]
    rejected = rejected[:max_resp]
    max_prompt = block_size + 1 - max(len(chosen), len(rejected))
    prompt = prompt[-max_prompt:]
    if len(prompt) + len(chosen) < 2 or len(prompt) + len(rejected) < 2:
        return None

    def to_xy(resp: list[int]) -> tuple[torch.Tensor, torch.Tensor]:
        seq = prompt + resp
        x = torch.tensor(seq[:-1], dtype=torch.long)
        y = torch.tensor(seq[1:], dtype=torch.long)
        y[: max(0, len(prompt) - 1)] = -100
        return x, y

    cx, cy = to_xy(chosen)
    rx, ry = to_xy(rejected)
    return cx, cy, rx, ry


def sequence_logprobs(model: GPTLanguageModel, x: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    logits, _ = model(x)
    log_probs = F.log_softmax(logits, dim=-1)
    mask = y != -100
    safe_y = y.masked_fill(~mask, 0)
    token_logprobs = log_probs.gather(dim=-1, index=safe_y.unsqueeze(-1)).squeeze(-1)
    return (token_logprobs * mask).sum(dim=-1)


def dpo_loss(
    policy_chosen: torch.Tensor,
    policy_rejected: torch.Tensor,
    ref_chosen: torch.Tensor,
    ref_rejected: torch.Tensor,
    beta: float = 0.1,
) -> torch.Tensor:
    margin = (policy_chosen - ref_chosen) - (policy_rejected - ref_rejected)
    return -F.logsigmoid(beta * margin).mean()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, default=PROJECT_DIR / "artifacts/instruction-tuned-v2.pt")
    parser.add_argument("--data", type=Path, required=True, help="JSONL with prompt, chosen, rejected")
    parser.add_argument("--output", type=Path, default=PROJECT_DIR / "artifacts/dpo-aligned.pt")
    parser.add_argument("--steps", type=int, default=200)
    parser.add_argument("--learning-rate", type=float, default=5e-6)
    parser.add_argument("--beta", type=float, default=0.1)
    parser.add_argument("--device", choices=("auto", "mps", "cuda", "cpu"), default="auto")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if not args.checkpoint.exists():
        raise SystemExit(f"Checkpoint not found: {args.checkpoint}")
    if not args.data.exists():
        raise SystemExit(f"Preference dataset not found: {args.data}")

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = choose_device(args.device)
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    tokenizer = load_tokenizer(checkpoint["tokenizer"])

    policy = GPTLanguageModel(**checkpoint["model_config"])
    policy.load_state_dict(checkpoint["model_state"])
    policy.to(device)
    ref_model = copy.deepcopy(policy).eval()
    for p in ref_model.parameters():
        p.requires_grad_(False)

    pairs = []
    for line in args.data.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        encoded = encode_pair(json.loads(line), tokenizer, policy.block_size)
        if encoded is not None:
            pairs.append(encoded)
    if not pairs:
        raise SystemExit("No valid preference pairs found.")

    optimizer = torch.optim.AdamW(policy.parameters(), lr=args.learning_rate, betas=(0.9, 0.95))
    print(f"Device: {device} | Preference pairs: {len(pairs)} | Steps: {args.steps}")

    policy.train()
    for step in range(1, args.steps + 1):
        cx, cy, rx, ry = random.choice(pairs)
        cx, cy = cx.unsqueeze(0).to(device), cy.unsqueeze(0).to(device)
        rx, ry = rx.unsqueeze(0).to(device), ry.unsqueeze(0).to(device)

        with torch.no_grad():
            ref_c = sequence_logprobs(ref_model, cx, cy)
            ref_r = sequence_logprobs(ref_model, rx, ry)
        pol_c = sequence_logprobs(policy, cx, cy)
        pol_r = sequence_logprobs(policy, rx, ry)

        loss = dpo_loss(pol_c, pol_r, ref_c, ref_r, beta=args.beta)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
        optimizer.step()

        if step == 1 or step % 25 == 0 or step == args.steps:
            print(f"step {step:>4}/{args.steps} | dpo loss {loss.item():.4f}")

    state = {key: value.detach().cpu() for key, value in policy.state_dict().items()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "stage": "dpo-aligned",
            "model_config": checkpoint["model_config"],
            "model_state": state,
            "tokenizer": tokenizer.to_dict(),
            "step": args.steps,
        },
        args.output,
    )
    print(f"Saved DPO-aligned model to {args.output}")


if __name__ == "__main__":
    main()
