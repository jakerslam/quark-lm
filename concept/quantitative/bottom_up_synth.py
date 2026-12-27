"""General type-aware bottom-up enumerative synthesis with observational equivalence (Cycle 22).

Replaces hardcoded expression families with genuine bottom-up composition over:
  - Input variables (`VAR`)
  - Constants
  - Binary arithmetic ops (`ADD`, `SUB`, `MUL`, `DIV`) with commutative canonicalization
  - First-class acquired `CognitiveToken`s (`CALL`) with explicit scoped argument binding!

Note: expressions are scoped to `eval_math_expr` using exact `fractions.Fraction` arithmetic.
Derived dependencies are extracted STRICTLY from the executable AST — never hardcoded!
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from concept.quantitative.engine import MathError, NumVal, eval_math_expr
from concept.tokens.anti_unify import ExprNode
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary, validate_signature


@dataclass(frozen=True)
class OpSpec:
    name: str
    arity: int
    commutative: bool = False


BINARY_OPS: tuple[OpSpec, ...] = (
    OpSpec("ADD", 2, commutative=True),
    OpSpec("SUB", 2, commutative=False),
    OpSpec("MUL", 2, commutative=True),
    OpSpec("DIV", 2, commutative=False),
)


def extract_actual_dependencies(expr: Any) -> tuple[str, ...]:
    """Derive dependencies STRICTLY from the executable AST (never manual declarations!)."""
    deps: list[str] = []
    def _walk(n: Any) -> None:
        if isinstance(n, ExprNode):
            if n.op == "CALL" and n.args:
                deps.append(str(n.args[0]))
            elif n.op in ("ADD", "SUB", "MUL", "DIV", "IF_GT"):
                deps.append(f"prim:math.{n.op.lower()}")
            for a in n.args:
                _walk(a)
    _walk(expr)
    return tuple(dict.fromkeys(deps))


def _eval_vec(expr: ExprNode, envs: list[dict[str, NumVal]], lib: CognitiveTokenLibrary | None) -> tuple[Fraction, ...] | None:
    vals: list[Fraction] = []
    for env in envs:
        r = eval_math_expr(expr, env, lib)
        if isinstance(r, (MathError, bool)):
            return None
        vals.append(r)
    return tuple(vals)


@dataclass
class BottomUpResult:
    expr: ExprNode | None
    candidates_evaluated: int
    pruned_equiv: int
    used_tokens: list[str]
    depth_reached: int


def _extract_called_tokens(expr: ExprNode) -> list[str]:
    out: list[str] = []
    def _walk(n: Any) -> None:
        if isinstance(n, ExprNode):
            if n.op == "CALL" and n.args:
                out.append(str(n.args[0]))
            for a in n.args:
                _walk(a)
    _walk(expr)
    return list(dict.fromkeys(out))


def synthesize_bottom_up(
    demos: list[tuple[dict[str, NumVal], NumVal]],
    *,
    var_names: tuple[str, ...],
    const_pool: tuple[int, ...] = (1, 2, 3),
    ops: tuple[OpSpec, ...] = BINARY_OPS,
    token_lib: CognitiveTokenLibrary | None = None,
    max_depth: int = 2,
    max_candidates: int = 4000,
    max_bank_per_level: int = 120,
) -> BottomUpResult:
    """Bottom-up enumerative synthesizer with observational equivalence pruning & first-class CALLs.

    Acquired tokens in `token_lib` with `param_names=('arg0',)` (callable single-input ops)
    participate DIRECTLY at every synthesis level alongside foundational ops!
    """
    envs = [e for e, _ in demos]
    target = tuple(Fraction(y) if isinstance(y, int) else y for _, y in demos)
    cands = 0
    pruned = 0
    seen_sigs: dict[tuple[Fraction, ...], ExprNode] = {}
    bank_by_depth: list[list[tuple[ExprNode, tuple[Fraction, ...]]]] = []

    # Level 0: variables & constants
    lvl0: list[tuple[ExprNode, tuple[Fraction, ...]]] = []
    base_nodes: list[ExprNode] = [ExprNode("VAR", (vn,)) for vn in var_names] + [
        ExprNode("CONST", (c,)) for c in const_pool
    ]
    for node in base_nodes:
        cands += 1
        sig = _eval_vec(node, envs, token_lib)
        if sig is None:
            continue
        if sig == target:
            return BottomUpResult(node, cands, pruned, _extract_called_tokens(node), 0)
        if sig in seen_sigs:
            pruned += 1
            continue
        seen_sigs[sig] = node
        lvl0.append((node, sig))
    bank_by_depth.append(lvl0)

    # Acquire callable 1-input tokens (e.g. template uses VAR('v') with param_names=('v',))
    callable_toks: list[tuple[str, int]] = []
    if token_lib is not None:
        for tid, tok in sorted(token_lib.tokens.items()):
            if len(tok.param_names) == 1 and tok.template.op in ("ADD", "SUB", "MUL", "DIV", "CALL", "INVOKE"):
                callable_toks.append((tid, len(tok.param_names)))

    # Levels 1..max_depth
    for depth in range(1, max_depth + 1):
        new_lvl: list[tuple[ExprNode, tuple[Fraction, ...]]] = []
        all_prev = [item for lv in bank_by_depth for item in lv]

        # 1. First-class acquired CALL tokens (unary callable ops over any previous expr!)
        for tid, _arity in callable_toks:
            for arg_expr, _ in all_prev:
                if cands >= max_candidates:
                    return BottomUpResult(None, cands, pruned, [], depth)
                cands += 1
                cand = ExprNode("CALL", (tid, arg_expr))
                sig = _eval_vec(cand, envs, token_lib)
                if sig is None:
                    continue
                if sig == target:
                    return BottomUpResult(cand, cands, pruned, _extract_called_tokens(cand), depth)
                if sig in seen_sigs:
                    pruned += 1
                    continue
                seen_sigs[sig] = cand
                if len(new_lvl) < max_bank_per_level:
                    new_lvl.append((cand, sig))

        # 2. Foundational binary ops over all previous expressions
        prev_nodes = [e for e, _ in all_prev]
        for spec in ops:
            for i, a in enumerate(prev_nodes):
                # At least one child should be from the deepest level for depth >= 2 to avoid dup pairs
                j_start = i if spec.commutative else 0
                for j in range(j_start, len(prev_nodes)):
                    b = prev_nodes[j]
                    if cands >= max_candidates:
                        return BottomUpResult(None, cands, pruned, [], depth)
                    cands += 1
                    cand = ExprNode(spec.name, (a, b))
                    sig = _eval_vec(cand, envs, token_lib)
                    if sig is None:
                        continue
                    if sig == target:
                        return BottomUpResult(cand, cands, pruned, _extract_called_tokens(cand), depth)
                    if sig in seen_sigs:
                        pruned += 1
                        continue
                    seen_sigs[sig] = cand
                    if len(new_lvl) < max_bank_per_level:
                        new_lvl.append((cand, sig))

        if not new_lvl:
            break
        bank_by_depth.append(new_lvl)

    return BottomUpResult(None, cands, pruned, [], max_depth)


def validate_and_register_token(
    lib: CognitiveTokenLibrary,
    token_id: str,
    template: ExprNode,
    param_names: tuple[str, ...],
    val_demos: list[tuple[dict[str, NumVal], NumVal]] | None,
    *,
    provenance: str = "bottom_up_discovered",
    on_op=None,
    strict: bool = False,
    max_depth: int = 10,
    memo: dict | None = None,
) -> str:
    """Explicit validation statuses — NEVER labels unvalidated tokens as validated!"""
    deps = extract_actual_dependencies(template)
    tok = CognitiveToken(
        immutable_id=token_id,
        template=template,
        param_names=param_names,
        provenance=provenance,
        dependencies=deps,
    )
    if len(set(param_names)) != len(param_names):
        return "invalid_signature"
    if strict and validate_signature(tok, lib):
        return "invalid_signature"
    if val_demos is None:
        lib.register(tok)
        return "discovered_unvalidated"
    if not val_demos:
        return "validation_missing"
    tmp = CognitiveTokenLibrary()
    for k, v in lib.tokens.items():
        tmp.register(v)
    tmp.register(tok)
    if tmp.validate_integrity():
        return "dependency_invalid"
    for env, expected in val_demos:
        # Handle ANY parameter arity (0, 1, 2, ...) via scoped CALL binding!
        if param_names and all(p in env for p in param_names):
            ce = ExprNode("CALL", (token_id,) + tuple(env[p] for p in param_names))
        else:
            ce = template
        r = eval_math_expr(ce, env, tmp, _on_op=on_op, _max_depth=max_depth, _memo=memo)
        exp_f = Fraction(expected) if isinstance(expected, int) else expected
        if isinstance(r, MathError) or r != exp_f:
            return "validation_failed"
    tok.epistemic_status = "validated"
    tok.validation_count = len(val_demos)
    lib.register(tok)
    return "promoted_validated"
