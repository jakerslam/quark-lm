"""Bounded reuse probe over a supplied bilinear grammar, without promotion."""

from itertools import product
from time import process_time_ns

from tournament import request
from formulation import solve
from model import load


def evaluation(tree, data):
    if isinstance(tree, str):
        return data[tree]
    op, left, right = tree
    a, b = evaluation(left, data), evaluation(right, data)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def infer(candidates, evidence, coefficients):
    start = process_time_ns()
    observations = 0
    for count, tree in enumerate(candidates, 1):
        for data, expected in evidence:
            observations += 1
            if evaluation(tree, data) != expected:
                break
        else:
            # Every admitted tree is bilinear with these two basis terms.
            actual = tuple(evaluation(tree, {"a": a, "b": b, "t": 1})
                           for a, b in ((1, 0), (0, 1)))
            if actual == coefficients:
                return count, observations, process_time_ns()-start, tree
    raise AssertionError("budget exhausted")


def main():
    model = load()
    evidence = []
    for a, b, t in [(8, 3, 4), (2, 7, 3), (4, 4, 6)]:
        source = request("netflow.change", ("in", "m3/s", a), ("out", "m3/s", b),
                         ("duration", "s", t), ("constant", "bool", True))
        observed = solve(model, source)["answer"]["values"]["derived:netflow.change"]
        evidence.append((dict(a=a, b=b, t=t), observed))
    # Task semantics and constant-load scope are supplied. The observation
    # stream supplies the values, while the target law fixes the proof basis.
    terms = [("*", name, "t") for name in ("a", "b")]
    primitive = terms + [(op, a, b) for op, a, b in product(("+", "-"), terms, terms)]
    macro = ("*", ("-", "a", "b"), "t")
    for label, candidates in (
        ("primitive", primitive),
        ("retained scoped shape", [macro, *primitive]),
        ("conventional parameterized macro", [macro, *primitive]),
    ):
        print(label, infer(candidates, evidence, (1, -1)))


if __name__ == "__main__":
    main()
