"""Typed connection schema and lifecycle states for white-matter graphs."""

from dataclasses import dataclass
from enum import Enum

from concept.ontology.schema import RelationType


class EdgeLifecycle(str, Enum):
    UNEXPLORED = "unexplored"
    CANDIDATE = "candidate"
    ESTABLISHED = "established"
    CONSOLIDATED = "consolidated"
    DORMANT = "dormant"
    PRUNED = "pruned"


@dataclass
class TypedEdge:
    src_idx: int
    dst_idx: int
    relation: RelationType
    semantic_confidence: float = 1.0   # Validity — separate from activation frequency!
    usage_count: int = 0
    lifecycle: EdgeLifecycle = EdgeLifecycle.CANDIDATE
    provenance: str = "semantic_init"
