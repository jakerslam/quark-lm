"""Architecture-independent Concept Registry with knowledge graph & cache invalidation."""

from concept.ontology.addressing import SemanticAddressTree
from concept.ontology.primitive_tree import build_primitive_tree
from concept.ontology.schema import (
    ConceptEntry,
    DerivedFact,
    RelationshipEdge,
    RelationType,
    Rule,
    SemanticClass,
    TruthStatus,
)


class ConceptRegistry:
    """Stores concepts, typed relationships, rules, and versioned derivations."""

    def __init__(self, primitive_tier: int = 64) -> None:
        self.primitives: SemanticAddressTree = build_primitive_tree(primitive_tier)
        self.concepts: dict[str, ConceptEntry] = {}
        self.edges: list[RelationshipEdge] = []
        self.rules: dict[str, Rule] = {}
        self.version: int = 1
        self._derivation_cache: dict[tuple[str, frozenset[str]], tuple[DerivedFact, ...]] = {}

    def _invalidate(self) -> None:
        self.version += 1
        self._derivation_cache.clear()

    def add_concept(self, concept: ConceptEntry) -> None:
        self.concepts[concept.uid] = concept
        self._invalidate()

    def update_concept_primitives(self, uid: str, add: set[str] | None = None, remove: set[str] | None = None) -> None:
        c = self.concepts[uid]
        if add:
            c.primitive_ids |= add
        if remove:
            c.primitive_ids -= remove
        c.version += 1
        self._invalidate()

    def add_edge(self, edge: RelationshipEdge) -> None:
        self.edges.append(edge)
        self._invalidate()

    def add_rule(self, rule: Rule) -> None:
        self.rules[rule.uid] = rule
        self._invalidate()

    def neighbors(self, uid: str, relation: RelationType | None = None) -> list[RelationshipEdge]:
        return [
            e
            for e in self.edges
            if e.source_id == uid and (relation is None or e.relation == relation)
        ]

    def derive_for_concept(self, uid: str, context_primitives: set[str] | None = None) -> list[DerivedFact]:
        """Apply rules to a concept + optional context, caching by registry version."""
        ctx_key = frozenset(context_primitives or ())
        cache_key = (uid, ctx_key)
        cached = self._derivation_cache.get(cache_key)
        if cached is not None and all(f.registry_version == self.version for f in cached):
            return list(cached)

        concept = self.concepts[uid]
        active = set(concept.primitive_ids) | set(context_primitives or ())
        derived: list[DerivedFact] = []
        for rule in self.rules.values():
            if any(exc in active for exc in rule.exceptions):
                continue
            if all(req in active for req in rule.required_primitives) and not any(
                forb in active for forb in rule.forbidden_primitives
            ):
                derived.append(
                    DerivedFact(
                        subject_id=uid,
                        conclusion=rule.consequence_primitive,
                        premises=rule.required_primitives,
                        rule_id=rule.uid,
                        exact=(rule.status == TruthStatus.TRUE),
                        confidence=rule.confidence,
                        registry_version=self.version,
                    )
                )
        self._derivation_cache[cache_key] = tuple(derived)
        return list(derived)


