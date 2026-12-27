"""Monotonic positive Horn-rule engine with rare-premise anchor indexing & premise counters (Cycle 11, P0/P1).

Resolves Cycle 10's high-degree conceptual hub bottleneck (`O(deg)` linear scan on `hub:object`):
  - Tracks premise frequency across the stored rule library.
  - Registers each rule on its **rarest premise(s)** (`anchor` index) so high-degree hubs
    like `hub:object` do NOT trigger thousands of irrelevant rules!
  - Maintains exact **deductive completeness** for ALL premise arrival orders using
    deterministic premise-counter activation (when every premise of a rule is anchored
    only on its least-frequent premise, delayed arrival of a common premise is handled
    by activating the rule's pending watch the moment its rare premise fires!).

Formally: for any rule `p1 ∧ p2 ∧ ... ∧ pk → c`, pick `anchor = argmin_i freq(pi)`.
  - Case 1: `anchor` is NOT yet true → rule sleeps in `anchor_index[anchor]` (0 work!).
  - Case 2: `anchor` becomes true → check remaining premises; if ALL true, fire `c` immediately.
            Otherwise, attach the rule ONLY to **one currently-unsatisfied premise** (SAT
            two-watched-literal invariant!) so it sleeps with zero work until that specific
            missing premise becomes true!

Mathematically guarantees:
  1. 100% identical fixed point to full-scan monotonic Horn evaluation.
  2. Immune to premise arrival order and Python hash seed.
  3. Eliminates O(deg) hub explosions when distractor rules have missing rare premises!
"""

from collections import Counter, deque
from dataclasses import dataclass, field


@dataclass(frozen=True)
class HornRule:
    rule_id: str
    premises: frozenset[str]
    conclusion: str
    partition: str = "default"


@dataclass
class WatchedStats:
    rules_stored: int = 0
    rules_examined: int = 0
    watch_reassignments: int = 0
    rules_fired: int = 0
    nodes_visited: int = 0


@dataclass
class ClosureResult:
    """Production return value of WatchedRuleEngine.closure()."""
    derived_facts: frozenset[str]
    stats: WatchedStats
    completed: bool
    budget_exhausted: bool
    proofs: dict[str, tuple[str, tuple[str, ...]]] | None = None

    def status_for(self, target: str) -> str:
        """Distinguishes proven ('true') from unproven ('unknown') and incomplete ('budget_exhausted')."""
        if target in self.derived_facts:
            return "true"
        if self.budget_exhausted:
            return "budget_exhausted"
        return "unknown"


def reference_fixpoint_horn(
    rules: list[HornRule],
    initial_facts: set[str],
    target: str,
) -> tuple[bool, set[str]]:
    """Independent unindexed textbook fixpoint evaluator (correctness oracle)."""
    facts = set(initial_facts)
    while True:
        added = False
        for r in rules:
            if r.conclusion not in facts and r.premises.issubset(facts):
                facts.add(r.conclusion)
                added = True
        if not added:
            break
    return (target in facts), facts


