"""Demand-driven quantitative synthesis with a shared resource budget."""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from itertools import zip_longest
import time
from typing import Any, Iterator

from concept.quantitative.bottom_up_synth import BINARY_OPS
from concept.quantitative.engine import MathError, eval_math_expr
from concept.quantitative.selective_synth import count_expanded_ops
from concept.tokens.anti_unify import ExprNode
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary


class BudgetExceeded(Exception):
    pass


@dataclass
class Budget:
    candidates: int = 250
    primitives: int | None = None
    seconds: float | None = None
    started: float = field(default_factory=time.perf_counter)
    constructed: int = 0
    evaluated: int = 0
    primitive_execs: int = 0
    inverse_execs: int = 0
    call_execs: int = 0
    recursive_calls: int = 0
    retrievals: int = 0
    bindings: int = 0
    descriptors: int = 0
    validations: int = 0
    promotions: int = 0
    peak_bank: int = 0
    generation_seconds: float = 0.0
    evaluation_seconds: float = 0.0
    pruned: int = 0
    replacements: int = 0

    def check(self) -> None:
        if self.seconds is not None and time.perf_counter() - self.started >= self.seconds:
            raise BudgetExceeded("wall_clock")

    def operation(self, op: str, depth: int) -> None:
        self.check()
        if op == "CALL":
            self.call_execs += 1
            self.recursive_calls += int(depth > 0)
        else:
            if self.primitives is not None and self.primitive_execs >= self.primitives:
                raise BudgetExceeded("primitive")
            self.primitive_execs += 1

    def inverse_operation(self, op: str, depth: int) -> None:
        self.operation(op, depth)
        self.inverse_execs += 1

    def snapshot(self) -> dict:
        return {k: v for k, v in vars(self).items() if k not in ("started", "seconds")} | {
            "elapsed_seconds": time.perf_counter() - self.started
        }


@dataclass
class Entry:
    expr: ExprNode
    signature: tuple
    cost: int
    depth: int


def _primitive_candidates(entries: list[Entry]) -> Iterator[ExprNode]:
    for op in BINARY_OPS:
        for i, a in enumerate(entries):
            for b in entries[i:] if op.commutative else entries:
                yield ExprNode(op.name, (a.expr, b.expr))


def _call_candidates(ids: list[str], entries: list[Entry], lib: CognitiveTokenLibrary,
                     budget: Budget) -> Iterator[ExprNode]:
    # Entries are ordered by expanded cost and depth, with no fixed first-N binding rule.
    for tid in ids:
        arity = len(lib.tokens[tid].param_names)
        if arity == 1:
            for a in entries:
                budget.bindings += 1
                yield ExprNode("CALL", (tid, a.expr))
        elif arity == 2:
            for a in entries:
                for b in entries:
                    budget.bindings += 1
                    yield ExprNode("CALL", (tid, a.expr, b.expr))


