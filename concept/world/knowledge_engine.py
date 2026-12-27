"""Domain-independent executable world knowledge engine (Cycle 25).

Supports:
  - Exact `fractions.Fraction` quantities throughout intermediate computation
  - Multi-entity typed relationships (`entity --rel--> other_entity`)
  - Enforced applicability conditions (`(">0")`, `(">=0")`)
  - Output-indexed O(1) principle retrieval (immune to 1,000+ unrelated principles!)
  - COMPLETE pure-JSON persistence of tokens + principles + entities + relationships
    (fresh subprocess restores full reasoning with ZERO manual principle reconstruction!)
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
import json
from pathlib import Path
from typing import Any

from concept.quantitative.bottom_up_synth import synthesize_bottom_up, validate_and_register_token
from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode, ParamVar
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary


@dataclass(frozen=True)
class ExactQty:
    value: Fraction
    unit: str
    status: str = "supplied_fact"  # observed | supplied_fact | derived_conclusion | typical_assumption

    def to_dict(self) -> dict[str, Any]:
        return {"value": f"{self.value.numerator}/{self.value.denominator}", "unit": self.unit, "status": self.status}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ExactQty":
        return cls(Fraction(d["value"]), d["unit"], d.get("status", "supplied_fact"))


@dataclass(frozen=True)
class PrincipleInput:
    """Binds a principle input to either the target entity or a related entity (`rel_via`)."""
    name: str
    unit: str
    rel_via: str | None = None  # e.g. "contains" -> read property from entity pointed to by `contains`

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "unit": self.unit, "rel_via": self.rel_via}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "PrincipleInput":
        return cls(d["name"], d["unit"], d.get("rel_via"))


@dataclass
class PrincipleSpec:
    """Fully JSON-serializable executable principle definition (no Python closures!)."""
    principle_id: str
    domain: str
    output_name: str
    output_unit: str
    inputs: tuple[PrincipleInput, ...]
    token_id: str | None = None
    expr: ExprNode | None = None
    conditions: tuple[tuple[str, str], ...] = ()  # ((input_name, ">0" | ">=0"), ...)
    epistemic_status: str = "supplied_principle"  # supplied_principle | acquired_validated
    cost: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "principle_id": self.principle_id,
            "domain": self.domain,
            "output_name": self.output_name,
            "output_unit": self.output_unit,
            "inputs": [i.to_dict() for i in self.inputs],
            "token_id": self.token_id,
            "expr": self.expr.to_dict() if self.expr is not None else None,
            "conditions": [list(c) for c in self.conditions],
            "epistemic_status": self.epistemic_status,
            "cost": self.cost,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "PrincipleSpec":
        return cls(
            principle_id=d["principle_id"],
            domain=d["domain"],
            output_name=d["output_name"],
            output_unit=d["output_unit"],
            inputs=tuple(PrincipleInput.from_dict(i) for i in d["inputs"]),
            token_id=d.get("token_id"),
            expr=ExprNode.from_dict(d["expr"]) if d.get("expr") is not None else None,
            conditions=tuple((c[0], c[1]) for c in d.get("conditions", ())),
            epistemic_status=d.get("epistemic_status", "supplied_principle"),
            cost=int(d.get("cost", 1)),
        )


@dataclass
class KnowledgeQueryResult:
    entity_id: str
    goal: str
    status: str  # "fact" | "derived" | "unknown" | "inapplicable"
    value: ExactQty | None
    principle_used: str | None
    missing: list[str]
    failed_condition: str | None
    principles_examined: int
    trace: list[dict[str, Any]]
    tokens_called: list[str]


class MultiDomainKnowledgeEngine:
    """Single shared goal-directed engine across Physics, Chemistry, Economics, Electricity & Everyday objects."""

    def __init__(self, token_lib: CognitiveTokenLibrary | None = None) -> None:
        self.lib: CognitiveTokenLibrary = token_lib if token_lib is not None else CognitiveTokenLibrary()
        self.entities: dict[str, dict[str, ExactQty]] = {}
        self.relations: dict[tuple[str, str], str] = {}  # (subject_id, rel_pred) -> object_id
        self.principles: dict[str, PrincipleSpec] = {}
        self.principles_by_output: dict[str, list[str]] = defaultdict(list)

    def add_entity(self, entity_id: str, props: dict[str, ExactQty]) -> None:
        self.entities[entity_id] = dict(props)

    def add_relation(self, subject_id: str, predicate: str, object_id: str) -> None:
        self.relations[(subject_id, predicate)] = object_id

    def register_principle(self, spec: PrincipleSpec) -> None:
        if spec.principle_id not in self.principles:
            self.principles_by_output[spec.output_name].append(spec.principle_id)
        self.principles[spec.principle_id] = spec

    def remove_principle_for_token(self, token_id: str) -> int:
        to_rm = [pid for pid, sp in self.principles.items() if sp.token_id == token_id]
        for pid in to_rm:
            sp = self.principles.pop(pid)
            self.principles_by_output[sp.output_name] = [x for x in self.principles_by_output[sp.output_name] if x != pid]
        return len(to_rm)

    def teach_relationship(
        self,
        demos: list[tuple[dict[str, int | Fraction], int | Fraction]],
        val_demos: list[tuple[dict[str, int | Fraction], int | Fraction]],
        *,
        domain: str,
        var_names: tuple[str, ...],
        input_units: tuple[str, ...],
        output_name: str,
        output_unit: str,
        token_id: str,
        principle_id: str,
        conditions: tuple[tuple[str, str], ...] = (),
        cost: int = 1,
        max_depth: int = 1,
    ) -> tuple[PrincipleSpec | None, str, int]:
        """Autonomously discover a quantitative law, validate it, and register as a live PrincipleSpec."""
        f_demos = [({k: Fraction(v) for k, v in e.items()}, Fraction(y)) for e, y in demos]
        res = synthesize_bottom_up(f_demos, var_names=var_names, const_pool=(1, 2), max_depth=max_depth, max_candidates=400)
        if res.expr is None:
            return None, "discovery_failed", res.candidates_evaluated

        def _to_scoped(n: Any) -> Any:
            if isinstance(n, ExprNode):
                if n.op == "VAR":
                    return ParamVar(str(n.args[0]), "number")
                return ExprNode(n.op, tuple(_to_scoped(a) for a in n.args))
            return n

        scoped = _to_scoped(res.expr)
        f_val = [({k: Fraction(v) for k, v in e.items()}, Fraction(y)) for e, y in val_demos]
        status = validate_and_register_token(
            self.lib, token_id, scoped, var_names, f_val,
            provenance=f"acquired_{domain}",
        )
        if status != "promoted_validated":
            return None, status, res.candidates_evaluated

        spec = PrincipleSpec(
            principle_id=principle_id,
            domain=domain,
            output_name=output_name,
            output_unit=output_unit,
            inputs=tuple(PrincipleInput(n, u) for n, u in zip(var_names, input_units)),
            token_id=token_id,
            conditions=conditions,
            epistemic_status="acquired_validated",
            cost=cost,
        )
        self.register_principle(spec)
        return spec, status, res.candidates_evaluated

    def _check_condition(self, val: Fraction, cond: str) -> bool:
        if cond == ">0":
            return val > 0
        if cond == ">=0":
            return val >= 0
        return True

    def query(
        self,
        entity_id: str,
        goal: str,
        *,
        _visiting: frozenset[tuple[str, str]] = frozenset(),
    ) -> KnowledgeQueryResult:
        key = (entity_id, goal)
        if key in _visiting:
            return KnowledgeQueryResult(entity_id, goal, "unknown", None, None, [f"cycle:{goal}"], None, 0, [], [])

        # 1. Direct entity fact
        props = self.entities.get(entity_id, {})
        if goal in props:
            return KnowledgeQueryResult(entity_id, goal, "fact", props[goal], None, [], None, 0, [], [])

        # 2. Output-indexed O(1) principle lookup!
        pids = self.principles_by_output.get(goal, [])
        if not pids:
            return KnowledgeQueryResult(entity_id, goal, "unknown", None, None, [goal], None, 0, [], [])

        cands = sorted((self.principles[pid] for pid in pids), key=lambda p: (p.cost, p.principle_id))
        examined = 0
        missing_all: list[str] = []
        failed_cond_seen: str | None = None

        for p in cands:
            examined += 1
            env_vals: dict[str, Fraction] = {}
            sub_traces: list[dict[str, Any]] = []
            toks_used: list[str] = []
            missing_here: list[str] = []

            for inp in p.inputs:
                target_ent = self.relations.get((entity_id, inp.rel_via)) if inp.rel_via else entity_id
                if target_ent is None:
                    missing_here.append(f"rel:{entity_id}--{inp.rel_via}-->?")
                    continue
                sub = self.query(target_ent, inp.name, _visiting=_visiting | {key})
                examined += sub.principles_examined
                if sub.status != "fact" and sub.status != "derived":
                    missing_here.extend(sub.missing or [inp.name])
                    if sub.failed_condition:
                        failed_cond_seen = sub.failed_condition
                    continue
                assert sub.value is not None
                if sub.value.unit != inp.unit:
                    missing_here.append(f"unit_mismatch:{inp.name}:{sub.value.unit}!={inp.unit}")
                    continue
                env_vals[inp.name] = sub.value.value
                sub_traces.extend(sub.trace)
                toks_used.extend(sub.tokens_called)

            if missing_here:
                missing_all.extend(missing_here)
                continue

            # Enforce applicability conditions!
            cond_bad = None
            for cname, cop in p.conditions:
                if cname in env_vals and not self._check_condition(env_vals[cname], cop):
                    cond_bad = f"{cname}{cop} (got {env_vals[cname]})"
                    break
            if cond_bad is not None:
                failed_cond_seen = cond_bad
                continue

            # Execute via LIVE CognitiveTokenLibrary CALL or declarative ExprNode
            call_trace: list[tuple[str, str]] = []
            if p.token_id is not None:
                if p.token_id not in self.lib.tokens:
                    missing_all.append(f"missing_token:{p.token_id}")
                    continue
                args = tuple(env_vals[inp.name] for inp in p.inputs)
                out_raw = eval_math_expr(ExprNode("CALL", (p.token_id,) + args), {}, self.lib, _trace=call_trace)
                toks_used.append(p.token_id)
            elif p.expr is not None:
                out_raw = eval_math_expr(p.expr, env_vals, self.lib, _trace=call_trace)
            else:
                continue

            if isinstance(out_raw, (MathError, bool)):
                missing_all.append(f"exec_error:{out_raw}")
                continue

            out_qty = ExactQty(out_raw, p.output_unit, "derived_conclusion")
            step = {
                "domain": p.domain,
                "principle": p.principle_id,
                "epistemic": p.epistemic_status,
                "entity": entity_id,
                "output": goal,
                "value": str(out_raw),
                "unit": p.output_unit,
                "token_id": p.token_id,
            }
            return KnowledgeQueryResult(
                entity_id=entity_id,
                goal=goal,
                status="derived",
                value=out_qty,
                principle_used=p.principle_id,
                missing=[],
                failed_condition=None,
                principles_examined=examined,
                trace=sub_traces + [step],
                tokens_called=list(dict.fromkeys(toks_used)),
            )

        if failed_cond_seen and not missing_all:
            return KnowledgeQueryResult(entity_id, goal, "inapplicable", None, None, [], failed_cond_seen, examined, [], [])
        return KnowledgeQueryResult(entity_id, goal, "unknown", None, None, sorted(set(missing_all)), failed_cond_seen, examined, [], [])

    def counterfactual(self, entity_id: str, goal: str, overrides: dict[str, ExactQty]) -> dict[str, Any]:
        orig = dict(self.entities[entity_id])
        before = self.query(entity_id, goal)
        self.entities[entity_id].update(overrides)
        try:
            after = self.query(entity_id, goal)
        finally:
            self.entities[entity_id] = orig
        b_s = str(before.value.value) if before.value else None
        a_s = str(after.value.value) if after.value else None
        return {"before": b_s, "after": a_s, "changed": (before.status != after.status) or (b_s != a_s)}

    def save_package(self, path: str | Path) -> int:
        """Persist COMPLETE world knowledge + principle semantics + cognitive tokens as pure JSON."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": 1,
            "tokens": [t.to_dict() for t in self.lib.tokens.values()],
            "principles": [sp.to_dict() for sp in self.principles.values()],
            "entities": {eid: {k: v.to_dict() for k, v in props.items()} for eid, props in self.entities.items()},
            "relations": [{"s": s, "p": pr, "o": o} for (s, pr), o in self.relations.items()],
        }
        txt = json.dumps(payload, indent=2)
        p.write_text(txt, encoding="utf-8")
        return len(txt.encode("utf-8"))

    @classmethod
    def load_package(cls, path: str | Path) -> "MultiDomainKnowledgeEngine":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        lib = CognitiveTokenLibrary()
        for td in raw.get("tokens", ()):
            lib.register(CognitiveToken.from_dict(td))
        eng = cls(lib)
        for pd in raw.get("principles", ()):
            eng.register_principle(PrincipleSpec.from_dict(pd))
        for eid, props in raw.get("entities", {}).items():
            eng.add_entity(eid, {k: ExactQty.from_dict(v) for k, v in props.items()})
        for rd in raw.get("relations", ()):
            eng.add_relation(rd["s"], rd["p"], rd["o"])
        return eng
