"""Continue pretraining with small prompt/answer examples."""

import argparse
import json
import random
from pathlib import Path

import torch

from model import GPTLanguageModel
from tokenizer import load_tokenizer
from train import choose_device


PROJECT_DIR = Path(__file__).resolve().parent


def encode_examples(
    paths: list[Path], tokenizer, block_size: int
) -> list[tuple[torch.Tensor, torch.Tensor]]:
    examples = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if "prompt" in row:
                prompt_text = row["prompt"]
            elif "instruction" in row:
                context = (row.get("context") or "").strip()
                prompt_text = f"{row['instruction'].strip()}\n\nContext: {context}" if context else row["instruction"].strip()
            else:
                continue
            prompt = tokenizer.encode(f"User: {prompt_text}\nAssistant:")
            answer = tokenizer.encode(f" {row['response'].strip()}\n")
            if len(answer) > block_size // 2:
                answer = answer[: block_size // 2]
            max_prompt_length = block_size + 1 - len(answer)
            prompt = prompt[-max_prompt_length:]
            sequence = prompt + answer
            if len(sequence) < 2:
                continue

            inputs = torch.tensor(sequence[:-1], dtype=torch.long)
            targets = torch.tensor(sequence[1:], dtype=torch.long)
            targets[: max(0, len(prompt) - 1)] = -100
            examples.append((inputs, targets))
    return examples


def make_batch(
    examples: list[tuple[torch.Tensor, torch.Tensor]], batch_size: int, device: torch.device
) -> tuple[torch.Tensor, torch.Tensor]:
    selected = [random.choice(examples) for _ in range(batch_size)]
    sequence_length = max(inputs.numel() for inputs, _ in selected)
    x = torch.zeros((batch_size, sequence_length), dtype=torch.long)
    y = torch.full((batch_size, sequence_length), -100, dtype=torch.long)
    for row, (inputs, targets) in enumerate(selected):
        x[row, : inputs.numel()] = inputs
        y[row, : targets.numel()] = targets
    return x.to(device), y.to(device)


@torch.no_grad()
def estimate_loss(
    model: GPTLanguageModel,
    examples: list[tuple[torch.Tensor, torch.Tensor]],
    batch_size: int,
    eval_iters: int,
    device: torch.device,
) -> float:
    model.eval()
    losses = []
    for _ in range(eval_iters):
        x, y = make_batch(examples, batch_size, device)
        _, loss = model(x, y)
        losses.append(loss.item())
    model.train()
    if device.type == "mps":
        torch.mps.empty_cache()
    return sum(losses) / len(losses)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, default=PROJECT_DIR / "artifacts/mixed-pretrain.pt")
    parser.add_argument("--data", type=Path, action="append", help="prompt/answer JSONL; repeat for multiple files")
    parser.add_argument("--output", type=Path, default=PROJECT_DIR / "artifacts/instruction-tuned.pt")
    parser.add_argument("--steps", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--eval-interval", type=int, default=50)
    parser.add_argument("--eval-iters", type=int, default=8)
    parser.add_argument("--device", choices=("auto", "mps", "cuda", "cpu"), default="auto")
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    if not args.checkpoint.exists():
        raise SystemExit(f"Checkpoint not found: {args.checkpoint}\nRun `python3 train.py` first.")
    data_paths = args.data or [
        PROJECT_DIR / "data/instructions.jsonl",
        PROJECT_DIR / "data/dolly-instructions-1000.jsonl",
    ]
    missing_paths = [path for path in data_paths if not path.exists()]
    if missing_paths:
        formatted = "\n".join(f"  {path}" for path in missing_paths)
        raise SystemExit(f"Instruction examples not found:\n{formatted}\nRun `python3 download_data.py` first.")

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = choose_device(args.device)
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    tokenizer = load_tokenizer(checkpoint["tokenizer"])
    model = GPTLanguageModel(**checkpoint["model_config"])
    model.load_state_dict(checkpoint["model_state"])
    model.to(device)

    examples = encode_examples(data_paths, tokenizer, model.block_size)
    if len(examples) < 2:
        raise SystemExit("Add at least two prompt/answer examples before instruction tuning.")
    random.shuffle(examples)
    split = max(1, int(0.8 * len(examples)))
    train_examples, val_examples = examples[:split], examples[split:]
    if not val_examples:
        val_examples = train_examples[-1:]

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
    print(f"Device: {device}")
    print(f"Instruction examples: {len(train_examples)} train, {len(val_examples)} validation")
    best_val_loss = float("inf")

    for step in range(1, args.steps + 1):
        x, y = make_batch(train_examples, args.batch_size, device)
        _, loss = model(x, y)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()

        if step == 1 or step % args.eval_interval == 0 or step == args.steps:
            val_loss = estimate_loss(
                model, val_examples, args.batch_size, args.eval_iters, device
            )
            print(
                f"step {step:>4}/{args.steps} | "
                f"batch loss {loss.item():.3f} | validation loss {val_loss:.3f}"
            )
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                state = {key: value.detach().cpu() for key, value in model.state_dict().items()}
                args.output.parent.mkdir(parents=True, exist_ok=True)
                torch.save(
                    {
                        "stage": "instruction-tuned",
                        "model_config": checkpoint["model_config"],
                        "model_state": state,
                        "tokenizer": tokenizer.to_dict(),
                        "step": step,
                        "val_loss": val_loss,
                    },
                    args.output,
                )

    print(f"Saved instruction-tuned model to {args.output}")


if __name__ == "__main__":
    main()

