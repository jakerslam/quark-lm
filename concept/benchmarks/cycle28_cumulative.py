"""Nested acquisition trajectories and real forked marginal challenges."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction as F
import random
import time

from concept.benchmarks.cycle28_families import digest, printable
from concept.benchmarks.cycle28_novelty import equivalent
from concept.benchmarks.cycle28_search import family_solution
from concept.quantitative.behavior_index import BehaviorIndex
from concept.quantitative.bottom_up_synth import validate_and_register_token
from concept.quantitative.engine import eval_math_expr
from concept.quantitative.lazy_search import Budget, BudgetExceeded, search
from concept.tokens.abstraction import FamilyIndex, scoped
from concept.tokens.anti_unify import ExprNode as E, ParamVar
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary


X, Y = E("VAR", ("x",)), E("VAR", ("y",))


def op(name, a, b):
    return E(name, (a, b))


def value(n, env):
    """Independent benchmark oracle for arithmetic expressions."""
    if isinstance(n, (int, F)):
        return F(n)
    if n.op == "VAR":
        return F(env[n.args[0]])
    a, b = (value(x, env) for x in n.args)
    return {"ADD": lambda: a + b, "SUB": lambda: a - b,
            "MUL": lambda: a * b, "DIV": lambda: a / b}[n.op]()


@dataclass
class Task:
    name: str
    expr: E
    names: tuple[str, ...] = ("x",)
    depth: int = 2

    def samples(self, seed):
        rng = random.Random(seed)
        train = [{n: rng.choice((-9, -6, -3, 2, 4, 7, 11)) for n in self.names} for _ in range(5)]
        held = [{n: rng.choice((F(-7, 2), F(1, 2), 13, 17, 23)) for n in self.names} for _ in range(4)]
        return ([(e, value(self.expr, e)) for e in train],
                [(e, value(self.expr, e)) for e in held])


def partitions():
    frozen = [
        Task("square_shift", op("MUL", op("ADD", X, 4), op("ADD", X, 4)), depth=3),
        Task("shift_product", op("MUL", op("ADD", X, 3), Y), ("x", "y")),
        Task("ratio_shift", op("DIV", op("ADD", X, 4), Y), ("x", "y")),
        Task("affine_two", op("ADD", op("MUL", X, 3), Y), ("x", "y")),
        Task("difference_product", op("MUL", op("SUB", X, Y), Y), ("x", "y")),
        Task("nested_affine", op("ADD", op("MUL", op("ADD", X, 4), 3), 2), depth=3),
        Task("ratio_product", op("DIV", op("MUL", X, Y), op("ADD", Y, 2)), ("x", "y"), 3),
        Task("branching", op("ADD", op("MUL", X, X), op("MUL", Y, 3)), ("x", "y"), 3),
    ]
    pool = []
    for k in range(1, 6):
        pool.extend((Task(f"offset{k}", op("ADD", X, k), depth=1),
                     Task(f"scale{k}", op("MUL", X, k), depth=1),
                     Task(f"subtract{k}", op("SUB", X, k), depth=1)))
        for b in range(1, 6):
            pool.append(Task(f"affine{k}_{b}", op("ADD", op("MUL", X, k), b)))
        pool.append(Task(f"square{k}", op("MUL", op("ADD", X, k), op("ADD", X, k)), depth=3))
    pool.extend(Task(n, op(o, X, Y), ("x", "y"), 1)
                for n, o in (("sum", "ADD"), ("difference", "SUB"), ("product", "MUL"), ("ratio", "DIV")))
    # Exclude algebraically equivalent complete expressions, including duplicates.
    accepted = []
    excluded = []
    for task in pool:
        comparisons = [equivalent(task.expr, other.expr) for other in frozen + accepted]
        if any(c is True for c in comparisons) or any(c is None for c in comparisons):
            excluded.append(task.name)
        else:
            accepted.append(task)
    overlap = {t.name: [p.name for p in accepted if equivalent(t.expr, p.expr) is not False] for t in frozen}
    return accepted, frozen, {"excluded": excluded, "overlap": overlap,
                              "method": "rational polynomial cross multiplication, conservative about domains"}


class Learner:
    def __init__(self):
        self.lib = CognitiveTokenLibrary()
        self.index = FamilyIndex(self.lib)
        self.sources = {}
        self.validation = {}
        self.acquired = {}
        self.seconds = 0.0
        self.counts = {"constructed": 0, "evaluated": 0, "primitive_execs": 0, "call_execs": 0,
                       "validations": 0, "promotions": 0, "abstraction_seconds": 0.0, "index_seconds": 0.0}
        self.behavior = None

    def refresh(self, hierarchical):
        t = time.perf_counter()
        self.behavior = BehaviorIndex(self.lib)
        self.counts["index_seconds"] += time.perf_counter() - t
        if hierarchical:
            t = time.perf_counter()
            self.index.discover(self.sources, self.validation)
            self.counts["abstraction_seconds"] += time.perf_counter() - t

    def solve(self, task, demos, condition):
        b = Budget(candidates=250, primitives=20000)
        if condition == "hierarchical":
            expr = family_solution(self.index, demos, task.names, b)
            if expr:
                return expr, b
        ids = []
        if condition in ("flat", "isolated"):
            ids = [tid for tid in self.lib.tokens if tid.startswith("tok:episode:")]
        elif condition in ("selective", "hierarchical") and self.behavior:
            ids, info = self.behavior.retrieve(demos, len(task.names))
            ids = [tid for tid in ids if tid.startswith("tok:episode:")]
            b.descriptors += info["visited"]
        expr = search(demos, task.names, self.lib, ids, b, depth=task.depth,
                      bank_limit=20, schedule="joint" if condition in ("selective", "hierarchical") else "flat")
        return expr, b

    def acquire(self, task, demos, held, condition):
        start = time.perf_counter()
        expr, budget = self.solve(task, demos, "fresh" if condition in ("fresh", "isolated") else condition)
        self.counts["validations"] += int(expr is not None)
        valid = expr is not None and all(eval_math_expr(expr, e, self.lib, _on_op=budget.operation) == y for e, y in held)
        promoted = False
        if valid and task.name not in self.acquired:
            tid = "tok:episode:" + task.name
            template = scoped(expr)
            if isinstance(template, ParamVar):
                template = E("VAR", (template.name,))
            elif not isinstance(template, E):
                template = E("CONST", (template,))
            target_lib = self.lib if condition != "fresh" else CognitiveTokenLibrary()
            try:
                status = validate_and_register_token(target_lib, tid, template, task.names, held,
                                                     provenance="cycle28_independent", on_op=budget.operation, strict=True)
            except BudgetExceeded:
                status = "budget_exhausted"
            if status == "promoted_validated":
                self.acquired[task.name] = tid
                if condition != "fresh":
                    self.sources[tid] = (task.names, task.name)
                    self.validation[tid] = held
                    self.counts["promotions"] += 1
                    self.refresh(condition == "hierarchical")
                    promoted = True
        self.counts["constructed"] += budget.constructed
        self.counts["evaluated"] += budget.evaluated
        self.counts["primitive_execs"] += budget.primitive_execs
        self.counts["call_execs"] += budget.call_execs
        self.seconds += time.perf_counter() - start
        return {"valid": valid, "promoted": promoted, "expression": expr.to_dict() if expr else None,
                "budget": budget.snapshot()}

    def snapshot(self):
        return {"unique_validated": len(self.acquired), "seconds": self.seconds,
                "acquisitions_per_second": len(self.acquired) / self.seconds if self.seconds else 0,
                "families": len(self.index.families), **self.counts}


def evaluate(learner, tasks, seed, condition):
    rows = []
    start = time.perf_counter()
    for i, task in enumerate(tasks):
        demos, held = task.samples(seed * 1000 + i)
        expr, b = learner.solve(task, demos, condition)
        trace = []
        ok = expr is not None and all(eval_math_expr(expr, e, learner.lib, _trace=trace, _on_op=b.operation) == y
                                      for e, y in held)
        rows.append({"task": task.name, "correct": ok, "budget": b.snapshot(),
                     "expression": expr.to_dict() if expr else None,
                     "calls": [v for op_name, v in trace if op_name == "CALL"],
                     "partition_hash": digest([demos, held])})
    elapsed = time.perf_counter() - start
    return {"solved": sum(r["correct"] for r in rows), "total": len(rows), "seconds": elapsed,
            "solutions_per_second": sum(r["correct"] for r in rows) / elapsed, "tasks": rows}


def marginal(learner, condition, seed):
    challenges = [
        (Task("m_shift_scale", op("MUL", op("ADD", X, 6), 3)),
         Task("down_shift_scale", op("ADD", op("MUL", op("ADD", X, 6), 3), 1), depth=3)),
        (Task("m_square_shift", op("MUL", op("ADD", X, 6), op("ADD", X, 6)), depth=3),
         Task("down_square_shift", op("ADD", op("MUL", op("ADD", X, 6), op("ADD", X, 6)), 2), depth=3)),
        (Task("m_ratio", op("DIV", op("ADD", X, 5), Y), ("x", "y")),
         Task("down_ratio", op("ADD", op("DIV", op("ADD", X, 5), Y), 2), ("x", "y"), 3)),
    ]
    rows = []
    for i, (task, downstream) in enumerate(challenges):
        fork = deepcopy(learner)
        control = deepcopy(learner)
        demos, held = task.samples(seed * 100 + i)
        acquisition = fork.acquire(task, demos, held, condition if condition != "fresh" else "isolated")
        dd, dh = downstream.samples(seed * 100 + i + 20)
        expr, b = fork.solve(downstream, dd, condition if condition != "fresh" else "flat")
        base, bb = control.solve(downstream, dd, condition if condition != "fresh" else "flat")
        trace = []
        ok = expr is not None and all(eval_math_expr(expr, e, fork.lib, _trace=trace, _on_op=b.operation) == y
                                      for e, y in dh)
        tid = fork.acquired.get(task.name)
        used = bool(tid and any(o == "CALL" and v.startswith(tid + "(") for o, v in trace))
        base_ok = base is not None and all(eval_math_expr(base, e, control.lib, _on_op=bb.operation) == y for e, y in dh)
        rows.append({"challenge": task.name, "acquisition": acquisition, "downstream_correct": ok,
                     "new_capability_executed": used, "control_correct": base_ok,
                     "downstream_budget": b.snapshot(), "control_budget": bb.snapshot(),
                     "trace": trace, "partition_hash": digest([demos, held, dd, dh])})
    return printable(rows)


def run(progress=print):
    pool, frozen, novelty = partitions()
    conditions = ("fresh", "isolated", "flat", "selective", "hierarchical")
    seeds = []
    for seed in (2801, 2802, 2803):
        rng = random.Random(seed)
        stream = list(pool)
        rng.shuffle(stream)
        stream = (stream * (100 // len(stream) + 1))[:100]
        learners = {c: Learner() for c in conditions}
        checkpoints = {}
        episodes = {c: [] for c in conditions}
        for i in range(101):
            if i in (0, 10, 30, 100):
                progress(f"Cycle 28 cumulative seed {seed}, checkpoint {i}")
                checkpoints[str(i)] = {
                    c: {"acquisition": learners[c].snapshot(),
                        "frozen": evaluate(learners[c], frozen, seed, c),
                        "marginal": marginal(learners[c], c, seed + i)}
                    for c in conditions
                }
            if i == 100:
                break
            task = stream[i]
            demos, held = task.samples(seed * 1000 + i)
            for c in conditions:
                row = learners[c].acquire(task, demos, held, c)
                episodes[c].append({"task": task.name, "partition_hash": digest([demos, held]), **row})
        seeds.append({"seed": seed, "stream_hash": digest([t.name for t in stream]),
                      "checkpoints": checkpoints, "episodes": episodes})
    return printable({"novelty": novelty, "seeds": seeds,
                      "notes": ["Repeated episodes can validate known capabilities. Only distinct task identities count as acquisitions.",
                                "Fresh retains no library. Isolated stores validated capabilities but cannot use them during acquisition.",
                                "Marginal forks are discarded after each probe. Evaluation time is excluded from acquisition time."]})
