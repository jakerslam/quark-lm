"""Structural anti-unification for autonomous parameterized abstraction discovery (Cycle 12, P1).

Given two concrete typed ASTs such as:
    APPLY(rot90, SELECT(color=1))
    APPLY(rot90, SELECT(color=2))
Computes their least general generalization (LGG):
    APPLY(rot90, SELECT(color=?v0))

The discovered template is a pure serializable dict/dataclass — NO arbitrary Python closures
and NO human-supplied abstraction definitions! It can be instantiated with previously unseen
parameter values (e.g., color=3, 4, 5) and serialized directly to JSON.
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ParamVar:
    name: str
    param_type: str = "any"

    def to_dict(self) -> dict[str, str]:
        return {"__var__": self.name, "type": self.param_type}


@dataclass(frozen=True)
class ExprNode:
    op: str
    args: tuple[Any, ...]  # ExprNode | ParamVar | int | str

    def to_dict(self) -> dict[str, Any]:
        def _ser(x: Any) -> Any:
            if isinstance(x, (ExprNode, ParamVar)):
                return x.to_dict()
            return x
        return {"op": self.op, "args": [_ser(a) for a in self.args]}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ExprNode":
        def _deser(x: Any) -> Any:
            if isinstance(x, dict):
                if "__var__" in x:
                    return ParamVar(x["__var__"], x.get("type", "any"))
                return cls.from_dict(x)
            return x
        return cls(d["op"], tuple(_deser(a) for a in d["args"]))

    def variables(self) -> tuple[str, ...]:
        seen: list[str] = []
        def _walk(x: Any) -> None:
            if isinstance(x, ParamVar):
                if x.name not in seen:
                    seen.append(x.name)
            elif isinstance(x, ExprNode):
                for a in x.args:
                    _walk(a)
        _walk(self)
        return tuple(seen)

    def substitute(self, env: dict[str, Any]) -> "ExprNode":
        def _sub(x: Any) -> Any:
            if isinstance(x, ParamVar):
                return env.get(x.name, x)
            if isinstance(x, ExprNode):
                return x.substitute(env)
            return x
        return ExprNode(self.op, tuple(_sub(a) for a in self.args))

    def pretty(self) -> str:
        parts = []
        for a in self.args:
            if isinstance(a, ExprNode):
                parts.append(a.pretty())
            elif isinstance(a, ParamVar):
                parts.append(f"?{a.name}")
            else:
                parts.append(repr(a))
        return f"{self.op}({', '.join(parts)})"


def anti_unify(a: Any, b: Any, _memo: dict[tuple, ParamVar] | None = None) -> Any:
    """Plotkin's least general generalization (structural anti-unification) over typed ExprNodes."""
    memo = _memo if _memo is not None else {}
    if a == b:
        return a
    if isinstance(a, ExprNode) and isinstance(b, ExprNode) and a.op == b.op and len(a.args) == len(b.args):
        new_args = tuple(anti_unify(x, y, memo) for x, y in zip(a.args, b.args))
        return ExprNode(a.op, new_args)
    # Differing subterms collapse to a shared variable keyed by the exact (a, b) pair!
    # (Preserves equality constraints when the same pair repeats in multiple positions!)
    key = (repr(a), repr(b))
    if key not in memo:
        inferred_type = type(a).__name__ if type(a) is type(b) else "any"
        memo[key] = ParamVar(f"v{len(memo)}", inferred_type)
    return memo[key]


def execute_expr(expr: ExprNode, grid: Any, prim_ops: dict[str, Any], apply_masked_fn: Any) -> Any:
    """Safe allowlisted AST interpreter (never uses eval/exec!)."""
    if expr.op == "APPLY":
        inner_op_node, sel_node = expr.args
        assert isinstance(inner_op_node, ExprNode) and inner_op_node.op == "PRIM"
        assert isinstance(sel_node, ExprNode) and sel_node.op == "SELECT_COLOR"
        op_name = str(inner_op_node.args[0])
        color = int(sel_node.args[0])
        return apply_masked_fn(grid, color, prim_ops[op_name])
    if expr.op == "SEQ":
        cur = grid
        for step in expr.args:
            cur = execute_expr(step, cur, prim_ops, apply_masked_fn)
        return cur
    if expr.op == "PRIM":
        return prim_ops[str(expr.args[0])](grid)
    raise ValueError(f"Unsupported AST op: {expr.op!r}")