def build_genesis_registry() -> ConceptRegistry:
    """Create the initial verifiable Genesis registry with curated concepts & rules."""
    reg = ConceptRegistry(primitive_tier=64)
    concepts = [
        ConceptEntry(
            uid="concept:basketball",
            name="basketball",
            address="1.1.1.1",
            semantic_class=SemanticClass.ENTITY,
            definition="Inflated elastic spherical ball used in basketball.",
            primitive_ids={
                "prim:sphere", "prim:curved", "prim:symmetric", "prim:hollow",
                "prim:elastic", "prim:rubber", "prim:inflated", "prim:orange",
                "prim:medium_size", "prim:lightweight", "prim:sport_equipment",
            },
            negative_primitive_ids={"prim:rigid", "prim:brittle", "prim:planar"},
        ),
        ConceptEntry(
            uid="concept:steel_cube",
            name="steel_cube",
            address="1.1.2.1",
            semantic_class=SemanticClass.ENTITY,
            definition="Solid rigid metallic cube.",
            primitive_ids={
                "prim:cube", "prim:planar", "prim:symmetric", "prim:solid_filled",
                "prim:rigid", "prim:metal", "prim:opaque", "prim:heavy", "prim:medium_size",
            },
            negative_primitive_ids={"prim:elastic", "prim:inflated", "prim:hollow"},
        ),
        ConceptEntry(
            uid="concept:glass_marble",
            name="glass_marble",
            address="1.1.1.2",
            semantic_class=SemanticClass.ENTITY,
            definition="Small solid brittle transparent glass sphere.",
            primitive_ids={
                "prim:sphere", "prim:curved", "prim:solid_filled", "prim:brittle",
                "prim:glass", "prim:transparent", "prim:small", "prim:blue",
            },
            negative_primitive_ids={"prim:elastic", "prim:hollow", "prim:inflated"},
        ),
        ConceptEntry(
            uid="concept:cardboard_box",
            name="cardboard_box",
            address="1.1.2.2",
            semantic_class=SemanticClass.ENTITY,
            definition="Hollow cubic container with an open top.",
            primitive_ids={
                "prim:cube", "prim:planar", "prim:hollow", "prim:container",
                "prim:open_boundary", "prim:wood", "prim:lightweight", "prim:medium_size",
            },
            negative_primitive_ids={"prim:sphere", "prim:inflated"},
        ),
        ConceptEntry(
            uid="concept:rubber_ball",
            name="rubber_ball",
            address="1.1.1.3",
            semantic_class=SemanticClass.ENTITY,
            definition="Small solid elastic red rubber sphere.",
            primitive_ids={
                "prim:sphere", "prim:curved", "prim:solid_filled", "prim:elastic",
                "prim:rubber", "prim:red", "prim:small", "prim:lightweight",
            },
            negative_primitive_ids={"prim:rigid", "prim:brittle", "prim:inflated"},
        ),
        ConceptEntry(
            uid="concept:wooden_block",
            name="wooden_block",
            address="1.1.2.3",
            semantic_class=SemanticClass.ENTITY,
            definition="Solid wooden toy cube.",
            primitive_ids={
                "prim:cube", "prim:planar", "prim:solid_filled", "prim:rigid",
                "prim:wood", "prim:blue", "prim:small", "prim:lightweight",
            },
            negative_primitive_ids={"prim:elastic", "prim:hollow", "prim:brittle"},
        ),
    ]
    for c in concepts:
        reg.add_concept(c)

    # Cross-branch semantic graph edges (Tree for classification, Graph for cross-branch relations)
    reg.add_edge(RelationshipEdge("prim:elastic", RelationType.ENABLES, "prim:rebound_capable"))
    reg.add_edge(RelationshipEdge("prim:sphere", RelationType.ENABLES, "prim:rollable"))
    reg.add_edge(RelationshipEdge("prim:planar", RelationType.ENABLES, "prim:stackable"))
    reg.add_edge(RelationshipEdge("prim:brittle", RelationType.CAUSES, "prim:fragile_impact"))

    # Reusable conceptual rules (never tied to specific entity IDs!)
    rules = [
        Rule(
            uid="rule:elastic_rebound",
            name="Elastic Rebound",
            required_primitives=("prim:elastic", "prim:collision"),
            forbidden_primitives=("prim:brittle",),
            consequence_primitive="prim:rebound_capable",
            status=TruthStatus.PROBABILISTIC,
            confidence=0.95,
        ),
        Rule(
            uid="rule:sphere_rolls",
            name="Spherical Rolling",
            required_primitives=("prim:sphere",),
            consequence_primitive="prim:rollable",
            status=TruthStatus.TRUE,
            confidence=1.0,
        ),
        Rule(
            uid="rule:cube_stacks",
            name="Cube Stacking",
            required_primitives=("prim:cube", "prim:rigid"),
            consequence_primitive="prim:stackable",
            status=TruthStatus.TRUE,
            confidence=1.0,
        ),
        Rule(
            uid="rule:cylinder_stacks",
            name="Cylinder Stacking",
            required_primitives=("prim:cylinder", "prim:rigid"),
            consequence_primitive="prim:stackable",
            status=TruthStatus.TRUE,
            confidence=1.0,
        ),
        Rule(
            uid="rule:brittle_fracture",
            name="Brittle Impact Fracture",
            required_primitives=("prim:brittle", "prim:collision"),
            consequence_primitive="prim:fragile_impact",
            status=TruthStatus.PROBABILISTIC,
            confidence=0.9,
        ),
        Rule(
            uid="rule:buoyant_hollow",
            name="Hollow Buoyancy",
            required_primitives=("prim:hollow", "prim:closed_boundary", "prim:lightweight"),
            consequence_primitive="prim:buoyant",
            status=TruthStatus.PROBABILISTIC,
            confidence=0.85,
        ),
    ]
    for r in rules:
        reg.add_rule(r)
    return reg
