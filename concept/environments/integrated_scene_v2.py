"""Shortcut-free counterfactual integrated scene environment (AutoResearch Cycle 2, Phase 1).

Every positive scene is paired with an EXACT counterfactual negative scene that preserves:
  - Identical entity identities & counts
  - Identical primitive & material counts
  - Identical edge count & relation-type counts
  - Identical input length & out/in-degree distribution

Only the directed relationship assignment changes (swapping `CAUSES` and `RELATED_TO`
between elastic entity A and brittle entity C), guaranteeing every superficial shortcut
predictor sits at exact chance (0.500)! Counterfactual pairs stay in the same split.
"""

from dataclasses import dataclass
import random

from concept.environments.integrated_scene import (
    BOUNDARIES,
    COLORS,
    MATERIALS,
    SHAPES,
    IntegratedSceneSample,
    exact_integrated_oracle,
)
from concept.ontology.schema import RelationType


def _make_ent(rng: random.Random, mat: str, force_shape: str | None = None, exclude_pairs=None) -> tuple[str, ...]:
    for _ in range(32):
        sh = force_shape or rng.choice(SHAPES)
        co = rng.choice(COLORS)
        bd = rng.choice(BOUNDARIES)
        if exclude_pairs and (sh, mat) in exclude_pairs:
            continue
        return (sh, co, mat, bd)
    return (rng.choice(SHAPES), rng.choice(COLORS), mat, rng.choice(BOUNDARIES))


def generate_counterfactual_integrated_dataset(
    n_pairs: int = 120,
    seed: int = 42,
    split: str = "train",
    exclude_pairs: set[tuple[str, str]] | None = None,
    require_pair: tuple[str, str] | None = None,
) -> list[IntegratedSceneSample]:
    """Generate `2 * n_pairs` strictly matched counterfactual scenes (50/50 exact balance)."""
    rng = random.Random(seed)
    out: list[IntegratedSceneSample] = []

    for _ in range(n_pairs):
        sh0 = require_pair[0] if require_pair else None
        # Fixed 4-entity template: 0=elastic, 1=rigid, 2=brittle, 3=brittle
        # (No extra elastic/rigid distractors that could accidentally satisfy swapped CAUSES!)
        ents = [
            _make_ent(rng, "prim:elastic", force_shape=sh0, exclude_pairs=None if require_pair else exclude_pairs),
            _make_ent(rng, "prim:rigid", exclude_pairs=exclude_pairs),
            _make_ent(rng, "prim:brittle", exclude_pairs=exclude_pairs),
            _make_ent(rng, "prim:brittle", exclude_pairs=exclude_pairs),
        ]
        # Base positive edge set: 1 CAUSES edge + 3 RELATED_TO edges (exact degree preserved on swap!)
        pos_edges = [
            (0, 1, RelationType.CAUSES),      # elastic -> rigid (REBOUND = 1)
            (2, 1, RelationType.RELATED_TO),  # brittle - rigid
            (3, 2, RelationType.RELATED_TO),  # brittle - brittle
            (0, 3, RelationType.RELATED_TO),  # elastic - brittle
        ]
        # Exact counterfactual swap: swap relation types of (0,1) and (2,1)!
        # IDENTICAL entities, edge count (4), CAUSES count (1), RELATED_TO count (3),
        # AND identical out-degree/in-degree for EVERY single node!
        neg_edges = [
            (0, 1, RelationType.RELATED_TO),  # elastic - rigid
            (2, 1, RelationType.CAUSES),      # brittle -> rigid (NO REBOUND = 0)
            (3, 2, RelationType.RELATED_TO),  # brittle - brittle
            (0, 3, RelationType.RELATED_TO),  # elastic - brittle
        ]

        # Independently permute node ordering & edge ordering for BOTH scenes
        for edges, expected_y in ((pos_edges, 1), (neg_edges, 0)):
            perm = [0, 1, 2, 3]
            rng.shuffle(perm)
            inv = {old: new for new, old in enumerate(perm)}
            shuf_ents = tuple(ents[old] for old in perm)
            shuf_edges = [(inv[u], inv[v], r) for u, v, r in edges]
            rng.shuffle(shuf_edges)
            shuf_edges_t = tuple(shuf_edges)
            assert exact_integrated_oracle(shuf_ents, shuf_edges_t) == expected_y
            out.append(IntegratedSceneSample(shuf_ents, shuf_edges_t, expected_y, split))

    rng.shuffle(out)
    return out
