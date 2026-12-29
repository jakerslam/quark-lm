"""Adaptive semantic resolution: Identity -> Minimal -> Expanded -> Active."""

from dataclasses import dataclass, field
from enum import Enum

from concept.ontology.registry import ConceptRegistry
from concept.ontology.schema import DerivedFact, RelationType, SemanticClass
from concept.operators.sets import ConceptualSetEngine


class ResolutionLevel(str, Enum):
    IDENTITY = "identity"
    MINIMAL = "minimal"
    EXPANDED = "expanded"
    ACTIVE = "active"


@dataclass
class CompositeConcept:
    uid: str
    components: tuple[str, ...]
    ordered: bool = False
    role_bindings: dict[str, str] = field(default_factory=dict)


@dataclass
class AdaptiveDescription:
    concept_id: str
    level: ResolutionLevel
    active_primitives: tuple[str, ...]
    derived_facts: tuple[DerivedFact, ...] = ()
    traversed_edges: int = 0
    truncated_by_budget: bool = False


QUERY_CLASS_RELEVANCE: dict[str, set[SemanticClass]] = {
    "bounce": {SemanticClass.MATERIAL, SemanticClass.DYNAMIC, SemanticClass.GEOMETRIC},
    "roll": {SemanticClass.GEOMETRIC, SemanticClass.DYNAMIC},
    "stack": {SemanticClass.GEOMETRIC, SemanticClass.MATERIAL, SemanticClass.DYNAMIC},
    "contain": {SemanticClass.GEOMETRIC, SemanticClass.TOPOLOGICAL, SemanticClass.SPATIAL, SemanticClass.QUANTITATIVE},
    "fracture": {SemanticClass.MATERIAL, SemanticClass.DYNAMIC},
    "float": {SemanticClass.GEOMETRIC, SemanticClass.TOPOLOGICAL, SemanticClass.QUANTITATIVE, SemanticClass.DYNAMIC},
}


class SemanticResolver:
    """Selectively expands concepts with cycle detection and expansion budgets."""

    def __init__(self, registry: ConceptRegistry) -> None:
        self.registry = registry
        self.set_engine = ConceptualSetEngine(registry)
        self._composite_cache: dict[tuple[str, bool, tuple[str, ...]], CompositeConcept] = {}

    def resolve(
        self,
        concept_id: str,
        level: ResolutionLevel = ResolutionLevel.ACTIVE,
        query: str = "",
        context_primitives: set[str] | None = None,
        max_primitives: int = 16,
        max_depth: int = 2,
    ) -> AdaptiveDescription:
        if level == ResolutionLevel.IDENTITY:
            return AdaptiveDescription(concept_id, level, ())

        if level == ResolutionLevel.MINIMAL:
            minimal, _ = self.set_engine.exact_minimal_description(concept_id)
            return AdaptiveDescription(concept_id, level, minimal[:max_primitives])

        concept = self.registry.concepts[concept_id]
        if level == ResolutionLevel.EXPANDED:
            visited: set[str] = set()
            collected = set(concept.primitive_ids)
            traversed = 0

            def _expand(cid: str, depth: int) -> None:
                nonlocal traversed
                if depth >= max_depth or cid in visited or len(collected) >= max_primitives:
                    return
                visited.add(cid)
                for edge in self.registry.neighbors(cid):
                    traversed += 1
                    if edge.target_id.startswith("prim:"):
                        collected.add(edge.target_id)
                    elif edge.target_id in self.registry.concepts:
                        collected.update(self.registry.concepts[edge.target_id].primitive_ids)
                        _expand(edge.target_id, depth + 1)

            _expand(concept_id, 0)
            prims = tuple(sorted(collected))
            facts = tuple(self.registry.derive_for_concept(concept_id, context_primitives))
            return AdaptiveDescription(
                concept_id, level, prims[:max_primitives], facts, traversed, len(prims) > max_primitives
            )

        # ACTIVE: activate only semantic classes & graph neighbors relevant to `query`.
        q_lower = query.lower()
        target_classes: set[SemanticClass] = set()
        for kw, classes in QUERY_CLASS_RELEVANCE.items():
            if kw in q_lower:
                target_classes |= classes
        if not target_classes:
            target_classes = {SemanticClass.GEOMETRIC, SemanticClass.MATERIAL, SemanticClass.DYNAMIC}

        active = []
        for pid in sorted(concept.primitive_ids):
            prim = self.registry.primitives.get(pid)
            if prim.semantic_class in target_classes:
                active.append(pid)
        facts = tuple(self.registry.derive_for_concept(concept_id, context_primitives))
        truncated = len(active) > max_primitives
        return AdaptiveDescription(concept_id, level, tuple(active[:max_primitives]), facts, 0, truncated)

    def compose(self, uid: str, *components: str, ordered: bool = False) -> CompositeConcept:
        key = (uid, ordered, components if ordered else tuple(sorted(components)))
        if key in self._composite_cache:
            return self._composite_cache[key]
        comp = CompositeConcept(uid=uid, components=tuple(components), ordered=ordered)
        self._composite_cache[key] = comp
        return comp