def search(demos: list[tuple[dict, Any]], names: tuple[str, ...], lib: CognitiveTokenLibrary,
           ids: list[str], budget: Budget, *, depth: int = 2, bank_limit: int = 40,
           schedule: str = "progressive", initial: int = 4,
           constants: tuple[int, ...] = (1, 2, 3), allow_unverified: bool = False,
           rejected: frozenset = frozenset(), accept=None) -> ExprNode | None:
    """Explore depth before widening. All stages share one budget.

    Finite signatures are observational evidence. Keep two representatives and
    replace the active entry when a cheaper one arrives.
    """
    if not demos or schedule not in ("flat", "fixed", "progressive", "joint", "cost"):
        raise ValueError("invalid_search")
    envs = [e for e, _ in demos]
    target = tuple(Fraction(y) for _, y in demos)
    ids = list(dict.fromkeys(i for i in ids if i in lib.tokens and len(lib.tokens[i].param_names) in (1, 2)
                             and (allow_unverified or lib.tokens[i].epistemic_status == "validated")))
    budget.retrievals += 1
    widths = [len(ids)]
    if schedule in ("progressive", "joint", "cost"):
        widths = list(dict.fromkeys([min(initial, len(ids)), min(initial * 3, len(ids)), len(ids)]))
    elif schedule == "fixed":
        widths = [min(initial, len(ids))]

    def evaluate(expr: ExprNode, d: int) -> tuple[Entry | None, bool]:
        budget.evaluated += 1
        t = time.perf_counter()
        try:
            values = []
            for env in envs:
                v = eval_math_expr(expr, env, lib, _on_op=budget.operation)
                if isinstance(v, (MathError, bool)):
                    return None, False
                values.append(v)
            sig = tuple(values)
            return Entry(expr, sig, count_expanded_ops(expr, lib), d), sig == target
        finally:
            budget.evaluation_seconds += time.perf_counter() - t

    def construct(iterator: Iterator[ExprNode]) -> Iterator[ExprNode]:
        while budget.constructed < budget.candidates:
            budget.check()
            t = time.perf_counter()
            try:
                expr = next(iterator)
            except StopIteration:
                return
            finally:
                budget.generation_seconds += time.perf_counter() - t
            budget.constructed += 1
            yield expr

    stages = [(w, depth) for w in widths]
    if schedule == "joint" and depth > 1:
        stages = [(widths[0], 1), *((w, depth) for w in widths)]
    try:
        for width, stage_depth in stages:
            bank: dict[tuple, list[Entry]] = {}

            def insert(entry: Entry) -> None:
                group = bank.setdefault(entry.signature, [])
                if any(e.expr == entry.expr for e in group):
                    budget.pruned += 1
                    return
                if group:
                    budget.pruned += 1
                group.append(entry)
                group.sort(key=lambda e: (e.cost, e.depth, e.expr.pretty()))
                if len(group) > 2:
                    removed = group.pop()
                    if removed is not entry:
                        budget.replacements += 1
                budget.peak_bank = max(budget.peak_bank, sum(map(len, bank.values())))

            leaves = (ExprNode("VAR", (n,)) for n in names)
            from itertools import chain
            constants_iter = (ExprNode("CONST", (c,)) for c in constants)
            for expr in construct(chain(leaves, constants_iter)):
                entry, hit = evaluate(expr, 0)
                if hit and expr not in rejected and (accept is None or accept(expr)):
                    return expr
                if entry:
                    insert(entry)

            for d in range(1, stage_depth + 1):
                entries = sorted((e for g in bank.values() for e in g if e.depth < d),
                                 key=lambda e: (e.cost, e.depth, e.expr.pretty()))[:bank_limit]
                prims = _primitive_candidates(entries)
                calls = _call_candidates(ids[:width], entries, lib, budget)
                if schedule == "cost":
                    stream = _cost_order(entries, ids[:width], lib, budget)
                elif schedule == "flat":
                    from itertools import chain
                    stream = chain(calls, prims)
                else:
                    stream = _interleave(calls, prims)
                for expr in construct(stream):
                    entry, hit = evaluate(expr, d)
                    if hit and expr not in rejected and (accept is None or accept(expr)):
                        return expr
                    if entry:
                        insert(entry)
                if budget.constructed >= budget.candidates:
                    return None
    except BudgetExceeded:
        return None
    return None


def _interleave(a: Iterator, b: Iterator) -> Iterator:
    sentinel = object()
    for x, y in zip_longest(a, b, fillvalue=sentinel):
        if x is not sentinel:
            yield x
        if y is not sentinel:
            yield y


