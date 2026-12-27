"""Environment B/D: Two-entity role binding (anti-bag-of-words) & multi-hop logic."""

from dataclasses import dataclass
import random


SHAPES = ("prim:sphere", "prim:cube", "prim:cylinder")
COLORS = ("prim:red", "prim:blue", "prim:orange")
SIZES = ("prim:small", "prim:large")


@dataclass(frozen=True)
class BoundSceneSample:
    entity1: tuple[str, str, str]  # (shape, color, size)
    entity2: tuple[str, str, str]
    query_shape: str
    query_color: str
    label: int  # 1 if an entity has BOTH query_shape and query_color, else 0
    split: str

    def to_text_pair(self) -> tuple[str, str]:
        e1 = " ".join(p.split(":", 1)[1] for p in self.entity1)
        e2 = " ".join(p.split(":", 1)[1] for p in self.entity2)
        qs = self.query_shape.split(":", 1)[1]
        qc = self.query_color.split(":", 1)[1]
        prompt = f"SCENE E1 {e1} E2 {e2} Q {qs} IS {qc} ->"
        return prompt, ("YES" if self.label == 1 else "NO")


def generate_binding_dataset(
    n_train: int = 240,
    n_ood: int = 120,
    seed: int = 7,
) -> list[BoundSceneSample]:
    """Generate role-bound two-entity scenes where bag-of-primitives fails (50/50 YES/NO)."""
    rng = random.Random(seed)
    # Hold out (cylinder, orange) and (cube, red) pairs for OOD generalization!
    held_out = {("prim:cylinder", "prim:orange"), ("prim:cube", "prim:red")}
    train_pos, train_neg, ood_pos, ood_neg = [], [], [], []

    for s1 in SHAPES:
        for c1 in COLORS:
            for s2 in SHAPES:
                for c2 in COLORS:
                    if s1 == s2 or c1 == c2:
                        continue  # Guarantee swapped attributes exist for anti-bag-of-words check!
                    sz1, sz2 = rng.choice(SIZES), rng.choice(SIZES)
                    e1 = (s1, c1, sz1)
                    e2 = (s2, c2, sz2)
                    is_ood = (s1, c1) in held_out or (s2, c2) in held_out
                    # Positive query: matches e1 exactly
                    pos_s = BoundSceneSample(e1, e2, s1, c1, 1, "ood" if is_ood else "train")
                    # Adversarial negative query: swaps shape of e1 with color of e2!
                    neg_s = BoundSceneSample(e1, e2, s1, c2, 0, "ood" if is_ood else "train")
                    if is_ood:
                        ood_pos.append(pos_s)
                        ood_neg.append(neg_s)
                    else:
                        train_pos.append(pos_s)
                        train_neg.append(neg_s)

    def _draw(pos_l, neg_l, k, split_name):
        out = []
        for i in range(k // 2):
            p = pos_l[i % len(pos_l)]
            n = neg_l[i % len(neg_l)]
            out.append(BoundSceneSample(p.entity1, p.entity2, p.query_shape, p.query_color, 1, split_name))
            out.append(BoundSceneSample(n.entity1, n.entity2, n.query_shape, n.query_color, 0, split_name))
        rng.shuffle(out)
        return out

    rng.shuffle(train_pos)
    rng.shuffle(train_neg)
    rng.shuffle(ood_pos)
    rng.shuffle(ood_neg)
    return [*_draw(train_pos, train_neg, n_train, "train"), *_draw(ood_pos, ood_neg, n_ood, "ood")]
