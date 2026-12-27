"""Unified executable physical principles & autonomous backward-chaining causal reasoner (Cycle 24).

Closes Cycle 23's gap:
  - Physical principles are interoperable `ExecutablePrinciple` records referencing either
    primitive `ExprNode`s OR acquired `CognitiveToken`s via live `CALL(token_id, ...)`!
  - `CausalReasoner.query(entity_id, goal)` autonomously backward-chains prerequisites,
    builds an actual dependency-linked explanation graph, chooses lower-cost alternative
    pathways, derives causal relevance strictly from touched leaf facts (all props live in
    ONE dict!), and handles missing prerequisites & counterfactuals without hardcoded predictors!
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Callable

from concept.quantitative.bottom_up_synth import (
    extract_actual_dependencies,
    synthesize_bottom_up,
    validate_and_register_token,
)
from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode, ParamVar
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary
from concept.world.causal_world import DimensionError


# --- Exact (M, L, T) dimensional algebra ---
@dataclass(frozen=True)
class Dimension:
    mass: int = 0
    length: int = 0
    time: int = 0
    name: str = ""

    def mul(self, other: "Dimension") -> "Dimension":
        return Dimension(self.mass + other.mass, self.length + other.length, self.time + other.time)

    def div(self, other: "Dimension") -> "Dimension":
        return Dimension(self.mass - other.mass, self.length - other.length, self.time - other.time)

    def matches(self, other: "Dimension") -> bool:
        return (self.mass, self.length, self.time) == (other.mass, other.length, other.time)

    def short(self) -> str:
        return self.name or f"M^{self.mass}L^{self.length}T^{self.time}"


DIM_ONE = Dimension(0, 0, 0, "1")
DIM_MASS = Dimension(1, 0, 0, "kg")
DIM_LENGTH = Dimension(0, 1, 0, "m")
DIM_TIME = Dimension(0, 0, 1, "s")
DIM_VOLUME = Dimension(0, 3, 0, "m^3")
DIM_DENSITY = Dimension(1, -3, 0, "kg/m^3")
DIM_ACCEL = Dimension(0, 1, -2, "m/s^2")
DIM_FORCE = Dimension(1, 1, -2, "N")
DIM_ENERGY = Dimension(1, 2, -2, "J")


@dataclass(frozen=True)
class DimQuantity:
    value: float
    dim: Dimension
    status: str = "supplied_fact"  # observed | supplied_fact | derived_conclusion | inferred_from_observation

    def add(self, other: "DimQuantity") -> "DimQuantity":
        if not self.dim.matches(other.dim):
            raise DimensionError(f"Incompatible dimensions: {self.dim.short()} vs {other.dim.short()}")
        return DimQuantity(self.value + other.value, self.dim, "derived_conclusion")


@dataclass
class UnifiedEntity:
    """All properties (causal AND distractor!) coexist in ONE flat dict."""
    entity_id: str
    concept_uri: str
    properties: dict[str, Any] = field(default_factory=dict)

    def copy(self) -> "UnifiedEntity":
        return UnifiedEntity(self.entity_id, self.concept_uri, dict(self.properties))


@dataclass
class ExecutablePrinciple:
    principle_id: str
    output_name: str
    inputs: tuple[tuple[str, Dimension], ...]  # (input_quantity_name, expected_dim)
    output_dim: Dimension | None
    token_id: str | None = None  # references CognitiveTokenLibrary via live CALL!
    token_param_map: tuple[str, ...] = ()  # positional input names matching token.param_names
    classifier: Callable[[dict[str, Any]], Any] | None = None
    epistemic_status: str = "supplied_principle"  # supplied_principle | acquired_validated
    cost: int = 1
    conditions: tuple[str, ...] = ()


@dataclass
class QueryResult:
    entity_id: str
    goal: str
    status: str  # "derived" | "fact" | "unknown"
    value: Any
    dim: Dimension | None
    principle_used: str | None
    missing_prerequisites: list[str]
    relevant_leaf_props: list[str]
    trace: list[dict[str, Any]]
    pathways_considered: int


class CausalReasoner:
    """Goal-directed backward-chaining reasoner over shared CognitiveTokenLibrary."""

    def __init__(self, token_lib: CognitiveTokenLibrary) -> None:
        self.lib = token_lib
        self.entities: dict[str, UnifiedEntity] = {}
        self.principles: list[ExecutablePrinciple] = []

    def add_entity(self, ent: UnifiedEntity) -> None:
        self.entities[ent.entity_id] = ent

    def register_principle(self, p: ExecutablePrinciple) -> None:
        self.principles.append(p)

    def remove_principle_for_token(self, token_id: str) -> int:
        before = len(self.principles)
        self.principles = [p for p in self.principles if p.token_id != token_id]
        return before - len(self.principles)

    def query(
        self,
        entity_id: str,
        goal: str,
        *,
        env_props: dict[str, Any] | None = None,
        _visiting: frozenset[str] = frozenset(),
    ) -> QueryResult:
        if goal in _visiting:
            return QueryResult(entity_id, goal, "unknown", None, None, None, [f"cycle:{goal}"], [], [], 0)
        ent = self.entities[entity_id]
        # 1. Check direct known facts (entity properties then environment facts)
        if goal in ent.properties:
            v = ent.properties[goal]
            dim = v.dim if isinstance(v, DimQuantity) else None
            return QueryResult(entity_id, goal, "fact", v, dim, None, [], [goal], [], 0)
        if env_props and goal in env_props:
            v = env_props[goal]
            dim = v.dim if isinstance(v, DimQuantity) else None
            return QueryResult(entity_id, goal, "fact", v, dim, None, [], [goal], [], 0)

        # 2. Backward-chain across all applicable principles producing `goal` (cheapest first!)
        candidates = sorted(
            [p for p in self.principles if p.output_name == goal],
            key=lambda p: (p.cost, p.principle_id),
        )
        if not candidates:
            return QueryResult(entity_id, goal, "unknown", None, None, None, [goal], [], [], 0)

        all_missing: list[str] = []
        pathways = 0
        for p in candidates:
            pathways += 1
            resolved_args: dict[str, Any] = {}
            leaf_props: list[str] = []
            sub_traces: list[dict[str, Any]] = []
            missing_here: list[str] = []
            for in_name, in_dim in p.inputs:
                sub = self.query(entity_id, in_name, env_props=env_props, _visiting=_visiting | {goal})
                if sub.status == "unknown":
                    missing_here.extend(sub.missing_prerequisites)
                    continue
                if isinstance(sub.value, DimQuantity) and not sub.value.dim.matches(in_dim):
                    missing_here.append(f"dim_mismatch:{in_name}")
                    continue
                resolved_args[in_name] = sub.value
                leaf_props.extend(sub.relevant_leaf_props)
                sub_traces.extend(sub.trace)

            if missing_here:
                all_missing.extend(missing_here)
                continue

            # Execute via LIVE CognitiveTokenLibrary CALL or supplied classifier!
            if p.token_id is not None:
                if p.token_id not in self.lib.tokens:
                    all_missing.append(f"missing_token:{p.token_id}")
                    continue
                call_args: list[Any] = []
                for pname in p.token_param_map:
                    val = resolved_args[pname]
                    num = val.value if isinstance(val, DimQuantity) else val
                    call_args.append(Fraction(num).limit_denominator(10**6))
                call_expr = ExprNode("CALL", (p.token_id,) + tuple(call_args))
                ev_trace: list[tuple[str, str]] = []
                res_num = eval_math_expr(call_expr, {}, self.lib, _trace=ev_trace)
                if isinstance(res_num, (MathError, bool)):
                    all_missing.append(f"exec_error:{res_num}")
                    continue
                out_val: Any = DimQuantity(round(float(res_num), 4), p.output_dim or DIM_ONE, "derived_conclusion")
                step_rec = {
                    "principle": p.principle_id,
                    "epistemic": p.epistemic_status,
                    "output": goal,
                    "token_call": p.token_id,
                    "call_trace": ev_trace,
                    "result": out_val.value,
                    "unit": out_val.dim.short(),
                    "depends_on": [n for n, _ in p.inputs],
                }
            elif p.classifier is not None:
                out_val = p.classifier(resolved_args)
                step_rec = {
                    "principle": p.principle_id,
                    "epistemic": p.epistemic_status,
                    "output": goal,
                    "result": out_val,
                    "depends_on": [n for n, _ in p.inputs],
                }
            else:
                continue

            return QueryResult(
                entity_id=entity_id,
                goal=goal,
                status="derived",
                value=out_val,
                dim=p.output_dim,
                principle_used=p.principle_id,
                missing_prerequisites=[],
                relevant_leaf_props=sorted(set(leaf_props)),
                trace=sub_traces + [step_rec],
                pathways_considered=pathways,
            )

        return QueryResult(
            entity_id, goal, "unknown", None, None, None,
            sorted(set(all_missing)), [], [], pathways,
        )

    def counterfactual(
        self,
        entity_id: str,
        goal: str,
        overrides: dict[str, Any],
        *,
        env_props: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Non-mutating counterfactual intervention through the exact same backward chainer."""
        before = self.query(entity_id, goal, env_props=env_props)
        orig = self.entities[entity_id]
        clone = orig.copy()
        clone.properties.update(overrides)
        self.entities[entity_id] = clone
        try:
            after = self.query(entity_id, goal, env_props=env_props)
        finally:
            self.entities[entity_id] = orig
        b_val = before.value.value if isinstance(before.value, DimQuantity) else before.value
        a_val = after.value.value if isinstance(after.value, DimQuantity) else after.value
        return {
            "before_status": before.status,
            "before_value": b_val,
            "after_status": after.status,
            "after_value": a_val,
            "changed": (before.status != after.status) or (b_val != a_val),
            "relevant_leaf_props": before.relevant_leaf_props,
        }


