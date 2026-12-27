"""Exact logical contradiction, substitution, and multi-hop graph inference."""

from collections import deque

from concept.ontology.schema import ConceptEntry, TruthStatus


def detect_contradictions(concept: ConceptEntry, observed_primitives: set[str] | None = None) -> list[str]:
    """Return any primitives asserted both TRUE and FALSE on `concept` + observations."""
    pos = set(concept.primitive_ids) | set(observed_primitives or ())
    overlap = sorted(pos & concept.negative_primitive_ids)
    return overlap


def query_truth(concept: ConceptEntry, primitive_id: str) -> TruthStatus:
    """Explicit open-world truth query (missing is UNKNOWN, never FALSE)."""
    return concept.property_status(primitive_id)


def multi_hop_reachable(edges: list[tuple[str, str]], start: str, goal: str) -> bool:
    """Exact BFS reachability over directed edges."""
    if start == goal:
        return True
    adj: dict[str, list[str]] = {}
    for src, dst in edges:
        adj.setdefault(src, []).append(dst)
    seen = {start}
    q = deque([start])
    while q:
        cur = q.popleft()
        for nxt in adj.get(cur, ()):
            if nxt == goal:
                return True
            if nxt not in seen:
                seen.add(nxt)
                q.append(nxt)
    return False
