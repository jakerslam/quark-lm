"""Fortified Genesis II binding benchmark: unique, shuffled, variable entities & arity."""

from dataclasses import dataclass
import random


SHAPES = ("prim:sphere", "prim:cube", "prim:cylinder")
COLORS = ("prim:red", "prim:blue", "prim:orange")
MATERIALS = ("prim:elastic", "prim:rigid", "prim:brittle")
SIZES = ("prim:small", "prim:large")
ROLES = (SHAPES, COLORS, MATERIALS, SIZES)


@dataclass(frozen=True)
class FortifiedSceneSample:
    entities: tuple[tuple[str, ...], ...]   # E entities, each with 4 typed primitives
    query_prims: tuple[str, ...]            # arity Q in {2, 3, 4}
    target_entity_idx: int                  # -1 for negative
    label: int                              # 1 if EXISTS entity containing all query_prims
    split: str


def _scene_signature(entities: tuple[tuple[str, ...], ...], query_prims: tuple[str, ...]) -> tuple:
    return (tuple(sorted(entities)), tuple(sorted(query_prims)))


def generate_fortified_binding(
    n_entities: int = 4,
    query_arity: int = 2,
    n_samples: int = 200,
    seed: int = 101,
    split: str = "train",
    exclude_pairs: set[tuple[str, str]] | None = None,
    require_pair: tuple[str, str] | None = None,
) -> list[FortifiedSceneSample]:
    """Generate unique, balanced, order-randomized scenes where positive targets ANY entity."""
    if query_arity < 2 or query_arity > len(ROLES):
        raise ValueError("query_arity must be in [2, 4]")
    rng = random.Random(seed)
    seen: set[tuple] = set()
    pos: list[FortifiedSceneSample] = []
    neg: list[FortifiedSceneSample] = []
    half = n_samples // 2
    max_attempts = n_samples * 50

    for _ in range(max_attempts):
        if len(pos) >= half and len(neg) >= half:
            break
        ents = [tuple(rng.choice(role) for role in ROLES) for _ in range(n_entities)]
        # Choose which entity to build a positive/adversarial query from
        tgt_idx = rng.randrange(n_entities)
        role_idxs = sorted(rng.sample(range(len(ROLES)), query_arity))
        q_pos = tuple(ents[tgt_idx][ri] for ri in role_idxs)

        if require_pair is not None:
            pair = (ents[tgt_idx][0], ents[tgt_idx][1])
            if pair != require_pair:
                continue
        if exclude_pairs is not None:
            if any((e[0], e[1]) in exclude_pairs for e in ents):
                continue

        # Try positive
        if len(pos) < half:
            ents_t = tuple(ents)
            sig = _scene_signature(ents_t, q_pos)
            if sig not in seen:
                seen.add(sig)
                pos.append(FortifiedSceneSample(ents_t, q_pos, tgt_idx, 1, split))
                continue

        # Try adversarial negative: swap one queried role with another entity's value
        # so ALL queried primitives still exist somewhere in the scene (defeats bag-of-words!).
        if len(neg) < half and n_entities >= 2:
            other_idx = rng.choice([i for i in range(n_entities) if i != tgt_idx])
            swap_pos = rng.randrange(query_arity)
            swap_role = role_idxs[swap_pos]
            alt_val = ents[other_idx][swap_role]
            if alt_val == q_pos[swap_pos]:
                continue
            q_neg_list = list(q_pos)
            q_neg_list[swap_pos] = alt_val
            q_neg = tuple(q_neg_list)
            # Ensure NO entity satisfies the swapped negative query.
            if any(all(qp in e for qp in q_neg) for e in ents):
                continue
            ents_t = tuple(ents)
            sig = _scene_signature(ents_t, q_neg)
            if sig not in seen:
                seen.add(sig)
                neg.append(FortifiedSceneSample(ents_t, q_neg, -1, 0, split))

    out = pos + neg
    rng.shuffle(out)
    return out
