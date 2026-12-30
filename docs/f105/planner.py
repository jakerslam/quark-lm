"""Finite deterministic planning with explicit unknowns and resumable search."""
from dataclasses import dataclass
from heapq import heappush, heappop
from itertools import count
from collections import defaultdict

UNKNOWN = None

@dataclass(frozen=True)
class Action:
    name: str
    requires: tuple
    writes: tuple
    duration: int = 1
    earliest: int = 0
    latest: int | None = None

@dataclass(frozen=True)
class Problem:
    initial: tuple
    goal: tuple
    deadline: int
    actions: tuple

class Search:
    def __init__(self, problem, *, indexed=True, protect=True, astar=False, memo=False):
        self.problem = problem
        self.indexed = indexed
        self.protect = protect
        self.astar = astar
        self.memo = {} if memo else None
        self.index = defaultdict(list)
        self.unconditional = []
        self.producers = {fact for action in problem.actions for fact in action.writes}
        self.max_effects = max((len(action.writes) for action in problem.actions), default=1)
        if indexed:
            for action in problem.actions:
                if action.requires:
                    self.index[action.requires[0]].append(action)
                else:
                    self.unconditional.append(action)
        self.queue = []
        self.sequence = count()
        self.best = {problem.initial: 0}
        self.parent = {(problem.initial, 0): None}
        self.expansions = 0
        self.inspections = 0
        self.exclusions = 0
        self.unknown = False
        self.peak = 0
        self.result = None
        self.push(problem.initial, 0)

    def push(self, values, time):
        unsatisfied = sum(values[key] != value for key, value in self.problem.goal)
        h = (unsatisfied + self.max_effects - 1) // self.max_effects if self.astar else 0
        heappush(self.queue, (time + h, time, next(self.sequence), values))
        self.peak = max(self.peak, len(self.queue))

    def candidates(self, values):
        if not self.indexed:
            return self.problem.actions
        possible = list(self.unconditional)
        for key, value in enumerate(values):
            if value is UNKNOWN:
                for fact, actions in self.index.items():
                    if fact[0] == key:
                        possible.extend(actions)
            else:
                possible.extend(self.index.get((key, value), ()))
        return possible

    def run(self, allowance):
        if self.result is not None:
            return self.result
        if len(dict(self.problem.goal)) != len(set(self.problem.goal)):
            self.result = ('contradiction', None, [])
            return self.result
        stop = self.expansions + allowance
        while self.queue and self.expansions < stop:
            _, time, _, values = heappop(self.queue)
            if self.best[values] != time:
                continue
            self.expansions += 1
            if all(values[key] == value for key, value in self.problem.goal):
                state = values, time
                plan = []
                while self.parent[state] is not None:
                    state, name = self.parent[state]
                    plan.append(name)
                self.result = ('solved', time, plan[::-1])
                return self.result
            for action in self.candidates(values):
                self.inspections += 1
                finish = max(time, action.earliest) + action.duration
                if finish > self.problem.deadline or (action.latest is not None and finish > action.latest):
                    continue
                actual = [(values[key], expected) for key, expected in action.requires]
                if any(got is not UNKNOWN and got != expected for got, expected in actual):
                    continue
                if any(got is UNKNOWN for got, _ in actual):
                    self.unknown = True
                    continue
                if self.memo is not None:
                    successor = self.memo.get((values, action.name))
                else:
                    successor = None
                if successor is None:
                    data = list(values)
                    for key, value in action.writes:
                        data[key] = value
                    successor = tuple(data)
                    if self.memo is not None:
                        self.memo[values, action.name] = successor
                if self.protect and any(
                    successor[key] is not UNKNOWN and successor[key] != value and (key, value) not in self.producers
                    for key, value in self.problem.goal
                ):
                    self.exclusions += 1
                    continue
                if finish < self.best.get(successor, float('inf')):
                    self.best[successor] = finish
                    self.parent[successor, finish] = ((values, time), action.name)
                    self.push(successor, finish)
        if self.queue:
            return 'budget', None, []
        self.result = ('unknown' if self.unknown else 'impossible', None, [])
        return self.result
