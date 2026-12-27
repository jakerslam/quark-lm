"""Architecture-independent ontology schema for Quark Concept."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TruthStatus(str, Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"
    CONTEXT_DEPENDENT = "context_dependent"
    PROBABILISTIC = "probabilistic"
    DISPUTED = "disputed"


class SemanticClass(str, Enum):
    ENTITY = "entity"
    GEOMETRIC = "geometric"
    TOPOLOGICAL = "topological"
    SPATIAL = "spatial"
    QUANTITATIVE = "quantitative"
    LOGICAL = "logical"
    MATERIAL = "material"
    DYNAMIC = "dynamic"


class RelationType(str, Enum):
    IS_A = "IS_A"
    HAS_PROPERTY = "HAS_PROPERTY"
    PART_OF = "PART_OF"
    CONTAINS = "CONTAINS"
    CAUSES = "CAUSES"
    ENABLES = "ENABLES"
    REQUIRES = "REQUIRES"
    CONTRADICTS = "CONTRADICTS"
    EQUIVALENT_TO = "EQUIVALENT_TO"
    RELATED_TO = "RELATED_TO"
    TRANSFORMS_INTO = "TRANSFORMS_INTO"


@dataclass
class Primitive:
    uid: str
    name: str
    address: str
    semantic_class: SemanticClass
    definition: str
    aliases: tuple[str, ...] = ()
    license: str = "CC0-1.0"
    version: str = "1.0.0"


@dataclass
class TypedAttribute:
    semantic_class: SemanticClass
    attribute: str
    value: Any
    unit: str | None = None
    status: TruthStatus = TruthStatus.TRUE
    confidence: float = 1.0


@dataclass
class RelationshipEdge:
    source_id: str
    relation: RelationType
    target_id: str
    status: TruthStatus = TruthStatus.TRUE
    confidence: float = 1.0
    provenance: str = "curated"


@dataclass
class ConceptEntry:
    uid: str
    name: str
    address: str
    semantic_class: SemanticClass
    definition: str = ""
    aliases: list[str] = field(default_factory=list)
    parent_ids: list[str] = field(default_factory=list)
    primitive_ids: set[str] = field(default_factory=set)
    negative_primitive_ids: set[str] = field(default_factory=set)
    attributes: dict[str, TypedAttribute] = field(default_factory=dict)
    preconditions: list[str] = field(default_factory=list)
    consequences: list[str] = field(default_factory=list)
    exceptions: list[str] = field(default_factory=list)
    confidence: float = 1.0
    provenance: str = "curated_genesis"
    license: str = "CC0-1.0"
    version: int = 1

    def property_status(self, primitive_id: str) -> TruthStatus:
        if primitive_id in self.primitive_ids and primitive_id in self.negative_primitive_ids:
            return TruthStatus.DISPUTED
        if primitive_id in self.primitive_ids:
            return TruthStatus.TRUE
        if primitive_id in self.negative_primitive_ids:
            return TruthStatus.FALSE
        return TruthStatus.UNKNOWN


@dataclass(frozen=True)
class Rule:
    uid: str
    name: str
    required_primitives: tuple[str, ...]
    forbidden_primitives: tuple[str, ...] = ()
    consequence_primitive: str = ""
    consequence_relation: str | None = None
    status: TruthStatus = TruthStatus.PROBABILISTIC
    confidence: float = 0.95
    exceptions: tuple[str, ...] = ()
    provenance: str = "curated_genesis"


@dataclass(frozen=True)
class DerivedFact:
    subject_id: str
    conclusion: str
    premises: tuple[str, ...]
    rule_id: str
    exact: bool
    confidence: float
    registry_version: int