def shallow_composition_search(demos, names, lib, ids, budget, constants=(1, 2, 3)):
    """Search one binary operation over an atom and a unary transformation.

    Primitive inner expressions are also considered. The grammar is bounded
    and independent of the target. All candidates share the supplied budget.
    """
    atoms = [*(ExprNode("VAR", (n,)) for n in names),
             *(ExprNode("CONST", (c,)) for c in constants)]
    unary = [tid for tid in ids if tid in lib.tokens and len(lib.tokens[tid].param_names) == 1
             and lib.tokens[tid].epistemic_status == "validated"]
    target = tuple(Fraction(y) for _, y in demos)

    def candidates():
        for atom in atoms:
            yield atom
        for op in BINARY_OPS:
            for a in atoms:
                for b in atoms:
                    yield ExprNode(op.name, (a, b))
        for tid in unary:
            for a in atoms:
                inner = ExprNode("CALL", (tid, a))
                yield inner
                for op in BINARY_OPS:
                    for b in atoms:
                        yield ExprNode(op.name, (inner, b))
                        if not op.commutative:
                            yield ExprNode(op.name, (b, inner))
        for inner_op in BINARY_OPS:
            for a in atoms:
                for b in atoms:
                    inner = ExprNode(inner_op.name, (a, b))
                    for outer_op in BINARY_OPS:
                        for c in atoms:
                            yield ExprNode(outer_op.name, (inner, c))
                            if not outer_op.commutative:
                                yield ExprNode(outer_op.name, (c, inner))

    try:
        iterator = iter(candidates())
        while budget.constructed < budget.candidates:
            budget.check()
            t = time.perf_counter()
            try:
                expr = next(iterator)
            except StopIteration:
                return None
            finally:
                budget.generation_seconds += time.perf_counter() - t
            budget.constructed += 1
            budget.evaluated += 1
            t = time.perf_counter()
            try:
                values = tuple(eval_math_expr(expr, env, lib, _on_op=budget.operation) for env, _ in demos)
            finally:
                budget.evaluation_seconds += time.perf_counter() - t
            if values == target:
                return expr
    except BudgetExceeded:
        return None
    return None


