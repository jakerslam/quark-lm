"""Cycle 113 / Foundations 113 — Dual-Representation Safe Compiler (`CompiledExecStore`).

One authoritative conceptual definition (`ExecLibrary` / `IndexedExecStore`).
Compiled artifacts are disposable derived caches keyed by `(concept_id, canonical_hash, dep_versions)`.
Zero `eval`/`exec` of arbitrary strings — builds whitelisted Python `ast` nodes programmatically,
enforces strict `type(x) is int`/`bool` & declared input bounds on entry, preserves exact integer
and boolean semantics, and immediately evicts transitive dependents on `revise()` or `delete()`.

5 Execution Engines:
- `interpreted`: existing `ExecLibrary.call`
- `cached_ast`: pre-resolved AST tuple nodes (no per-node dict lookup)
- `linear_vm`: flat stack-based bytecode instruction list
- `compiled_py_ast`: safe Python `ast.FunctionDef` calling shared compiled constituent closures
- `compiled_fused_dag`: selective constituent inlining + constant folding + CSE temp-var DAG!
"""
from __future__ import annotations

import ast
import copy
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

DOCS = Path(__file__).resolve().parent.parent
for p in (DOCS / "c111", DOCS / "c112"):
    s = str(p)
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)

from applicability_lib import IndexedExecStore  # type: ignore[import-not-found]
from exec_lib import AUTH_STATUSES, ExecLibrary, KERNEL_BIN, KERNEL_UN, record_digest  # type: ignore[import-not-found]

COMPILER_VERSION = "c113-pyast-v1"
SUPPORTED_KINDS = ("cached_ast", "linear_vm", "compiled_py_ast", "compiled_fused_dag")


# Strict runtime helpers injected into restricted empty-builtins namespace
def _req_int(x: Any) -> int:
    if type(x) is not int:
        raise ValueError(f"Expected strict int, got {type(x).__name__}")
    return x


def _req_bool(x: Any) -> bool:
    if type(x) is not bool:
        raise ValueError(f"Expected strict bool, got {type(x).__name__}")
    return x


def _eq_strict(a: Any, b: Any) -> bool:
    return (a == b) and (type(a) is type(b))


def _neq_strict(a: Any, b: Any) -> bool:
    return (a != b) or (type(a) is not type(b))


def _fold_add_strict(fn: Callable[..., Any], vecs: list[Any], scas: list[Any]) -> int:
    if not vecs:
        raise ValueError("fold_add requires at least one vector")
    n = len(vecs[0])
    if any(len(v) != n for v in vecs[1:]):
        raise ValueError("fold_add unequal vector lengths")
    acc = 0
    for idx in range(n):
        term = fn(*([v[idx] for v in vecs] + scas))
        if type(term) is not int:
            raise ValueError("fold_add element must return strict int")
        acc += term
    return acc


def _make_entry_checker(inputs: list[Any]) -> Callable[[tuple[Any, ...]], None]:
    """Compile a fast strict entry type/bounds checker for `inputs`."""
    checks: list[tuple[str, Any]] = []
    for sp in inputs:
        if isinstance(sp, dict) and "vec" in sp:
            checks.append(("vec", (sp["vec"][0], sp["vec"][1], sp["len"][0], sp["len"][1])))
        elif isinstance(sp, dict) and sp.get("type") == "bool":
            checks.append(("bool", None))
        else:
            checks.append(("int", (sp[0], sp[1])))
    n_exp = len(checks)

    def check(vals: tuple[Any, ...]) -> None:
        if len(vals) != n_exp:
            raise ValueError(f"Arity mismatch: got {len(vals)}, expected {n_exp}")
        for v, (kind, meta) in zip(vals, checks):
            if kind == "int":
                if type(v) is not int or not (meta[0] <= v <= meta[1]):
                    raise ValueError(f"Scalar {v!r} outside [{meta[0]}, {meta[1]}]")
            elif kind == "bool":
                if type(v) is not bool:
                    raise ValueError(f"Expected strict bool, got {type(v).__name__}")
            else:
                lo, hi, lmin, lmax = meta
                if not isinstance(v, (list, tuple)) or not (lmin <= len(v) <= lmax):
                    raise ValueError("Vector length violation")
                for el in v:
                    if type(el) is not int or not (lo <= el <= hi):
                        raise ValueError("Vector element violation")

    return check


