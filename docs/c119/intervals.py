"""Exact integer preimages under signed idle. Conventional and library arithmetic."""

import math, operator
from fractions import Fraction


class Arithmetic:
    def subtract(self, a, b):
        return a - b

    def ratio(self, a, b):
        return Fraction(a, b)


class Composed:
    def __init__(self, model):
        self.model = model
        self.calls = 0

    def subtract(self, a, b):
        self.calls += 1
        return self.model.call("math.difference", a, b)

    def ratio(self, a, b):
        self.calls += 1
        return self.model.call("math.ratio", a, b)


def specialize(model):
    """Lower only these scalar, binary single-kernel definitions."""
    pairs = {}
    expected = {"difference": ("sub", operator.sub), "ratio": ("quotient", Fraction)}
    for name, (kernel, implementation) in expected.items():
        row = model.records["math." + name]
        if (
            row["body"] != ["host", kernel, ["arg", 0], ["arg", 1]]
            or row["dependencies"]
            or row["inputs"] != ["scalar", "scalar"]
            or row["output"] != "scalar"
        ):
            raise ValueError("unsupported changed arithmetic definition")
        pairs[name] = implementation
    return type(
        "Specialized",
        (),
        {
            "subtract": staticmethod(pairs["difference"]),
            "ratio": staticmethod(pairs["ratio"]),
        },
    )()


def restrict(window, start, delta, op, target, arith):
    lo, hi = window
    if not delta:
        good = (
            start == target
            if op == "eq"
            else start >= target
            if op == "ge"
            else start <= target
        )
        return window if good else (1, 0)
    q = arith.ratio(arith.subtract(target, start), delta)
    if op == "eq":
        return max(lo, math.ceil(q)), min(hi, math.floor(q))
    lower_bound = (op == "ge") == (delta > 0)
    return (max(lo, math.ceil(q)), hi) if lower_bound else (lo, min(hi, math.floor(q)))


def first_event(problem, state, time, optional, arith):
    """First legal decision on the idle ray, with current decisions at offset zero."""
    rates = problem["idle"]
    deadline = problem["deadline"]
    horizon = (0, deadline - time)
    for k, (lo, hi) in problem["bounds"].items():
        horizon = restrict(horizon, state[k], rates.get(k, 0), "ge", lo, arith)
        horizon = restrict(horizon, state[k], rates.get(k, 0), "le", hi, arith)

    def guards(window, conditions):
        for k, op, value in conditions:
            window = restrict(window, state[k], rates.get(k, 0), op, value, arith)
            if window[0] > window[1]:
                break
        return window

    lower, upper = guards(horizon, problem["goal"])
    first = lower if lower <= upper else None
    if first == 0:
        return 0
    for a in problem["actions"]:
        enabled = a.get("enabled", True)
        if enabled is False or enabled is None and not optional:
            continue
        lo, hi = horizon
        dt = a["duration"]
        lo = max(lo, a.get("earliest", 0) - time)
        hi = min(
            hi,
            deadline - time - dt,
            a.get("latest_start", deadline) - time,
            a.get("latest_finish", deadline) - time - dt,
        )
        lo, hi = guards((lo, hi), a["guards"])
        if lo > hi:
            continue
        for k, op, v in a["effects"]:
            bottom, top = problem["bounds"][k]
            intercept = state[k] + v if op == "add" else v
            slope = rates.get(k, 0) if op == "add" else 0
            lo, hi = restrict((lo, hi), intercept, slope, "ge", bottom, arith)
            lo, hi = restrict((lo, hi), intercept, slope, "le", top, arith)
        if lo <= hi:
            first = lo if first is None else min(first, lo)
            if first == 0:
                return 0
    return first
