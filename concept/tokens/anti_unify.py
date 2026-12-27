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

    def variables_typed(self) -> list[tuple[str, str]]:
        seen: dict[str, str] = {}
        def _walk(x: Any) -> None:
            if isinstance(x, ParamVar):
                if x.name not in seen:
                    seen[x.name] = x.param_type
            elif isinstance(x, ExprNode):
                for a in x.args:
                    _walk(a)
        _walk(self)
        return list(seen.items())

    def skeleton(self) -> str:
        """Structural signature for fast O(1) clustering (replaces leaves with '_')."""
        parts = []
        for a in self.args:
            if isinstance(a, ExprNode):
                parts.append(a.skeleton())
            else:
                parts.append("_")
        return f"{self.op}({','.join(parts)})"

    def substitute(self, env: dict[str, Any], *, check_types: bool = False) -> "ExprNode":
        def _sub(x: Any) -> Any:
            if isinstance(x, ParamVar):
                if x.name in env:
                    val = env[x.name]
                    if check_types:
                        if x.param_type == "color" and not (isinstance(val, int) and 0 <= val <= 9):
                            raise TypeError(f"Expected color 0..9 for ?{x.name}, got {val!r}")
                        if x.param_type == "op" and not isinstance(val, str):
                            raise TypeError(f"Expected op name str for ?{x.name}, got {val!r}")
                        if x.param_type == "callable" and not (isinstance(val, str) and val.startswith("tok:")):
                            raise TypeError(f"Expected token ID for ?{x.name}, got {val!r}")
                    return val
                return x
            if isinstance(x, ExprNode):
                return x.substitute(env, check_types=check_types)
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


def _infer_arg_type(parent_op: str | None, arg_idx: int, a: Any, b: Any) -> str:
    if parent_op in ("SELECT_COLOR", "FILL_HOLES", "COLOR_SWAP", "RECOLOR") and isinstance(a, int) and isinstance(b, int):
        return "color"
    if parent_op == "CALL" and arg_idx >= 1 and isinstance(a, int) and isinstance(b, int):
        return "color"
    if parent_op == "PRIM" and isinstance(a, str) and isinstance(b, str):
        return "op"
    if parent_op == "SHIFT" and isinstance(a, int) and isinstance(b, int):
        return "coord"
    return type(a).__name__ if type(a) is type(b) else "any"


def anti_unify(
    a: Any,
    b: Any,
    _memo: dict[tuple, ParamVar] | None = None,
    _parent_op: str | None = None,
    _arg_idx: int = 0,
) -> Any:
    """Plotkin's least general generalization (typed structural anti-unification) over ExprNodes."""
    memo = _memo if _memo is not None else {}
    if a == b:
        return a
    if isinstance(a, ExprNode) and isinstance(b, ExprNode) and a.op == b.op and len(a.args) == len(b.args):
        new_args = tuple(
            anti_unify(x, y, memo, _parent_op=a.op, _arg_idx=i)
            for i, (x, y) in enumerate(zip(a.args, b.args))
        )
        return ExprNode(a.op, new_args)
    # Differing subterms collapse to a shared variable keyed by the exact (a, b) pair!
    # (Preserves equality constraints when the same pair repeats in multiple positions!)
    key = (repr(a), repr(b))
    if key not in memo:
        inferred_type = _infer_arg_type(_parent_op, _arg_idx, a, b)
        memo[key] = ParamVar(f"v{len(memo)}", inferred_type)
    return memo[key]