@dataclass
class CompiledArtifact:
    concept_id: str
    canonical_hash: str
    dep_versions: dict[str, tuple[int, str]]
    compiler_version: str
    artifact_kind: str
    scope_complete: bool
    fn: Callable[..., Any]
    fn_unchecked: Callable[..., Any]
    code_size_bytes: int
    compile_ms: float
    rec_version: int = 1
    body_obj_id: int = 0
    hit_count: int = 0


def _dep_closure_versions(lib: ExecLibrary, key: str) -> dict[str, tuple[int, str]]:
    out: dict[str, tuple[int, str]] = {}
    stack = list(lib.records[key].get("dependencies", ()))
    while stack:
        d = stack.pop()
        if d in out:
            continue
        r = lib.records[d]
        out[d] = (r["version"], record_digest(r))
        stack.extend(r.get("dependencies", ()))
    return out


# =============================================================================
# Backend 1: `cached_ast` (pre-resolved AST nodes, zero repeated dict lookup)
# =============================================================================

def _compile_cached_ast(lib: ExecLibrary, key: str) -> tuple[Callable[..., Any], int]:
    rec = lib.records[key]
    checker = _make_entry_checker(rec["inputs"])

    def build_node(expr: Any) -> Callable[[tuple[Any, ...]], Any]:
        k, *a = expr
        if k == "arg":
            idx = a[0]
            return lambda vs, _i=idx: vs[_i]
        if k == "literal":
            val = a[0]
            return lambda vs, _v=val: _v
        if k == "if":
            cf, yf, nf = build_node(a[0]), build_node(a[1]), build_node(a[2])
            def _if(vs: tuple[Any, ...]) -> Any:
                c = cf(vs)
                if type(c) is not bool:
                    raise ValueError("Non-bool condition")
                return yf(vs) if c else nf(vs)
            return _if
        if k == "kernel":
            op, *ch = a
            cns = [build_node(c) for c in ch]
            if op in KERNEL_BIN:
                kf = KERNEL_BIN[op]
                return lambda vs, _a=cns[0], _b=cns[1], _k=kf: _k(_a(vs), _b(vs))
            uf = KERNEL_UN[op]
            return lambda vs, _a=cns[0], _u=uf: _u(_a(vs))
        if k == "call":
            tgt, *ch = a
            cns = [build_node(c) for c in ch]
            return lambda vs, _t=tgt, _cs=cns: lib.call(_t, *[c(vs) for c in _cs])
        if k == "fold_add":
            efn, ves, ses = a
            vns = [build_node(v) for v in ves]
            sns = [build_node(s) for s in ses]
            return lambda vs, _e=efn, _vn=vns, _sn=sns: _fold_add_strict(
                lambda *args: lib.call(_e, *args), [v(vs) for v in _vn], [s(vs) for s in _sn]
            )
        raise ValueError(f"Unsupported AST kind {k}")

    root = build_node(rec["body"])

    def fn(*vals: Any) -> Any:
        checker(vals)
        return root(vals)

    return fn, len(str(rec["body"]))


# =============================================================================
# Backend 2: `linear_vm` (flat stack-based instruction list!)
# =============================================================================

