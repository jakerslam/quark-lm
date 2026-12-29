"""Reversible structural factoring over the existing Concept expression representation."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import time

from concept.tokens.anti_unify import ExprNode as E, ParamVar as P, ast_node_count, execute_expr
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary, TrackedDict
from concept.tokens.abstraction import generalize, match, normalize_linear, structure
from concept.quantitative.engine import eval_math_expr, MathError


def encode(n):
    if isinstance(n, E):
        return {"op": n.op, "args": [encode(a) for a in n.args]}
    if isinstance(n, P):
        return n.to_dict()
    if isinstance(n, Fraction):
        return {"fraction": [n.numerator, n.denominator]}
    if isinstance(n, tuple):
        return {"tuple": [encode(a) for a in n]}
    if isinstance(n, list):
        return [encode(a) for a in n]
    if isinstance(n, dict):
        return {k: encode(v) for k, v in n.items()}
    return n


def decode(n):
    if isinstance(n, list):
        return [decode(a) for a in n]
    if isinstance(n, dict):
        if "fraction" in n:
            return Fraction(*n["fraction"])
        if "__var__" in n:
            return P(n["__var__"], n.get("type", "any"))
        if "tuple" in n:
            return tuple(decode(a) for a in n["tuple"])
        if "op" not in n:
            return {k: decode(v) for k, v in n.items()}
        return E(n["op"], tuple(decode(a) for a in n["args"]))
    return n


def key(n):
    return json.dumps(encode(n), sort_keys=True, separators=(",", ":"))


def canonical(node):
    """Alpha-normalize free parameters in encounter order without reordering operations."""
    variables = {}

    def walk(n):
        if isinstance(n, P):
            if n not in variables:
                variables[n] = P(f"p{len(variables)}", n.param_type)
            return variables[n]
        if isinstance(n, E):
            return E(n.op, tuple(walk(a) for a in n.args))
        return n
    return walk(node), tuple(variables)


def references(n):
    if isinstance(n, str) and n.startswith("tok:"):
        return (n,)
    if not isinstance(n, E):
        return ()
    out = [str(n.args[0])] if n.op == "CALL" and n.args else []
    for a in n.args:
        out.extend(references(a))
    return tuple(dict.fromkeys(out))


def subtrees(n):
    if isinstance(n, E):
        yield n
        for a in n.args:
            yield from subtrees(a)


def substitute(n, bindings):
    if isinstance(n, P):
        return bindings.get(n.name, n)
    if isinstance(n, E):
        return E(n.op, tuple(substitute(a, bindings) for a in n.args))
    return n


def scope_math(n):
    if isinstance(n, E):
        if n.op == "VAR":
            return P(str(n.args[0]), "number")
        if n.op == "CONST":
            return n.args[0]
        return E(n.op, tuple(scope_math(a) for a in n.args))
    return n


def digest(n):
    return hashlib.sha256(key(n).encode()).hexdigest()[:20]


def run_expression(expr, env, lib, domain="number", trace=None, on_op=None, *, trusted=True):
    """Execute supported domains using their existing primitive interpreters."""
    if domain == "number":
        return eval_math_expr(expr, env, lib, _trace=trace, _max_depth=64, _on_op=on_op, _trusted=trusted)
    if domain == "spatial":
        from concept.perception.spatial_ops import SPATIAL_PRIMITIVES, apply_object_masked, InvalidOperation
        return execute_expr(expr, env["grid"], SPATIAL_PRIMITIVES, apply_object_masked, lib,
                            _max_depth=64, _invalid_cls=InvalidOperation, _trace=trace)
    if domain == "relation":
        from concept.tokens.relations import eval_rel_expr
        if on_op: on_op("REL_EVAL", 0)
        return eval_rel_expr(expr, env["relations"], env["nodes"])
    if domain != "logic":
        raise ValueError("unsupported_domain")

    def walk(n, scope, stack=()):
        if isinstance(n, P):
            return scope[n.name]
        if isinstance(n, bool):
            return n
        if not isinstance(n, E):
            raise ValueError("invalid_logic_node")
        if n.op == "VAR" and len(n.args) == 1:
            return scope[n.args[0]]
        if n.op == "BOOL" and len(n.args) == 1 and type(n.args[0]) is bool:
            return n.args[0]
        if n.op == "CALL":
            tid = n.args[0]
            if on_op: on_op("CALL", len(stack))
            if tid in stack or tid not in lib.tokens:
                raise ValueError("invalid_dependency")
            tok = lib.tokens[tid]
            if trusted and not lib.authorized(tid):
                raise ValueError(f"untrusted_token:{tid}:{tok.epistemic_status}")
            if len(n.args) - 1 != len(tok.param_names):
                raise ValueError("invalid_arity")
            vals = [walk(a, scope, stack) for a in n.args[1:]]
            if trace is not None:
                trace.append(("CALL", tid))
            return walk(tok.template, dict(zip(tok.param_names, vals)), (*stack, tid))
        if on_op: on_op(n.op, len(stack))
        vals = [walk(a, scope, stack) for a in n.args]
        if any(type(v) is not bool for v in vals):
            raise ValueError("expected_boolean")
        ops = {"AND": lambda a, b: a and b, "OR": lambda a, b: a or b, "NOT": lambda a: not a}
        if n.op not in ops:
            raise ValueError("invalid_logic_op")
        if trace is not None:
            trace.append(("PRIM", n.op))
        return ops[n.op](*vals)
    return walk(expr, env)


@dataclass
class Source:
    body: E
    domain: str
    provenance: str
    evidence: int
    original: object = None
    validation: object = None


class RecursiveLibrary:
    """Shared implementations retain separate source identities and a reversible journal."""

    def __init__(self):
        self._domains_rev: int = 0
        self.lib = CognitiveTokenLibrary()
        self.sources: dict[str, Source] = {}
        self.domains: dict[str, str] = TrackedDict(self._bump_domains_rev)
        self.journal: list[dict] = []
        self.events: list[dict] = []
        # Cycle 31.1: exact content-keyed runtime hash-consing pool (zero truncated hashes)
        self._node_pool: dict[tuple, E] = {}
        # Cycle 32: explicit acquisition chronology independent of dict serialization order
        self.acquisition_order: list[str] = []

    def _bump_domains_rev(self) -> None:
        self._domains_rev += 1

    def record_acquisition(self, tid: str) -> None:
        if tid in self.acquisition_order:
            self.acquisition_order.remove(tid)
        self.acquisition_order.append(tid)

    def prune_intern_pool(self) -> int:
        """Drop unreachable AST entries from `_node_pool`; return count pruned."""
        live: set[int] = set()
        def _mark(n):
            if isinstance(n, E):
                nid = id(n)
                if nid not in live:
                    live.add(nid)
                    for a in n.args:
                        _mark(a)
        for s in self.sources.values():
            _mark(s.body)
            _mark(s.original)
        for t in self.lib.tokens.values():
            _mark(t.template)
        for j in self.journal:
            for b in j["before"].values():
                _mark(b)
        before = len(self._node_pool)
        self._node_pool = {k: v for k, v in self._node_pool.items() if id(v) in live}
        return before - len(self._node_pool)

    def intern(self, node):
        """Return the canonical shared Python `ExprNode` instance for an immutable AST subtree."""
        if not isinstance(node, E):
            return node
        args = tuple(self.intern(a) for a in node.args)
        # Distinguish bool vs int in Python dict keys (True == 1, False == 0)
        key_args = tuple((type(a), a) if isinstance(a, (bool, int, Fraction)) else (id(a) if isinstance(a, E) else type(a), a) for a in args)
        canon_key = (node.op, key_args)
        existing = self._node_pool.get(canon_key)
        if existing is not None:
            return existing
        shared = E(node.op, args)
        self._node_pool[canon_key] = shared
        return shared

    def runtime_sharing_stats(self):
        """Measure actual Python object-level sharing across sources, tokens & journal."""
        unique_ids: set[int] = set()
        structural_keys: set[str] = set()
        total_refs = 0
        def visit(n):
            nonlocal total_refs
            if isinstance(n, E):
                total_refs += 1
                unique_ids.add(id(n))
                structural_keys.add(key(n))
                for a in n.args:
                    visit(a)
        for s in self.sources.values():
            visit(s.body)
            visit(s.original)
        for t in self.lib.tokens.values():
            visit(t.template)
        for j in self.journal:
            for b in j["before"].values():
                visit(b)
        return {
            "total_runtime_refs": total_refs,
            "unique_python_objects": len(unique_ids),
            "unique_structural_subtrees": len(structural_keys),
            "duplicate_runtime_objects": max(0, len(unique_ids) - len(structural_keys)),
            "sharing_ratio": round(1.0 - (len(unique_ids) / max(1, total_refs)), 4),
        }

    def validate_tree(self, body, domain, parameters=None):
        """Check scoped leaves, primitive signatures and same-domain calls."""
        if domain not in ("number", "logic", "spatial", "relation"):
            raise ValueError("unknown_domain")
        expected = {"number": "number", "logic": "bool", "spatial": "grid", "relation": "relation"}[domain]
        def callable_argument(n):
            if isinstance(n, P):
                if n.param_type != "callable" or parameters is not None and n.name not in parameters:
                    raise ValueError("invalid_callable_parameter")
            elif not (isinstance(n, str) and n in self.lib.tokens and self.domains.get(n) == domain
                      and len(self.lib.tokens[n].param_names) == 1):
                raise ValueError("invalid_callable_binding")
        def walk(n):
            if isinstance(n, P):
                if domain == "spatial" or n.param_type != expected or parameters is not None and n.name not in parameters:
                    raise ValueError("invalid_parameter")
                return
            if not isinstance(n, E):
                if domain == "number" and isinstance(n, (int, Fraction)) and not isinstance(n, bool):
                    return
                if domain == "logic" and type(n) is bool:
                    return
                raise ValueError("invalid_literal")
            if n.op == "CALL":
                if not n.args or n.args[0] not in self.lib.tokens or self.domains.get(n.args[0]) != domain:
                    raise ValueError("invalid_dependency")
                target = self.lib.tokens[n.args[0]]
                if len(n.args) - 1 != len(target.param_names):
                    raise ValueError("invalid_arity")
                types = dict(target.template.variables_typed())
                for name, a in zip(target.param_names, n.args[1:]):
                    if types.get(name) == "callable":
                        callable_argument(a)
                    else:
                        walk(a)
                return
            if n.op == "INVOKE" and domain == "number" and len(n.args) == 2:
                callable_argument(n.args[0])
                walk(n.args[1])
                return
            if domain == "spatial":
                from concept.perception.spatial_ops import SPATIAL_PRIMITIVES
                if n.op == "PRIM" and len(n.args) == 1 and n.args[0] in SPATIAL_PRIMITIVES:
                    return
                if n.op == "SEQ" and n.args:
                    for a in n.args:
                        walk(a)
                    return
                raise ValueError("invalid_spatial_operation")
            if domain == "relation":
                rel_arities = {"REL": 1, "ID": 0, "TOP": 0, "EMPTY": 0, "CONV": 1, "COMP": 2, "INTER": 2, "SUBSET": 2}
                if n.op not in rel_arities or len(n.args) != rel_arities[n.op]:
                    raise ValueError("invalid_relation_operation")
                if n.op == "REL":
                    if not isinstance(n.args[0], str):
                        raise ValueError("invalid_relation_name")
                    if parameters is not None and n.args[0] not in parameters:
                        raise ValueError("invalid_relation_parameter")
                    return
                for a in n.args:
                    walk(a)
                return
            arities = ({"ADD": 2, "SUB": 2, "MUL": 2, "DIV": 2, "IF_GT": 4}
                       if domain == "number" else {"AND": 2, "OR": 2, "NOT": 1})
            if n.op == "CONST" and domain == "number" and len(n.args) == 1:
                walk(n.args[0])
                return
            if n.op not in arities or len(n.args) != arities[n.op]:
                raise ValueError("invalid_primitive")
            for a in n.args:
                walk(a)
        walk(body)

    def bind_operation(self, tid, target, arguments, validation):
        """Expose a validated numeric definition with fixed arguments and one input."""
        from concept.quantitative.bottom_up_synth import validate_and_register_token
        if (tid in self.lib.tokens or target not in self.lib.tokens or self.domains[target] != "number"
                or arguments.count(None) != 1 or not validation):
            raise ValueError("invalid_operation_binding")
        body = E("CALL", (target, *(P("x", "number") if a is None else a for a in arguments)))
        self.validate_tree(body, "number", {"x"})
        status = validate_and_register_token(self.lib, tid, body, ("x",), validation,
                                             provenance="bound_operation", strict=True)
        if status != "promoted_validated":
            raise ValueError(status)
        self.domains[tid] = "number"
        self.events.append({"kind": "bound_operation", "token": tid, "target": target})
        return tid

    def learn_operations(self, programs, validation):
        """Lift differing unary call targets using the existing composition learner."""
        from concept.tokens.abstraction import learn_composition
        tid = learn_composition(programs, "x", self.lib, validation)
        if tid is None:
            return None
        self.domains[tid] = "number"
        try:
            self.validate_tree(self.lib.tokens[tid].template, "number", set(self.lib.tokens[tid].param_names))
        except ValueError:
            del self.lib.tokens[tid], self.domains[tid]
            raise
        self.events.append({"kind": "operation_abstraction", "token": tid})
        return tid

    def add_source(self, sid, body, domain, provenance, validation, on_op=None, *,
                   skip_expand_check=False, eval_max_depth=64, memo=None):
        if sid in self.sources or not validation:
            raise ValueError("duplicate_or_missing_evidence")
        bound = set.intersection(*(set(env) for env, _ in validation))
        self.validate_tree(body, domain, bound)
        original = body
        for env, expected in validation:
            if domain == "number":
                result = eval_math_expr(body, env, self.lib, _max_depth=eval_max_depth, _on_op=on_op, _memo=memo)
            else:
                result = run_expression(body, env, self.lib, domain, on_op=on_op)
            if isinstance(result, MathError) or result != expected:
                raise ValueError("validation_failed")
        if any(t not in self.lib.tokens or self.domains[t] != domain for t in references(body)):
            raise ValueError("invalid_dependency")
        if not skip_expand_check:
            if domain == "number":
                def normalize(n):
                    if not isinstance(n, E) or n.op == "CALL":
                        return n
                    n = E(n.op, tuple(normalize(a) for a in n.args))
                    # Only total arithmetic is normalized. Calls and division keep
                    # their original evaluation and error behavior.
                    if all(t.op in ("ADD", "SUB", "MUL") for t in subtrees(n)):
                        inputs = n.variables()
                        if not inputs:
                            result = run_expression(n, {}, self.lib, "number", on_op=on_op)
                            return int(result) if isinstance(result, Fraction) and result.denominator == 1 else result
                        return normalize_linear(n, inputs, self.lib)
                    return n
                normalized = normalize(body)
                if all(run_expression(normalized, env, self.lib, domain, on_op=on_op) == expected for env, expected in validation):
                    body = normalized
            factored = self.reuse(body, domain)
            if self.expand(factored) != self.expand(body):
                raise ValueError("reuse_changed_semantics")
            body = factored
        body = self.intern(body)
        original = self.intern(original)
        self.sources[sid] = Source(body, domain, provenance, len(validation), original, validation)
        self.events.append({"kind": "source_validated", "source": sid, "evidence": len(validation)})

    def reuse(self, body, domain):
        """Refactor a new experience using already validated definitions."""
        candidates = sorted((t for t in self.lib.tokens.values() if self.domains[t.immutable_id] == domain),
                            key=lambda t: -ast_node_count(t.template))
        def visit(n):
            if not isinstance(n, E):
                return n
            norm, variables = canonical(n)
            for token in candidates:
                params = tuple(p for p in token.param_names if p.startswith("parameter_"))
                inputs = tuple(p for p in token.param_names if p not in params)
                if len(inputs) != len(variables) or ast_node_count(n) <= 2 + len(inputs) + len(params):
                    continue
                bindings = {}
                if match(token.template, norm, set(params), bindings) and all(p in bindings for p in params):
                    return E("CALL", (token.immutable_id, *variables, *(bindings[p] for p in params)))
            return E(n.op, tuple(visit(a) for a in n.args))
        return visit(body)

    def expand(self, body, stack=()):
        if not isinstance(body, E):
            return body
        if body.op == "INVOKE" and isinstance(body.args[0], str):
            return self.expand(E("CALL", body.args), stack)
        if body.op == "CALL":
            tid = body.args[0]
            if tid in stack or tid not in self.lib.tokens:
                raise ValueError("cycle_or_missing_dependency")
            tok = self.lib.tokens[tid]
            if len(body.args) - 1 != len(tok.param_names):
                raise ValueError("arity")
            args = [self.expand(a, stack) for a in body.args[1:]]
            return self.expand(substitute(tok.template, dict(zip(tok.param_names, args))), (*stack, tid))
        return E(body.op, tuple(self.expand(a, stack) for a in body.args))

    def factor(self, min_support=3, max_new=2):
        start = time.perf_counter()
        promoted = []
        for _ in range(max_new):
            groups = defaultdict(list)
            for sid, source in self.sources.items():
                root_id = digest(self.expand(source.body))
                for node in subtrees(source.body):
                    if node.op == "CALL" or ast_node_count(node) < 4:
                        continue
                    norm, variables = canonical(node)
                    if not variables and source.domain != "spatial":
                        continue
                    shape = structure(norm, tuple(p.name for p in canonical(norm)[1]))
                    groups[(source.domain, shape)].append((sid, root_id, norm, variables))
            choices = []
            for (domain, k), occurrences in groups.items():
                support = len({r[1] for r in occurrences})
                if support < min_support:
                    continue
                norm, variables = occurrences[0][2:]
                inputs = tuple(p.name for p in canonical(norm)[1])
                try:
                    template = generalize([r[2] for r in occurrences], inputs)
                except ValueError:
                    continue
                parameters = tuple(p for p in template.variables() if p not in inputs)
                # Count a CALL, its target, input arguments and inferred literals.
                saving = len(occurrences) * (ast_node_count(norm) - 2 - len(inputs) - len(parameters)) - ast_node_count(template)
                if saving > 0:
                    choices.append((saving, support, domain, k, template, inputs, parameters))
            if not choices:
                break
            _, support, domain, _, template, inputs, parameters = max(choices, key=lambda c: (c[0], c[1], c[3]))
            tid = "tok:rec:" + digest(E("DOMAIN", (domain, template)))
            if tid in self.lib.tokens:
                break
            deps = references(template)
            if any(d not in self.lib.tokens or self.domains[d] != domain for d in deps):
                raise ValueError("invalid_dependency")
            template = self.intern(template)
            token = CognitiveToken(tid, template, inputs + parameters, "recursive_factoring",
                                   dependencies=deps, epistemic_status="validated", validation_count=support)
            self.lib.register(token)
            self.domains[tid] = domain
            self.record_acquisition(tid)
            before = {}
            def rewrite(n):
                if not isinstance(n, E):
                    return n
                norm, variables = canonical(n)
                binding = {}
                if len(variables) == len(inputs) and match(template, norm, set(parameters), binding):
                    return E("CALL", (tid, *variables, *(binding[p] for p in parameters)))
                return E(n.op, tuple(rewrite(a) for a in n.args))
            try:
                self.validate_tree(template, domain, set(inputs + parameters))
                for sid, source in self.sources.items():
                    if source.domain != domain:
                        continue
                    updated = rewrite(source.body)
                    if updated != source.body:
                        if self.expand(updated) != self.expand(source.body):
                            raise ValueError("rewrite_changed_semantics")
                        before[sid] = self.intern(source.body)
                        source.body = self.intern(updated)
                if not before or self.lib.validate_integrity():
                    raise ValueError("invalid_rewrite")
            except Exception:
                for sid, old in before.items():
                    self.sources[sid].body = old
                del self.lib.tokens[tid], self.domains[tid]
                if tid in self.acquisition_order:
                    self.acquisition_order.remove(tid)
                raise
            self.journal.append({"token": tid, "before": before})
            event = {"kind": "factored", "token": tid, "support": support, "dependencies": list(deps),
                     "sources": list(before), "level": self.lib.dependency_depth(tid)}
            self.events.append(event)
            promoted.append(event)
        return {"promoted": promoted, "seconds": time.perf_counter() - start}

    def undo(self):
        if not self.journal:
            return False
        entry = self.journal.pop()
        tid = entry["token"]
        if any(tid in t.dependencies for k, t in self.lib.tokens.items() if k != tid):
            self.journal.append(entry)
            raise ValueError("dependent_abstraction")
        for sid, body in entry["before"].items():
            self.sources[sid].body = body
        def inline(n):
            if not isinstance(n, E):
                return n
            if n.op == "CALL" and n.args[0] == tid:
                tok = self.lib.tokens[tid]
                args = tuple(inline(a) for a in n.args[1:])
                return inline(substitute(tok.template, dict(zip(tok.param_names, args))))
            return E(n.op, tuple(inline(a) for a in n.args))
        for source in self.sources.values():
            source.body = self.intern(inline(source.body))
            source.original = self.intern(inline(source.original))
        del self.lib.tokens[entry["token"]], self.domains[entry["token"]]
        if entry["token"] in self.acquisition_order:
            self.acquisition_order.remove(entry["token"])
        self.events.append({"kind": "rewrite_reverted", "token": entry["token"]})
        return True

    def execute(self, sid, env, trace=None):
        source = self.sources[sid]
        return run_expression(source.body, env, self.lib, source.domain, trace)

    def payload(self, compact=True):
        nodes = {}
        def pack(n):
            if not isinstance(n, E):
                return encode(n)
            if not compact:
                return {"op": n.op, "args": [pack(a) for a in n.args]}
            children = [pack(a) for a in n.args]
            body = {"op": n.op, "args": children}
            ident = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:24]
            nodes[ident] = body
            return {"ref": ident}
        sources = {sid: {"body": pack(s.body), "domain": s.domain, "provenance": s.provenance,
                         "evidence": s.evidence, "original": pack(s.original),
                         "validation": encode(s.validation)} for sid, s in self.sources.items()}
        tokens = {tid: {"body": pack(t.template), "parameters": list(t.param_names),
                        "domain": self.domains[tid], "dependencies": list(t.dependencies),
                        "evidence": t.validation_count, "provenance": t.provenance}
                  for tid, t in self.lib.tokens.items()}
        journal = [{"token": j["token"], "before": {sid: pack(b) for sid, b in j["before"].items()}}
                   for j in self.journal]
        return {"schema": 1, "nodes": nodes, "sources": sources, "tokens": tokens,
                "journal": journal, "events": self.events}

    def serialized(self, compact=True):
        return json.dumps(self.payload(compact), sort_keys=True, separators=(",", ":"))

    @classmethod
    def restore(cls, text):
        raw = json.loads(text)
        if raw["schema"] != 1:
            raise ValueError("schema")
        def unpack(n, seen=()):
            if isinstance(n, dict) and "ref" in n:
                ident = n["ref"]
                if ident in seen or ident not in raw["nodes"]:
                    raise ValueError("invalid_node_reference")
                body = raw["nodes"][ident]
                expected = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:24]
                if expected != ident:
                    raise ValueError("invalid_node_hash")
                return unpack(raw["nodes"][ident], (*seen, ident))
            if isinstance(n, dict) and "op" in n:
                return E(n["op"], tuple(unpack(a, seen) for a in n["args"]))
            return decode(n)
        graph = cls()
        for tid, t in raw["tokens"].items():
            body = unpack(t["body"])
            graph.lib.register(CognitiveToken(tid, body, tuple(t["parameters"]), t.get("provenance", "recursive_factoring"),
                                              dependencies=references(body), epistemic_status="validated",
                                              validation_count=t["evidence"]))
            graph.domains[tid] = t["domain"]
        if graph.lib.validate_integrity():
            raise ValueError("invalid_dependencies")
        for tid, tok in graph.lib.tokens.items():
            if tok.validation_count < 1 or any(graph.domains.get(d) != graph.domains[tid] for d in tok.dependencies):
                raise ValueError("invalid_evidence_or_domain")
            graph.validate_tree(tok.template, graph.domains[tid], set(tok.param_names))
        for sid, s in raw["sources"].items():
            graph.sources[sid] = Source(unpack(s["body"]), s["domain"], s["provenance"], s["evidence"],
                                        unpack(s.get("original", s["body"])), decode(s.get("validation")))
            graph.expand(graph.sources[sid].body)
            source = graph.sources[sid]
            if not source.validation or len(source.validation) != source.evidence:
                raise ValueError("missing_source_evidence")
            bound = set.intersection(*(set(env) for env, _ in source.validation))
            graph.validate_tree(source.body, source.domain, bound)
            graph.validate_tree(source.original, source.domain, bound)
            if any(run_expression(source.body, env, graph.lib, source.domain) != expected
                   for env, expected in source.validation):
                raise ValueError("invalid_source_evidence")
        graph.journal = [{"token": j["token"], "before": {sid: unpack(b) for sid, b in j["before"].items()}}
                         for j in raw["journal"]]
        graph.events = raw["events"]
        return graph
