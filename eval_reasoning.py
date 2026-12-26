"""Deterministic synthetic reasoning & generalization benchmark suite."""

import random
from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class ReasoningExample:
    task: str
    prompt: str
    answer: str
    split: str  # "train" or "ood"


def generate_associative_recall(n: int = 32, n_pairs: int = 4, seed: int = 0, split: str = "ood") -> list[ReasoningExample]:
    rng = random.Random(seed)
    keys = [f"K{i}" for i in range(1, 21)]
    vals = [f"V{i}" for i in range(1, 21)]
    examples = []
    for _ in range(n):
        chosen_k = rng.sample(keys, n_pairs)
        chosen_v = rng.sample(vals, n_pairs)
        query_k, expected_v = rng.choice(list(zip(chosen_k, chosen_v)))
        pairs_str = " ".join(f"{k}={v}" for k, v in zip(chosen_k, chosen_v))
        examples.append(
            ReasoningExample("associative_recall", f"{pairs_str} ? {query_k} ->", expected_v, split)
        )
    return examples


def generate_copy_task(n: int = 32, length: int = 6, seed: int = 1, split: str = "ood") -> list[ReasoningExample]:
    rng = random.Random(seed)
    alphabet = "abcdefghij"
    examples = []
    for _ in range(n):
        seq = "".join(rng.choice(alphabet) for _ in range(length))
        examples.append(ReasoningExample("copy", f"COPY {seq} ->", seq, split))
    return examples


def generate_mod_arithmetic(n: int = 32, mod: int = 17, seed: int = 2, split: str = "ood") -> list[ReasoningExample]:
    rng = random.Random(seed)
    examples = []
    for _ in range(n):
        a = rng.randint(0, mod - 1)
        b = rng.randint(0, mod - 1)
        examples.append(
            ReasoningExample("mod_add", f"({a} + {b}) mod {mod} =", str((a + b) % mod), split)
        )
    return examples


def generate_variable_binding(n: int = 16, seed: int = 3, split: str = "ood") -> list[ReasoningExample]:
    rng = random.Random(seed)
    vars_ = ["X", "Y", "Z", "W"]
    vals = [str(i) for i in range(10, 50)]
    examples = []
    for _ in range(n):
        a, b = rng.sample(vals, 2)
        v1, v2 = rng.sample(vars_, 2)
        examples.append(
            ReasoningExample("var_bind", f"LET {v1}={a}; LET {v2}={v1}; RETURN {v2} ->", a, split)
        )
    return examples


def generate_multihop_deduction(n: int = 16, hops: int = 2, seed: int = 4, split: str = "ood") -> list[ReasoningExample]:
    rng = random.Random(seed)
    entities = [f"E{i}" for i in range(1, 20)]
    examples = []
    for i in range(n):
        chain = rng.sample(entities, hops + 2)
        facts = " ".join(f"{chain[j]}>{chain[j+1]}" for j in range(hops))
        if i % 2 == 0:
            examples.append(
                ReasoningExample("multihop", f"{facts} ? {chain[0]}>>{chain[hops]} ->", "YES", split)
            )
        else:
            # Balanced negative: reversed or unreachable query has answer NO.
            query = f"{chain[hops]}>>{chain[0]}" if (i % 4 == 1) else f"{chain[0]}>>{chain[hops + 1]}"
            examples.append(
                ReasoningExample("multihop", f"{facts} ? {query} ->", "NO", split)
            )
    return examples


def generate_contradiction(n: int = 16, seed: int = 5, split: str = "ood") -> list[ReasoningExample]:
    rng = random.Random(seed)
    props = ["P", "Q", "R", "S"]
    examples = []
    for i in range(n):
        p = rng.choice(props)
        is_contra = i % 2 == 0
        stmt = f"{p}=T AND {p}=F" if is_contra else f"{p}=T AND {p}=T"
        examples.append(
            ReasoningExample("contradiction", f"CHECK {stmt} ->", "CONTRA" if is_contra else "OK", split)
        )
    return examples


def build_suite(seed: int = 42) -> list[ReasoningExample]:
    return [
        *generate_associative_recall(n=16, n_pairs=4, seed=seed, split="train"),
        *generate_associative_recall(n=16, n_pairs=8, seed=seed + 100, split="ood"),
        *generate_copy_task(n=16, length=4, seed=seed + 1, split="train"),
        *generate_copy_task(n=16, length=8, seed=seed + 101, split="ood"),
        *generate_mod_arithmetic(n=16, mod=17, seed=seed + 2, split="train"),
        *generate_mod_arithmetic(n=16, mod=29, seed=seed + 102, split="ood"),
        *generate_variable_binding(n=16, seed=seed + 3, split="train"),
        *generate_variable_binding(n=16, seed=seed + 103, split="ood"),
        *generate_multihop_deduction(n=16, hops=2, seed=seed + 4, split="train"),
        *generate_multihop_deduction(n=16, hops=4, seed=seed + 104, split="ood"),
        *generate_contradiction(n=16, seed=seed + 5, split="train"),
        *generate_contradiction(n=16, seed=seed + 105, split="ood"),
    ]


@torch.no_grad()
def evaluate_model(model, tokenizer, device, max_new_tokens: int | None = None, examples: list[ReasoningExample] | None = None) -> dict[str, float]:
    """Score a model with greedy decoding exact-match across train and ood splits."""
    suite = examples if examples is not None else build_suite()
    model.eval()
    stats: dict[str, list[int]] = {}
    for ex in suite:
        prompt_ids = tokenizer.encode(ex.prompt)
        if not prompt_ids:
            continue
        budget = max_new_tokens if max_new_tokens is not None else max(16, len(tokenizer.encode(f" {ex.answer}\n")) + 4)
        x = torch.tensor([prompt_ids], dtype=torch.long, device=device)
        out_ids = x
        for _ in range(budget):
            ctx = out_ids[:, -model.block_size :]
            logits, _ = model(ctx)
            next_tok = logits[:, -1, :].argmax(dim=-1, keepdim=True)
            out_ids = torch.cat((out_ids, next_tok), dim=1)
            partial = tokenizer.decode(out_ids[0, len(prompt_ids) :].tolist())
            if "\n" in partial:
                break
        generated = tokenizer.decode(out_ids[0, len(prompt_ids) :].tolist()).strip()
        pred = generated.split()[0] if generated else ""
        hit = int(pred == ex.answer)
        key = f"{ex.task}:{ex.split}"
        stats.setdefault(key, []).append(hit)
    return {k: sum(v) / max(1, len(v)) for k, v in sorted(stats.items())}


if __name__ == "__main__":
    suite = build_suite()
    print(f"Generated {len(suite)} deterministic reasoning examples across {len({e.task for e in suite})} tasks.")
    for ex in suite[:3]:
        print(f"  [{ex.task}:{ex.split}] {ex.prompt} {ex.answer}")