def _compile_linear_vm(lib: ExecLibrary, key: str) -> tuple[Callable[..., Any], int]:
    rec = lib.records[key]
    checker = _make_entry_checker(rec["inputs"])
    code: list[tuple[Any, ...]] = []

    def emit(expr: Any) -> None:
        k, *a = expr
        if k == "arg":
            code.append(("ARG", a[0]))
        elif k == "literal":
            code.append(("LIT", a[0]))
        elif k == "if":
            emit(a[0])
            jf = len(code); code.append(("JMP_IF_FALSE", -1))
            emit(a[1])
            je = len(code); code.append(("JMP", -1))
            code[jf] = ("JMP_IF_FALSE", len(code))
            emit(a[2])
            code[je] = ("JMP", len(code))
        elif k == "kernel":
            op, *ch = a
            for c in ch:
                emit(c)
            code.append(("KBIN", KERNEL_BIN[op]) if op in KERNEL_BIN else ("KUN", KERNEL_UN[op]))
        elif k == "call":
            tgt, *ch = a
            for c in ch:
                emit(c)
            code.append(("CALL", tgt, len(ch)))
        elif k == "fold_add":
            efn, ves, ses = a
            for v in ves:
                emit(v)
            for s in ses:
                emit(s)
            code.append(("FOLD", efn, len(ves), len(ses)))
        else:
            raise ValueError(f"Unsupported VM kind {k}")

    emit(rec["body"])
    prog = tuple(code)

    def run(*vals: Any) -> Any:
        checker(vals)
        stk: list[Any] = []
        pc = 0
        n = len(prog)
        while pc < n:
            ins = prog[pc]
            op = ins[0]
            if op == "ARG":
                stk.append(vals[ins[1]])
            elif op == "LIT":
                stk.append(ins[1])
            elif op == "KBIN":
                b = stk.pop(); a_v = stk.pop()
                stk.append(ins[1](a_v, b))
            elif op == "KUN":
                stk.append(ins[1](stk.pop()))
            elif op == "JMP_IF_FALSE":
                cv = stk.pop()
                if type(cv) is not bool:
                    raise ValueError("Non-bool VM condition")
                if not cv:
                    pc = ins[1]; continue
            elif op == "JMP":
                pc = ins[1]; continue
            elif op == "CALL":
                ar = ins[2]
                args = stk[-ar:] if ar else []
                if ar:
                    del stk[-ar:]
                stk.append(lib.call(ins[1], *args))
            elif op == "FOLD":
                _, efn, nv, ns = ins
                scas = stk[-ns:] if ns else []
                if ns: del stk[-ns:]
                vecs = stk[-nv:]
                del stk[-nv:]
                stk.append(_fold_add_strict(lambda *args: lib.call(efn, *args), vecs, scas))
            pc += 1
        return stk[-1]

    return run, len(prog) * 16


# =============================================================================
# Backend 3 & 4: Safe Python `ast.FunctionDef` (`compiled_py_ast` & `compiled_fused_dag`)
# =============================================================================

def _const_fold(expr: Any) -> Any:
    """Safe exact integer/boolean constant folding over whitelisted AST nodes."""
    k, *a = expr
    if k in ("arg", "literal"):
        return expr
    if k == "if":
        c, y, n = _const_fold(a[0]), _const_fold(a[1]), _const_fold(a[2])
        if c[0] == "literal" and type(c[1]) is bool:
            return y if c[1] else n
        return ["if", c, y, n]
    if k == "kernel":
        op = a[0]
        ch = [_const_fold(c) for c in a[1:]]
        if all(c[0] == "literal" for c in ch):
            vals = [c[1] for c in ch]
            if op in KERNEL_BIN:
                return ["literal", KERNEL_BIN[op](*vals)]
            return ["literal", KERNEL_UN[op](*vals)]
        return ["kernel", op, *ch]
    if k == "call":
        return ["call", a[0], *[_const_fold(c) for c in a[1:]]]
    if k == "fold_add":
        return ["fold_add", a[0], [_const_fold(v) for v in a[1]], [_const_fold(s) for s in a[2]]]
    return expr


def _inline_all_calls(expr: Any, lib: ExecLibrary, *, max_depth: int = 12) -> Any:
    """Inline constituent `call(...)` ASTs up to `max_depth` (leaves `fold_add` intact!)."""
    if max_depth <= 0:
        return expr
    k, *a = expr
    if k == "call":
        tgt = a[0]
        sub_body = lib.records[tgt]["body"]
        in_args = [_inline_all_calls(c, lib, max_depth=max_depth - 1) for c in a[1:]]

        def subst(e: Any) -> Any:
            ek, *ea = e
            if ek == "arg": return copy.deepcopy(in_args[ea[0]])
            if ek == "literal": return e
            if ek == "if": return ["if", *[subst(c) for c in ea]]
            if ek == "kernel": return ["kernel", ea[0], *[subst(c) for c in ea[1:]]]
            if ek == "call": return ["call", ea[0], *[subst(c) for c in ea[1:]]]
            if ek == "fold_add": return ["fold_add", ea[0], [subst(v) for v in ea[1]], [subst(s) for s in ea[2]]]
            return e

        return _inline_all_calls(subst(sub_body), lib, max_depth=max_depth - 1)
    if k == "kernel":
        return ["kernel", a[0], *[_inline_all_calls(c, lib, max_depth=max_depth) for c in a[1:]]]
    if k == "if":
        return ["if", *[_inline_all_calls(c, lib, max_depth=max_depth) for c in a]]
    if k == "fold_add":
        return ["fold_add", a[0], [_inline_all_calls(v, lib, max_depth=max_depth) for v in a[1]], [_inline_all_calls(s, lib, max_depth=max_depth) for s in a[2]]]
    return expr


