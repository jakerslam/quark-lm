"""Deterministic Conceptual Set Engine and Formal Concept Analysis (FCA) utilities."""

from itertools import combinations
import math

from concept.ontology.registry import ConceptRegistry


class ConceptualSetEngine:
    """Inverted-index set operations and minimal distinguishing descriptions."""

    def __init__(self, registry: ConceptRegistry) -> None:
        self.registry = registry

    @property
    def universe(self) -> set[str]:
        return set(self.registry.concepts.keys())

    def extent(self, primitive_id: str) -> set[str]:
        """All concepts known to possess `primitive_id` (FCA extent)."""
        return {
            cid for cid, c in self.registry.concepts.items() if primitive_id in c.primitive_ids
        }

    def intent(self, concept_ids: set[str]) -> set[str]:
        """Primitives shared by every concept in `concept_ids` (FCA intent)."""
        if not concept_ids:
            return set()
        sets = [self.registry.concepts[cid].primitive_ids for cid in concept_ids]
        return set.intersection(*sets)

    def intersection(self, *primitive_ids: str) -> set[str]:
        if not primitive_ids:
            return self.universe
        result = self.extent(primitive_ids[0])
        for pid in primitive_ids[1:]:
            result = result & self.extent(pid)
        return result

    def union(self, *primitive_ids: str) -> set[str]:
        result: set[str] = set()
        for pid in primitive_ids:
            result = result | self.extent(pid)
        return result

    def difference(self, pos_primitive: str, neg_primitive: str) -> set[str]:
        return self.extent(pos_primitive) - self.extent(neg_primitive)

    def complement(self, primitive_id: str) -> set[str]:
        return self.universe - self.extent(primitive_id)

    def exact_minimal_description(self, target_cid: str, max_len: int = 4) -> tuple[tuple[str, ...], bool]:
        """Find a provably minimal set of primitives uniquely identifying `target_cid`."""
        target_prims = sorted(self.registry.concepts[target_cid].primitive_ids)
        for k in range(1, min(max_len, len(target_prims)) + 1):
            for combo in combinations(target_prims, k):
                if self.intersection(*combo) == {target_cid}:
                    return combo, True
        return tuple(target_prims), False

    def greedy_info_gain_description(self, target_cid: str) -> list[str]:
        """Select primitives maximizing ambiguity reduction toward `target_cid`."""
        candidates = self.universe
        target_prims = set(self.registry.concepts[target_cid].primitive_ids)
        chosen: list[str] = []
        while len(candidates) > 1:
            best_p = None
            best_gain = -1.0
            cur_entropy = math.log2(len(candidates))
            for pid in sorted(target_prims - set(chosen)):
                remaining = candidates & self.extent(pid)
                if 0 < len(remaining) < len(candidates):
                    gain = cur_entropy - math.log2(len(remaining))
                    if gain > best_gain:
                        best_gain = gain
                        best_p = pid
            if best_p is None:
                break
            chosen.append(best_p)
            candidates = candidates & self.extent(best_p)
        return chosen
