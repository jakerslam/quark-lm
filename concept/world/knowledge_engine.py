"""Domain-independent executable world knowledge engine (Cycle 25–26).

Supports:
  - Exact `fractions.Fraction` quantities AND nonnumerical qualitative values (bool/str/ref)
  - Multi-entity typed one-to-many relationships (`entity --rel--> [other_entity, ...]`)
  - Fail-closed applicability conditions (`>0`, `>=0`, `<0`, `<=0`, `==...`, `!=...`, binary comparisons)
    with explicit `unsupported_condition` rejection for unknown operators
  - Declarative qualitative principles (rules, conditions, contradiction detection) — zero Python closures
  - Output-indexed O(1) principle retrieval (immune to 1,000+ unrelated principles!)
  - Minimal temporal state transitions (`apply_event`, `counterfactual_event`) with preserved history
  - Experience-assisted `teach_relationship(..., use_library=True)` passing `self.lib` into synthesis
  - COMPLETE pure-JSON persistence of tokens + principles + entities + relationships + history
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


ValueT = Fraction | bool | str


@dataclass(frozen=True)
class ExactQty:
    value: ValueT
    unit: str
    status: str = "supplied_fact"  # observed | supplied_fact | derived_conclusion | typical_assumption | unknown | inapplicable | contradicted | conditional

    def to_dict(self) -> dict[str, Any]:
        if isinstance(self.value, bool):
            return {"type": "bool", "value": self.value, "unit": self.unit, "status": self.status}
        if isinstance(self.value, Fraction):
            return {"value": f"{self.value.numerator}/{self.value.denominator}", "unit": self.unit, "status": self.status}
        return {"type": "str", "value": str(self.value), "unit": self.unit, "status": self.status}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ExactQty":
        t = d.get("type")
        if t == "bool":
            return cls(bool(d["value"]), d["unit"], d.get("status", "supplied_fact"))
        if t == "str":
            return cls(str(d["value"]), d["unit"], d.get("status", "supplied_fact"))
        return cls(Fraction(d["value"]), d["unit"], d.get("status", "supplied_fact"))


@dataclass(frozen=True)
class PrincipleInput:
    """Binds a principle input to either the target entity or a related entity (`rel_via`)."""
    name: str
    unit: str
    rel_via: str | None = None  # e.g. "contains" -> read property from entity pointed to by `contains`
    bind_as: str | None = None  # optional alias in env_vals (e.g. read `temperature` from two entities as `temp_a`, `temp_b`)

    @property
    def env_name(self) -> str:
        return self.bind_as if self.bind_as is not None else self.name

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"name": self.name, "unit": self.unit, "rel_via": self.rel_via}
        if self.bind_as is not None:
            d["bind_as"] = self.bind_as
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "PrincipleInput":
        return cls(d["name"], d["unit"], d.get("rel_via"), d.get("bind_as"))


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
    conditions: tuple[tuple[str, str], ...] = ()  # ((input_name, cond_expr), ...)
    epistemic_status: str = "supplied_principle"  # supplied_principle | acquired_validated
    cost: int = 1
    kind: str = "quantitative"  # "quantitative" | "qualitative"
    qual_output_value: bool | str | None = None
    qual_rules: tuple[dict[str, Any], ...] = ()
    default_status: str = "derived"  # derived | conditional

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
            "kind": self.kind,
            "qual_output_value": self.qual_output_value,
            "qual_rules": [dict(r) for r in self.qual_rules],
            "default_status": self.default_status,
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
            kind=d.get("kind", "quantitative"),
            qual_output_value=d.get("qual_output_value"),
            qual_rules=tuple(dict(r) for r in d.get("qual_rules", ())),
            default_status=d.get("default_status", "derived"),
        )


@dataclass
class KnowledgeQueryResult:
    entity_id: str
    goal: str
    status: str  # "fact" | "derived" | "conditional" | "unknown" | "inapplicable" | "contradicted" | "unsupported_condition"
    value: ExactQty | None
    principle_used: str | None
    missing: list[str]
    failed_condition: str | None
    principles_examined: int
    trace: list[dict[str, Any]]
    tokens_called: list[str]


def _parse_cmp_rhs(raw: Any, env: dict[str, ValueT]) -> tuple[bool, Any]:
    if isinstance(raw, dict) and "var" in raw:
        vn = str(raw["var"])
        if vn not in env:
            return False, None
        return True, env[vn]
    if isinstance(raw, str) and raw.startswith("$"):
        vn = raw[1:]
        if vn not in env:
            return False, None
        return True, env[vn]
    if isinstance(raw, bool):
        return True, raw
    if isinstance(raw, int):
        return True, Fraction(raw)
    if isinstance(raw, str):
        if raw.lower() == "true":
            return True, True
        if raw.lower() == "false":
            return True, False
        try:
            if "/" in raw or raw.lstrip("-").isdigit():
                return True, Fraction(raw)
        except (ValueError, ZeroDivisionError):
            pass
    return True, raw


def _eval_cmp(lhs: Any, op: str, rhs: Any) -> tuple[bool, str | None]:
    if op == "==":
        return lhs == rhs, None
    if op == "!=":
        return lhs != rhs, None
    if op in (">", "<", ">=", "<="):
        if isinstance(lhs, bool) or isinstance(rhs, bool):
            return False, f"non_numeric_cmp:{op}"
        if not isinstance(lhs, Fraction) or not isinstance(rhs, Fraction):
            return False, f"non_numeric_cmp:{op}"
        if op == ">":
            return lhs > rhs, None
        if op == "<":
            return lhs < rhs, None
        if op == ">=":
            return lhs >= rhs, None
        return lhs <= rhs, None
    return False, f"unsupported_condition:{op}"


class MultiDomainKnowledgeEngine:
    """Single shared goal-directed engine across Physics, Chemistry, Economics, Electricity & Everyday objects."""

    def __init__(self, token_lib: CognitiveTokenLibrary | None = None) -> None:
        self.lib: CognitiveTokenLibrary = token_lib if token_lib is not None else CognitiveTokenLibrary()
        self.entities: dict[str, dict[str, ExactQty]] = {}
        self.relations: dict[tuple[str, str], str] = {}  # legacy single target view (first target)
        self.multi_relations: dict[tuple[str, str], list[str]] = defaultdict(list)  # one-to-many edges
        self.principles: dict[str, PrincipleSpec] = {}
        self.principles_by_output: dict[str, list[str]] = defaultdict(list)
        self.history: list[dict[str, Any]] = []

    def add_entity(self, entity_id: str, props: dict[str, ExactQty]) -> None:
        self.entities[entity_id] = dict(props)

    def add_relation(self, subject_id: str, predicate: str, object_id: str) -> None:
        key = (subject_id, predicate)
        targets = self.multi_relations[key]
        if object_id not in targets:
            targets.append(object_id)
        if key not in self.relations:
            self.relations[key] = object_id

    def get_relations(self, subject_id: str, predicate: str) -> list[str]:
        return list(self.multi_relations.get((subject_id, predicate), ()))

    def register_principle(self, spec: PrincipleSpec) -> None:
        old = self.principles.get(spec.principle_id)
        if old is not None and old.output_name != spec.output_name:
            self.principles_by_output[old.output_name] = [
                x for x in self.principles_by_output[old.output_name] if x != spec.principle_id
            ]
        bucket = self.principles_by_output[spec.output_name]
        if spec.principle_id not in bucket:
            bucket.append(spec.principle_id)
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
        const_pool: tuple[int, ...] = (1, 2),
        max_candidates: int = 400,
        use_library: bool = True,
    ) -> tuple[PrincipleSpec | None, str, int]:
        """Autonomously discover a quantitative law, validate it, and register as a live PrincipleSpec."""
        f_demos = [({k: Fraction(v) for k, v in e.items()}, Fraction(y)) for e, y in demos]
        res = synthesize_bottom_up(
            f_demos,
            var_names=var_names,
            const_pool=const_pool,
            token_lib=self.lib if use_library else None,
            max_depth=max_depth,
            max_candidates=max_candidates,
        )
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

    def _check_condition(self, val: ValueT, cond: str, env_vals: dict[str, ValueT] | None = None) -> tuple[bool, str | None]:
        """Fail-closed applicability condition checker. Unknown operators ALWAYS fail explicitly."""
        if cond == ">0":
            return _eval_cmp(val, ">", Fraction(0))
        if cond == ">=0":
            return _eval_cmp(val, ">=", Fraction(0))
        if cond == "<0":
            return _eval_cmp(val, "<", Fraction(0))
        if cond == "<=0":
            return _eval_cmp(val, "<=", Fraction(0))
        if cond == "is_known":
            return True, None
        for prefix, op in ((">=:", ">="), ("<=:", "<="), ("==:", "=="), ("!=:", "!="), (">:", ">"), ("<:", "<")):
            if cond.startswith(prefix):
                rhs_raw = cond[len(prefix):]
                ok_rhs, rhs_val = _parse_cmp_rhs(f"${rhs_raw}", env_vals or {})
                if not ok_rhs:
                    return False, f"missing_rhs:{rhs_raw}"
                return _eval_cmp(val, op, rhs_val)
        for op in ("==", "!="):
            if cond.startswith(op):
                rhs_raw = cond[len(op):]
                ok_rhs, rhs_val = _parse_cmp_rhs(rhs_raw, env_vals or {})
                if not ok_rhs:
                    return False, f"missing_rhs:{rhs_raw}"
                return _eval_cmp(val, op, rhs_val)
        return False, f"unsupported_condition:{cond}"

    def _eval_qual_principle(
        self,
        p: PrincipleSpec,
        env_vals: dict[str, ValueT],
        target_refs: dict[str, str],
    ) -> tuple[str, ValueT | None, str | None]:
        """Evaluate declarative qualitative rules/output. Returns (status, value, err)."""
        if p.qual_rules:
            for rule in p.qual_rules:
                conds = rule.get("if", ())
                matched = True
                for clause in conds:
                    if len(clause) != 3:
                        return "unsupported_condition", None, f"malformed_clause:{clause}"
                    lhs_name, op, rhs_raw = str(clause[0]), str(clause[1]), clause[2]
                    if lhs_name not in env_vals:
                        matched = False
                        break
                    ok_rhs, rhs_val = _parse_cmp_rhs(rhs_raw, env_vals)
                    if not ok_rhs:
                        matched = False
                        break
                    ok, err = _eval_cmp(env_vals[lhs_name], op, rhs_val)
                    if err is not None:
                        return "unsupported_condition", None, err
                    if not ok:
                        matched = False
                        break
                if matched:
                    r_status = str(rule.get("status", p.default_status))
                    if "then_template" in rule:
                        fmt_map: dict[str, Any] = {k: str(v) for k, v in env_vals.items()}
                        fmt_map.update({f"ref_{k}": v for k, v in target_refs.items()})
                        return r_status, str(rule["then_template"]).format(**fmt_map), None
                    return r_status, rule.get("then"), None
            return "inapplicable", None, "no_qual_rule_matched"
        if p.qual_output_value is not None:
            return p.default_status, p.qual_output_value, None
        return "unknown", None, "empty_qualitative_principle"

    def query(
        self,
        entity_id: str,
        goal: str,
        *,
        _visiting: frozenset[tuple[str, str]] = frozenset(),
        detect_contradictions: bool = True,
        _root_principle: str | None = None,
    ) -> KnowledgeQueryResult:
        key = (entity_id, goal)
        if key in _visiting:
            return KnowledgeQueryResult(entity_id, goal, "unknown", None, None, [f"cycle:{goal}"], None, 0, [], [])

        # 1. Direct entity fact
        props = self.entities.get(entity_id, {})
        if goal in props and _root_principle is None:
            pv = props[goal]
            if pv.status == "unknown":
                return KnowledgeQueryResult(entity_id, goal, "unknown", None, None, [goal], None, 0, [], [])
            return KnowledgeQueryResult(entity_id, goal, "fact", pv, None, [], None, 0, [], [])

        # 2. Output-indexed O(1) principle lookup!
        pids = self.principles_by_output.get(goal, [])
        if _root_principle is not None:
            pids = [pid for pid in pids if pid == _root_principle]
        if not pids:
            return KnowledgeQueryResult(entity_id, goal, "unknown", None, None, [goal], None, 0, [], [])

        cands = sorted((self.principles[pid] for pid in pids), key=lambda p: (p.cost, p.principle_id))
        examined = 0
        missing_all: list[str] = []
        failed_cond_seen: str | None = None
        unsupported_cond_seen: str | None = None
        successes: list[KnowledgeQueryResult] = []
        best_cost: int | None = None

        for p in cands:
            if best_cost is not None and p.cost > best_cost:
                break
            examined += 1
            env_vals: dict[str, ValueT] = {}
            target_refs: dict[str, str] = {}
            sub_traces: list[dict[str, Any]] = []
            toks_used: list[str] = []
            missing_here: list[str] = []
            inapplicable_here: list[str] = []

            for inp in p.inputs:
                key_name = inp.env_name
                target_ent = entity_id
                if inp.rel_via:
                    targets = self.multi_relations.get((entity_id, inp.rel_via), ())
                    if len(targets) > 1:
                        missing_here.append(f"ambiguous_rel:{entity_id}--{inp.rel_via}-->{len(targets)}")
                        continue
                    target_ent = targets[0] if targets else None
                if target_ent is None:
                    missing_here.append(f"rel:{entity_id}--{inp.rel_via}-->?")
                    continue
                target_refs[key_name] = target_ent
                sub = self.query(target_ent, inp.name, _visiting=_visiting | {key}, detect_contradictions=detect_contradictions)
                examined += sub.principles_examined
                if sub.status == "inapplicable":
                    inapplicable_here.append(sub.failed_condition or f"inapplicable:{inp.name}")
                    if sub.failed_condition:
                        failed_cond_seen = sub.failed_condition
                    continue
                if sub.status == "unsupported_condition":
                    unsupported_cond_seen = sub.failed_condition
                    failed_cond_seen = sub.failed_condition
                    inapplicable_here.append(sub.failed_condition or f"unsupported:{inp.name}")
                    continue
                if sub.status not in ("fact", "derived", "conditional"):
                    missing_here.extend(sub.missing or [inp.name])
                    if sub.failed_condition:
                        failed_cond_seen = sub.failed_condition
                    continue
                assert sub.value is not None
                if inp.unit != "*" and sub.value.unit != inp.unit:
                    missing_here.append(f"unit_mismatch:{inp.name}:{sub.value.unit}!={inp.unit}")
                    continue
                env_vals[key_name] = sub.value.value
                sub_traces.extend(sub.trace)
                toks_used.extend(sub.tokens_called)

            if missing_here:
                missing_all.extend(missing_here)
                continue
            if inapplicable_here:
                failed_cond_seen = inapplicable_here[0]
                continue

            # Enforce applicability conditions (FAIL CLOSED on unknown operators OR missing operands!)
            cond_bad = None
            cond_unsupported = None
            for cname, cop in p.conditions:
                if cname not in env_vals:
                    cond_unsupported = f"missing_condition_operand:{cname}"
                    break
                ok, err = self._check_condition(env_vals[cname], cop, env_vals)
                if err is not None:
                    if err.startswith("unsupported_condition"):
                        cond_unsupported = f"{cname}:{err}"
                    else:
                        cond_bad = f"{cname} {cop} ({err})"
                    break
                if not ok:
                    cond_bad = f"{cname}{cop} (got {env_vals[cname]})"
                    break
            if cond_unsupported is not None:
                unsupported_cond_seen = cond_unsupported
                failed_cond_seen = cond_unsupported
                continue
            if cond_bad is not None:
                failed_cond_seen = cond_bad
                continue

            # Execute qualitative or quantitative principle
            if p.kind == "qualitative":
                q_status, q_val, q_err = self._eval_qual_principle(p, env_vals, target_refs)
                if q_status == "unsupported_condition":
                    unsupported_cond_seen = q_err
                    failed_cond_seen = q_err
                    continue
                if q_status == "inapplicable":
                    failed_cond_seen = q_err
                    continue
                if q_val is None:
                    missing_all.append(f"qual_error:{q_err}")
                    continue
                out_qty = ExactQty(q_val, p.output_unit, "derived_conclusion" if q_status == "derived" else q_status)
                step = {
                    "domain": p.domain,
                    "principle": p.principle_id,
                    "epistemic": p.epistemic_status,
                    "entity": entity_id,
                    "output": goal,
                    "value": str(q_val),
                    "unit": p.output_unit,
                    "kind": "qualitative",
                    "status": q_status,
                    "token_id": p.token_id,
                }
                res = KnowledgeQueryResult(
                    entity_id=entity_id,
                    goal=goal,
                    status=q_status,
                    value=out_qty,
                    principle_used=p.principle_id,
                    missing=[],
                    failed_condition=None,
                    principles_examined=examined,
                    trace=sub_traces + [step],
                    tokens_called=list(dict.fromkeys(toks_used)),
                )
                successes.append(res)
                best_cost = p.cost
                if not detect_contradictions:
                    return res
                continue

            # Quantitative path: execute via LIVE CognitiveTokenLibrary CALL or declarative ExprNode
            # Allow qualitative guard inputs (used only in `conditions`) without blocking numeric computation!
            call_trace: list[tuple[str, str]] = []
            num_env: dict[str, Fraction] = {k: v for k, v in env_vals.items() if isinstance(v, Fraction)}
            if p.token_id is not None:
                if p.token_id not in self.lib.tokens:
                    missing_all.append(f"missing_token:{p.token_id}")
                    continue
                tok = self.lib.tokens[p.token_id]
                missing_tok_args = [pn for pn in tok.param_names if pn not in num_env]
                if missing_tok_args:
                    missing_all.append(f"non_numeric_input_to_quantitative:{missing_tok_args}")
                    continue
                args = tuple(num_env[pn] for pn in tok.param_names) if tok.param_names else tuple(num_env[inp.env_name] for inp in p.inputs if inp.env_name in num_env)
                out_raw = eval_math_expr(ExprNode("CALL", (p.token_id,) + args), {}, self.lib, _trace=call_trace)
                toks_used.append(p.token_id)
            elif p.expr is not None:
                out_raw = eval_math_expr(p.expr, num_env, self.lib, _trace=call_trace)
            else:
                continue

            if isinstance(out_raw, (MathError, bool)):
                missing_all.append(f"exec_error:{out_raw}")
                continue
            toks_used.extend(value.split("(", 1)[0] for op, value in call_trace if op == "CALL")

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
            res = KnowledgeQueryResult(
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
            if not detect_contradictions:
                return res
            successes.append(res)
            best_cost = p.cost

        if successes:
            if detect_contradictions and len(successes) > 1:
                distinct_vals = {str(s.value.value) for s in successes if s.value is not None}
                if len(distinct_vals) > 1:
                    return KnowledgeQueryResult(
                        entity_id=entity_id,
                        goal=goal,
                        status="contradicted",
                        value=None,
                        principle_used=None,
                        missing=[],
                        failed_condition=f"conflicting_values:{sorted(distinct_vals)}",
                        principles_examined=examined,
                        trace=[t for s in successes for t in s.trace],
                        tokens_called=list(dict.fromkeys(tc for s in successes for tc in s.tokens_called)),
                    )
            successes[0].principles_examined = examined
            return successes[0]

        if unsupported_cond_seen and not missing_all:
            return KnowledgeQueryResult(entity_id, goal, "unsupported_condition", None, None, [], unsupported_cond_seen, examined, [], [])
        if failed_cond_seen and not missing_all:
            return KnowledgeQueryResult(entity_id, goal, "inapplicable", None, None, [], failed_cond_seen, examined, [], [])
        return KnowledgeQueryResult(entity_id, goal, "unknown", None, None, sorted(set(missing_all)), failed_cond_seen, examined, [], [])

    def query_related_agg(
        self,
        entity_id: str,
        rel_pred: str,
        prop_name: str,
        agg: str,
        *,
        expected: ValueT | None = None,
        unit: str | None = None,
    ) -> dict[str, Any]:
        """Generic multi-entity aggregation over canonical `multi_relations`.

        Supports: 'any_eq', 'all_eq', 'count', 'sum'.
        Explicitly distinguishes incomplete information ('unknown') from a proven negative ('derived' False)!
        """
        targets = self.get_relations(entity_id, rel_pred)
        if not targets:
            return {"status": "unknown", "value": None, "targets": [], "missing": [f"rel:{entity_id}--{rel_pred}-->?"]}
        if agg == "count":
            return {"status": "derived", "value": len(targets), "targets": targets, "missing": []}

        vals: list[ValueT] = []
        missing: list[str] = []
        for tid in targets:
            qr = self.query(tid, prop_name)
            if qr.status in ("fact", "derived", "conditional") and qr.value is not None:
                if unit is not None and qr.value.unit != unit:
                    missing.append(f"unit_mismatch:{tid}.{prop_name}:{qr.value.unit}!={unit}")
                else:
                    vals.append(qr.value.value)
            else:
                missing.append(f"{tid}.{prop_name}")

        if agg == "sum":
            if missing:
                return {"status": "unknown", "value": None, "targets": targets, "missing": missing}
            if not all(isinstance(v, Fraction) for v in vals):
                return {"status": "unsupported_condition", "value": None, "targets": targets, "missing": ["non_numeric_sum"]}
            total = sum((v for v in vals if isinstance(v, Fraction)), Fraction(0))
            return {"status": "derived", "value": str(total), "unit": unit, "targets": targets, "missing": []}

        if agg == "any_eq":
            if any(v == expected for v in vals):
                return {"status": "derived", "value": True, "targets": targets, "missing": missing}
            if missing:
                return {"status": "unknown", "value": None, "targets": targets, "missing": missing}
            return {"status": "derived", "value": False, "targets": targets, "missing": []}

        if agg == "all_eq":
            if any(v != expected for v in vals):
                return {"status": "derived", "value": False, "targets": targets, "missing": missing}
            if missing:
                return {"status": "unknown", "value": None, "targets": targets, "missing": missing}
            return {"status": "derived", "value": True, "targets": targets, "missing": []}

        return {"status": "unsupported_condition", "value": None, "targets": targets, "missing": [f"unknown_agg:{agg}"]}

    def query_strict_contradictions(self, entity_id: str, goal: str) -> dict[str, Any]:
        """Evaluate ALL applicable principles across ALL cost tiers (cost != truth!)."""
        pids = self.principles_by_output.get(goal, [])
        derived: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        for pid in sorted(pids):
            p = self.principles[pid]
            # Restrict only the root. Subgoals still need the complete principle graph.
            r = self.query(entity_id, goal, _root_principle=pid)
            if r.status in ("derived", "conditional") and r.value is not None:
                derived.append({"principle_id": pid, "cost": p.cost, "value": str(r.value.value), "unit": r.value.unit})
            else:
                rejected.append({"principle_id": pid, "cost": p.cost, "status": r.status, "reason": r.failed_condition or r.missing})
        distinct = sorted({d["value"] for d in derived})
        return {
            "entity_id": entity_id,
            "goal": goal,
            "applicable_count": len(derived),
            "rejected_count": len(rejected),
            "distinct_values": distinct,
            "contradicted": len(distinct) > 1,
            "applicable": derived,
            "rejected": rejected,
        }

    def apply_event(
        self,
        event_name: str,
        changes: dict[str, dict[str, ExactQty]],
        *,
        persist_history: bool = True,
    ) -> dict[str, Any]:
        """Minimal temporal state transition: records before/after snapshot and applies changes."""
        before: dict[str, dict[str, Any]] = {}
        after: dict[str, dict[str, Any]] = {}
        for eid, updates in changes.items():
            ent = self.entities.setdefault(eid, {})
            before[eid] = {k: ent[k].to_dict() if k in ent else None for k in updates}
            ent.update(updates)
            after[eid] = {k: ent[k].to_dict() for k in updates}
        rec = {
            "step": len(self.history),
            "event": event_name,
            "before": before,
            "after": after,
        }
        if persist_history:
            self.history.append(rec)
        return rec

    def counterfactual_event(
        self,
        entity_id: str,
        goal: str,
        changes: dict[str, dict[str, ExactQty]],
    ) -> dict[str, Any]:
        """Non-mutating counterfactual event across one or more entities."""
        saved: dict[str, dict[str, ExactQty] | None] = {
            eid: dict(self.entities[eid]) if eid in self.entities else None for eid in changes
        }
        before = self.query(entity_id, goal)
        try:
            self.apply_event("__counterfactual__", changes, persist_history=False)
            after = self.query(entity_id, goal)
        finally:
            for eid, old in saved.items():
                if old is None:
                    self.entities.pop(eid, None)
                else:
                    self.entities[eid] = old
        b_s = str(before.value.value) if before.value is not None else None
        a_s = str(after.value.value) if after.value is not None else None
        return {
            "before_status": before.status,
            "before": b_s,
            "after_status": after.status,
            "after": a_s,
            "changed": (before.status != after.status) or (b_s != a_s),
        }

    def counterfactual(self, entity_id: str, goal: str, overrides: dict[str, ExactQty]) -> dict[str, Any]:
        orig = dict(self.entities[entity_id])
        before = self.query(entity_id, goal)
        self.entities[entity_id].update(overrides)
        try:
            after = self.query(entity_id, goal)
        finally:
            self.entities[entity_id] = orig
        b_s = str(before.value.value) if before.value is not None else None
        a_s = str(after.value.value) if after.value is not None else None
        return {"before": b_s, "after": a_s, "changed": (before.status != after.status) or (b_s != a_s)}

    def save_package(self, path: str | Path) -> int:
        """Persist COMPLETE world knowledge + principle semantics + cognitive tokens + history as pure JSON."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        rels = [
            {"s": s, "p": pr, "o": o}
            for (s, pr), objs in self.multi_relations.items()
            for o in objs
        ]
        payload = {
            "schema_version": 2,
            "tokens": [t.to_dict() for t in self.lib.tokens.values()],
            "principles": [sp.to_dict() for sp in self.principles.values()],
            "entities": {eid: {k: v.to_dict() for k, v in props.items()} for eid, props in self.entities.items()},
            "relations": rels,
            "history": self.history,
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
        eng.history = list(raw.get("history", ()))
        return eng