def acquire_and_ground_law(
    demos: list[tuple[dict[str, float | int], float | int]],
    val_demos: list[tuple[dict[str, float | int], float | int]],
    *,
    var_names: tuple[str, ...],
    output_name: str,
    input_dims: tuple[Dimension, ...],
    output_dim: Dimension,
    token_id: str,
    principle_id: str,
    token_lib: CognitiveTokenLibrary,
    max_depth: int = 1,
) -> tuple[ExecutablePrinciple | None, str, int]:
    """Autonomously discover a math law, auto-scope its params, validate, and ground as a principle!"""
    frac_demos = [({k: Fraction(v).limit_denominator(10**6) for k, v in e.items()}, Fraction(y).limit_denominator(10**6)) for e, y in demos]
    res = synthesize_bottom_up(frac_demos, var_names=var_names, const_pool=(1, 2), max_depth=max_depth, max_candidates=400)
    if res.expr is None:
        return None, "discovery_failed", res.candidates_evaluated

    # Auto-scope free variables VAR(vn) -> ParamVar(vn) (NO manual template rewriting!)
    def _to_scoped(n: Any) -> Any:
        if isinstance(n, ExprNode):
            if n.op == "VAR":
                return ParamVar(str(n.args[0]), "number")
            return ExprNode(n.op, tuple(_to_scoped(a) for a in n.args))
        return n

    scoped_tpl = _to_scoped(res.expr)
    status = validate_and_register_token(
        token_lib, token_id, scoped_tpl, var_names,
        [({k: Fraction(v).limit_denominator(10**6) for k, v in e.items()}, Fraction(y).limit_denominator(10**6)) for e, y in val_demos],
        provenance="autonomous_physical_law_acquisition",
    )
    if status != "promoted_validated":
        return None, status, res.candidates_evaluated

    principle = ExecutablePrinciple(
        principle_id=principle_id,
        output_name=output_name,
        inputs=tuple(zip(var_names, input_dims)),
        output_dim=output_dim,
        token_id=token_id,
        token_param_map=var_names,
        epistemic_status="acquired_validated",
        cost=2,
    )
    return principle, status, res.candidates_evaluated