def goal_directed_search(demos, names, lib, ids, budget, max_bank=64, rejected=frozenset()):
    """Build a small forward bank and invert binary goals against its signatures.

    Inversion is limited to uniquely determined values. Ambiguous zero products
    remain available to ordinary search. All arithmetic probes are charged.
    """
    target = tuple(Fraction(y) for _, y in demos)
    envs = [e for e, _ in demos]
    bank = {}
    ids = [t for t in ids if t in lib.tokens and lib.tokens[t].epistemic_status == "validated"
           and len(lib.tokens[t].param_names) in (1, 2)]

    def add(expr, sig, cost):
        if sig == target and expr not in rejected:
            return expr
        if sig not in bank and len(bank) < max_bank:
            bank[sig] = Entry(expr, sig, cost, cost)
            budget.peak_bank = max(budget.peak_bank, len(bank))
        return None

    def charge():
        budget.check()
        if budget.constructed >= budget.candidates:
            raise BudgetExceeded("candidate")
        budget.constructed += 1
        budget.evaluated += 1

    def evaluate(expr):
        return tuple(eval_math_expr(expr, e, lib, _on_op=budget.operation) for e in envs)

    def primitive(op, a, b, inverse_probe=False):
        return tuple(eval_math_expr(ExprNode(op, (x, y)), {}, lib, _on_op=budget.inverse_operation if inverse_probe else budget.operation)
                     for x, y in zip(a, b))

    def probe():
        for a in sorted(bank.values(), key=lambda e: e.cost):
            for op in ("ADD", "SUB", "MUL", "DIV"):
                try:
                    if op == "ADD":
                        wanted = primitive("SUB", target, a.signature, True)
                    elif op == "SUB":
                        wanted = primitive("SUB", a.signature, target, True)
                    elif op == "MUL":
                        if any(v == 0 for v in a.signature):
                            continue
                        wanted = primitive("DIV", target, a.signature, True)
                    else:
                        if any(v == 0 for v in target):
                            continue
                        wanted = primitive("DIV", a.signature, target, True)
                    budget.bindings += 1
                    b = bank.get(wanted)
                    if b is None:
                        continue
                    expr = ExprNode(op, (a.expr, b.expr))
                    if expr in rejected:
                        continue
                    charge()
                    if evaluate(expr) == target:
                        return expr
                except (ZeroDivisionError, TypeError):
                    continue
        return None

    try:
        for expr in [*(ExprNode("VAR", (n,)) for n in names),
                     *(ExprNode("CONST", (c,)) for c in (1, 2, 3))]:
            charge()
            found = add(expr, evaluate(expr), 0)
            if found:
                return found
        leaves = list(bank.values())
        for op in BINARY_OPS:
            for i, a in enumerate(leaves):
                for b in leaves[i:] if op.commutative else leaves:
                    charge()
                    sig = primitive(op.name, a.signature, b.signature)
                    if any(isinstance(v, MathError) for v in sig):
                        continue
                    found = add(ExprNode(op.name, (a.expr, b.expr)), sig, 1)
                    if found:
                        return found
        for tid in ids:
            arity = len(lib.tokens[tid].param_names)
            for a in leaves:
                for b in ([None] if arity == 1 else leaves):
                    charge()
                    expr = ExprNode("CALL", (tid, a.expr, *((b.expr,) if b else ())))
                    sig = evaluate(expr)
                    if not any(isinstance(v, MathError) for v in sig):
                        found = add(expr, sig, 1)
                        if found:
                            return found
        found = probe()
        if found:
            return found
        # Expand promising low-cost intermediates, then refine the goal again.
        entries = sorted(bank.values(), key=lambda e: e.cost)[:24]
        for op in BINARY_OPS:
            for i, a in enumerate(entries):
                for b in entries[i:] if op.commutative else entries:
                    if budget.constructed >= min(budget.candidates, 600):
                        return probe()
                    charge()
                    sig = primitive(op.name, a.signature, b.signature)
                    if any(isinstance(v, MathError) for v in sig):
                        continue
                    found = add(ExprNode(op.name, (a.expr, b.expr)), sig, a.cost + b.cost + 1)
                    if found:
                        return found
        return probe()
    except BudgetExceeded:
        return None


def _cost_order(entries: list[Entry], ids: list[str], lib: CognitiveTokenLibrary,
                budget: Budget) -> Iterator[ExprNode]:
    """Merge sorted rows of argument pairs without materializing the product."""
    import heapq
    heap = []
    specs = [(op.name, None, op.commutative) for op in BINARY_OPS]
    specs += [("CALL", tid, False) for tid in ids if len(lib.tokens[tid].param_names) == 2]
    unary = [tid for tid in ids if len(lib.tokens[tid].param_names) == 1]
    for s, (_, _, commutative) in enumerate(specs):
        for i, a in enumerate(entries):
            j = i if commutative else 0
            if j < len(entries):
                heapq.heappush(heap, (a.cost + entries[j].cost + 1, s, i, j))
    for u, tid in enumerate(unary, len(specs)):
        if entries:
            heapq.heappush(heap, (entries[0].cost + 1, u, 0, 0))
    while heap:
        _, s, i, j = heapq.heappop(heap)
        if s >= len(specs):
            tid = unary[s - len(specs)]
            budget.bindings += 1
            yield ExprNode("CALL", (tid, entries[i].expr))
            if i + 1 < len(entries):
                heapq.heappush(heap, (entries[i + 1].cost + 1, s, i + 1, 0))
            continue
        op, tid, _ = specs[s]
        if tid is not None:
            budget.bindings += 1
        args = (entries[i].expr, entries[j].expr)
        yield ExprNode(op, (tid, *args) if tid is not None else args)
        if j + 1 < len(entries):
            heapq.heappush(heap, (entries[i].cost + entries[j + 1].cost + 1, s, i, j + 1))
