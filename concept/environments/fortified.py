"""Fortified Genesis II/III binding benchmark with constructive adversarial generation.

Guarantees exact class balance across arbitrary entity counts (2..128+) and query arities
(1..4 default, extensible to 8 roles), canonical deduplication within and across splits,
independent exact-oracle verification, and full dataset statistics.
"""

from collections import Counter
from dataclasses import dataclass
import random


SHAPES = ("prim:sphere", "prim:cube", "prim:cylinder")
COLORS = ("prim:red", "prim:blue", "prim:orange")
MATERIALS = ("prim:elastic", "prim:rigid", "prim:brittle")
SIZES = ("prim:small", "prim:large")
ROLES = (SHAPES, COLORS, MATERIALS, SIZES)

# Extended 8-role pool using existing ontology primitives for arity stress tests (Q=1..8)
INTERIORS = ("prim:hollow", "prim:solid_filled")
MASSES = ("prim:lightweight", "prim:heavy")
BOUNDARIES = ("prim:closed_boundary", "prim:open_boundary")
CONTEXTS = ("prim:collision", "prim:planar", "prim:adjacent")
EXTENDED_ROLES = (SHAPES, COLORS, MATERIALS, SIZES, INTERIORS, MASSES, BOUNDARIES, CONTEXTS)


@dataclass(frozen=True)
class FortifiedSceneSample:
    entities: tuple[tuple[str, ...], ...]   # E entities, each with P typed primitives
    query_prims: tuple[str, ...]            # arity Q >= 1
    target_entity_idx: int                  # -1 for negative
    label: int                              # 1 if EXISTS entity containing all query_prims
    split: str


def exact_binding_oracle(entities: tuple[tuple[str, ...], ...], query_prims: tuple[str, ...]) -> int:
    """Independent exact oracle: 1 iff some single entity contains all query primitives."""
    if not query_prims:
        return 0
    return int(any(all(q in e for q in query_prims) for e in entities))


def _scene_signature(entities: tuple[tuple[str, ...], ...], query_prims: tuple[str, ...]) -> tuple:
    return (tuple(sorted(entities)), tuple(sorted(query_prims)))


def _entity_pair_forbidden(entity: tuple[str, ...], exclude_pairs: set[tuple[str, str]] | None) -> bool:
    if not exclude_pairs or len(entity) < 2:
        return False
    return (entity[0], entity[1]) in exclude_pairs


def _sample_entity(
    rng: random.Random,
    roles: tuple[tuple[str, ...], ...],
    exclude_pairs: set[tuple[str, str]] | None = None,
    forced: dict[int, str] | None = None,
    forbid_all_of: dict[int, str] | None = None,
) -> tuple[str, ...] | None:
    """Sample a single valid entity satisfying role constraints without rejection storms."""
    for _ in range(32):
        ent = [forced[ri] if (forced and ri in forced) else rng.choice(role) for ri, role in enumerate(roles)]
        if forbid_all_of and all(ent[ri] == val for ri, val in forbid_all_of.items()):
            # Flip one non-forced role in forbid_all_of to break full match constructively
            breakable = [ri for ri in forbid_all_of if not (forced and ri in forced) and len(roles[ri]) > 1]
            if not breakable:
                return None
            ri = rng.choice(breakable)
            alts = [v for v in roles[ri] if v != forbid_all_of[ri]]
            ent[ri] = rng.choice(alts)
        ent_t = tuple(ent)
        if _entity_pair_forbidden(ent_t, exclude_pairs):
            continue
        return ent_t
    return None


