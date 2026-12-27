"""Preregistered Cycle 30 workloads. Programs are private to the benchmark."""
from dataclasses import dataclass
from fractions import Fraction as F
import hashlib
import json
import random

from concept.tokens.anti_unify import ExprNode as E
from concept.benchmarks.cycle29_tasks import X, Y, op
from concept.benchmarks.cycle28_cumulative import value


@dataclass(frozen=True)
class Task:
    name: str
    program: E
    names: tuple = ("x",)
    domain: str = "number"
    context: str = "abstract"

    def samples(self, seed):
        rng = random.Random(seed)
        if self.domain == "logic":
            from itertools import product
            all_rows = [(dict(zip(self.names, vs)), logic(self.program, dict(zip(self.names, vs))))
                        for vs in product((False, True), repeat=len(self.names))]
            rng.shuffle(all_rows)
            return all_rows[:max(1, 3*len(all_rows)//4)], all_rows[max(1, 3*len(all_rows)//4):]
        def draw(n, pool):
            out = []
            for _ in range(1000):
                env = {k: rng.choice(pool) for k in self.names}
                try:
                    y = value(self.program, env)
                except ZeroDivisionError:
                    continue
                out.append((env, y))
                if len(out) == n:
                    return out
            raise ValueError("undefined_task")
        return draw(6, (-9, -5, -3, -1, 0, 2, 4, 7, 12)), draw(5, (F(-7, 2), F(1, 2), 13, 17, 23))


def logic(n, env):
    if isinstance(n, bool):
        return n
    if isinstance(n, str):
        return env[n]
    if isinstance(n, E) and n.op == "VAR":
        return env[n.args[0]]
    a = [logic(v, env) for v in n.args]
    return {"AND": lambda: a[0] and a[1], "OR": lambda: a[0] or a[1],
            "NOT": lambda: not a[0]}[n.op]()


def workloads():
    add = lambda a,b: op("ADD", a,b)
    sub = lambda a,b: op("SUB", a,b)
    mul = lambda a,b: op("MUL", a,b)
    div = lambda a,b: op("DIV", a,b)
    affine = lambda x: add(mul(x, 2), 3)
    shift = lambda x: add(x, 2)
    warm = [Task(f"warm_{i}", p) for i,p in enumerate(
        [affine(X), add(mul(X, 3), 4), add(mul(X, 4), 5),
         shift(X), add(X, 3), add(X, 4), mul(X, 2), mul(X, 3),
         mul(X, 4), mul(shift(X), 2), mul(add(X, 3), 2), mul(add(X, 4), 2)])]
    pool = [Task(f"affine_{a}_{b}", add(mul(X,a),b))
            for a in (2,3,4) for b in (3,5,7,9)]
    pool += [Task(f"branch_{a}_{b}", add(mul(add(X,a),2),mul(Y,b)), ("x","y"))
             for a in (1,2,3) for b in (2,3)]
    pool += [Task(f"square_{k}", add(mul(add(X,k),add(X,k)), 2)) for k in (1,2,3,4)]
    frozen = [
        Task("shared_square", mul(add(X,3),add(X,3))),
        Task("branch_product", mul(add(X,2),add(Y,3)), ("x","y")),
        Task("difference_ratio", div(sub(X,Y),add(Y,2)), ("x","y")),
        Task("deep_branch", add(mul(affine(X),add(Y,3)),mul(X,Y)), ("x","y")),
        Task("nested_shared", mul(add(affine(X),2),add(affine(X),2))),
        Task("cross_context", mul(add(X,4),Y), ("x","y"), context="revenue"),
        Task("nonlinear_ratio", div(mul(X,X),add(mul(Y,Y),2)), ("x","y")),
        Task("inverse_difference", sub(div(add(X,3),add(Y,2)),X), ("x","y")),
    ]
    # Each initial problem is distinct from all downstream complete programs.
    marginal = [
        ("parameters", Task("initial_shift", add(X,6)), Task("new_shift", add(X,8))),
        ("composition", Task("initial_affine", affine(X)), Task("new_composition", mul(affine(X),Y), ("x","y"))),
        ("intermediate", Task("initial_shift3", add(X,3)), Task("new_shared", mul(add(X,3),add(Y,3)), ("x","y"))),
        ("context", Task("initial_scale", mul(X,3)), Task("new_context", mul(add(X,1),mul(Y,3)), ("x","y"), context="mass")),
        ("recursive", Task("initial_nested", mul(shift(X),2)), Task("new_recursive", add(mul(shift(X),2),mul(shift(Y),2)), ("x","y"))),
        ("irrelevant", Task("initial_irrelevant", add(X,7)), Task("negative_product", mul(X,Y), ("x","y"))),
        ("misleading", Task("initial_division", div(X,2)), Task("negative_sum", add(X,Y), ("x","y"))),
    ]
    marginal += [
        ("ratio_parameters", Task("ratio_initial", div(X,2)), Task("ratio_new", div(X,3))),
        ("ratio_composition", Task("ratio_start", div(add(X,2),2)),
         Task("ratio_comp", mul(div(add(X,2),2),Y), ("x","y"))),
        ("square_intermediate", Task("square_start", mul(X,X)),
         Task("square_new", add(mul(X,X),mul(Y,Y)), ("x","y"))),
        ("scale_context", Task("scale_start", mul(X,4)),
         Task("scale_new", add(mul(X,4),Y), ("x","y"), context="energy")),
        ("deep_recursive", Task("deep_start", add(mul(X,3),2)),
         Task("deep_new", mul(add(mul(X,3),2),add(mul(Y,3),2)), ("x","y"))),
        ("negative_log", Task("negative_start", mul(X,2)), Task("negative_ratio", div(X,add(Y,2)), ("x","y"))),
    ]
    return warm, pool, frozen, marginal


def stream(seed):
    _, pool, _, _ = workloads()
    rng = random.Random(seed)
    out = []
    while len(out) < 100:
        batch = list(pool)
        rng.shuffle(batch)
        out.extend(batch)
    return out[:100]


def fingerprint():
    def pack(t):
        return [t.name, t.program.to_dict(), t.names, t.domain, t.context]
    w,p,f,m = workloads()
    payload = [[pack(t) for t in g] for g in (w,p,f)]
    payload.append([[level,pack(a),pack(b)] for level,a,b in m])
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def confirmation():
    """Additional held-out structures fixed after the first campaign and before the revised run."""
    add = lambda a,b: op("ADD",a,b)
    sub = lambda a,b: op("SUB",a,b)
    mul = lambda a,b: op("MUL",a,b)
    div = lambda a,b: op("DIV",a,b)
    frozen = [
        Task("confirm_square_difference",mul(sub(X,2),sub(X,2))),
        Task("confirm_two_factors",mul(add(X,5),sub(Y,3)),("x","y")),
        Task("confirm_ratio",div(add(X,Y),add(mul(Y,Y),3)),("x","y")),
        Task("confirm_shared",add(mul(add(X,4),Y),mul(add(X,4),3)),("x","y")),
        Task("confirm_nested",mul(add(mul(X,3),2),sub(Y,4)),("x","y")),
        Task("confirm_reciprocal",div(sub(X,2),add(X,3))),
        Task("confirm_branch",sub(mul(X,X),mul(Y,2)),("x","y")),
        Task("confirm_deep",div(mul(add(X,2),add(Y,3)),add(Y,4)),("x","y")),
    ]
    marginal = [
        ("confirm_parameter",Task("confirm_start_shift",sub(X,4)),Task("confirm_shift",sub(X,7))),
        ("confirm_composition",Task("confirm_start_scale",mul(X,5)),
         Task("confirm_composed",add(mul(X,5),Y),("x","y"))),
        ("confirm_intermediate",Task("confirm_start_square",mul(X,X)),
         Task("confirm_shared_square",add(mul(X,X),mul(Y,Y)),("x","y"))),
        ("confirm_context",Task("confirm_start_ratio",div(X,3)),
         Task("confirm_context_target",mul(div(X,3),Y),("x","y"),context="volume")),
        ("confirm_recursive",Task("confirm_start_nested",add(mul(X,2),4)),
         Task("confirm_recursive_target",mul(add(mul(X,2),4),add(mul(Y,2),4)),("x","y"))),
        ("confirm_negative",Task("confirm_start_unused",add(X,6)),
         Task("confirm_negative_target",div(X,add(Y,2)),("x","y"))),
    ]
    return frozen,marginal


def confirmation_v2():
    """Fresh suite fixed before the family-activation correction is evaluated."""
    add=lambda a,b:op("ADD",a,b)
    sub=lambda a,b:op("SUB",a,b)
    mul=lambda a,b:op("MUL",a,b)
    div=lambda a,b:op("DIV",a,b)
    frozen=[
        Task("v2_square",mul(sub(X,5),sub(X,5))),
        Task("v2_sum_product",mul(add(X,Y),sub(X,Y)),("x","y")),
        Task("v2_ratio",div(sub(X,2),add(mul(Y,Y),1)),("x","y")),
        Task("v2_reused",add(mul(sub(X,3),Y),mul(sub(X,3),2)),("x","y")),
        Task("v2_composed",mul(add(mul(X,4),1),sub(Y,5)),("x","y")),
        Task("v2_reciprocal",div(add(X,4),sub(X,2))),
        Task("v2_branch",sub(mul(X,X),mul(Y,3)),("x","y")),
        Task("v2_deep",div(mul(sub(X,1),add(Y,2)),add(Y,5)),("x","y")),
    ]
    marginal=[
        ("v2_parameter",Task("v2_start_shift",sub(X,6)),Task("v2_new_shift",sub(X,9))),
        ("v2_composition",Task("v2_start_scale",mul(X,6)),
         Task("v2_new_composed",add(mul(X,6),Y),("x","y"))),
        ("v2_intermediate",Task("v2_start_square",mul(X,X)),
         Task("v2_new_square",sub(mul(X,X),mul(Y,Y)),("x","y"))),
        ("v2_context",Task("v2_start_ratio",div(X,4)),
         Task("v2_new_context",mul(div(X,4),Y),("x","y"),context="material")),
        ("v2_recursive",Task("v2_start_nested",add(mul(X,4),2)),
         Task("v2_new_nested",mul(add(mul(X,4),2),add(mul(Y,4),2)),("x","y"))),
        ("v2_negative",Task("v2_start_unused",sub(X,8)),
         Task("v2_negative_target",div(X,add(Y,3)),("x","y"))),
    ]
    return frozen,marginal
