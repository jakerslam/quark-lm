"""Indexed event-driven forward-chaining rule engine (AutoResearch Cycle 5, Phase 3).

Replaces O(R) full rule scanning with a predicate-to-rule inverted index and agenda queue
(RETE/Datalog-inspired). Only rules triggered by newly established facts are retrieved
and evaluated — so irrelevant stored knowledge does NOT scale active inference cost!

Also distinguishes:
  - TRUE (derived)
  - FALSE (explicitly negated & not derivable)
  - UNKNOWN (not derivable, budget not exhausted)
  - DISPUTED (both derived and explicitly negated)
  - BUDGET_EXHAUSTED (work limit hit before fixed point)
"""

from collections import deque
from dataclasses import dataclass, field
from typing import Iterable

from concept.architecture.nano import PersistentRule, ProofStep


@dataclass
class IndexedCounters:
    rules_stored: int = 0
    rules_retrieved: int = 0
    rules_evaluated: int = 0
    rules_fired: int = 0
    facts_derived: int = 0
    iterations: int = 0


@dataclass
class IndexedDeductionResult:
    status: str  # "true" | "false" | "unknown" | "disputed" | "budget_exhausted"
    proof: tuple[ProofStep, ...] = ()
    derived_facts: frozenset[str] = field(default_factory=frozenset)
    counters: IndexedCounters = field(default_factory=IndexedCounters)


