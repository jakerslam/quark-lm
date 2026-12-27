"""Environment A: Unseen-object compositional reasoning (ZORB_*) with strict OOD split."""

from dataclasses import dataclass
import random


SHAPES = ("prim:sphere", "prim:cube", "prim:cylinder")
INTERIORS = ("prim:hollow", "prim:solid_filled")
MATERIALS = ("prim:elastic", "prim:rigid", "prim:brittle")
MASSES = ("prim:lightweight", "prim:heavy")
COLORS = ("prim:red", "prim:blue", "prim:orange")
BOUNDARIES = ("prim:closed_boundary", "prim:open_boundary")

QUERIES = (
    ("bounce", ("prim:collision",), lambda p: ("prim:elastic" in p) and ("prim:brittle" not in p)),
    ("roll", ("prim:planar",), lambda p: "prim:sphere" in p),
    ("stack", ("prim:planar",), lambda p: ("prim:cube" in p or "prim:cylinder" in p) and ("prim:rigid" in p)),
    ("fracture", ("prim:collision",), lambda p: "prim:brittle" in p),
    ("float", ("prim:water",), lambda p: ("prim:hollow" in p) and ("prim:closed_boundary" in p) and ("prim:lightweight" in p)),
)

# Hold out unseen (shape, material) combinations strictly for OOD generalization!
HELD_OUT_COMBOS = {
    ("prim:cylinder", "prim:elastic"),
    ("prim:sphere", "prim:brittle"),
    ("prim:cube", "prim:elastic"),
}


@dataclass(frozen=True)
class ObjectReasoningSample:
    entity_name: str
    primitives: tuple[str, ...]
    query_name: str
    context_primitives: tuple[str, ...]
    label: int  # 1 = YES, 0 = NO
    split: str  # "train", "iid", "ood"

    def to_text_pair(self) -> tuple[str, str]:
        props = " ".join(p.split(":", 1)[1] for p in self.primitives)
        ctx = " ".join(p.split(":", 1)[1] for p in self.context_primitives)
        prompt = f"OBJ {self.entity_name} PROPS {props} CTX {ctx} Q {self.query_name} ->"
        ans = "YES" if self.label == 1 else "NO"
        return prompt, ans


def generate_object_dataset(
    n_train: int = 320,
    n_iid: int = 128,
    n_ood: int = 160,
    seed: int = 42,
) -> list[ObjectReasoningSample]:
    """Generate balanced compositional object-reasoning dataset with strict OOD holdout."""
    rng = random.Random(seed)
    train_pool: list[ObjectReasoningSample] = []
    ood_pool: list[ObjectReasoningSample] = []

    idx = 0
    for shape in SHAPES:
        for interior in INTERIORS:
            for mat in MATERIALS:
                for mass in MASSES:
                    for boundary in BOUNDARIES:
                        color = rng.choice(COLORS)
                        prims = (shape, interior, mat, mass, boundary, color)
                        is_ood = (shape, mat) in HELD_OUT_COMBOS
                        for q_name, ctx, rule_fn in QUERIES:
                            idx += 1
                            label = int(rule_fn(set(prims)))
                            ent = f"ZORB_{idx}" if is_ood else f"OBJ_{idx}"
                            sample = ObjectReasoningSample(
                                entity_name=ent,
                                primitives=prims,
                                query_name=q_name,
                                context_primitives=ctx,
                                label=label,
                                split="ood" if is_ood else "train",
                            )
                            (ood_pool if is_ood else train_pool).append(sample)

    def _balanced_sample(pool: list[ObjectReasoningSample], k: int, split_name: str) -> list[ObjectReasoningSample]:
        pos = [s for s in pool if s.label == 1]
        neg = [s for s in pool if s.label == 0]
        rng.shuffle(pos)
        rng.shuffle(neg)
        half = k // 2
        chosen = []
        for i in range(half):
            p_s = pos[i % len(pos)]
            n_s = neg[i % len(neg)]
            chosen.append(ObjectReasoningSample(p_s.entity_name, p_s.primitives, p_s.query_name, p_s.context_primitives, p_s.label, split_name))
            chosen.append(ObjectReasoningSample(n_s.entity_name, n_s.primitives, n_s.query_name, n_s.context_primitives, n_s.label, split_name))
        rng.shuffle(chosen)
        return chosen

    rng.shuffle(train_pool)
    split_idx = max(n_iid, int(0.75 * len(train_pool)))
    tr_sub, iid_sub = train_pool[:split_idx], train_pool[split_idx:]
    if not iid_sub:
        iid_sub = train_pool[-n_iid:]
    return [
        *_balanced_sample(tr_sub, n_train, "train"),
        *_balanced_sample(iid_sub, n_iid, "iid"),
        *_balanced_sample(ood_pool, n_ood, "ood"),
    ]