def _construct_positive_scene(
    rng: random.Random,
    n_entities: int,
    roles: tuple[tuple[str, ...], ...],
    query_arity: int,
    exclude_pairs: set[tuple[str, str]] | None = None,
    require_pair: tuple[str, str] | None = None,
) -> tuple[tuple[tuple[str, ...], ...], tuple[str, ...], int] | None:
    if require_pair is not None:
        forced_tgt = {0: require_pair[0], 1: require_pair[1]}
        remaining_roles = [ri for ri in range(2, len(roles))]
        extra_count = max(0, query_arity - 2)
        if extra_count > len(remaining_roles):
            return None
        role_idxs = sorted([0, 1, *rng.sample(remaining_roles, extra_count)]) if query_arity >= 2 else [0]
        if query_arity == 1:
            forced_tgt = {0: require_pair[0]}
    else:
        role_idxs = sorted(rng.sample(range(len(roles)), query_arity))
        forced_tgt = {}

    tgt_ent = _sample_entity(rng, roles, exclude_pairs=None if require_pair else exclude_pairs, forced=forced_tgt)
    if tgt_ent is None:
        return None
    q_pos = tuple(tgt_ent[ri] for ri in role_idxs)

    ents: list[tuple[str, ...]] = [tgt_ent]
    for _ in range(n_entities - 1):
        d = _sample_entity(rng, roles, exclude_pairs=exclude_pairs)
        if d is None:
            return None
        ents.append(d)

    order = list(range(n_entities))
    rng.shuffle(order)
    shuffled = tuple(ents[i] for i in order)
    tgt_idx = order.index(0)
    return shuffled, q_pos, tgt_idx


def _construct_negative_scene(
    rng: random.Random,
    n_entities: int,
    roles: tuple[tuple[str, ...], ...],
    query_arity: int,
    exclude_pairs: set[tuple[str, str]] | None = None,
    require_pair: tuple[str, str] | None = None,
) -> tuple[tuple[tuple[str, ...], ...], tuple[str, ...]] | None:
    if query_arity == 1:
        role_idx = 0 if require_pair is not None else rng.randrange(len(roles))
        q_val = require_pair[0] if require_pair is not None else rng.choice(roles[role_idx])
        if len(roles[role_idx]) < 2:
            return None
        q_neg = (q_val,)
        forbid = {role_idx: q_val}
        ents: list[tuple[str, ...]] = []
        for _ in range(n_entities):
            d = _sample_entity(rng, roles, exclude_pairs=exclude_pairs, forbid_all_of=forbid)
            if d is None:
                return None
            ents.append(d)
        rng.shuffle(ents)
        return tuple(ents), q_neg

    if n_entities < 2:
        return None

    # Pick query primitives
    if require_pair is not None:
        remaining_roles = [ri for ri in range(2, len(roles))]
        extra_count = max(0, query_arity - 2)
        if extra_count > len(remaining_roles):
            return None
        role_idxs = sorted([0, 1, *rng.sample(remaining_roles, extra_count)])
        q_map = {0: require_pair[0], 1: require_pair[1]}
        for ri in role_idxs:
            if ri not in q_map:
                q_map[ri] = rng.choice(roles[ri])
    else:
        role_idxs = sorted(rng.sample(range(len(roles)), query_arity))
        q_map = {ri: rng.choice(roles[ri]) for ri in role_idxs}
    q_neg = tuple(q_map[ri] for ri in role_idxs)

    # Constructively guarantee EVERY queried primitive appears in at least one entity,
    # while NO single entity satisfies ALL queried primitives!
    ents_list: list[tuple[str, ...]] = []
    # Entity 0 gets a strict non-empty subset (all except the last role)
    split_at = max(1, len(role_idxs) - 1)
    first_roles = role_idxs[:split_at]
    second_roles = role_idxs[split_at:]

    forced_0 = {ri: q_map[ri] for ri in first_roles}
    # Force at least one role from second_roles to differ
    e0 = _sample_entity(rng, roles, exclude_pairs=exclude_pairs, forced=forced_0, forbid_all_of=q_map)
    if e0 is None:
        return None
    ents_list.append(e0)

    forced_1 = {ri: q_map[ri] for ri in second_roles}
    e1 = _sample_entity(rng, roles, exclude_pairs=exclude_pairs, forced=forced_1, forbid_all_of=q_map)
    if e1 is None:
        return None
    ents_list.append(e1)

    # Remaining entities are distractors explicitly forbidden from matching all q_map roles
    for _ in range(n_entities - 2):
        d = _sample_entity(rng, roles, exclude_pairs=exclude_pairs, forbid_all_of=q_map)
        if d is None:
            return None
        ents_list.append(d)

    rng.shuffle(ents_list)
    return tuple(ents_list), q_neg


