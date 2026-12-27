"""Native Conceptual Token Network (Cycle 10, Phase II — Architecture C & D).

Represents knowledge through compact immutable `ConceptToken` identities connected by
typed directed edges and higher-order `RuleNode` hyperedges (preserving multi-premise
conjunctions, negation, and exceptions — never reducing conjunctions to faulty pairwise edges).

Includes honest instrumentation (`TraversalStats`) counting every node visited, edge
traversed, and rule evaluated.
"""

from collections import deque
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class ConceptToken:
    immutable_id: str
    semantic_type: str = "concept"
    lexical_refs: dict[str, str] = field(default_factory=dict)  # lang -> word
    provenance: str = "supplied"
    partition: str = "default"


@dataclass
class TypedConnection:
    src_id: str
    relation: str
    dst_id: str
    confidence: float = 1.0
    provenance: str = "supplied"


@dataclass
class HyperRuleNode:
    """Higher-order rule hyperedge preserving conjunction, negation, and exceptions."""
    rule_id: str
    premises: frozenset[str]
    neg_premises: frozenset[str] = field(default_factory=frozenset)
    exceptions: frozenset[str] = field(default_factory=frozenset)
    conclusion: str = ""
    compute_fn: Callable[[dict], object] | None = None
    partition: str = "default"
    provenance: str = "supplied"

    def matches(self, facts: set[str]) -> bool:
        if not self.premises.issubset(facts):
            return False
        if not self.neg_premises.isdisjoint(facts):
            return False
        if self.exceptions and self.exceptions.issubset(facts):
            return False
        return True


@dataclass
class TraversalStats:
    nodes_visited: int = 0
    edges_traversed: int = 0
    rules_examined: int = 0
    rules_fired: int = 0
    partitions_loaded: int = 0


class ConceptTokenNetwork:
    """Logically unified conceptual token network with optional physical partition tracking."""

    def __init__(self) -> None:
        self.tokens: dict[str, ConceptToken] = {}
        self.out_edges: dict[str, list[TypedConnection]] = {}
        self.in_edges: dict[str, list[TypedConnection]] = {}
        self.rules: dict[str, HyperRuleNode] = {}
        # Secondary inverted index: premise_token_id -> list[rule_id]
        self.premise_to_rules: dict[str, list[str]] = {}
        # Partition manifest: partition_name -> set of token/rule ids
        self.partitions: dict[str, set[str]] = {}

    def register_token(self, tok: ConceptToken) -> None:
        self.tokens[tok.immutable_id] = tok
        self.partitions.setdefault(tok.partition, set()).add(tok.immutable_id)

    def connect(self, src_id: str, relation: str, dst_id: str, confidence: float = 1.0) -> None:
        conn = TypedConnection(src_id, relation, dst_id, confidence)
        self.out_edges.setdefault(src_id, []).append(conn)
        self.in_edges.setdefault(dst_id, []).append(conn)

    def add_rule(self, rule: HyperRuleNode) -> None:
        self.rules[rule.rule_id] = rule
        for p in rule.premises:
            self.premise_to_rules.setdefault(p, []).append(rule.rule_id)
        self.partitions.setdefault(rule.partition, set()).add(rule.rule_id)

    def deduce_reachable(
        self,
        initial_facts: set[str],
        target: str,
        max_evals: int = 100_000,
    ) -> tuple[str, TraversalStats]:
        """Event-driven hyperedge activation from active concept tokens (never scans whole store)."""
        stats = TraversalStats()
        facts = set(initial_facts)
        loaded_parts: set[str] = set()
        if target in facts:
            return "true", stats

        agenda: deque[str] = deque(initial_facts)
        fired: set[str] = set()

        while agenda:
            tok_id = agenda.popleft()
            stats.nodes_visited += 1
            cand_rules = self.premise_to_rules.get(tok_id)
            if not cand_rules:
                continue
            for rid in cand_rules:
                stats.edges_traversed += 1
                if rid in fired:
                    continue
                rule = self.rules[rid]
                if rule.partition not in loaded_parts:
                    loaded_parts.add(rule.partition)
                    stats.partitions_loaded = len(loaded_parts)
                stats.rules_examined += 1
                if stats.rules_examined > max_evals:
                    return "budget_exhausted", stats
                if not rule.conclusion or rule.conclusion in facts:
                    continue
                if rule.matches(facts):
                    fired.add(rid)
                    facts.add(rule.conclusion)
                    agenda.append(rule.conclusion)
                    stats.rules_fired += 1
                    if rule.conclusion == target:
                        return "true", stats
        return "unknown", stats

    def find_path(
        self,
        src_id: str,
        dst_id: str,
        relation: str | None = None,
        max_nodes: int = 100_000,
    ) -> tuple[bool, TraversalStats]:
        """Relation-filtered BFS traversal with explicit node/edge accounting."""
        stats = TraversalStats()
        visited = {src_id}
        q: deque[str] = deque([src_id])
        while q and stats.nodes_visited < max_nodes:
            u = q.popleft()
            stats.nodes_visited += 1
            if u == dst_id:
                return True, stats
            for conn in self.out_edges.get(u, ()):
                stats.edges_traversed += 1
                if relation is not None and conn.relation != relation:
                    continue
                if conn.dst_id == dst_id:
                    return True, stats
                if conn.dst_id not in visited:
                    visited.add(conn.dst_id)
                    q.append(conn.dst_id)
        return False, stats
