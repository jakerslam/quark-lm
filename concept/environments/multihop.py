"""Multi-hop conceptual reasoning environment (Genesis III Phase 4).

Distinguishes TRUE (reachable via positive chain), FALSE (explicitly negated target),
and UNPROVABLE (neither reachable nor negated) across arbitrary chain depths.
"""

from dataclasses import dataclass
import random


LABEL_FALSE = 0
LABEL_TRUE = 1
LABEL_UNPROVABLE = 2


@dataclass(frozen=True)
class MultiHopSample:
    num_nodes: int
    edges: tuple[tuple[int, int], ...]  # directed edges u -> v
    src: int
    dst: int
    hops: int                           # shortest path length, -1 if unreachable
    label: int                          # 0=FALSE, 1=TRUE, 2=UNPROVABLE
    split: str


def _exact_reachable(num_nodes: int, edges: tuple[tuple[int, int], ...], src: int, dst: int) -> int:
    """BFS oracle returning shortest hop count or -1 if unreachable."""
    adj: list[list[int]] = [[] for _ in range(num_nodes)]
    for u, v in edges:
        adj[u].append(v)
    dist = [-1] * num_nodes
    dist[src] = 0
    queue = [src]
    for u in queue:
        if u == dst:
            return dist[u]
        for v in adj[u]:
            if dist[v] == -1:
                dist[v] = dist[u] + 1
                queue.append(v)
    return -1


def generate_multihop_dataset(
    n_samples: int = 120,
    min_depth: int = 1,
    max_depth: int = 3,
    n_distractors: int = 4,
    seed: int = 42,
    split: str = "train",
    include_unprovable: bool = True,
) -> list[MultiHopSample]:
    """Generate balanced multi-hop reachability problems with exact BFS oracle."""
    rng = random.Random(seed)
    n_classes = 3 if include_unprovable else 2
    per_class = n_samples // n_classes
    out: list[MultiHopSample] = []

    for cls in ([LABEL_TRUE, LABEL_FALSE, LABEL_UNPROVABLE] if include_unprovable else [LABEL_TRUE, LABEL_FALSE]):
        for _ in range(per_class):
            depth = rng.randint(min_depth, max_depth)
            num_nodes = depth + 1 + n_distractors
            perm = list(range(num_nodes))
            rng.shuffle(perm)
            chain = perm[: depth + 1]
            distractors = perm[depth + 1 :]
            edges: list[tuple[int, int]] = [(chain[i], chain[i + 1]) for i in range(depth)]
            # Add distractor edges that never bridge the disconnected target
            for i in range(len(distractors) - 1):
                if rng.random() < 0.6:
                    edges.append((distractors[i], distractors[i + 1]))
            src = chain[0]
            if cls == LABEL_TRUE:
                dst = chain[-1]
                hops = _exact_reachable(num_nodes, tuple(edges), src, dst)
                assert hops == depth
            else:
                # Pick unreachable distractor node
                dst = distractors[-1] if distractors else chain[0]
                hops = _exact_reachable(num_nodes, tuple(edges), src, dst)
                if hops != -1:
                    continue
            rng.shuffle(edges)
            out.append(MultiHopSample(num_nodes, tuple(edges), src, dst, hops, cls, split))

    rng.shuffle(out)
    return out