def generate_fortified_binding(
    n_entities: int = 4,
    query_arity: int = 2,
    n_samples: int = 200,
    seed: int = 101,
    split: str = "train",
    exclude_pairs: set[tuple[str, str]] | None = None,
    require_pair: tuple[str, str] | None = None,
    roles: tuple[tuple[str, ...], ...] = ROLES,
    existing_sigs: set[tuple] | None = None,
    return_stats: bool = False,
) -> list[FortifiedSceneSample] | tuple[list[FortifiedSceneSample], dict]:
    """Constructively generate strictly balanced, deduplicated, oracle-verified scenes."""
    if query_arity < 1 or query_arity > len(roles):
        raise ValueError(f"query_arity must be in [1, {len(roles)}]")
    rng = random.Random(seed)
    seen: set[tuple] = existing_sigs if existing_sigs is not None else set()
    pos: list[FortifiedSceneSample] = []
    neg: list[FortifiedSceneSample] = []
    half = n_samples // 2
    max_attempts = max(200, n_samples * 40)
    attempts = 0
    rejections = 0

    while len(pos) < half and attempts < max_attempts:
        attempts += 1
        built = _construct_positive_scene(rng, n_entities, roles, query_arity, exclude_pairs, require_pair)
        if built is None:
            rejections += 1
            continue
        ents_t, q_pos, tgt_idx = built
        if exact_binding_oracle(ents_t, q_pos) != 1:
            rejections += 1
            continue
        sig = _scene_signature(ents_t, q_pos)
        if sig in seen:
            rejections += 1
            continue
        seen.add(sig)
        pos.append(FortifiedSceneSample(ents_t, q_pos, tgt_idx, 1, split))

    while len(neg) < half and attempts < max_attempts:
        attempts += 1
        built = _construct_negative_scene(rng, n_entities, roles, query_arity, exclude_pairs, require_pair)
        if built is None:
            rejections += 1
            continue
        ents_t, q_neg = built
        if exact_binding_oracle(ents_t, q_neg) != 0:
            rejections += 1
            continue
        sig = _scene_signature(ents_t, q_neg)
        if sig in seen:
            rejections += 1
            continue
        seen.add(sig)
        neg.append(FortifiedSceneSample(ents_t, q_neg, -1, 0, split))

    out = pos + neg
    rng.shuffle(out)
    if return_stats:
        stats = compute_dataset_stats(out, attempts=attempts, rejections=rejections)
        return out, stats
    return out


def compute_dataset_stats(
    samples: list[FortifiedSceneSample],
    train_sigs: set[tuple] | None = None,
    attempts: int = 0,
    rejections: int = 0,
) -> dict:
    sigs = [_scene_signature(s.entities, s.query_prims) for s in samples]
    scene_sigs = [tuple(sorted(s.entities)) for s in samples]
    pos_count = sum(s.label == 1 for s in samples)
    neg_count = len(samples) - pos_count
    overlap = sum(sig in train_sigs for sig in sigs) if train_sigs is not None else 0
    q_counts = Counter(s.query_prims for s in samples)
    return {
        "total_samples": len(samples),
        "unique_samples": len(set(sigs)),
        "unique_scenes": len(set(scene_sigs)),
        "pos_count": pos_count,
        "neg_count": neg_count,
        "pos_ratio": round(pos_count / max(1, len(samples)), 4),
        "train_eval_overlap": overlap,
        "unique_queries": len(q_counts),
        "attempts": attempts,
        "rejection_rate": round(rejections / max(1, attempts), 4) if attempts else 0.0,
    }
