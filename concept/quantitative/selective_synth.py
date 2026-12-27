"""Selective Cognitive Activation, Descriptors, Consolidation & Strategy Learning (Cycle 27).

Built directly on Quark Concept's unified `CognitiveTokenLibrary`, `ExprNode`, and exact
`fractions.Fraction` math engine. Zero PyTorch, zero Core expansion.

Provides:
  - `CapabilityDescriptor` (A1): structural + empirical behavioral + experience metadata
  - `ProblemDescriptor` (A2): leak-free observable representation from demos alone
  - `canonical_math_key()` & `consolidate_library()` (A7): proven alpha/commutative dedup
    preserving immutable identities & distinct semantic roles
  - `ContextualStrategyStore` (B2-B5): JSON-persisted Bayesian contextual utility +
    recurring intermediate expression mining, strictly separate from computational library
  - `synthesize_selective()` (A3-A6, A8): single-budget synthesis with unary & binary CALLs,
    staged selective activation, competitive primitive/token interleaving, cost-aware
    equivalence pruning, and full runtime primitive/CALL execution accounting!
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
import json
import math
from pathlib import Path
import time
from typing import Any

from concept.quantitative.bottom_up_synth import BINARY_OPS, OpSpec, extract_actual_dependencies
from concept.quantitative.engine import MathError, NumVal, eval_math_expr
from concept.tokens.anti_unify import ExprNode, ParamVar
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary

COMMUTATIVE_OPS = frozenset({"ADD", "MUL"})
MATH_PRIMS = frozenset({"ADD", "SUB", "MUL", "DIV", "IF_GT"})


# ---------------------------------------------------------------------------
# A6. Expanded Execution Cost Instrumentation
# ---------------------------------------------------------------------------

def count_expanded_ops(expr: Any, lib: CognitiveTokenLibrary | None, _seen: frozenset[str] = frozenset()) -> int:
    """Count primitive operations executed if `expr` is fully expanded (not just AST nodes!)."""
    if not isinstance(expr, ExprNode):
        return 0
    if expr.op in ("VAR", "CONST"):
        return 0
    if expr.op == "CALL" and expr.args:
        tid = str(expr.args[0])
        arg_cost = sum(count_expanded_ops(a, lib, _seen) for a in expr.args[1:])
        if lib is None or tid not in lib.tokens or tid in _seen:
            return 1 + arg_cost
        body_cost = count_expanded_ops(lib.tokens[tid].template, lib, _seen | {tid})
        return body_cost + arg_cost
    base = 1 if expr.op in MATH_PRIMS else 0
    return base + sum(count_expanded_ops(a, lib, _seen) for a in expr.args)


def eval_math_instrumented(
    expr: Any,
    env: dict[str, NumVal],
    lib: CognitiveTokenLibrary | None = None,
    *,
    _depth: int = 0,
    _max_depth: int = 10,
    stats: dict[str, Any] | None = None,
) -> Fraction | bool | MathError:
    """Exact Fraction evaluator counting primitive ops, CALLs & recursive CALLs (even on failures!)."""
    if _depth > _max_depth:
        return MathError("recursion_depth_exceeded")
    if isinstance(expr, Fraction):
        return expr
    if isinstance(expr, int) and not isinstance(expr, bool):
        return Fraction(expr)
    if isinstance(expr, ParamVar):
        if expr.name not in env:
            return MathError(f"missing_var:{expr.name}")
        v = env[expr.name]
        return v if isinstance(v, Fraction) else Fraction(v)
    if not isinstance(expr, ExprNode):
        return MathError(f"unsupported_node:{expr!r}")

    op = expr.op
    if op == "VAR":
        name = str(expr.args[0])
        if name not in env:
            return MathError(f"missing_var:{name}")
        v = env[name]
        return v if isinstance(v, Fraction) else Fraction(v)
    if op == "CONST":
        v = expr.args[0]
        return v if isinstance(v, Fraction) else Fraction(v)
    if op in ("ADD", "SUB", "MUL", "DIV"):
        a = eval_math_instrumented(expr.args[0], env, lib, _depth=_depth + 1, _max_depth=_max_depth, stats=stats)
        if isinstance(a, MathError):
            return a
        b = eval_math_instrumented(expr.args[1], env, lib, _depth=_depth + 1, _max_depth=_max_depth, stats=stats)
        if isinstance(b, MathError):
            return b
        if stats is not None:
            stats["prim_execs"] = stats.get("prim_execs", 0) + 1
        af = a if isinstance(a, Fraction) else Fraction(a)
        bf = b if isinstance(b, Fraction) else Fraction(b)
        if op == "ADD":
            return af + bf
        if op == "SUB":
            return af - bf
        if op == "MUL":
            return af * bf
        if bf == 0:
            return MathError("division_by_zero")
        return af / bf
    if op == "IF_GT":
        lhs = eval_math_instrumented(expr.args[0], env, lib, _depth=_depth + 1, _max_depth=_max_depth, stats=stats)
        rhs = eval_math_instrumented(expr.args[1], env, lib, _depth=_depth + 1, _max_depth=_max_depth, stats=stats)
        if isinstance(lhs, MathError):
            return lhs
        if isinstance(rhs, MathError):
            return rhs
        if stats is not None:
            stats["prim_execs"] = stats.get("prim_execs", 0) + 1
        branch = expr.args[2] if lhs > rhs else expr.args[3]
        return eval_math_instrumented(branch, env, lib, _depth=_depth + 1, _max_depth=_max_depth, stats=stats)
    if op == "CALL":
        if lib is None:
            return MathError("missing_token_lib")
        tid = str(expr.args[0])
        if tid not in lib.tokens:
            return MathError(f"missing_dep:{tid}")
        tok = lib.tokens[tid]
        vals = expr.args[1:]
        if len(vals) != len(tok.param_names):
            return MathError(f"arity_mismatch:{tid}:{len(vals)}!={len(tok.param_names)}")
        if stats is not None:
            stats["call_execs"] = stats.get("call_execs", 0) + 1
            if _depth > 0:
                stats["recursive_call_execs"] = stats.get("recursive_call_execs", 0) + 1
            ids = stats.setdefault("runtime_call_ids", [])
            ids.append(tid)
        sub_env: dict[str, Any] = {}
        for pname, raw_v in zip(tok.param_names, vals):
            if isinstance(raw_v, ExprNode):
                ev = eval_math_instrumented(raw_v, env, lib, _depth=_depth + 1, _max_depth=_max_depth, stats=stats)
                if isinstance(ev, MathError):
                    return ev
                sub_env[pname] = int(ev) if isinstance(ev, Fraction) and ev.denominator == 1 else ev
            else:
                sub_env[pname] = raw_v
        inst = tok.template.substitute(sub_env)
        return eval_math_instrumented(inst, env, lib, _depth=_depth + 1, _max_depth=_max_depth, stats=stats)
    return MathError(f"unknown_math_op:{op}")


# ---------------------------------------------------------------------------
# A7. Canonical Structural / Alpha / Commutative Equivalence & Consolidation
# ---------------------------------------------------------------------------

def canonical_math_key(expr: Any, param_names: tuple[str, ...] = ()) -> str:
    """Compute a proven alpha-equivalent, commutative-canonical key for a math AST."""
    alpha_map: dict[str, str] = {}

    def _alias(vname: str) -> str:
        if vname in alpha_map:
            return alpha_map[vname]
        if vname in param_names:
            idx = param_names.index(vname)
            a = f"p{idx}"
        else:
            a = f"v{len(alpha_map)}"
        alpha_map[vname] = a
        return a

    def _ser(n: Any) -> str:
        if isinstance(n, ParamVar):
            return f"P({_alias(n.name)})"
        if isinstance(n, Fraction):
            return f"C({n.numerator}/{n.denominator})"
        if isinstance(n, int) and not isinstance(n, bool):
            return f"C({n})"
        if not isinstance(n, ExprNode):
            return f"L({n!r})"
        if n.op == "VAR":
            return f"P({_alias(str(n.args[0]))})"
        if n.op == "CONST":
            v = n.args[0]
            if isinstance(v, Fraction):
                return f"C({v.numerator}/{v.denominator})"
            return f"C({v})"
        if n.op == "CALL":
            tid = str(n.args[0])
            cargs = ",".join(_ser(a) for a in n.args[1:])
            return f"CALL({tid}:{cargs})"
        children = [_ser(a) for a in n.args]
        if n.op in COMMUTATIVE_OPS:
            children.sort()
        return f"{n.op}({','.join(children)})"

    return _ser(expr)


@dataclass
class ConsolidationReport:
    original_count: int
    canonical_count: int
    removed_duplicates: list[dict[str, str]]
    preserved_semantic_roles: list[dict[str, str]]
    alias_map: dict[str, str]
    integrity_issues: list[str]


def consolidate_library(
    lib: CognitiveTokenLibrary,
    *,
    preserve_distinct_roles: bool = True,
) -> tuple[CognitiveTokenLibrary, ConsolidationReport]:
    """Deduplicate PROVEN structurally/alpha/commutatively equivalent capabilities.

    Never merges solely on empirical examples; preserves semantic roles & dependency integrity.
    """
    out = CognitiveTokenLibrary()
    by_key: dict[tuple[str, str], str] = {}
    removed: list[dict[str, str]] = []
    preserved_roles: list[dict[str, str]] = []
    alias_map: dict[str, str] = {}
    by_key_any_role: dict[str, str] = {}

    for tid in sorted(lib.tokens):
        tok = lib.tokens[tid]
        ckey = canonical_math_key(tok.template, tok.param_names)
        role_key = tok.provenance if preserve_distinct_roles else "*"
        full_key = (ckey, role_key)
        if full_key in by_key:
            canon_id = by_key[full_key]
            alias_map[tid] = canon_id
            removed.append({"duplicate_id": tid, "canonical_id": canon_id, "reason": "proven_structural_alpha_commutative_equiv", "canonical_key": ckey})
            continue
        if preserve_distinct_roles and ckey in by_key_any_role:
            preserved_roles.append({"kept_id": tid, "same_math_as": by_key_any_role[ckey], "role": tok.provenance})
        else:
            by_key_any_role[ckey] = tid
        by_key[full_key] = tid
        alias_map[tid] = tid
        out.register(tok)

    # Rewrite CALL/dependency references only when a duplicate was collapsed to its canonical ID
    def _rewrite(n: Any) -> Any:
        if isinstance(n, ExprNode):
            if n.op == "CALL" and n.args:
                old_id = str(n.args[0])
                new_id = alias_map.get(old_id, old_id)
                return ExprNode("CALL", (new_id,) + tuple(_rewrite(a) for a in n.args[1:]))
            return ExprNode(n.op, tuple(_rewrite(a) for a in n.args))
        return n

    for tid, tok in list(out.tokens.items()):
        new_tpl = _rewrite(tok.template)
        new_deps = tuple(dict.fromkeys(alias_map.get(d, d) for d in tok.dependencies))
        out.tokens[tid] = CognitiveToken(
            immutable_id=tok.immutable_id,
            template=new_tpl,
            param_names=tok.param_names,
            provenance=tok.provenance,
            version=tok.version,
            uses=tok.uses,
            dependencies=new_deps,
        )

    issues = out.validate_integrity()
    return out, ConsolidationReport(
        original_count=len(lib.tokens),
        canonical_count=len(out.tokens),
        removed_duplicates=removed,
        preserved_semantic_roles=preserved_roles,
        alias_map=alias_map,
        integrity_issues=issues,
    )


# ---------------------------------------------------------------------------
# A1. Capability Descriptors & A2. Objective-Sensitive Problem Descriptors
# ---------------------------------------------------------------------------

@dataclass
class CapabilityDescriptor:
    token_id: str
    arity: int
    param_names: tuple[str, ...]
    op_root: str
    expanded_ops: int
    dep_depth: int
    dependencies: tuple[str, ...]
    canonical_key: str
    semantic_role: str
    # Empirical behavioral metadata (NOT mathematical proof!)
    monotonic: str = "unknown"  # increasing | decreasing | constant | non_monotonic | unknown
    ratio_constant: bool = False
    diff_constant: bool = False
    sign_preserving: bool = True
    has_zero_failure: bool = False
    uses_ok: int = 0
    uses_fail: int = 0
    proven: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "token_id": self.token_id,
            "arity": self.arity,
            "param_names": list(self.param_names),
            "op_root": self.op_root,
            "expanded_ops": self.expanded_ops,
            "dep_depth": self.dep_depth,
            "dependencies": list(self.dependencies),
            "canonical_key": self.canonical_key,
            "semantic_role": self.semantic_role,
            "behavioral": {
                "monotonic": self.monotonic,
                "ratio_constant": self.ratio_constant,
                "diff_constant": self.diff_constant,
                "sign_preserving": self.sign_preserving,
                "has_zero_failure": self.has_zero_failure,
                "proven": self.proven,
            },
            "experience": {"uses_ok": self.uses_ok, "uses_fail": self.uses_fail},
        }


def build_capability_descriptor(tok: CognitiveToken, lib: CognitiveTokenLibrary) -> CapabilityDescriptor:
    """Build structural + empirical behavioral descriptor for a single CognitiveToken."""
    arity = len(tok.param_names)
    op_root = tok.template.op if isinstance(tok.template, ExprNode) else "CONST"
    exp_ops = count_expanded_ops(tok.template, lib)
    d_depth = lib.dependency_depth(tok.immutable_id)
    ckey = canonical_math_key(tok.template, tok.param_names)

    monotonic = "unknown"
    ratio_const = False
    diff_const = False
    sign_pres = True
    zero_fail = False

    if arity == 1 and op_root in MATH_PRIMS | {"CALL"}:
        pname = tok.param_names[0]
        probes = [Fraction(x) for x in (1, 2, 3, 5)]
        outs: list[Fraction] = []
        ok_all = True
        for px in probes:
            r = eval_math_expr(ExprNode("CALL", (tok.immutable_id, px)), {pname: px}, lib)
            if isinstance(r, (MathError, bool)):
                ok_all = False
                break
            outs.append(r)
        if ok_all and len(outs) == len(probes):
            diffs = [outs[i + 1] - outs[i] for i in range(len(outs) - 1)]
            if all(o == outs[0] for o in outs):
                monotonic = "constant"
            elif all(d > 0 for d in diffs):
                monotonic = "increasing"
            elif all(d < 0 for d in diffs):
                monotonic = "decreasing"
            else:
                monotonic = "non_monotonic"
            ratios = [outs[i] / probes[i] for i in range(len(probes))]
            ratio_const = all(rt == ratios[0] for rt in ratios)
            unit_diffs = [outs[i] - probes[i] for i in range(len(probes))]
            diff_const = all(ud == unit_diffs[0] for ud in unit_diffs)
            sign_pres = all(o > 0 for o in outs)
        rz = eval_math_expr(ExprNode("CALL", (tok.immutable_id, Fraction(0))), {pname: Fraction(0)}, lib)
        zero_fail = isinstance(rz, MathError)
    elif arity == 2 and op_root in MATH_PRIMS | {"CALL"}:
        p0, p1 = tok.param_names
        r = eval_math_expr(ExprNode("CALL", (tok.immutable_id, Fraction(6), Fraction(2))), {p0: Fraction(6), p1: Fraction(2)}, lib)
        if not isinstance(r, (MathError, bool)):
            sign_pres = r > 0
        rz = eval_math_expr(ExprNode("CALL", (tok.immutable_id, Fraction(6), Fraction(0))), {p0: Fraction(6), p1: Fraction(0)}, lib)
        zero_fail = isinstance(rz, MathError)

    return CapabilityDescriptor(
        token_id=tok.immutable_id,
        arity=arity,
        param_names=tok.param_names,
        op_root=op_root,
        expanded_ops=exp_ops,
        dep_depth=d_depth,
        dependencies=tok.dependencies,
        canonical_key=ckey,
        semantic_role=tok.provenance,
        monotonic=monotonic,
        ratio_constant=ratio_const,
        diff_constant=diff_const,
        sign_preserving=sign_pres,
        has_zero_failure=zero_fail,
        uses_ok=tok.uses,
    )


def build_descriptor_index(lib: CognitiveTokenLibrary) -> tuple[dict[str, CapabilityDescriptor], float]:
    t0 = time.perf_counter()
    idx = {tid: build_capability_descriptor(tok, lib) for tid, tok in sorted(lib.tokens.items())}
    ms = (time.perf_counter() - t0) * 1000.0
    return idx, ms


@dataclass(frozen=True)
class ProblemDescriptor:
    """Leak-free observable summary constructed strictly from visible demonstrations."""
    arity: int
    var_names: tuple[str, ...]
    target_min: Fraction
    target_max: Fraction
    has_fractional_target: bool
    has_negative_target: bool
    is_monotonic_inc: bool
    is_monotonic_dec: bool
    is_proportional: bool
    is_constant_diff: bool
    has_superlinear_growth: bool
    context_tag: str


def build_problem_descriptor(
    demos: list[tuple[dict[str, NumVal], NumVal]],
    var_names: tuple[str, ...],
) -> ProblemDescriptor:
    ys = [Fraction(y) if not isinstance(y, Fraction) else y for _, y in demos]
    has_frac = any(y.denominator != 1 for y in ys)
    has_neg = any(y < 0 for y in ys)
    is_inc = False
    is_dec = False
    is_prop = False
    is_diff = False
    superlin = False

    if len(var_names) == 1 and len(demos) >= 2:
        vn = var_names[0]
        pairs = sorted(
            ((Fraction(e[vn]) if not isinstance(e[vn], Fraction) else e[vn]), Fraction(y) if not isinstance(y, Fraction) else y)
            for e, y in demos
        )
        xs = [p[0] for p in pairs]
        sy = [p[1] for p in pairs]
        if len(set(xs)) == len(xs):
            dxs = [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]
            dys = [sy[i + 1] - sy[i] for i in range(len(sy) - 1)]
            is_inc = all(d > 0 for d in dys)
            is_dec = all(d < 0 for d in dys)
            if all(x != 0 for x in xs):
                rs = [sy[i] / xs[i] for i in range(len(xs))]
                is_prop = all(r == rs[0] for r in rs)
            ud = [sy[i] - xs[i] for i in range(len(xs))]
            is_diff = all(d == ud[0] for d in ud)
            slopes = [dys[i] / dxs[i] for i in range(len(dxs))]
            superlin = len(slopes) >= 2 and all(slopes[i + 1] > slopes[i] for i in range(len(slopes) - 1))

    tags = [f"a{len(var_names)}"]
    if has_frac:
        tags.append("frac")
    elif superlin:
        tags.append("superlin")
    elif is_prop:
        tags.append("prop")
    elif is_diff:
        tags.append("diff")
    elif is_inc:
        tags.append("inc")
    elif is_dec:
        tags.append("dec")
    else:
        tags.append("gen")
    return ProblemDescriptor(
        arity=len(var_names),
        var_names=var_names,
        target_min=min(ys),
        target_max=max(ys),
        has_fractional_target=has_frac,
        has_negative_target=has_neg,
        is_monotonic_inc=is_inc,
        is_monotonic_dec=is_dec,
        is_proportional=is_prop,
        is_constant_diff=is_diff,
        has_superlinear_growth=superlin,
        context_tag="|".join(tags),
    )


# ---------------------------------------------------------------------------
# B2-B5. Contextual Strategy Store (Separate from Computational Library!)
# ---------------------------------------------------------------------------

class ContextualStrategyStore:
    """Lightweight Bayesian contextual utility + recurring intermediate expression miner.

    Strictly separate from `CognitiveTokenLibrary` so identical libraries can be evaluated
    under fixed / deterministic / learned guidance.
    """

    def __init__(self) -> None:
        self.token_stats: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # ctx -> tid -> [ok, fail]
        self.op_stats: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # ctx -> op -> [ok, fail]
        self.intermediate_counts: Counter[str] = Counter()
        self.episodes_recorded: int = 0

    def record_outcome(
        self,
        context_tag: str,
        activated_tokens: list[str],
        used_tokens: list[str],
        solved: bool,
        discovered_expr: ExprNode | None = None,
    ) -> None:
        self.episodes_recorded += 1
        used_set = set(used_tokens)
        for tid in activated_tokens:
            slot = self.token_stats[context_tag][tid]
            if solved and tid in used_set:
                slot[0] += 1
            elif not solved:
                slot[1] += 1
        if discovered_expr is not None:
            op_slot = self.op_stats[context_tag][discovered_expr.op]
            op_slot[0 if solved else 1] += 1
            if solved:
                for sub in _collect_intermediates(discovered_expr):
                    self.intermediate_counts[canonical_math_key(sub)] += 1

    def token_utility(self, context_tag: str, token_id: str, *, explore_c: float = 0.25) -> float:
        """Laplace-smoothed Bayesian utility with mild exploration bonus."""
        ok, fail = self.token_stats.get(context_tag, {}).get(token_id, [0, 0])
        mean = (ok + 1.0) / (ok + fail + 2.0)
        bonus = explore_c / math.sqrt(ok + fail + 1.0)
        return mean + bonus

    def top_intermediates(self, n: int = 5) -> list[tuple[str, int]]:
        return self.intermediate_counts.most_common(n)

    def save_json(self, path: str | Path) -> int:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": 1,
            "episodes_recorded": self.episodes_recorded,
            "token_stats": {c: dict(v) for c, v in self.token_stats.items()},
            "op_stats": {c: dict(v) for c, v in self.op_stats.items()},
            "intermediate_counts": dict(self.intermediate_counts.most_common(50)),
        }
        txt = json.dumps(payload, indent=2)
        p.write_text(txt, encoding="utf-8")
        return len(txt.encode("utf-8"))

    @classmethod
    def load_json(cls, path: str | Path) -> "ContextualStrategyStore":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        st = cls()
        st.episodes_recorded = int(raw.get("episodes_recorded", 0))
        for c, v in raw.get("token_stats", {}).items():
            for tid, pair in v.items():
                st.token_stats[c][tid] = [int(pair[0]), int(pair[1])]
        for c, v in raw.get("op_stats", {}).items():
            for op, pair in v.items():
                st.op_stats[c][op] = [int(pair[0]), int(pair[1])]
        st.intermediate_counts = Counter({k: int(v) for k, v in raw.get("intermediate_counts", {}).items()})
        return st


def _collect_intermediates(expr: ExprNode) -> list[ExprNode]:
    out: list[ExprNode] = []
    if expr.op in MATH_PRIMS | {"CALL"}:
        out.append(expr)
        for a in expr.args:
            if isinstance(a, ExprNode):
                out.extend(_collect_intermediates(a))
    return out


# ---------------------------------------------------------------------------
# A3/A4/A5/A8. Selective Activation & Single-Budget Competitive Synthesis
# ---------------------------------------------------------------------------

def _behavioral_score(desc: CapabilityDescriptor, prob: ProblemDescriptor) -> float:
    """Deterministic objective-sensitive relevance score (zero oracle!)."""
    score = 0.0
    # Arity exact match slightly favored over unused args
    if desc.arity == prob.arity:
        score += 1.5
    elif desc.arity == 1:
        score += 1.0
    # Observable structural / numerical alignment
    if prob.has_fractional_target and desc.op_root == "DIV":
        score += 3.0
    if prob.is_proportional and desc.ratio_constant:
        score += 3.0
    if prob.is_constant_diff and desc.diff_constant:
        score += 3.0
    if prob.has_superlinear_growth and desc.op_root in ("MUL", "CALL"):
        score += 2.5
    if prob.is_monotonic_inc and desc.monotonic == "increasing":
        score += 1.5
    if prob.is_monotonic_dec and desc.monotonic == "decreasing":
        score += 1.5
    if prob.has_negative_target and desc.op_root == "SUB":
        score += 1.5
    if prob.has_negative_target and not desc.sign_preserving:
        score += 1.0
    # Prefer compact expanded cost & shallow dependency depth (tie-breaker)
    score -= 0.08 * desc.expanded_ops
    score -= 0.05 * desc.dep_depth
    return score


def select_and_rank_tokens(
    lib: CognitiveTokenLibrary | None,
    descriptors: dict[str, CapabilityDescriptor] | None,
    prob: ProblemDescriptor,
    *,
    mode: str,
    strategy: ContextualStrategyStore | None = None,
    deduplicate: bool = True,
) -> tuple[list[CapabilityDescriptor], float]:
    """Return ordered list of compatible CapabilityDescriptors and ranking latency (ms)."""
    t0 = time.perf_counter()
    if lib is None or mode == "primitive_only" or not lib.tokens:
        return [], 0.0

    if descriptors is None:
        descriptors = {tid: build_capability_descriptor(tok, lib) for tid, tok in sorted(lib.tokens.items())}

    # Step 1: Signature filter (arity 1 or 2, valid deps, callable math body)
    cands: list[CapabilityDescriptor] = []
    seen_canon: set[str] = set()
    for tid in sorted(lib.tokens):
        tok = lib.tokens[tid]
        desc = descriptors.get(tid) or build_capability_descriptor(tok, lib)
        if mode != "unrestricted":
            if desc.arity not in (1, 2):
                continue
            if desc.arity > prob.arity:
                continue
            if desc.op_root not in MATH_PRIMS | {"CALL"}:
                continue
            if any(d.startswith("tok:") and d not in lib.tokens for d in desc.dependencies):
                continue
            if deduplicate:
                if desc.canonical_key in seen_canon:
                    continue
                seen_canon.add(desc.canonical_key)
        else:
            if desc.arity != 1 or desc.op_root not in ("ADD", "SUB", "MUL", "DIV"):
                continue
        cands.append(desc)

    if mode in ("behavior_ranked", "adaptive_selective"):
        cands.sort(key=lambda d: (-_behavioral_score(d, prob), d.expanded_ops, d.token_id))
    elif mode == "learned_guided":
        def _lscore(d: CapabilityDescriptor) -> float:
            beh = _behavioral_score(d, prob)
            util = strategy.token_utility(prob.context_tag, d.token_id) if strategy is not None else 0.5
            return beh + 2.5 * (util - 0.5)
        cands.sort(key=lambda d: (-_lscore(d), d.expanded_ops, d.token_id))
    elif mode == "signature_filtered":
        cands.sort(key=lambda d: (d.expanded_ops, d.token_id))
    else:
        cands.sort(key=lambda d: d.token_id)

    ms = (time.perf_counter() - t0) * 1000.0
    return cands, ms


@dataclass
class SelectiveSynthResult:
    expr: ExprNode | None
    mode: str
    candidates_evaluated: int
    pruned_equiv: int
    prim_executions: int
    call_executions: int
    recursive_call_executions: int
    active_tokens: list[str]
    used_tokens: list[str]
    runtime_call_ids: list[str]
    expanded_cost: int
    rank_time_ms: float
    gen_time_ms: float
    total_time_ms: float
    depth_reached: int
    stages_run: int
    problem_descriptor: ProblemDescriptor


def _extract_called_tokens(expr: ExprNode) -> list[str]:
    out: list[str] = []
    def _w(n: Any) -> None:
        if isinstance(n, ExprNode):
            if n.op == "CALL" and n.args:
                out.append(str(n.args[0]))
            for a in n.args:
                _w(a)
    _w(expr)
    return list(dict.fromkeys(out))


def synthesize_selective(
    demos: list[tuple[dict[str, NumVal], NumVal]],
    *,
    var_names: tuple[str, ...],
    const_pool: tuple[int, ...] = (1, 2),
    ops: tuple[OpSpec, ...] = BINARY_OPS,
    token_lib: CognitiveTokenLibrary | None = None,
    descriptors: dict[str, CapabilityDescriptor] | None = None,
    strategy: ContextualStrategyStore | None = None,
    mode: str = "adaptive_selective",
    max_depth: int = 2,
    max_candidates: int = 250,
    max_bank_per_level: int = 120,
    stage1_top_k: int = 4,
    deduplicate: bool = True,
) -> SelectiveSynthResult:
    """Single-budget generalized synthesis comparing activation & competitive ordering strategies."""
    t_total0 = time.perf_counter()
    prob = build_problem_descriptor(demos, var_names)
    ranked, rank_ms = select_and_rank_tokens(
        token_lib, descriptors, prob, mode=mode, strategy=strategy, deduplicate=deduplicate,
    )
    active_ids = [d.token_id for d in ranked]

    envs = [e for e, _ in demos]
    target = tuple(y if isinstance(y, Fraction) else Fraction(y) for _, y in demos)
    exec_stats: dict[str, Any] = {"prim_execs": 0, "call_execs": 0, "recursive_call_execs": 0, "runtime_call_ids": []}
    cands = 0
    pruned = 0
    seen_sigs: dict[tuple[Fraction, ...], tuple[ExprNode, int]] = {}  # sig -> (best_expr, expanded_cost)

    def _eval_and_check(expr: ExprNode, depth_cur: int, stages: int) -> tuple[str, tuple[Fraction, ...] | None]:
        nonlocal cands, pruned
        cands += 1
        vals: list[Fraction] = []
        for env in envs:
            r = eval_math_instrumented(expr, env, token_lib, stats=exec_stats)
            if isinstance(r, (MathError, bool)):
                return "err", None
            vals.append(r if isinstance(r, Fraction) else Fraction(r))
        sig = tuple(vals)
        if sig == target:
            return "hit", sig
        ec = count_expanded_ops(expr, token_lib)
        prev = seen_sigs.get(sig)
        if prev is not None:
            # Cost-aware equivalence pruning: keep CHEAPER expanded expression!
            if ec < prev[1]:
                seen_sigs[sig] = (expr, ec)
            pruned += 1
            return "dup", sig
        seen_sigs[sig] = (expr, ec)
        return "new", sig

    def _finish(expr: ExprNode | None, depth_cur: int, stages: int) -> SelectiveSynthResult:
        t_tot = (time.perf_counter() - t_total0) * 1000.0
        gen_ms = max(0.0, t_tot - rank_ms)
        return SelectiveSynthResult(
            expr=expr,
            mode=mode,
            candidates_evaluated=cands,
            pruned_equiv=pruned,
            prim_executions=int(exec_stats["prim_execs"]),
            call_executions=int(exec_stats["call_execs"]),
            recursive_call_executions=int(exec_stats["recursive_call_execs"]),
            active_tokens=active_ids,
            used_tokens=_extract_called_tokens(expr) if expr is not None else [],
            runtime_call_ids=list(dict.fromkeys(exec_stats["runtime_call_ids"])),
            expanded_cost=count_expanded_ops(expr, token_lib) if expr is not None else 0,
            rank_time_ms=round(rank_ms, 4),
            gen_time_ms=round(gen_ms, 4),
            total_time_ms=round(t_tot, 4),
            depth_reached=depth_cur,
            stages_run=stages,
            problem_descriptor=prob,
        )

    # Level 0: variables & constants
    t_gen0 = time.perf_counter()
    lvl0: list[ExprNode] = []
    for node in [ExprNode("VAR", (vn,)) for vn in var_names] + [ExprNode("CONST", (c,)) for c in const_pool]:
        st, _ = _eval_and_check(node, 0, 1)
        if st == "hit":
            return _finish(node, 0, 1)
        if st == "new":
            lvl0.append(node)

    # Stage token slices (adaptive_selective & learned_guided use small Stage-1 slice!)
    if mode in ("adaptive_selective", "learned_guided") and len(ranked) > stage1_top_k:
        stage1_toks = ranked[:stage1_top_k]
        stage2_toks = ranked[stage1_top_k:]
    else:
        stage1_toks = ranked
        stage2_toks = []

    def _gen_token_cands(tok_list: list[CapabilityDescriptor], prev_nodes: list[ExprNode]) -> list[ExprNode]:
        out_c: list[ExprNode] = []
        for desc in tok_list:
            if desc.arity == 1:
                for a in prev_nodes:
                    out_c.append(ExprNode("CALL", (desc.token_id, a)))
            elif desc.arity == 2:
                # Bounded non-Cartesian binary binding: pairs of distinct variables/consts/prev up to bank cap
                lim = min(len(prev_nodes), 6)
                for i in range(lim):
                    for j in range(lim):
                        if i == j and prev_nodes[i].op == "CONST":
                            continue
                        out_c.append(ExprNode("CALL", (desc.token_id, prev_nodes[i], prev_nodes[j])))
        return out_c

    def _gen_prim_cands(prev_nodes: list[ExprNode]) -> list[ExprNode]:
        out_c: list[ExprNode] = []
        for spec in ops:
            for i, a in enumerate(prev_nodes):
                j_start = i if spec.commutative else 0
                for j in range(j_start, len(prev_nodes)):
                    out_c.append(ExprNode(spec.name, (a, prev_nodes[j])))
        return out_c

    bank_by_depth: list[list[ExprNode]] = [lvl0]
    stages_run = 1

    for depth in range(1, max_depth + 1):
        all_prev = [n for lv in bank_by_depth for n in lv]
        new_lvl: list[ExprNode] = []

        prim_cands = _gen_prim_cands(all_prev)
        tok1_cands = _gen_token_cands(stage1_toks, all_prev)
        tok2_cands = _gen_token_cands(stage2_toks, all_prev) if stage2_toks else []

        # Competitive ordering!
        if mode in ("adaptive_selective", "learned_guided"):
            # Stage 1: Interleave top-K relevant tokens with foundational primitives (1:1 competitive!)
            ordered_s1: list[ExprNode] = []
            max_len = max(len(tok1_cands), len(prim_cands))
            for k in range(max_len):
                if k < len(tok1_cands):
                    ordered_s1.append(tok1_cands[k])
                if k < len(prim_cands):
                    ordered_s1.append(prim_cands[k])
            for cand in ordered_s1:
                if cands >= max_candidates:
                    return _finish(None, depth, stages_run)
                st, _ = _eval_and_check(cand, depth, stages_run)
                if st == "hit":
                    return _finish(cand, depth, stages_run)
                if st == "new" and len(new_lvl) < max_bank_per_level:
                    new_lvl.append(cand)
            # Stage 2 fallback: remaining compatible tokens if budget remains
            if tok2_cands and cands < max_candidates:
                stages_run = max(stages_run, 2)
                for cand in tok2_cands:
                    if cands >= max_candidates:
                        return _finish(None, depth, stages_run)
                    st, _ = _eval_and_check(cand, depth, stages_run)
                    if st == "hit":
                        return _finish(cand, depth, stages_run)
                    if st == "new" and len(new_lvl) < max_bank_per_level:
                        new_lvl.append(cand)
        else:
            # Unrestricted / signature / behavior: tokens then primitives (matches Cycle 26 ordering!)
            ordered = tok1_cands + prim_cands
            for cand in ordered:
                if cands >= max_candidates:
                    return _finish(None, depth, stages_run)
                st, _ = _eval_and_check(cand, depth, stages_run)
                if st == "hit":
                    return _finish(cand, depth, stages_run)
                if st == "new" and len(new_lvl) < max_bank_per_level:
                    new_lvl.append(cand)

        if not new_lvl:
            break
        bank_by_depth.append(new_lvl)

    return _finish(None, max_depth, stages_run)