def execute_expr(
    expr: ExprNode,
    grid: Any,
    prim_ops: dict[str, Any],
    apply_masked_fn: Any,
    token_lib: Any = None,
    _depth: int = 0,
    _max_depth: int = 8,
    _invalid_cls: type | None = None,
    _trace: list[tuple[str, str]] | None = None,
    _rel_hooks: dict[str, Any] | None = None,
) -> Any:
    """Safe allowlisted AST interpreter with genuine recursive CALL, execution trace, and unified relational ops."""
    if _depth > _max_depth:
        raise RecursionError(f"CognitiveToken call depth exceeded {_max_depth}")

    def _is_invalid(val: Any) -> bool:
        return _invalid_cls is not None and isinstance(val, _invalid_cls)

    if expr.op == "APPLY":
        inner_op_node, sel_node = expr.args
        assert isinstance(inner_op_node, ExprNode) and inner_op_node.op == "PRIM"
        assert isinstance(sel_node, ExprNode) and sel_node.op == "SELECT_COLOR"
        op_name = str(inner_op_node.args[0])
        color = int(sel_node.args[0])
        if _trace is not None:
            _trace.append(("APPLY", f"{op_name}:c={color}"))
        return apply_masked_fn(grid, color, prim_ops[op_name])
    if expr.op == "CALL":
        if token_lib is None:
            raise ValueError("CALL requires token_lib")
        tid = str(expr.args[0])
        if tid not in token_lib.tokens:
            raise KeyError(f"Missing CognitiveToken dependency: {tid!r}")
        tok = token_lib.tokens[tid]
        vals = expr.args[1:]
        if len(vals) != len(tok.param_names):
            raise TypeError(f"Token {tid!r} expects {len(tok.param_names)} args, got {len(vals)}")
        if _trace is not None:
            _trace.append(("CALL", tid))
        env = dict(zip(tok.param_names, vals))
        instantiated = tok.template.substitute(env, check_types=True)
        return execute_expr(
            instantiated, grid, prim_ops, apply_masked_fn, token_lib,
            _depth + 1, _max_depth, _invalid_cls, _trace, _rel_hooks,
        )
    if expr.op == "SEQ":
        cur = grid
        for step in expr.args:
            cur = execute_expr(
                step, cur, prim_ops, apply_masked_fn, token_lib,
                _depth + 1, _max_depth, _invalid_cls, _trace, _rel_hooks,
            )
            if _is_invalid(cur):
                return cur  # propagate immediately — NEVER mask failure!
        return cur
    if expr.op == "PRIM":
        op_name = str(expr.args[0])
        if _trace is not None:
            _trace.append(("PRIM", op_name))
        return prim_ops[op_name](grid)
    if expr.op == "REL_LOCAL" and _rel_hooks is not None:
        sel_name, local_op = str(expr.args[0]), str(expr.args[1])
        if _trace is not None:
            _trace.append(("REL_LOCAL", f"{sel_name}:{local_op}"))
        return _rel_hooks["rel_local"](grid, sel_name, local_op)
    if expr.op == "REL_PLACE" and _rel_hooks is not None:
        tgt_sel, ref_sel, rel_op = str(expr.args[0]), str(expr.args[1]), str(expr.args[2])
        if _trace is not None:
            _trace.append(("REL_PLACE", f"{tgt_sel}->{ref_sel}:{rel_op}"))
        return _rel_hooks["rel_place"](grid, tgt_sel, ref_sel, rel_op)
    raise ValueError(f"Unsupported AST op: {expr.op!r}")


def ast_node_count(expr: Any) -> int:
    """Actual structural node count for real description-length accounting."""
    if isinstance(expr, ExprNode):
        return 1 + sum(ast_node_count(a) for a in expr.args)
    return 1


def expanded_prim_cost(expr: ExprNode, token_lib: Any = None, _seen: frozenset[str] = frozenset()) -> int:
    """Exact expanded primitive execution depth/cost through recursive CALL references."""
    if expr.op == "PRIM":
        return 1
    if expr.op == "APPLY":
        return 1
    if expr.op == "SEQ":
        return sum(expanded_prim_cost(step, token_lib, _seen) for step in expr.args if isinstance(step, ExprNode))
    if expr.op == "CALL" and token_lib is not None:
        tid = str(expr.args[0])
        if tid in _seen or tid not in token_lib.tokens:
            return 1
        return expanded_prim_cost(token_lib.tokens[tid].template, token_lib, _seen | {tid})
    return 1
