"""Cycle 111 — Hardened Executable Conceptual Knowledge Library (`ExecLibrary`).

Backwards-compatible extension of `docs/synthetic/library.py` (untouched!).
Post-audit hardened:
- Strict `type(x) is int` checks everywhere (rejects Python `bool` subclassing `int`!).
- Strict `type(a) is type(b)` in `eq`/`neq`, strict `int` in arithmetic/ordering kernels.
- `check_shape` enforces vector arg types in `fold_add` and non-authoritative dependency blocking.
- `promote_constructed` enforces `scope_complete is True`, `checked_cases` is strict positive `int`,
  `method != "observations_only"`, matching `output_type` on all evidence checks.
- `revise()` validates `rec["id"] == key`, `evidence`, `status`, `verification` identically to `import_records`,
  and `import_records()` skips re-evaluating pre-existing `invalidated` records!
- `export()` refuses `"invalidated"` records by default.
"""
from __future__ import annotations

import copy
import hashlib
import json
import operator
from typing import Any


def _require_int(x: Any, op: str) -> int:
    if type(x) is not int:
        raise ValueError(f"Kernel {op} requires strict int, got {type(x).__name__}")
    return x


def _require_bool(x: Any, op: str) -> bool:
    if type(x) is not bool:
        raise ValueError(f"Kernel {op} requires strict bool, got {type(x).__name__}")
    return x


KERNEL_BIN = {
    "add": lambda a, b: _require_int(a, "add") + _require_int(b, "add"),
    "sub": lambda a, b: _require_int(a, "sub") - _require_int(b, "sub"),
    "mul": lambda a, b: _require_int(a, "mul") * _require_int(b, "mul"),
    "le": lambda a, b: _require_int(a, "le") <= _require_int(b, "le"),
    "lt": lambda a, b: _require_int(a, "lt") < _require_int(b, "lt"),
    "eq": lambda a, b: (a == b) and (type(a) is type(b)),
    "neq": lambda a, b: (a != b) or (type(a) is not type(b)),
    "and": lambda a, b: _require_bool(a, "and") and _require_bool(b, "and"),
    "or": lambda a, b: _require_bool(a, "or") or _require_bool(b, "or"),
}
KERNEL_UN = {
    "not": lambda a: not _require_bool(a, "not"),
    "neg": lambda a: -_require_int(a, "neg"),
    "id": lambda a: a,
}
AUTH_STATUSES = ("supplied_checked", "constructed_verified")


