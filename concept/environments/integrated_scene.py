"""Integrated scene environment requiring binding + directed routing + learned rule + propagation (Genesis III.1 Phase 6.5).

Scene structure (E entities, each with P typed properties):
  - Roles: shape, color, material, boundary
  - Directed typed relationships between entities:
      * COLLIDES_WITH  (relevant causal channel!)
      * ADJACENT_TO    (distractor spatial relation — must be ignored!)
  - Ground-truth label = 1 iff there EXISTS a directed edge (u -> v) of type COLLIDES_WITH
    such that entity u satisfies the learned rule (elastic AND NOT brittle) AND entity v
    satisfies the target rule (rigid).

Every single component is strictly necessary:
  - Without binding (bag-of-primitives): fails because properties are split across entities!
  - Without relationship routing: fails because ADJACENT_TO distractors share the same entities!
  - Without rule learning: fails to identify elastic & NOT brittle -> rigid!
  - Without propagation: cannot combine source entity state u with destination entity state v!
"""

from dataclasses import dataclass
import random

from concept.ontology.schema import RelationType


SHAPES = ("prim:sphere", "prim:cube", "prim:cylinder")
COLORS = ("prim:red", "prim:blue", "prim:orange")
MATERIALS = ("prim:elastic", "prim:rigid", "prim:brittle")
BOUNDARIES = ("prim:closed_boundary", "prim:open_boundary")
ROLES = (SHAPES, COLORS, MATERIALS, BOUNDARIES)


@dataclass(frozen=True)
class IntegratedSceneSample:
    entities: tuple[tuple[str, ...], ...]             # E entities, each with 4 typed prims
    edges: tuple[tuple[int, int, RelationType], ...]  # directed typed edges
    label: int                                        # 1 = rebound occurs across COLLIDES_WITH
    split: str


def exact_integrated_oracle(
    entities: tuple[tuple[str, ...], ...],
    edges: tuple[tuple[int, int, RelationType], ...],
) -> int:
    for u, v, rel in edges:
        if rel != RelationType.CAUSES:
            continue
        eu, ev = entities[u], entities[v]
        u_ok = ("prim:elastic" in eu) and ("prim:brittle" not in eu)
        v_ok = "prim:rigid" in ev
        if u_ok and v_ok:
            return 1
    return 0


def generate_integrated_dataset(
    n_entities: int = 4,
    n_samples: int = 240,
    seed: int = 42,
    split: str = "train",
    exclude_pairs: set[tuple[str, str]] | None = None,
    require_pair: tuple[str, str] | None = None,
) -> list[IntegratedSceneSample]:
    """Generate constructively balanced scenes requiring binding + directed routing + rule."""
    rng = random.Random(seed)
    half = n_samples // 2
    out: list[IntegratedSceneSample] = []

    def _make_ent(mat: str | None = None, force_shape: str | None = None, force_color: str | None = None):
        for _ in range(32):
            sh = force_shape or rng.choice(SHAPES)
            co = force_color or rng.choice(COLORS)
            ma = mat or rng.choice(MATERIALS)
            bd = rng.choice(BOUNDARIES)
            if exclude_pairs and (sh, ma) in exclude_pairs:
                continue
            return (sh, co, ma, bd)
        return (rng.choice(SHAPES), rng.choice(COLORS), mat or rng.choice(MATERIALS), rng.choice(BOUNDARIES))

    # Positives: entity 0 (elastic) --CAUSES(collides)--> entity 1 (rigid)
    for _ in range(half):
        sh0 = require_pair[0] if require_pair else None
        ents = [
            _make_ent(mat="prim:elastic", force_shape=sh0),
            _make_ent(mat="prim:rigid"),
            *[_make_ent() for _ in range(n_entities - 2)],
        ]
        # Constructive distractor ADJACENT_TO edges + the causal edge
        edges = [(0, 1, RelationType.CAUSES)]
        for i in range(n_entities):
            for j in range(n_entities):
                if i != j and (i, j) != (0, 1) and rng.random() < 0.35:
                    edges.append((i, j, RelationType.RELATED_TO))
        perm = list(range(n_entities))
        rng.shuffle(perm)
        inv = {old: new for new, old in enumerate(perm)}
        shuf_ents = tuple(ents[old] for old in perm)
        shuf_edges = tuple((inv[u], inv[v], r) for u, v, r in edges)
        out.append(IntegratedSceneSample(shuf_ents, shuf_edges, exact_integrated_oracle(shuf_ents, shuf_edges), split))

    # Hard adversarial negatives:
    # Entities contain elastic AND rigid, BUT connected ONLY via distractor RELATED_TO,
    # OR CAUSES connects wrong materials (e.g. brittle -> rigid or elastic -> brittle)!
    for idx in range(half):
        sh0 = require_pair[0] if require_pair else None
        if idx % 2 == 0:
            # Elastic & rigid exist, connected ONLY by RELATED_TO distractor!
            ents = [
                _make_ent(mat="prim:elastic", force_shape=sh0),
                _make_ent(mat="prim:rigid"),
                _make_ent(mat="prim:brittle"),
                *[_make_ent(mat="prim:brittle") for _ in range(max(0, n_entities - 3))],
            ]
            edges = [
                (0, 1, RelationType.RELATED_TO),  # distractor!
                (2, 1, RelationType.CAUSES),      # wrong source (brittle -> rigid)
            ]
        else:
            # CAUSES connects reversed direction (rigid -> elastic)!
            ents = [
                _make_ent(mat="prim:elastic", force_shape=sh0),
                _make_ent(mat="prim:rigid"),
                *[_make_ent(mat="prim:brittle") for _ in range(n_entities - 2)],
            ]
            edges = [
                (1, 0, RelationType.CAUSES),      # wrong direction!
                (0, 1, RelationType.RELATED_TO),  # distractor!
            ]
        perm = list(range(n_entities))
        rng.shuffle(perm)
        inv = {old: new for new, old in enumerate(perm)}
        shuf_ents = tuple(ents[old] for old in perm)
        shuf_edges = tuple((inv[u], inv[v], r) for u, v, r in edges)
        assert exact_integrated_oracle(shuf_ents, shuf_edges) == 0
        out.append(IntegratedSceneSample(shuf_ents, shuf_edges, 0, split))

    rng.shuffle(out)
    return out