class IndexedRuleEngine:
    """Persistent rule store with inverted predicate index & dependency tracking."""

    def __init__(self) -> None:
        self.rules: dict[str, PersistentRule] = {}
        self.pred_to_rules: dict[str | None, list[str]] = {}
        self.conseq_to_rules: dict[str, list[str]] = {}
        # Macro dependency tracking: macro_id -> set of constituent base rule IDs
        self.macro_deps: dict[str, set[str]] = {}

    def add_rule(self, rule: PersistentRule) -> None:
        if rule.rule_id in self.rules:
            self.remove_rule(rule.rule_id)
        self.rules[rule.rule_id] = rule
        for p in rule.pos_preconditions or (None,):
            self.pred_to_rules.setdefault(p, []).append(rule.rule_id)
        if rule.consequence:
            self.conseq_to_rules.setdefault(rule.consequence, []).append(rule.rule_id)

    def remove_rule(self, rule_id: str) -> None:
        old = self.rules.pop(rule_id, None)
        if old is None:
            return
        self.macro_deps.pop(rule_id, None)
        for p in old.pos_preconditions or (None,):
            lst = self.pred_to_rules.get(p)
            if lst and rule_id in lst:
                lst.remove(rule_id)
        if old.consequence:
            lst = self.conseq_to_rules.get(old.consequence)
            if lst and rule_id in lst:
                lst.remove(rule_id)
        # Invalidate any consolidated macro depending on this modified/removed rule!
        stale = [mid for mid, deps in self.macro_deps.items() if rule_id in deps]
        for mid in stale:
            self.macro_deps.pop(mid, None)
            self.remove_rule(mid)

    def consolidate_two_step_macro(self, rule_a_id: str, rule_b_id: str, macro_id: str) -> PersistentRule | None:
        """Compose `A -> B` and `B & Z -> W` into reusable macro `A & Z -> W` with dependency tracking."""
        if rule_a_id not in self.rules or rule_b_id not in self.rules:
            return None
        ra, rb = self.rules[rule_a_id], self.rules[rule_b_id]
        if not ra.consequence or ra.consequence not in rb.pos_preconditions:
            return None
        pos = (ra.pos_preconditions | (rb.pos_preconditions - {ra.consequence}))
        neg = ra.neg_preconditions | rb.neg_preconditions
        exc = ra.exception_conditions | rb.exception_conditions
        macro = PersistentRule(
            rule_id=macro_id,
            name=f"macro_{rule_a_id}_{rule_b_id}",
            pos_preconditions=frozenset(pos),
            neg_preconditions=frozenset(neg),
            exception_conditions=frozenset(exc),
            consequence=rb.consequence,
            confidence=min(ra.confidence, rb.confidence),
            provenance=f"consolidated({rule_a_id},{rule_b_id})",
        )
        self.add_rule(macro)
        self.macro_deps[macro_id] = {rule_a_id, rule_b_id}
        return macro

    def query_full_scan(
        self,
        initial_facts: Iterable[str],
        target: str,
        negated_facts: Iterable[str] = (),
        max_evals: int = 1_000_000,
    ) -> IndexedDeductionResult:
        """O(R) full-scan baseline (identical semantics to QuarkNano.query_deduce)."""
        facts = set(initial_facts)
        neg_set = set(negated_facts)
        counters = IndexedCounters(rules_stored=len(self.rules))
        proof: list[ProofStep] = []

        if target in facts:
            st = "disputed" if target in neg_set else "true"
            return IndexedDeductionResult(st, (), frozenset(facts), counters)

        while True:
            counters.iterations += 1
            derived_any = False
            for rule in self.rules.values():
                counters.rules_retrieved += 1
                if not rule.consequence or rule.consequence in facts:
                    continue
                counters.rules_evaluated += 1
                if counters.rules_evaluated > max_evals:
                    return IndexedDeductionResult("budget_exhausted", tuple(proof), frozenset(facts), counters)
                if rule.matches(facts):
                    facts.add(rule.consequence)
                    proof.append(ProofStep(rule.rule_id, tuple(sorted(rule.pos_preconditions)), rule.consequence))
                    counters.rules_fired += 1
                    counters.facts_derived += 1
                    derived_any = True
                    if rule.consequence == target:
                        st = "disputed" if target in neg_set else "true"
                        return IndexedDeductionResult(st, tuple(proof), frozenset(facts), counters)
            if not derived_any:
                break
        st = "false" if target in neg_set else "unknown"
        return IndexedDeductionResult(st, tuple(proof), frozenset(facts), counters)

    def query_indexed(
        self,
        initial_facts: Iterable[str],
        target: str,
        negated_facts: Iterable[str] = (),
        max_evals: int = 1_000_000,
    ) -> IndexedDeductionResult:
        """Event-driven agenda forward chaining via predicate-to-rule inverted index."""
        facts = set(initial_facts)
        neg_set = set(negated_facts)
        counters = IndexedCounters(rules_stored=len(self.rules))
        proof: list[ProofStep] = []

        if target in facts:
            st = "disputed" if target in neg_set else "true"
            return IndexedDeductionResult(st, (), frozenset(facts), counters)

        agenda: deque[str | None] = deque(sorted(facts))
        # Rules without positive premises cannot be triggered by a newly derived fact.
        if self.pred_to_rules.get(None):
            agenda.appendleft(None)
        fired_rules: set[str] = set()

        while agenda:
            fact = agenda.popleft()
            counters.iterations += 1
            cand_ids = self.pred_to_rules.get(fact)
            if not cand_ids:
                continue
            for rid in cand_ids:
                counters.rules_retrieved += 1
                if rid in fired_rules:
                    continue
                rule = self.rules.get(rid)
                if rule is None or not rule.consequence or rule.consequence in facts:
                    continue
                counters.rules_evaluated += 1
                if counters.rules_evaluated > max_evals:
                    return IndexedDeductionResult("budget_exhausted", tuple(proof), frozenset(facts), counters)
                if rule.matches(facts):
                    fired_rules.add(rid)
                    facts.add(rule.consequence)
                    agenda.append(rule.consequence)
                    proof.append(ProofStep(rid, tuple(sorted(rule.pos_preconditions)), rule.consequence))
                    counters.rules_fired += 1
                    counters.facts_derived += 1
                    if rule.consequence == target:
                        st = "disputed" if target in neg_set else "true"
                        return IndexedDeductionResult(st, tuple(proof), frozenset(facts), counters)

        st = "false" if target in neg_set else "unknown"
        return IndexedDeductionResult(st, tuple(proof), frozenset(facts), counters)