def record_digest(rec: dict[str, Any]) -> str:
    payload = json.dumps({k: v for k, v in rec.items() if k != "revision_history"}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def _check_input_val(val: Any, spec: Any, key: str) -> None:
    if isinstance(spec, dict) and "vec" in spec:
        lo, hi = spec["vec"]
        lmin, lmax = spec["len"]
        if type(lo) is not int or type(hi) is not int or type(lmin) is not int or type(lmax) is not int:
            raise ValueError(f"Non-int vector spec bounds in {key}")
        if not isinstance(val, (list, tuple)):
            raise ValueError(f"Expected vector input in {key}, got {type(val).__name__}")
        if not (lmin <= len(val) <= lmax):
            raise ValueError(f"Vector len {len(val)} outside [{lmin}, {lmax}] in {key}")
        for x in val:
            if type(x) is not int or not (lo <= x <= hi):
                raise ValueError(f"Vector element {x!r} outside [{lo}, {hi}] in {key}")
    elif isinstance(spec, dict) and spec.get("type") == "bool":
        if type(val) is not bool:
            raise ValueError(f"Expected bool input in {key}")
    else:
        lo, hi = spec
        if type(lo) is not int or type(hi) is not int:
            raise ValueError(f"Non-int scalar spec bounds in {key}")
        if type(val) is not int or not (lo <= val <= hi):
            raise ValueError(f"Scalar {val!r} outside checked scope [{lo}, {hi}] in {key}")


def _is_vec_arg_expr(expr: Any, inputs: list[Any]) -> bool:
    if isinstance(expr, (list, tuple)) and len(expr) == 2 and expr[0] == "arg" and type(expr[1]) is int and 0 <= expr[1] < len(inputs):
        sp = inputs[expr[1]]
        return isinstance(sp, dict) and "vec" in sp
    return False


def _validate_record_meta(key: str, rec: dict[str, Any], *, allow_constructed: bool = True) -> None:
    if rec.get("id") != key:
        raise ValueError(f"Record id mismatch: key={key!r} vs id={rec.get('id')!r}")
    ver_num = rec.get("version")
    if type(ver_num) is not int or ver_num < 1:
        raise ValueError(f"Invalid strict-int version for {key}: {ver_num!r}")
    st = rec.get("status", "supplied_checked")
    if st not in AUTH_STATUSES:
        raise ValueError(f"Non-authoritative status {st!r} disallowed for {key}")
    if st == "constructed_verified":
        if not allow_constructed:
            raise ValueError(f"Constructed record {key} disallowed in strict supplied import")
        ver = rec.get("verification", {})
        if ver.get("scope_complete") is not True:
            raise ValueError(f"Refusing promotion of {key}: scope_complete is not True")
        if ver.get("method") == "observations_only":
            raise ValueError(f"Refusing promotion of {key}: observations_only cannot be authoritative")
        cc = ver.get("checked_cases")
        if type(cc) is not int or cc <= 0:
            raise ValueError(f"Refusing promotion of {key}: checked_cases must be positive strict int")
    if not rec.get("evidence"):
        raise ValueError(f"Missing finite evidence for {key}")


class ExecLibrary:
    """Authoritative portable executable knowledge store with provenance & revision invalidation."""

    def __init__(self) -> None:
        self.records: dict[str, dict[str, Any]] = {}
        self.hypotheses: dict[str, dict[str, Any]] = {}
        self._dependents: dict[str, set[str]] = {}

    def _rebuild_dependents(self) -> None:
        deps: dict[str, set[str]] = {}
        for key, rec in self.records.items():
            for d in rec.get("dependencies", ()):
                deps.setdefault(d, set()).add(key)
        self._dependents = deps

    def check_shape(self, key: str, path: tuple[str, ...] = ()) -> None:
        if key in path:
            raise ValueError(f"Cyclic definition for {key}")
        r = self.records[key]
        used: set[str] = set()
        inputs = r["inputs"]
        n_args = len(inputs)

        def check(expr: Any) -> None:
            if not isinstance(expr, (list, tuple)) or not expr:
                raise ValueError(f"Malformed expr in {key}: {expr}")
            kind, *args = expr
            if kind == "arg":
                (i,) = args
                if type(i) is not int or not (0 <= i < n_args):
                    raise ValueError(f"Invalid arg index {i!r} in {key}")
            elif kind == "literal":
                (v,) = args
                if type(v) not in (int, bool):
                    raise ValueError(f"Unsafe literal {v!r} in {key}")
            elif kind == "if":
                t, y, n = args
                for ch in (t, y, n):
                    check(ch)
            elif kind == "kernel":
                op, *children = args
                if op in KERNEL_BIN:
                    if len(children) != 2:
                        raise ValueError(f"Binary kernel {op} arity != 2 in {key}")
                elif op in KERNEL_UN:
                    if len(children) != 1:
                        raise ValueError(f"Unary kernel {op} arity != 1 in {key}")
                else:
                    raise ValueError(f"Unknown kernel {op} in {key}")
                for ch in children:
                    check(ch)
            elif kind == "call":
                target, *children = args
                if target not in self.records:
                    raise ValueError(f"Missing dependency {target} in {key}")
                if self.records[target].get("status") not in AUTH_STATUSES:
                    raise ValueError(f"Dependency {target} not authoritative in {key} (status={self.records[target].get('status')})")
                if len(children) != len(self.records[target]["inputs"]):
                    raise ValueError(f"Arity mismatch calling {target} from {key}")
                used.add(target)
                for ch in children:
                    check(ch)
            elif kind == "fold_add":
                elem_fn, vec_exprs, scalar_exprs = args
                if elem_fn not in self.records:
                    raise ValueError(f"Missing fold_add elem_fn {elem_fn} in {key}")
                if self.records[elem_fn].get("status") not in AUTH_STATUSES:
                    raise ValueError(f"fold_add elem_fn {elem_fn} not authoritative in {key}")
                if not vec_exprs:
                    raise ValueError(f"fold_add requires >=1 vector in {key}")
                for ve in vec_exprs:
                    if not _is_vec_arg_expr(ve, inputs):
                        raise ValueError(f"fold_add vector arg must be a vector input in {key}: {ve}")
                if len(vec_exprs) + len(scalar_exprs) != len(self.records[elem_fn]["inputs"]):
                    raise ValueError(f"fold_add arity mismatch for {elem_fn} in {key}")
                if self.records[elem_fn].get("output_type", "int") != "int":
                    raise ValueError(f"fold_add element must declare output_type='int' in {key}")
                used.add(elem_fn)
                for ch in (*vec_exprs, *scalar_exprs):
                    check(ch)
            else:
                raise ValueError(f"Invalid expr kind {kind} in {key}")

        check(r["body"])
        if used != set(r.get("dependencies", ())):
            raise ValueError(f"Inconsistent dependency manifest for {key}: AST={sorted(used)} vs decl={sorted(r.get('dependencies', ()))}")
        for dep in used:
            self.check_shape(dep, (*path, key))

    def _verify_record_evidence(self, key: str, rec: dict[str, Any]) -> None:
        exp_t = rec.get("output_type")
        for args, expected in rec["evidence"]:
            actual = self.call(key, *args)
            if actual != expected or type(actual) is not type(expected):
                raise ValueError(f"Failed finite evidence check for {key}: call{tuple(args)} -> {actual!r} != {expected!r}")
            if exp_t == "int" and type(actual) is not int:
                raise ValueError(f"Output type mismatch for {key}: expected int, got {type(actual).__name__}")
            if exp_t == "bool" and type(actual) is not bool:
                raise ValueError(f"Output type mismatch for {key}: expected bool, got {type(actual).__name__}")

    def import_records(self, incoming: list[dict[str, Any]], *, allow_constructed: bool = True) -> None:
        staged = copy.deepcopy(self.records)
        new_keys: list[str] = []
        for item in incoming:
            rec = copy.deepcopy(item)
            key = rec["id"]
            _validate_record_meta(key, rec, allow_constructed=allow_constructed)
            if key in staged and staged[key] != rec:
                raise ValueError(f"Incompatible definition for {key}")
            staged[key] = rec
            new_keys.append(key)

        other = ExecLibrary()
        other.records = staged
        # Only verify incoming records (so pre-existing invalidated records do NOT block unrelated imports!)
        for key in new_keys:
            other.check_shape(key, ())
            other._verify_record_evidence(key, staged[key])
        self.records = staged
        self._rebuild_dependents()

    def register_hypothesis(self, rec: dict[str, Any]) -> None:
        r = copy.deepcopy(rec)
        r["status"] = "hypothesis_unverified"
        self.hypotheses[r["id"]] = r

    def promote_constructed(self, rec: dict[str, Any]) -> None:
        if rec.get("status") != "constructed_verified":
            raise ValueError(f"promote_constructed requires status=constructed_verified, got {rec.get('status')}")
        _validate_record_meta(rec["id"], rec, allow_constructed=True)
        self.import_records([rec], allow_constructed=True)

    def delete(self, key: str) -> list[str]:
        if key not in self.records:
            return []
        affected = self._transitive_dependents(key)
        del self.records[key]
        for dep in affected:
            if dep in self.records:
                self.records[dep]["status"] = "invalidated"
        self._rebuild_dependents()
        return sorted(affected)

    def _transitive_dependents(self, key: str) -> set[str]:
        seen: set[str] = set()
        stack = list(self._dependents.get(key, ()))
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(self._dependents.get(cur, ()))
        return seen

    def revise(self, key: str, new_record: dict[str, Any]) -> dict[str, Any]:
        if key not in self.records:
            raise KeyError(key)
        old = self.records[key]
        old_dig = record_digest(old)
        rec = copy.deepcopy(new_record)
        rec["version"] = old["version"] + 1
        rec["revision_history"] = [*old.get("revision_history", ()), {"version": old["version"], "digest": old_dig}]
        _validate_record_meta(key, rec, allow_constructed=True)
        tmp = ExecLibrary()
        tmp.records = {k: copy.deepcopy(v) for k, v in self.records.items() if k != key}
        tmp.records[key] = rec
        tmp.check_shape(key, ())
        tmp._verify_record_evidence(key, rec)

        self.records[key] = rec
        self._rebuild_dependents()
        affected = sorted(self._transitive_dependents(key))
        for dep in affected:
            self.records[dep]["status"] = "invalidated"
        unaffected = sorted(k for k in self.records if k != key and k not in affected)
        return {"revised": key, "new_version": rec["version"], "invalidated": affected, "unaffected": unaffected}

    def call(self, key: str, *values: Any) -> Any:
        rec = self.records[key]
        if rec.get("status") not in AUTH_STATUSES:
            raise ValueError(f"Cannot execute non-authoritative concept {key} (status={rec.get('status')})")
        if len(values) != len(rec["inputs"]):
            raise ValueError(f"Arity mismatch for {key}: got {len(values)}, expected {len(rec['inputs'])}")
        for val, spec in zip(values, rec["inputs"]):
            _check_input_val(val, spec, key)

        def eval_expr(expr: Any) -> Any:
            kind, *args = expr
            if kind == "arg":
                return values[args[0]]
            if kind == "literal":
                return args[0]
            if kind == "if":
                cond, yes, no = args
                cv = eval_expr(cond)
                if type(cv) is not bool:
                    raise ValueError(f"Non-bool condition in {key}: {cv!r}")
                return eval_expr(yes if cv else no)
            if kind == "kernel":
                op, *children = args
                ops = [eval_expr(ch) for ch in children]
                if op in KERNEL_BIN:
                    return KERNEL_BIN[op](*ops)
                return KERNEL_UN[op](*ops)
            if kind == "call":
                target, *children = args
                ops = [eval_expr(ch) for ch in children]
                return self.call(target, *ops)
            if kind == "fold_add":
                elem_fn, vec_exprs, scalar_exprs = args
                vecs = [eval_expr(ve) for ve in vec_exprs]
                scalars = [eval_expr(se) for se in scalar_exprs]
                vlen = len(vecs[0])
                if any(len(v) != vlen for v in vecs[1:]):
                    raise ValueError(f"fold_add unequal vector lengths in {key}")
                acc = 0
                for idx in range(vlen):
                    row_args = [v[idx] for v in vecs] + scalars
                    term = self.call(elem_fn, *row_args)
                    if type(term) is not int:
                        raise ValueError(f"fold_add element must return strict int in {key}, got {type(term).__name__}")
                    acc += term
                return acc
            raise ValueError(f"Invalid expr kind {kind} in {key}")

        return eval_expr(rec["body"])

    def export(self, ids: list[str], *, include_invalidated: bool = False) -> list[dict[str, Any]]:
        result: dict[str, dict[str, Any]] = {}
        pending = list(ids)
        while pending:
            k = pending.pop()
            if k in result:
                continue
            r = self.records[k]
            if not include_invalidated and r.get("status") not in AUTH_STATUSES:
                raise ValueError(f"Refusing export of non-authoritative record {k} (status={r.get('status')})")
            result[k] = r
            pending.extend(r.get("dependencies", ()))
        return copy.deepcopy([result[k] for k in sorted(result)])
