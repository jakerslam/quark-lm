"""Small exact host boundary used by the canonical synthetic model."""

from fractions import Fraction
from heapq import heappop, heappush
from collections import defaultdict
import operator
from resource_route import constrained_route
from state_search import plan


def path(edges, source, goal):
    graph = defaultdict(list)
    for a, b, cost in edges:
        if type(cost) is not int or cost < 0:
            raise ValueError("nonnegative integer weights required")
        graph[a].append((b, cost))
    best = {source: 0}
    queue = [(0, source, (source,))]
    while queue:
        cost, a, witness = heappop(queue)
        if best[a] != cost:
            continue
        if a == goal:
            return (cost, witness)
        for b, weight in graph[a]:
            total = cost + weight
            if b not in best or total < best[b]:
                best[b] = total
                heappush(queue, (total, b, (*witness, b)))
    return None


class OutsideScope(ValueError):
    """The supplied quantities violate a quantitative applicability guard."""


def divide(a, b):
    if not b:
        raise OutsideScope("nonzero denominator required")
    return Fraction(a) / Fraction(b)


def require(condition, value):
    if condition is not True:
        raise OutsideScope("applicability condition failed")
    return value


def nonnegative(x):
    if x < 0:
        raise OutsideScope("nonnegative physical quantity required")
    return x


def positive(x):
    if x <= 0:
        raise OutsideScope("positive physical quantity required")
    return x


def linear(a, b, c):
    # ax+b=c. Output is a tagged exact solution set.
    if a == 0:
        return ("all",) if b == c else ("empty",)
    return ("singleton", divide(c - b, a))


def restrict_factor(solution, strictly_positive):
    """Intersect a linear solution with positive or nonnegative rationals."""
    tag, *payload = solution
    if tag == "all":
        return ("domain", "positive" if strictly_positive else "nonnegative")
    if tag == "singleton":
        value, = payload
        if value < 0 or (strictly_positive and value == 0):
            return ("empty",)
    return solution


def pair(a, b):
    return a, b


def select(records, identity, field):
    rows = [r for r in records if r[0] == identity]
    if len(rows) != 1 or type(field) is not int or not 1 <= field < len(rows[0]):
        raise ValueError("unique object and valid property required")
    return rows[0][field]


class Unavailable(ValueError):
    pass


def route_duration(result):
    if result is None:
        raise Unavailable("no reachable route")
    return result[0]


HOST = {
    "guarded_plan": (2, plan),
    "resource_route": (6, constrained_route),
    "add": (2, operator.add),
    "sub": (2, operator.sub),
    "mul": (2, operator.mul),
    "quotient": (2, divide),
    "abs": (1, abs),
    "le": (2, operator.le),
    "eq": (2, operator.eq),
    "and": (2, operator.and_),
    "or": (2, operator.or_),
    "not": (1, operator.not_),
    "positive": (1, positive),
    "require": (2, require),
    "nonnegative": (1, nonnegative),
    "linear": (3, linear),
    "restrict_factor": (2, restrict_factor),
    "route": (3, path),
    "route_duration": (1, route_duration),
    "property": (3, select),
    "pair": (2, pair),
    "max": (2, max),
}
