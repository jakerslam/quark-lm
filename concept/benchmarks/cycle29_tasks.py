"""Frozen Cycle 29 workloads. Only the benchmark sees the generating programs."""

from dataclasses import dataclass
from fractions import Fraction as F
import hashlib
import json
import random

from concept.tokens.anti_unify import ExprNode as E
from concept.benchmarks.cycle28_cumulative import value, partitions

X, Y = E("VAR", ("x",)), E("VAR", ("y",))


def op(name, a, b):
    return E(name, (a, b))


@dataclass(frozen=True)
class Problem:
    name: str
    expr: E
    names: tuple[str, ...] = ("x",)
    depth: int = 3
    kind: str = "composition"

    def samples(self, seed):
        rng = random.Random(seed)
        def draw(count, values):
            samples = []
            for _ in range(1000):
                env = {n: rng.choice(values) for n in self.names}
                try:
                    result = value(self.expr, env)
                except ZeroDivisionError:
                    continue
                samples.append((env, result))
                if len(samples) == count:
                    return samples
            raise ValueError("insufficient_defined_samples")
        return draw(5, (-8, -5, -2, 2, 4, 7, 11)), draw(4, (F(-7, 2), F(1, 2), 13, 17, 23))


def workloads():
    # Ordinary problems share subexpressions across distinct complete programs.
    a = op("ADD", op("MUL", X, 2), 3)
    b = op("ADD", X, 2)
    warm = [
        Problem(f"warm_affine_{kind}_{k}", op(kind, a, k), depth=3)
        for kind in ("ADD", "SUB", "MUL") for k in (1, 2, 3, 4, 5)
    ] + [
        Problem(f"warm_shift_{kind}_{k}", op(kind, b, k), depth=2)
        for kind in ("ADD", "MUL") for k in (1, 2, 3, 4)
    ]
    pool = [
        Problem(f"affine_{kind}_{k}", op(kind, a, k), depth=3)
        for kind in ("ADD", "SUB", "MUL") for k in (6, 7, 8, 9)
    ] + [
        Problem(f"nested_{kind}_{k}", op(kind, op("MUL", a, 2), k), depth=4)
        for kind in ("ADD", "SUB", "MUL") for k in (1, 2, 4, 5)
    ] + [
        Problem(f"square_{k}", op("ADD", op("MUL", b, b), k), depth=3, kind="nonlinear")
        for k in (1, 2, 3, 4)
    ] + [
        Problem(f"multi_{kind}_{k}", op(kind, a, op("ADD", Y, k)), ("x", "y"), 3, "multivariable")
        for kind in ("ADD", "MUL") for k in (1, 2, 3)
    ]
    frozen = [
        Problem("unseen_affine", op("ADD", op("MUL", X, 7), 11)),
        Problem("shift_square", op("MUL", op("ADD", X, 4), op("ADD", X, 4)), depth=3, kind="nonlinear"),
        Problem("shift_product", op("MUL", op("ADD", X, 3), Y), ("x", "y"), 3, "multivariable"),
        Problem("difference_product", op("MUL", op("SUB", X, Y), Y), ("x", "y"), 3, "multivariable"),
        Problem("nested_affine", op("ADD", op("MUL", op("ADD", X, 4), 3), 2), depth=4),
        Problem("ratio_product", op("DIV", op("MUL", X, Y), op("ADD", Y, 2)), ("x", "y"), 3, "multivariable"),
        Problem("branching", op("ADD", op("MUL", X, X), op("MUL", Y, 3)), ("x", "y"), 3, "nonlinear"),
        Problem("deep", op("MUL", op("ADD", op("MUL", X, 2), 5), op("ADD", Y, 3)),
                ("x", "y"), 4, "multivariable"),
    ]
    marginal = [
        (Problem("m_affine", a, depth=2), Problem("d_affine", op("MUL", a, Y), ("x", "y"), 3)),
        (Problem("m_square", op("MUL", b, b), depth=2, kind="nonlinear"),
         Problem("d_square", op("ADD", op("MUL", b, b), 5), depth=3, kind="nonlinear")),
        (Problem("m_deep", op("MUL", a, 2), depth=3),
         Problem("d_deep", op("ADD", op("MUL", a, 2), Y), ("x", "y"), 4)),
    ]
    return warm, pool, frozen, marginal


def fingerprint():
    warm, pool, frozen, marginal = workloads()
    def encode(p):
        return [p.name, p.expr.to_dict(), p.names, p.depth, p.kind]
    data = [[encode(p) for p in group] for group in (warm, pool, frozen)]
    data.append([[encode(a), encode(b)] for a, b in marginal])
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def stream(seed):
    _, pool, _, _ = workloads()
    rng = random.Random(seed)
    result = []
    while len(result) < 100:
        batch = list(pool)
        rng.shuffle(batch)
        result.extend(batch)
    return result[:100]