def _ast_compile_expr(
    body_expr: Any,
    n_args: int,
    ns: dict[str, Any],
    call_map: dict[str, str],
    *,
    enable_cse: bool = False,
) -> tuple[Callable[..., Any], int]:
    """Programmatically build a safe `ast.FunctionDef` — ZERO string `eval`/`exec`!"""
    arg_names = [f"_a{i}" for i in range(n_args)]
    stmts: list[ast.stmt] = []
    cse_map: dict[str, str] = {}
    tmp_cnt = [0]

    def _key(e: Any) -> str:
        return repr(e)

    def _to_py_ast(e: Any) -> ast.expr:
        k, *a = e
        if k == "arg":
            return ast.Name(id=arg_names[a[0]], ctx=ast.Load())
        if k == "literal":
            if type(a[0]) not in (int, bool):
                raise ValueError(f"Unsafe literal type in compiler: {type(a[0]).__name__}")
            return ast.Constant(value=a[0])
        if enable_cse and k in ("kernel", "if"):
            ek = _key(e)
            if ek in cse_map:
                return ast.Name(id=cse_map[ek], ctx=ast.Load())
        def _wi(expr_n: ast.expr) -> ast.expr:
            return ast.Call(func=ast.Name(id="_req_int", ctx=ast.Load()), args=[expr_n], keywords=[])
        def _wb(expr_n: ast.expr) -> ast.expr:
            return ast.Call(func=ast.Name(id="_req_bool", ctx=ast.Load()), args=[expr_n], keywords=[])
        if k == "if":
            ce = _wb(_to_py_ast(a[0])); ye = _to_py_ast(a[1]); ne = _to_py_ast(a[2])
            node: ast.expr = ast.IfExp(test=ce, body=ye, orelse=ne)
        elif k == "kernel":
            op, *ch = a
            ps = [_to_py_ast(c) for c in ch]
            if op == "add": node = ast.BinOp(left=_wi(ps[0]), op=ast.Add(), right=_wi(ps[1]))
            elif op == "sub": node = ast.BinOp(left=_wi(ps[0]), op=ast.Sub(), right=_wi(ps[1]))
            elif op == "mul": node = ast.BinOp(left=_wi(ps[0]), op=ast.Mult(), right=_wi(ps[1]))
            elif op == "le": node = ast.Compare(left=_wi(ps[0]), ops=[ast.LtE()], comparators=[_wi(ps[1])])
            elif op == "lt": node = ast.Compare(left=_wi(ps[0]), ops=[ast.Lt()], comparators=[_wi(ps[1])])
            elif op == "eq": node = ast.Call(func=ast.Name(id="_eq_strict", ctx=ast.Load()), args=ps, keywords=[])
            elif op == "neq": node = ast.Call(func=ast.Name(id="_neq_strict", ctx=ast.Load()), args=ps, keywords=[])
            elif op == "and": node = ast.BoolOp(op=ast.And(), values=[_wb(ps[0]), _wb(ps[1])])
            elif op == "or": node = ast.BoolOp(op=ast.Or(), values=[_wb(ps[0]), _wb(ps[1])])
            elif op == "not": node = ast.UnaryOp(op=ast.Not(), operand=_wb(ps[0]))
            elif op == "neg": node = ast.UnaryOp(op=ast.USub(), operand=_wi(ps[0]))
            elif op == "id": node = ps[0]
            else: raise ValueError(f"Unsupported compile kernel {op}")
        elif k == "call":
            fn_name = call_map[a[0]]
            node = ast.Call(func=ast.Name(id=fn_name, ctx=ast.Load()), args=[_to_py_ast(c) for c in a[1:]], keywords=[])
        elif k == "fold_add":
            fn_name = call_map[a[0]]
            vs = ast.List(elts=[_to_py_ast(v) for v in a[1]], ctx=ast.Load())
            ss = ast.List(elts=[_to_py_ast(s) for s in a[2]], ctx=ast.Load())
            node = ast.Call(func=ast.Name(id="_fold_add_strict", ctx=ast.Load()), args=[ast.Name(id=fn_name, ctx=ast.Load()), vs, ss], keywords=[])
        else:
            raise ValueError(f"Unsupported compile AST kind {k}")

        if enable_cse and k in ("kernel", "if"):
            ek = _key(e)
            tn = f"_t{tmp_cnt[0]}"; tmp_cnt[0] += 1
            stmts.append(ast.Assign(targets=[ast.Name(id=tn, ctx=ast.Store())], value=node))
            cse_map[ek] = tn
            return ast.Name(id=tn, ctx=ast.Load())
        return node

    ret_node = _to_py_ast(body_expr)
    stmts.append(ast.Return(value=ret_node))
    fn_def = ast.FunctionDef(
        name="_compiled_fn",
        args=ast.arguments(posonlyargs=[], args=[ast.arg(arg=nm) for nm in arg_names], kwonlyargs=[], kw_defaults=[], defaults=[]),
        body=stmts, decorator_list=[],
    )
    mod = ast.Module(body=[fn_def], type_ignores=[])
    ast.fix_missing_locations(mod)
    code_obj = compile(mod, "<concept-ast>", "exec")
    ns_local = dict(ns)
    ns_local["__builtins__"] = {}
    exec(code_obj, ns_local)  # noqa: S102 — safe whitelisted AST, empty builtins!
    return ns_local["_compiled_fn"], len(code_obj.co_code)


