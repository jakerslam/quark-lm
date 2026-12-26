"""Deterministic synthetic reasoning & generalization benchmark suite."""

import random
from dataclasses import dataclass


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


def build_suite(seed: int = 42) -> list[ReasoningExample]:
    return [
        *generate_associative_recall(n=16, n_pairs=4, seed=seed, split="train"),
        *generate_associative_recall(n=16, n_pairs=8, seed=seed + 100, split="ood"),
        *generate_copy_task(n=16, length=4, seed=seed + 1, split="train"),
        *generate_copy_task(n=16, length=8, seed=seed + 101, split="ood"),
        *generate_mod_arithmetic(n=16, mod=17, seed=seed + 2, split="train"),
        *generate_mod_arithmetic(n=16, mod=29, seed=seed + 102, split="ood"),
    ]


if __name__ == "__main__":
    suite = build_suite()
    print(f"Generated {len(suite)} deterministic reasoning examples across {len({e.task for e in suite})} tasks.")
    for ex in suite[:3]:
        print(f"  [{ex.task}:{ex.split}] {ex.prompt} {ex.answer}")
