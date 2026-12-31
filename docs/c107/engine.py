"""Bind supplied finite transition schemas through the pinned search interface."""

from pathlib import Path
import sys
from dataclasses import dataclass
from itertools import product
from collections import Counter, defaultdict

DOCS = Path(__file__).resolve().parents[1]
sys.path.append(str(DOCS / "f107"))
from mechanics import model
from planner import Action, Problem, Search


@dataclass(frozen=True)
class Rule:
    name: str
    reads: tuple
    checks: tuple
    writes: tuple


class Binder:
    def __init__(self, rules, domains, lib, mode):
        def inputs(expr):
            if expr is None:
                raise ValueError("missing value must be a state slot")
            if not isinstance(expr, tuple):
                return set()
            if expr[0] == "slot":
                return {expr[1]}
            return set().union(*(inputs(child) for child in expr[1:]))

        if len(set(r.name for r in rules)) != len(rules):
            raise ValueError("duplicate rule identity")
        for r in rules:
            if set(r.reads) != set().union(*(inputs(check) for check in r.checks)):
                raise ValueError(f"incorrect dependencies for {r.name}")
        self.rules = rules
        self.mode = mode
        self.lib = lib
        self.cache = {}
        self.count = Counter()
        self.domains = domains
        self.trace = []
        self.postings = defaultdict(list)
        self.unindexed = []
        if mode == "join":
            for r in rules:
                for predicate in r.checks:
                    if (
                        predicate[0] == "eq"
                        and isinstance(predicate[1], tuple)
                        and predicate[1][0] == "slot"
                        and not isinstance(predicate[2], tuple)
                    ):
                        self.postings[predicate[1][1], predicate[2]].append(r)
                        break
                else:
                    self.unindexed.append(r)

    def evaluate(self, e, state):
        if not isinstance(e, tuple):
            return e
        op, *args = e
        if op == "slot":
            return state[args[0]]
        if op == "all":
            values = [self.evaluate(a, state) for a in args]
            if any(x is not None and type(x) is not bool for x in values):
                raise ValueError("guard must return Boolean or unknown")
            return False if False in values else None if None in values else True
        values = [self.evaluate(a, state) for a in args]
        if any(v is None for v in values):
            return None
        if op == "eq":
            return values[0] == values[1]
        self.count["calls"] += 1
        return self.lib.call(op, *values)

    def bind(self, r, state):
        before = self.count["calls"]
        result = self.evaluate(("all", *r.checks), state)
        self.count["evaluated"] += 1
        self.count[
            "rejected"
            if result is False
            else "unresolved"
            if result is None
            else "applicable"
        ] += 1
        self.trace.append(
            (
                r.name,
                tuple(state[i] for i in r.reads),
                result,
                self.count["calls"] - before,
            )
        )
        if result is False:
            return None
        requires = tuple((i, state[i]) for i in r.reads if state[i] is not None)
        if result is None:
            unknown = tuple((i, 1) for i in r.reads if state[i] is None)
            if not unknown:
                raise ValueError("unresolved guard lacks an unknown read")
            requires += unknown
        return Action(r.name, requires, r.writes)

    def at(self, state):
        if self.mode == "conventional":
            if state not in self.cache:
                self.cache[state] = tuple(
                    a for r in self.rules if (a := self.bind(r, state)) is not None
                )
            else:
                self.count["hits"] += 1
            return self.cache[state]
        actions = []
        candidates = self.rules
        if self.mode == "join":
            candidates = self.unindexed.copy()
            for (slot, value), rules in self.postings.items():
                if state[slot] is None or state[slot] == value:
                    candidates.extend(rules)
        for rule in candidates:
            key = rule.name, tuple(state[i] for i in rule.reads)
            if self.mode in ("projected", "join") and key in self.cache:
                self.count["hits"] += 1
                a = self.cache[key]
            else:
                a = self.bind(rule, state)
                if self.mode in ("projected", "join"):
                    self.cache[key] = a
            if a is not None:
                actions.append(a)
        return actions

    def materialize(self):
        for r in self.rules:
            for values in product(*(self.domains[i] for i in r.reads)):
                state = dict(zip(r.reads, values))
                action = self.bind(r, state)
                if action is not None:
                    yield action


class Dynamic(Search):
    def __init__(self, problem, binder):
        self.binder = binder
        super().__init__(problem, indexed=False, protect=False)

    def candidates(self, values):
        return self.binder.at(values)