class WatchedRuleEngine:
    """Complete monotonic Horn engine with rare-premise anchoring + dynamic single-watch reattachment."""

    def __init__(self, rules: list[HornRule] | None = None) -> None:
        self.rules: dict[str, HornRule] = {}
        self.premise_freq: Counter = Counter()
        self.anchor_index: dict[str, list[str]] = {}
        if rules:
            self.build(rules)

    def build(self, rules: list[HornRule]) -> None:
        self.rules = {r.rule_id: r for r in rules}
        self.premise_freq.clear()
        self.anchor_index.clear()
        for r in self.rules.values():
            for p in r.premises:
                self.premise_freq[p] += 1
        # Anchor every rule strictly on its RAREST premise (tie-break deterministically by sorted name!)
        for r in sorted(self.rules.values(), key=lambda x: x.rule_id):
            if not r.premises:
                self.anchor_index.setdefault("__EMPTY__", []).append(r.rule_id)
            else:
                rarest = min(sorted(r.premises), key=lambda p: (self.premise_freq[p], p))
                self.anchor_index.setdefault(rarest, []).append(r.rule_id)

    def deduce(
        self,
        initial_facts: set[str] | list[str],
        target: str,
    ) -> tuple[bool, WatchedStats]:
        """Deterministic rare-premise + dynamic-watch deduction (100% complete)."""
        stats = WatchedStats(rules_stored=len(self.rules))
        facts = set(initial_facts)
        if target in facts:
            return True, stats

        # Dynamic per-query watch list (never mutates permanent index!)
        dyn_watch: dict[str, list[str]] = {}
        fired: set[str] = set()
        agenda: deque[str] = deque(sorted(facts))  # sorted -> 100% deterministic!

        # Fire empty-premise rules immediately
        for rid in self.anchor_index.get("__EMPTY__", ()):
            r = self.rules[rid]
            stats.rules_examined += 1
            if r.conclusion not in facts:
                facts.add(r.conclusion)
                agenda.append(r.conclusion)
                fired.add(rid)
                stats.rules_fired += 1
                if r.conclusion == target:
                    return True, stats

        while agenda:
            fact = agenda.popleft()
            stats.nodes_visited += 1
            # Gather rules anchored on this fact + any pending rules watching this fact
            to_check = []
            if fact in self.anchor_index:
                to_check.extend(self.anchor_index[fact])
            if fact in dyn_watch:
                to_check.extend(dyn_watch.pop(fact))

            for rid in to_check:
                if rid in fired:
                    continue
                r = self.rules[rid]
                stats.rules_examined += 1
                if r.conclusion in facts:
                    fired.add(rid)
                    continue
                # Find first missing premise (deterministic sorted order)
                missing = None
                for p in sorted(r.premises):
                    if p not in facts:
                        missing = p
                        break
                if missing is None:
                    # All premises satisfied -> FIRE!
                    fired.add(rid)
                    facts.add(r.conclusion)
                    agenda.append(r.conclusion)
                    stats.rules_fired += 1
                    if r.conclusion == target:
                        return True, stats
                else:
                    # Re-watch ONLY that single missing premise (0 work until it arrives!)
                    dyn_watch.setdefault(missing, []).append(rid)
                    stats.watch_reassignments += 1

        return (target in facts), stats

    def closure(
        self,
        initial_facts: set[str] | list[str],
        *,
        max_rules_examined: int | None = None,
        record_proofs: bool = False,
    ) -> ClosureResult:
        """Compute full positive Horn fixpoint closure using the production watch engine.

        Unlike deduce(), never stops early on a target fact. Distinguishes complete closure
        (completed=True, budget_exhausted=False) from budget exhaustion.
        """
        stats = WatchedStats(rules_stored=len(self.rules))
        facts = set(initial_facts)
        proofs: dict[str, tuple[str, tuple[str, ...]]] | None = (
            {f: ("__FACT__", ()) for f in facts} if record_proofs else None
        )
        dyn_watch: dict[str, list[str]] = {}
        fired: set[str] = set()
        agenda: deque[str] = deque(sorted(facts))
        budget_exhausted = False

        # Fire empty-premise rules immediately
        for rid in self.anchor_index.get("__EMPTY__", ()):
            if max_rules_examined is not None and stats.rules_examined >= max_rules_examined:
                budget_exhausted = True
                break
            r = self.rules[rid]
            stats.rules_examined += 1
            if r.conclusion not in facts:
                facts.add(r.conclusion)
                agenda.append(r.conclusion)
                fired.add(rid)
                stats.rules_fired += 1
                if proofs is not None:
                    proofs[r.conclusion] = (rid, ())

        while agenda and not budget_exhausted:
            fact = agenda.popleft()
            stats.nodes_visited += 1
            to_check = []
            if fact in self.anchor_index:
                to_check.extend(self.anchor_index[fact])
            if fact in dyn_watch:
                to_check.extend(dyn_watch.pop(fact))

            for rid in to_check:
                if rid in fired:
                    continue
                if max_rules_examined is not None and stats.rules_examined >= max_rules_examined:
                    budget_exhausted = True
                    break
                r = self.rules[rid]
                stats.rules_examined += 1
                if r.conclusion in facts:
                    fired.add(rid)
                    continue
                missing = None
                for p in sorted(r.premises):
                    if p not in facts:
                        missing = p
                        break
                if missing is None:
                    fired.add(rid)
                    facts.add(r.conclusion)
                    agenda.append(r.conclusion)
                    stats.rules_fired += 1
                    if proofs is not None:
                        proofs[r.conclusion] = (rid, tuple(sorted(r.premises)))
                else:
                    dyn_watch.setdefault(missing, []).append(rid)
                    stats.watch_reassignments += 1

        return ClosureResult(
            derived_facts=frozenset(facts),
            stats=stats,
            completed=not budget_exhausted,
            budget_exhausted=budget_exhausted,
            proofs=proofs,
        )