class CompiledExecStore:
    """Dual-representation wrapper over `IndexedExecStore` (ONE authoritative store, derived cache!)."""

    def __init__(self, store: IndexedExecStore | None = None, *, default_kind: str = "compiled_fused_dag", policy: str = "lazy_first_use", reuse_threshold: int = 5) -> None:
        self.store = store if store is not None else IndexedExecStore()
        self.default_kind = default_kind
        self.policy = policy  # eager | lazy_first_use | threshold_reuse_k | dormant_evict
        self.reuse_threshold = reuse_threshold
        self.artifacts: dict[tuple[str, str], CompiledArtifact] = {}
        self.call_counts: dict[str, int] = {}
        self.total_compile_ms = 0.0
        self.compile_count = 0
        self.evict_count = 0
        if policy == "eager":
            for cid in sorted(self.store.lib.records):
                if self.store.lib.records[cid].get("status") in AUTH_STATUSES:
                    self.compile_concept(cid, kind=default_kind)

    def _base_ns(self) -> dict[str, Any]:
        return {
            "_req_int": _req_int,
            "_req_bool": _req_bool,
            "_eq_strict": _eq_strict,
            "_neq_strict": _neq_strict,
            "_fold_add_strict": _fold_add_strict,
        }

    def compile_concept(self, key: str, *, kind: str | None = None) -> CompiledArtifact:
        ak = kind if kind is not None else self.default_kind
        if ak not in SUPPORTED_KINDS:
            raise ValueError(f"Unsupported artifact_kind {ak}")
        rec = self.store.lib.records[key]
        if rec.get("status") not in AUTH_STATUSES:
            raise ValueError(f"Refusing compilation of non-authoritative {key}")
        chash = record_digest(rec)
        dvers = _dep_closure_versions(self.store.lib, key)
        ckey = (key, ak)
        existing = self.artifacts.get(ckey)
        if existing is not None and existing.canonical_hash == chash and existing.dep_versions == dvers:
            return existing

        t0 = time.perf_counter()
        checker = _make_entry_checker(rec["inputs"])
        if ak == "cached_ast":
            fn, sz = _compile_cached_ast(self.store.lib, key)
            fn_un = fn
        elif ak == "linear_vm":
            fn, sz = _compile_linear_vm(self.store.lib, key)
            fn_un = fn
        elif ak == "compiled_py_ast":
            ns = self._base_ns()
            call_map: dict[str, str] = {}
            for dep in sorted(rec.get("dependencies", ())):
                da = self.compile_concept(dep, kind="compiled_py_ast")
                sym = f"_dep_{len(call_map)}"
                ns[sym] = da.fn_unchecked
                call_map[dep] = sym
            raw_fn, sz = _ast_compile_expr(rec["body"], len(rec["inputs"]), ns, call_map, enable_cse=False)
            fn_un = raw_fn
            def fn(*vals: Any, _c=checker, _f=raw_fn) -> Any:
                _c(vals); return _f(*vals)
        else:  # compiled_fused_dag: inline + constant-fold + CSE!
            ns = self._base_ns()
            fused_body = _const_fold(_inline_all_calls(rec["body"], self.store.lib))
            call_map = {}
            # Any remaining calls (e.g., `fold_add` element functions) compile recursively!
            def _gather_calls(e: Any) -> None:
                ek, *ea = e
                if ek == "call":
                    if ea[0] not in call_map:
                        da = self.compile_concept(ea[0], kind="compiled_fused_dag")
                        sym = f"_dep_{len(call_map)}"; ns[sym] = da.fn_unchecked; call_map[ea[0]] = sym
                    for c in ea[1:]: _gather_calls(c)
                elif ek == "fold_add":
                    if ea[0] not in call_map:
                        da = self.compile_concept(ea[0], kind="compiled_fused_dag")
                        sym = f"_dep_{len(call_map)}"; ns[sym] = da.fn_unchecked; call_map[ea[0]] = sym
                    for c in (*ea[1], *ea[2]): _gather_calls(c)
                elif ek == "if":
                    for c in ea: _gather_calls(c)
                elif ek == "kernel":
                    for c in ea[1:]: _gather_calls(c)
            _gather_calls(fused_body)
            raw_fn, sz = _ast_compile_expr(fused_body, len(rec["inputs"]), ns, call_map, enable_cse=True)
            fn_un = raw_fn
            def fn(*vals: Any, _c=checker, _f=raw_fn) -> Any:
                _c(vals); return _f(*vals)

        ms = (time.perf_counter() - t0) * 1000.0
        art = CompiledArtifact(
            concept_id=key, canonical_hash=chash, dep_versions=dvers,
            compiler_version=COMPILER_VERSION, artifact_kind=ak,
            scope_complete=bool(rec.get("verification", {}).get("scope_complete", False)),
            fn=fn, fn_unchecked=fn_un, code_size_bytes=sz, compile_ms=ms,
            rec_version=rec["version"], body_obj_id=id(rec["body"]),
        )
        self.artifacts[ckey] = art
        self.total_compile_ms += ms
        self.compile_count += 1
        return art

    def evict_dormant(self) -> int:
        dormant_keys = {cid for cid, ps in self.store.pool_state.items() if ps == "dormant"}
        return self._evict_keys(dormant_keys)

    def call(self, key: str, *vals: Any, kind: str | None = None) -> Any:
        ak = kind if kind is not None else self.default_kind
        self.call_counts[key] = self.call_counts.get(key, 0) + 1
        if self.policy == "dormant_evict" and self.store.pool_state.get(key) == "dormant":
            self._evict_keys({key})
        if self.policy == "threshold_reuse_k" and self.call_counts[key] < self.reuse_threshold and (key, ak) not in self.artifacts:
            return self.store.lib.call(key, *vals)
        art = self.artifacts.get((key, ak))
        rec = self.store.lib.records.get(key)
        if rec is None or rec.get("status") not in AUTH_STATUSES:
            self._evict_keys({key})
            raise ValueError(f"Cannot execute non-authoritative concept {key}")
        # Fast O(1) freshness guard catching direct `store.revise()` or body mutation bypassing `CompiledExecStore.revise()`!
        if art is None or art.rec_version != rec["version"] or art.body_obj_id != id(rec["body"]):
            art = self.compile_concept(key, kind=ak)
        art.hit_count += 1
        return art.fn(*vals)

    def _evict_keys(self, keys: set[str]) -> int:
        ev = 0
        for ck in [k for k in self.artifacts if k[0] in keys]:
            del self.artifacts[ck]
            ev += 1
        self.evict_count += ev
        return ev

    def revise(self, key: str, new_record: dict[str, Any]) -> dict[str, Any]:
        """Revise authoritative record AND evict key + ALL transitive dependents from compiled cache!"""
        out = self.store.revise(key, new_record)
        evicted = self._evict_keys({key, *out["invalidated"]})
        out["compiled_evicted"] = evicted
        return out

    def delete(self, key: str) -> dict[str, Any]:
        inv = self.store.lib.delete(key)
        for dep in inv:
            self.store.pool_state[dep] = "invalidated"
            if dep in self.store.app_meta:
                tgt = self.store.app_meta[dep].target_concept
                if tgt in self.store.by_verified_app:
                    self.store.by_verified_app[tgt].discard(dep)
        self.store.pool_state.pop(key, None)
        evicted = self._evict_keys({key, *inv})
        return {"deleted": key, "invalidated": inv, "compiled_evicted": evicted}
