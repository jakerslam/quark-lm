"""Validated structural families over the existing cognitive token library."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
import hashlib
from itertools import product
import json
from pathlib import Path
from typing import Any

from concept.quantitative.bottom_up_synth import extract_actual_dependencies
from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode, ParamVar, anti_unify
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary, validate_signature


def scoped(node: Any) -> Any:
    if isinstance(node, ExprNode):
        if node.op == "VAR":
            return ParamVar(str(node.args[0]), "number")
        if node.op == "CONST":
            return node.args[0]
        return ExprNode(node.op, tuple(scoped(a) for a in node.args))
    return node


def structure(node: Any, inputs: tuple[str, ...]) -> str:
    if isinstance(node, ParamVar):
        return f"input:{inputs.index(node.name)}" if node.name in inputs else "parameter"
    if isinstance(node, ExprNode):
        if node.op == "CALL":
            return f"CALL:{node.args[0]}({','.join(structure(a, inputs) for a in node.args[1:])})"
        return f"{node.op}({','.join(structure(a, inputs) for a in node.args)})"
    return "number" if isinstance(node, (int, Fraction)) and not isinstance(node, bool) else f"literal:{node!r}"


def generalize(nodes: list[Any], inputs: tuple[str, ...]) -> ExprNode:
    """N-way anti-unification. Repeated disagreements share a parameter."""
    variables: dict[tuple, ParamVar] = {}

    def walk(parts: list[Any]) -> Any:
        first = parts[0]
        if all(p == first for p in parts):
            return first
        if isinstance(first, ExprNode) and all(
            isinstance(p, ExprNode) and p.op == first.op and len(p.args) == len(first.args)
            for p in parts
        ):
            return ExprNode(first.op, tuple(walk(list(col)) for col in zip(*(p.args for p in parts))))
        if not all(isinstance(p, (int, Fraction)) and not isinstance(p, bool) for p in parts):
            raise ValueError("incompatible_structure_or_input")
        key = tuple(Fraction(p) for p in parts)
        if key not in variables:
            # Reuse the existing anti-unifier's disagreement handling for the leaf.
            leaf = anti_unify(parts[0], next(p for p in parts if p != parts[0]))
            if not isinstance(leaf, ParamVar):
                raise ValueError("invalid_disagreement")
            name = f"parameter_{len(variables)}"
            while name in inputs:
                name = "_" + name
            variables[key] = ParamVar(name, "number")
        return variables[key]

    result = walk(nodes)
    if not isinstance(result, ExprNode):
        raise ValueError("expected_expression")
    return result


def match(template: Any, concrete: Any, parameters: set[str], bindings: dict) -> bool:
    if isinstance(template, ParamVar) and template.name in parameters:
        if not isinstance(concrete, (int, Fraction)) or isinstance(concrete, bool):
            return False
        if template.name in bindings:
            return bindings[template.name] == concrete
        bindings[template.name] = Fraction(concrete)
        return True
    if isinstance(template, ExprNode) and isinstance(concrete, ExprNode):
        return (template.op == concrete.op and len(template.args) == len(concrete.args)
                and all(match(a, b, parameters, bindings) for a, b in zip(template.args, concrete.args)))
    return template == concrete


@dataclass
class Linear:
    constant: Fraction
    coefficients: tuple[Fraction, ...]

    def add(self, other: "Linear", sign: int = 1) -> "Linear":
        return Linear(self.constant + sign * other.constant,
                      tuple(a + sign * b for a, b in zip(self.coefficients, other.coefficients)))

    def scale(self, n: Fraction) -> "Linear":
        return Linear(self.constant * n, tuple(c * n for c in self.coefficients))

    @property
    def fixed(self) -> bool:
        return not any(self.coefficients)


def linear_form(node: Any, scope: dict[str, Linear], width: int,
                lib: CognitiveTokenLibrary, depth: int = 0) -> Linear:
    """Evaluate symbolically in the unknown parameters, for one observed input."""
    if depth > 20:
        raise ValueError("recursion_limit")
    if isinstance(node, (int, Fraction)) and not isinstance(node, bool):
        return Linear(Fraction(node), (Fraction(0),) * width)
    if isinstance(node, ParamVar):
        return scope[node.name]
    if not isinstance(node, ExprNode):
        raise ValueError("unsupported")
    op, args = node.op, node.args
    if op == "VAR":
        return scope[str(args[0])]
    if op == "CONST":
        return linear_form(args[0], scope, width, lib, depth + 1)
    if op == "CALL":
        tok = lib.tokens[str(args[0])]
        if len(args) - 1 != len(tok.param_names):
            raise ValueError("arity")
        values = [linear_form(a, scope, width, lib, depth + 1) for a in args[1:]]
        return linear_form(tok.template, dict(zip(tok.param_names, values)), width, lib, depth + 1)
    if op == "IF_GT":
        a, b = (linear_form(x, scope, width, lib, depth + 1) for x in args[:2])
        if not a.fixed or not b.fixed:
            raise ValueError("nonlinear_condition")
        return linear_form(args[2] if a.constant > b.constant else args[3], scope, width, lib, depth + 1)
    if op not in ("ADD", "SUB", "MUL", "DIV") or len(args) != 2:
        raise ValueError("unsupported")
    a, b = (linear_form(x, scope, width, lib, depth + 1) for x in args)
    if op == "ADD":
        return a.add(b)
    if op == "SUB":
        return a.add(b, -1)
    if op == "MUL":
        if a.fixed:
            return b.scale(a.constant)
        if b.fixed:
            return a.scale(b.constant)
    if op == "DIV" and b.fixed and b.constant:
        return a.scale(1 / b.constant)
    raise ValueError("nonlinear_or_undefined")


def infer(template: ExprNode, inputs: tuple[str, ...], parameters: tuple[str, ...],
          observations: list[tuple[dict, Any]], lib: CognitiveTokenLibrary) -> tuple[str, dict]:
    """Solve exact linear constraints on parameters using rational elimination."""
    if not observations:
        return "insufficient", {}
    n = len(parameters)
    rows = []
    try:
        for env, output in observations:
            scope = {k: Linear(Fraction(env[k]), (Fraction(0),) * n) for k in inputs}
            for i, p in enumerate(parameters):
                scope[p] = Linear(Fraction(0), tuple(Fraction(j == i) for j in range(n)))
            form = linear_form(template, scope, n, lib)
            rows.append([*form.coefficients, Fraction(output) - form.constant])
    except (KeyError, ValueError, TypeError, ZeroDivisionError):
        return "unsupported", {}
    pivot_cols = []
    rank = 0
    for col in range(n):
        pivot = next((i for i in range(rank, len(rows)) if rows[i][col]), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        divisor = rows[rank][col]
        rows[rank] = [v / divisor for v in rows[rank]]
        for i in range(len(rows)):
            if i != rank:
                factor = rows[i][col]
                rows[i] = [a - factor * b for a, b in zip(rows[i], rows[rank])]
        pivot_cols.append(col)
        rank += 1
    if any(not any(row[:n]) and row[n] for row in rows):
        return "inconsistent", {}
    if rank < n:
        return "underdetermined", {}
    binding = {parameters[col]: rows[i][n] for i, col in enumerate(pivot_cols)}
    return "unique", binding


def normalize_linear(node: ExprNode, inputs: tuple[str, ...], lib: CognitiveTokenLibrary) -> ExprNode:
    """Canonicalize exact linear expressions. Leave unsupported programs intact."""
    n = len(inputs)
    scope = {name: Linear(Fraction(0), tuple(Fraction(i == j) for j in range(n)))
             for i, name in enumerate(inputs)}
    try:
        form = linear_form(node, scope, n, lib)
    except (KeyError, ValueError, TypeError, ZeroDivisionError):
        return node
    terms = []
    for name, coefficient in zip(inputs, form.coefficients):
        if coefficient:
            if coefficient.denominator != 1:
                return node
            value = int(coefficient)
            terms.append(ParamVar(name, "number") if value == 1 else
                         ExprNode("MUL", (ParamVar(name, "number"), value)))
    if form.constant or not terms:
        if form.constant.denominator != 1:
            return node
        terms.append(int(form.constant))
    result = terms[0]
    for term in terms[1:]:
        result = ExprNode("ADD", (result, term))
    return result if isinstance(result, ExprNode) else ExprNode("ADD", (result, 0))


@dataclass
class Family:
    token_id: str
    inputs: tuple[str, ...]
    parameters: tuple[str, ...]
    members: dict[str, dict[str, str]]
    evidence: int

    def to_dict(self) -> dict:
        return {"token_id": self.token_id, "inputs": list(self.inputs),
                "parameters": list(self.parameters), "members": self.members, "evidence": self.evidence}


@dataclass
class FamilyIndex:
    lib: CognitiveTokenLibrary
    families: dict[str, Family] = field(default_factory=dict)
    by_arity: dict[int, list[str]] = field(default_factory=dict)

    def rebuild(self) -> None:
        self.by_arity = {}
        for fid, family in self.families.items():
            self.by_arity.setdefault(len(family.inputs), []).append(fid)

    def discover(self, sources: dict[str, tuple[tuple[str, ...], str]],
                 validation: dict[str, list[tuple[dict, Any]]], min_support: int = 3) -> dict:
        """Group validated source IDs by executable structure. Keep source identities intact."""
        groups = defaultdict(list)
        for tid, (inputs, role) in sources.items():
            tok = self.lib.tokens[tid]
            if (tok.epistemic_status != "validated" or tuple(tok.param_names) != inputs
                    or not validation.get(tid)):
                continue
            if not all(eval_math_expr(ExprNode("CALL", (tid, *(env[p] for p in inputs))), {}, self.lib) == y
                       for env, y in validation[tid]):
                continue
            normalized = normalize_linear(tok.template, inputs, self.lib)
            groups[(inputs, structure(normalized, inputs))].append((tid, normalized, role))
        promoted = []
        for (inputs, _), members in groups.items():
            if len(members) < min_support:
                continue
            try:
                template = generalize([m[1] for m in members], inputs)
            except ValueError:
                continue
            parameters = tuple(p for p in template.variables() if p not in inputs)
            if not parameters:
                continue
            bindings = {}
            for tid, concrete, role in members:
                binding = {}
                if not match(template, concrete, set(parameters), binding):
                    break
                bindings[tid] = {"role": role, "binding": {k: str(v) for k, v in binding.items()}}
            else:
                # Require a smaller description even after paying for the template and bindings.
                from concept.tokens.anti_unify import ast_node_count
                old_cost = sum(ast_node_count(m[1]) for m in members)
                new_cost = ast_node_count(template) + len(parameters) * len(members)
                if new_cost >= old_cost:
                    continue
                digest = hashlib.sha256(json.dumps(template.to_dict(), sort_keys=True).encode()).hexdigest()[:16]
                fid = f"tok:family:{digest}"
                existing = fid in self.families
                tok = CognitiveToken(fid, template, inputs + parameters, "validated_family",
                                     dependencies=extract_actual_dependencies(template),
                                     epistemic_status="validated",
                                     validation_count=sum(len(validation[m[0]]) for m in members))
                if set(template.variables()) != set(tok.param_names) or len(set(tok.param_names)) != len(tok.param_names):
                    continue
                trial = CognitiveTokenLibrary()
                trial.tokens.update(self.lib.tokens)
                trial.register(tok)
                if validate_signature(tok, trial):
                    continue
                valid = True
                for tid, concrete, _ in members:
                    binding = {k: Fraction(v) for k, v in bindings[tid]["binding"].items()}
                    for env, expected in validation[tid]:
                        call = ExprNode("CALL", (fid, *(env[p] for p in inputs), *(binding[p] for p in parameters)))
                        if eval_math_expr(call, {}, trial) != expected:
                            valid = False
                if not valid or trial.validate_integrity():
                    continue
                self.lib.register(tok)
                self.families[fid] = Family(fid, inputs, parameters, bindings, sum(len(validation[m[0]]) for m in members))
                if not existing:
                    promoted.append({"id": fid, "old_nodes": old_cost, "new_nodes_with_bindings": new_cost})
        self.rebuild()
        return {"promoted": promoted, "groups_considered": len(groups)}

    def retrieve(self, inputs: tuple[str, ...], observations: list[tuple[dict, Any]]) -> list[dict]:
        """Visit family templates only. No source instance enumeration occurs here."""
        out = []
        for fid in self.by_arity.get(len(inputs), ()):
            family = self.families[fid]
            renamed = [({p: env[q] for p, q in zip(family.inputs, inputs)}, y) for env, y in observations]
            status, binding = infer(self.lib.tokens[fid].template, family.inputs, family.parameters, renamed, self.lib)
            out.append({"family": fid, "status": status, "binding": binding})
        return out

    def call(self, result: dict, values: tuple[Any, ...]) -> Any:
        family = self.families[result["family"]]
        if result["status"] != "unique" or len(values) != len(family.inputs):
            raise ValueError("invalid_binding")
        args = values + tuple(result["binding"][p] for p in family.parameters)
        return eval_math_expr(ExprNode("CALL", (family.token_id, *args)), {}, self.lib)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps({"schema": 1, "tokens": [t.to_dict() for t in self.lib.tokens.values()],
                                    "families": [f.to_dict() for f in self.families.values()]}, indent=2) + "\n")

    @classmethod
    def load(cls, path: Path) -> "FamilyIndex":
        data = json.loads(path.read_text())
        lib = CognitiveTokenLibrary()
        for t in data["tokens"]:
            lib.register(CognitiveToken.from_dict(t))
        if lib.validate_integrity():
            raise ValueError("invalid_dependencies")
        index = cls(lib)
        for f in data["families"]:
            family = Family(f["token_id"], tuple(f["inputs"]), tuple(f["parameters"]), f["members"], f["evidence"])
            if family.token_id not in lib.tokens or any(t not in lib.tokens for t in family.members):
                raise ValueError("missing_family_member")
            tok = lib.tokens[family.token_id]
            if (tok.epistemic_status != "validated" or tok.validation_count < 1
                    or tok.param_names != family.inputs + family.parameters or validate_signature(tok, lib)):
                raise ValueError("invalid_family_signature_or_evidence")
            index.families[family.token_id] = family
        index.rebuild()
        return index


def learn_composition(programs: list[ExprNode], input_name: str, lib: CognitiveTokenLibrary,
                      validation: list[tuple[tuple[str, ...], Any, Any]]) -> str | None:
    """Abstract differing unary CALL targets in independently discovered programs.

    Validation rows contain operation IDs, input and expected output. Only
    existing unary tokens may be bound to the operation parameters.
    """
    if len(programs) < 2 or not validation:
        return None
    op_vars: dict[tuple[str, ...], ParamVar] = {}

    def walk(nodes):
        first = nodes[0]
        if all(n == first for n in nodes):
            return first
        if not isinstance(first, ExprNode) or not all(
            isinstance(n, ExprNode) and n.op == first.op and len(n.args) == len(first.args) for n in nodes
        ):
            raise ValueError("different_shapes")
        if first.op != "CALL" or len(first.args) != 2:
            return ExprNode(first.op, tuple(walk(list(col)) for col in zip(*(n.args for n in nodes))))
        ids = tuple(str(n.args[0]) for n in nodes)
        if any(t not in lib.tokens or len(lib.tokens[t].param_names) != 1
               or lib.tokens[t].epistemic_status != "validated" for t in ids):
            raise ValueError("invalid_unary_target")
        if len(set(ids)) == 1:
            return ExprNode("CALL", (ids[0], walk([n.args[1] for n in nodes])))
        if ids not in op_vars:
            op_vars[ids] = ParamVar(f"operation_{len(op_vars)}", "callable")
        return ExprNode("INVOKE", (op_vars[ids], walk([n.args[1] for n in nodes])))

    try:
        template = walk(programs)
    except ValueError:
        return None
    if not isinstance(template, ExprNode) or not op_vars:
        return None
    params = (input_name, *(p.name for p in op_vars.values()))
    tid = "tok:composition:" + hashlib.sha256(json.dumps(template.to_dict(), sort_keys=True).encode()).hexdigest()[:16]
    tok = CognitiveToken(tid, template, params, "validated_operation_composition",
                         dependencies=extract_actual_dependencies(template),
                         epistemic_status="validated", validation_count=len(validation))
    trial = CognitiveTokenLibrary()
    trial.tokens.update(lib.tokens)
    trial.register(tok)
    if validate_signature(tok, trial):
        return None
    for ops, x, expected in validation:
        if len(ops) != len(op_vars):
            return None
        if any(op not in lib.tokens or len(lib.tokens[op].param_names) != 1 for op in ops):
            return None
        if eval_math_expr(ExprNode("CALL", (tid, x, *ops)), {}, trial) != expected:
            return None
    lib.register(tok)
    return tid


def infer_operations(token_id: str, inputs: tuple[str, ...], operations: tuple[str, ...],
                     observations: list[tuple[Any, Any]], lib: CognitiveTokenLibrary,
                     candidates: list[str], limit: int = 256) -> tuple[str, list[tuple[str, ...]]]:
    """Bounded inference over existing unary operations."""
    if not observations:
        return "insufficient", []
    valid = [t for t in candidates if t in lib.tokens and len(lib.tokens[t].param_names) == 1
             and lib.tokens[t].epistemic_status == "validated"]
    matches = []
    for i, binding in enumerate(product(valid, repeat=len(operations))):
        if i >= limit:
            return "incomplete", matches
        if all(eval_math_expr(ExprNode("CALL", (token_id, x, *binding)), {}, lib) == y
               for x, y in observations):
            matches.append(binding)
    return ("unique" if len(matches) == 1 else "multiple" if matches else "inconsistent"), matches
