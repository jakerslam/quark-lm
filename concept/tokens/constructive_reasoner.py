"""Bounded bidirectional construction over the existing typed expression language."""
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import product, islice
import time

from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.abstraction import infer, linear_form, Linear
from concept.tokens.recursive_library import encode, scope_math, digest, canonical, RecursiveLibrary
from concept.quantitative.engine import eval_math_expr, MathError
from concept.quantitative.bottom_up_synth import validate_and_register_token


@dataclass
class Work:
    limit: int = 1200
    primitive_limit: int = 100000
    constructed: int = 0
    evaluated: int = 0
    primitives: int = 0
    calls: int = 0
    inverse_ops: int = 0
    symbolic_steps: int = 0
    inversions: int = 0
    goals: int = 0
    cache_hits: int = 0
    analogies: int = 0
    inferred_bindings: int = 0
    bindings: list = field(default_factory=list)
    rejected_analogies: int = 0
    retrieved_ids: list = field(default_factory=list)
    retrieved: int = 0
    peak_bank: int = 0
    trace: list = field(default_factory=list)

    def spent(self):
        return self.primitives + self.inverse_ops + self.symbolic_steps

    def charge(self, n=0):
        if self.constructed >= self.limit or self.spent() + n > self.primitive_limit:
            raise Exhausted()
        self.constructed += 1
        self.evaluated += 1
        self.primitives += n

    def ops(self, n):
        if self.spent() + n > self.primitive_limit:
            raise Exhausted()
        self.primitives += n

    def inverse(self, n):
        if self.spent() + n > self.primitive_limit: raise Exhausted()
        self.inverse_ops += n

    def symbolic(self, n):
        if self.spent() + n > self.primitive_limit: raise Exhausted()
        self.symbolic_steps += n

    def operation(self, op, depth=0):
        if op == "CALL": self.calls += 1
        else: self.ops(1)

    def event(self, **event):
        if len(self.trace) < 24:
            self.trace.append(event)

    def snapshot(self):
        return vars(self).copy()


class Exhausted(Exception):
    pass


@dataclass(frozen=True)
class Term:
    expr: E
    values: tuple
    cost: int
    depth: int


NUMBER = ("ADD", "SUB", "MUL", "DIV")
LOGIC = ("AND", "OR", "NOT")


def apply(op, a, b=None):
    if op == "ADD": return a + b
    if op == "SUB": return a - b
    if op == "MUL": return a * b
    if op == "DIV": return a / b
    if op == "AND": return a and b
    if op == "OR": return a or b
    if op == "NOT": return not a
    raise ValueError(op)


def inverse(op, target, anchor, side, domain):
    """Return possible missing signatures. Undefined or nonunique numeric inverses are skipped."""
    if domain == "logic":
        choices = []
        for t, a in zip(target, anchor):
            choices.append(tuple(v for v in (False, True)
                                 if (apply(op, a, v) if side == 0 else apply(op, v, a)) == t))
        if any(not c for c in choices):
            return ()
        # Bound the number of ambiguous assignments without asserting uniqueness.
        from itertools import islice
        return tuple(islice(product(*choices), 8))
    try:
        if op == "ADD": return (tuple(t-a for t,a in zip(target, anchor)),)
        if op == "SUB": return (tuple(a-t if side == 0 else t+a for t,a in zip(target, anchor)),)
        if op == "MUL":
            if any(a == 0 for a in anchor): return ()
            return (tuple(t/a for t,a in zip(target, anchor)),)
        if op == "DIV":
            if side == 0:
                if any(t == 0 for t in target): return ()
                return (tuple(a/t for t,a in zip(target, anchor)),)
            if any(a == 0 for a in anchor): return ()
            return (tuple(t*a for t,a in zip(target, anchor)),)
    except ZeroDivisionError:
        return ()
    return ()


from concept.tokens.structural_matching import align


class Constructor:
    def __init__(self, lib=None, domains=None, *, forward=True, analogy=True, max_depth=5, index=None,
                 recent_reserve=0, acquisition_order=None, recursive_compose=False, backward_acquired=False):
        self.index = index
        self.lib = lib
        self.domains = domains or {}
        self.forward = forward
        self.analogy = analogy
        self.max_depth = max_depth
        self.recent_reserve = recent_reserve
        self.acquisition_order = acquisition_order
        self.recursive_compose = recursive_compose
        self.backward_acquired = backward_acquired

    def blocked(self, tid, excluded, seen=frozenset()):
        if tid in excluded or tid in seen: return True
        if self.lib and tid in self.lib.tokens:
            tok = self.lib.tokens[tid]
            if tok.epistemic_status in ("contradicted", "refuted", "invalidated"):
                return True
            return any(self.blocked(d, excluded, seen | {tid})
                       for d in tok.dependencies if d in self.lib.tokens)
        return False

    def solve(self, demos, names, domain="number", work=None, excluded=frozenset()):
        w = work or Work()
        if not demos:
            w.event(kind="unresolved", reason="insufficient_observations")
            return None, w
        seen = {}
        for env,y in demos:
            k = tuple(sorted(env.items()))
            if k in seen and seen[k] != y:
                w.event(kind="unresolved", reason="inconsistent_observations")
                return None, w
            seen[k] = y
        target = tuple(y for _,y in demos)
        envs = [e for e,_ in demos]
        ops = NUMBER if domain == "number" else LOGIC
        bank, memo, visiting = {}, {}, set()
        def insert(term):
            old = bank.get(term.values)
            if old is None or (term.cost, term.depth) < (old.cost, old.depth):
                bank[term.values] = term
                w.peak_bank = max(w.peak_bank, len(bank))
            return term.values == target
        def combine(op, a, b=None):
            w.charge(len(demos))
            expression = E(op, (a.expr, b.expr) if b else (a.expr,))
            if op == "NOT" and a.expr.op == "NOT":
                inner = a.expr.args[0]
                return Term(inner, tuple(not v for v in a.values), max(0,a.cost-1), max(0,a.depth-1))
            try:
                vals = tuple(apply(op, x, y) for x,y in zip(a.values, b.values)) if b else tuple(apply(op,x) for x in a.values)
            except ZeroDivisionError:
                return None
            return Term(expression, vals,
                        1+a.cost+(b.cost if b else 0), 1+max(a.depth,b.depth if b else 0))
        def anchors():
            return sorted(bank.values(), key=lambda t: (t.cost, t.depth, t.expr.pretty()))[:24]
        def _derive_linear_inverse(tid):
            """Derive exact (a, b) for y = a*x + b using existing `linear_form()`. Returns None if non-linear/non-invertible."""
            if not self.lib or tid not in self.lib.tokens:
                return None
            tok = self.lib.tokens[tid]
            if len(tok.param_names) != 1 or any(t == "callable" for _, t in tok.template.variables_typed()):
                return None
            pname = tok.param_names[0]
            try:
                form = linear_form(tok.template, {pname: Linear(Fraction(0), (Fraction(1),))}, 1, self.lib)
                a, b = form.coefficients[0], form.constant
                if a == 0:
                    return None
                return (a, b)
            except (KeyError, ValueError, TypeError, ZeroDivisionError):
                return None

        acquired_inverses = []

        def descend(goal, depth):
            w.goals += 1
            w.event(kind="objective", values=goal, remaining_depth=depth)
            if goal in bank:
                w.cache_hits += 1
                return bank[goal]
            key = (goal, depth)
            if key in memo:
                w.cache_hits += 1
                return memo[key]
            if depth == 0 or goal in visiting or w.goals > 180:
                return None
            visiting.add(goal)
            try:
                # Cycle 32: Backward reasoning directly through uniquely invertible acquired unary capabilities!
                if self.backward_acquired and domain == "number" and acquired_inverses:
                    for tid, a, b in acquired_inverses:
                        w.inversions += 1
                        w.inverse(len(demos))
                        sub = tuple((g - b) / a for g in goal)
                        if sub == goal:
                            continue
                        sub_term = descend(sub, depth - 1)
                        if sub_term is None:
                            continue
                        expr = E("CALL", (tid, sub_term.expr))
                        w.charge()
                        vals = tuple(eval_math_expr(expr, e, self.lib, _max_depth=64, _on_op=w.operation) for e in envs)
                        if not any(isinstance(v, MathError) for v in vals) and vals == goal:
                            out = Term(expr, vals, 1 + sub_term.cost, 1 + sub_term.depth)
                            insert(out)
                            w.event(kind="acquired_inverse_refinement", token=tid, goal=goal, intermediate=sub)
                            return out
                for a in anchors():
                    for op in ops:
                        if op == "NOT":
                            w.inversions += 1
                            w.inverse(len(demos))
                            sub = tuple(not v for v in goal)
                            b = descend(sub, depth-1)
                            if b:
                                out = combine(op,b)
                                if out and out.values == goal:
                                    insert(out)
                                    w.event(kind="refinement", operation=op, goal=goal)
                                    return out
                            continue
                        for side in (0, 1):
                            w.inversions += 1
                            w.inverse(len(demos) * (2 if domain == "logic" else 1))
                            possibilities = inverse(op, goal, a.values, side, domain)
                            if not possibilities:
                                w.event(kind="rejected_inverse", operation=op, side=side, reason="undefined_or_ambiguous")
                            for sub in possibilities:
                                if sub == goal: continue
                                b = descend(sub, depth-1)
                                if b is None: continue
                                out = combine(op,a,b) if side == 0 else combine(op,b,a)
                                if out and out.values == goal:
                                    insert(out)
                                    w.event(kind="refinement", operation=op, goal=goal,
                                            anchor=encode(a.expr), intermediate=sub)
                                    return out
                memo[key] = None
                return None
            finally:
                visiting.discard(goal)
        try:
            if self.index and domain == "number":
                ids = []
                for arity in (1, 2, 3):
                    found, info = self.index.retrieve(demos, arity, limit=12)
                    ids.extend(found)
                    w.retrieved += info["visited"]
                # Cycle 31 fix: optional recency-protected retrieval slot prevents
                # newly promoted tokens from being crowded out as the library grows.
                if self.recent_reserve > 0 and self.lib:
                    ordered_src = self.acquisition_order if self.acquisition_order else self.lib.tokens
                    recent = (
                        tid for tid in reversed(ordered_src)
                        if tid in self.lib.tokens and self.domains.get(tid) == domain and not self.blocked(tid, excluded)
                    )
                    ids.extend(islice(recent, self.recent_reserve))
                ids = list(dict.fromkeys(ids))
            else:
                ids = list(self.lib.tokens) if self.lib else []
            w.retrieved_ids = list(ids)
            if self.backward_acquired and self.lib and domain == "number":
                for tid in ids:
                    if self.domains.get(tid) != domain or self.blocked(tid, excluded):
                        continue
                    inv = _derive_linear_inverse(tid)
                    if inv is not None:
                        acquired_inverses.append((tid, inv[0], inv[1]))
            leaves = [Term(E("VAR",(n,)), tuple(e[n] for e in envs), 0, 0) for n in names]
            if domain == "number":
                leaves += [Term(E("CONST",(c,)), (Fraction(c),)*len(demos), 0, 0) for c in (1,2,3)]
            else:
                leaves += [Term(E("BOOL",(c,)), (c,)*len(demos), 0, 0) for c in (False,True)]
            for term in leaves:
                w.charge()
                if insert(term): return term.expr, w
            if self.analogy and self.lib and domain == "number":
                # Reuse typed templates and infer literal parameters with the existing
                # exact linear constraint solver. No target program is available.
                for tid in ids:
                    tok = self.lib.tokens[tid]
                    if self.domains.get(tid) != domain or self.blocked(tid, excluded): continue
                    params = tuple(p for p in tok.param_names if p.startswith("parameter_"))
                    inputs = tuple(p for p in tok.param_names if p not in params)
                    if len(inputs) != 1 or not params: continue
                    w.analogies += 1
                    for name in names:
                        status, binding = infer(tok.template, inputs, params,
                                                [({inputs[0]: e[name]}, y) for e,y in demos], self.lib,
                                                on_step=w.symbolic)
                        if status != "unique":
                            w.rejected_analogies += 1
                            continue
                        w.inferred_bindings += 1
                        if len(w.bindings) < 12:
                            w.bindings.append({"token":tid,"input":name,"parameters":binding})
                        expr = E("CALL", (tid, E("VAR",(name,)), *(binding[p] for p in params)))
                        w.charge()
                        vals = tuple(eval_math_expr(expr, e, self.lib, _max_depth=64,
                                                   _on_op=w.operation) for e in envs)
                        if any(isinstance(v, MathError) for v in vals): continue
                        if insert(Term(expr, vals, 2, 1)): return expr, w
                # Direct callable reuse supplies forward anchors.
                for tid in ids:
                    tok = self.lib.tokens[tid]
                    if self.domains.get(tid) != domain or self.blocked(tid, excluded) or len(tok.param_names) not in (1, 2): continue
                    if any(t == "callable" for _,t in tok.template.variables_typed()): continue
                    for args in product(leaves, repeat=len(tok.param_names)):
                        expr = E("CALL",(tid,*(a.expr for a in args)))
                        w.charge()
                        vals = tuple(eval_math_expr(expr,e,self.lib,_max_depth=64,
                                                   _on_op=w.operation) for e in envs)
                        if not any(isinstance(v,MathError) for v in vals):
                            if insert(Term(expr,vals,2,1)): return expr,w
            if self.analogy and self.lib and domain == "logic":
                from concept.tokens.recursive_library import run_expression
                for tid in ids:
                    tok = self.lib.tokens[tid]
                    if self.domains.get(tid) != domain or self.blocked(tid, excluded): continue
                    if len(tok.param_names) not in (1, 2, 3): continue
                    for args in product(leaves, repeat=len(tok.param_names)):
                        expr = E("CALL",(tid,*(a.expr for a in args)))
                        w.charge()
                        vals = []
                        for e in envs:
                            trace = []
                            vals.append(run_expression(expr,e,self.lib,"logic",trace=trace))
                            for kind, op in trace: w.operation("CALL" if kind == "CALL" else op)
                        vals = tuple(vals)
                        if insert(Term(expr,vals,2,1)): return expr,w
            if self.forward:
                for op in ops:
                    for i,a in enumerate(leaves):
                        for b in ([None] if op == "NOT" else leaves):
                            term = combine(op,a,b)
                            if term and insert(term): return term.expr,w
            # Cycle 32: Recursive forward composition of acquired capabilities over non-leaf bank terms!
            if self.recursive_compose and self.lib and ids:
                cur_anchors = anchors()[:12]
                non_leaf = [t for t in cur_anchors if t.depth > 0]
                if non_leaf:
                    unary_toks = [
                        tid for tid in ids
                        if self.domains.get(tid) == domain and not self.blocked(tid, excluded)
                        and len(self.lib.tokens[tid].param_names) == 1
                        and not any(t == "callable" for _, t in self.lib.tokens[tid].template.variables_typed())
                    ][:8]
                    for tid in unary_toks:
                        for arg_t in non_leaf:
                            expr = E("CALL", (tid, arg_t.expr))
                            w.charge()
                            if domain == "number":
                                vals = tuple(eval_math_expr(expr, e, self.lib, _max_depth=64, _on_op=w.operation) for e in envs)
                                if any(isinstance(v, MathError) for v in vals):
                                    continue
                            else:
                                from concept.tokens.recursive_library import run_expression
                                vals_l = []
                                for e in envs:
                                    tr = []
                                    vals_l.append(run_expression(expr, e, self.lib, "logic", trace=tr))
                                    for kind, opname in tr:
                                        w.operation("CALL" if kind == "CALL" else opname)
                                vals = tuple(vals_l)
                            if insert(Term(expr, vals, 1 + arg_t.cost, 1 + arg_t.depth)):
                                w.event(kind="recursive_forward_compose", token=tid, arg_depth=arg_t.depth)
                                return expr, w
                    # Binary acquired capabilities taking at least one non-leaf anchor (bounded!)
                    bin_toks = [
                        tid for tid in ids
                        if self.domains.get(tid) == domain and not self.blocked(tid, excluded)
                        and len(self.lib.tokens[tid].param_names) == 2
                        and not any(t == "callable" for _, t in self.lib.tokens[tid].template.variables_typed())
                    ][:4]
                    arg_pool = cur_anchors[:6]
                    for tid in bin_toks:
                        for a_t in arg_pool:
                            for b_t in arg_pool:
                                if a_t.depth == 0 and b_t.depth == 0:
                                    continue
                                expr = E("CALL", (tid, a_t.expr, b_t.expr))
                                w.charge()
                                if domain == "number":
                                    vals = tuple(eval_math_expr(expr, e, self.lib, _max_depth=64, _on_op=w.operation) for e in envs)
                                    if any(isinstance(v, MathError) for v in vals):
                                        continue
                                else:
                                    from concept.tokens.recursive_library import run_expression
                                    vals_l = []
                                    for e in envs:
                                        tr = []
                                        vals_l.append(run_expression(expr, e, self.lib, "logic", trace=tr))
                                        for kind, opname in tr:
                                            w.operation("CALL" if kind == "CALL" else opname)
                                    vals = tuple(vals_l)
                                if insert(Term(expr, vals, 1 + a_t.cost + b_t.cost, 1 + max(a_t.depth, b_t.depth))):
                                    w.event(kind="recursive_forward_compose_bin", token=tid)
                                    return expr, w
            term = descend(target,self.max_depth)
            return (term.expr if term else None), w
        except Exhausted:
            w.event(kind="unresolved", reason="budget")
            return None,w


class ConsolidatingLearner:
    """Promote independently verified, distinct programs into the shared token graph."""
    def __init__(self, graph=None, *, incremental=False, lazy_index=False):
        self.incremental = incremental
        self.lazy_index = lazy_index
        self._index_dirty = bool(lazy_index)
        self.graph = graph or RecursiveLibrary()
        from concept.quantitative.behavior_index import BehaviorIndex
        self.index = None if lazy_index else BehaviorIndex(self.graph.lib)
        self.index_seconds = 0.0 if lazy_index else self.index.build_seconds
        self.events = []
        self.costs = {"validation_primitive_ops": 0, "validation_calls": 0}
        self.seconds = {"search": 0., "validation": 0., "promotion": 0., "consolidation": 0.}

        self.implementations = {}
        self.org_store = None
        self.rel_store = None
        self.dep_ledger = None
        self.rebuild_implementations(incremental=incremental)

    def ensure_index(self):
        """Materialize `BehaviorIndex` lazily when dirty (safe zero-change default when `lazy_index=False`)."""
        if self._index_dirty or self.index is None:
            self.refresh()
        return self.index

    @staticmethod
    def _canonical_dag_key(body, names, domain):
        # Cycle 39: O(|body|) canonical signature — NEVER expands O(2^depth) trees!
        def _canon_rename(n):
            if isinstance(n, P) and n.name in names:
                return P("arg" + str(names.index(n.name)), n.param_type)
            if isinstance(n, E):
                return E(n.op, tuple(_canon_rename(a) for a in n.args))
            if type(n) is Fraction and n.denominator == 1:
                return int(n)
            return n
        return (domain, len(names), "canonical_dag", _canon_rename(body))

    def implementation_key(self, body, names, domain):
        expanded = self.graph.expand(body)
        def total(n):
            return not isinstance(n,E) or (n.op in ("ADD","SUB","MUL") and all(total(a) for a in n.args))
        if domain == "number" and total(expanded):
            n = len(names)
            scope = {name:Linear(Fraction(0),tuple(Fraction(i == j) for j in range(n)))
                     for i,name in enumerate(names)}
            try:
                form = linear_form(expanded,scope,n,self.graph.lib)
                return (domain,n,"linear",form.constant,form.coefficients)
            except (ValueError,KeyError,TypeError,ZeroDivisionError):
                pass
        def rename(n):
            if isinstance(n,P) and n.name in names:
                return P("arg"+str(names.index(n.name)),n.param_type)
            if isinstance(n,E): return E(n.op,tuple(rename(a) for a in n.args))
            return n
        return (domain,len(names),"structure",rename(expanded))

    def _restore_verified_original_aliases(self, *, incremental=False):
        """Restore deduplication aliases for verified rewritten tokens using persisted promotion events.

        Never infers ownership from provenance strings and never overwrites an existing direct key.
        """
        if not self.events:
            return 0
        added = 0
        for ev in self.events:
            if not isinstance(ev, dict) or ev.get("kind") != "promoted":
                continue
            sid = ev.get("source")
            tid = ev.get("token")
            if sid not in self.graph.sources or tid not in self.graph.lib.tokens:
                continue
            src = self.graph.sources[sid]
            tok = self.graph.lib.tokens[tid]
            if self.graph.domains.get(tid) != src.domain:
                continue
            if any(t not in ("number", "bool") for _, t in tok.template.variables_typed()):
                continue
            if src.original == tok.template:
                continue
            try:
                orig_vars = {n for n, t in src.original.variables_typed() if t in ("number", "bool")}
                if not orig_vars.issubset(set(tok.param_names)):
                    continue
                if self.graph.expand(src.original) != self.graph.expand(tok.template):
                    continue
                if incremental:
                    key = self._canonical_dag_key(src.original, tok.param_names, src.domain)
                else:
                    key = self.implementation_key(src.original, tok.param_names, src.domain)
                if key not in self.implementations:
                    self.implementations[key] = tid
                    added += 1
            except (ValueError, KeyError, TypeError):
                continue
        return added

    def rebuild_implementations(self, *, incremental=False):
        self.implementations = {}
        for tid,tok in self.graph.lib.tokens.items():
            if any(t not in ("number","bool") for _,t in tok.template.variables_typed()): continue
            try:
                if incremental:
                    key = self._canonical_dag_key(tok.template,tok.param_names,self.graph.domains[tid])
                else:
                    key = self.implementation_key(tok.template,tok.param_names,self.graph.domains[tid])
                self.implementations.setdefault(key,tid)
            except (ValueError,KeyError,TypeError):
                continue
        self._restore_verified_original_aliases(incremental=incremental)

    def serialize(self):
        """Persist complete learner state using the lossless Cycle 31.1 canonical DAG format (schema v32)."""
        from concept.tokens.canonical_dag import pack_recursive_library
        metadata = {
            "events": self.events,
            "seconds": self.seconds,
            "costs": self.costs,
            "index_seconds": self.index_seconds,
        }
        if self.org_store is not None:
            metadata["org_store"] = self.org_store.to_dict()
        if self.rel_store is not None:
            metadata["rel_store"] = self.rel_store.to_dict()
        if self.dep_ledger is not None:
            metadata["dep_ledger"] = self.dep_ledger.to_dict()
        package = pack_recursive_library(
            self.graph,
            share_evidence=True,
            incremental_history=True,
            learner_metadata=metadata,
        )
        if self.incremental:
            package.payload["incremental"] = True
        return package.to_json()

    @classmethod
    def restore(cls, text, *, incremental=None, eval_max_depth=64):
        """Restore schema v32 canonical DAG packages OR explicitly migrate legacy Cycle 30 packages."""
        import json
        from concept.tokens.canonical_dag import SCHEMA_VERSION, unpack_recursive_library
        raw = json.loads(text)
        if incremental is None:
            incremental = raw.get("incremental", False)
        if raw.get("v") == SCHEMA_VERSION:
            graph, metadata = unpack_recursive_library(
                raw, return_metadata=True, incremental=incremental, eval_max_depth=eval_max_depth
            )
            # Re-intern runtime AST nodes so restored graph shares Python objects too!
            for sid, s in graph.sources.items():
                s.body = graph.intern(s.body)
                s.original = graph.intern(s.original)
            for tid, tok in graph.lib.tokens.items():
                tok.template = graph.intern(tok.template)
            learner = cls(graph, incremental=incremental)
            if any(tid.startswith("tok:rel:") for tid in graph.lib.tokens) and not (
                metadata and metadata.get("dep_ledger")
            ):
                raise ValueError("missing_relational_ledger")
            if metadata is not None:
                learner.events = metadata["events"]
                learner.seconds = metadata["seconds"]
                learner.costs = metadata["costs"]
                learner.index_seconds = metadata["index_seconds"]
                if "org_store" in metadata and metadata["org_store"] is not None:
                    from concept.tokens.requirements import OrgStrategyStore
                    learner.org_store = OrgStrategyStore.from_dict(metadata["org_store"])
                if "rel_store" in metadata and metadata["rel_store"] is not None:
                    from concept.tokens.relations import RelationalPropertyStore
                    learner.rel_store = RelationalPropertyStore.from_dict(metadata["rel_store"])
                if "dep_ledger" in metadata and metadata["dep_ledger"] is not None:
                    from concept.tokens.relations import DependencyLedger
                    learner.dep_ledger = DependencyLedger.from_dict(metadata["dep_ledger"])
                    ledger = learner.dep_ledger
                    for tid, token in graph.lib.tokens.items():
                        if graph.domains[tid] != "relation" or not tid.startswith("tok:rel:"):
                            continue
                        if tid not in ledger.items:
                            raise ValueError("missing_relational_authority")
                        scope = ledger.scopes.get(tid, "")
                        role, = token.param_names
                        identity = (token.template.pretty(), role)
                        if scope:
                            identity += (scope,)
                        if tid != "tok:rel:" + digest(identity):
                            raise ValueError("inconsistent_relational_identity")
                        support = ledger.execution_edges.get(tid, set())
                        if set(token.dependencies) != support:
                            # Legacy snapshots may have lost inlined support on a prior restart.
                            if token.dependencies or not support or not any(
                                j == support for j in ledger.justifications.get(tid, ())
                            ):
                                raise ValueError("inconsistent_relational_support")
                            token.dependencies = tuple(sorted(support))
                    if graph.lib.validate_integrity():
                        raise ValueError("invalid_restored_dependencies")
                    ledger.attach_library(learner.graph.lib)
                    ledger.revalidate()
                    # Cycle 71: automatically re-verify any retained proof certificates on ordinary restore!
                    if ledger.proof_certs:
                        from concept.tokens.relations import ProofStep, verify_proof
                        ledger.verify_proof_certs(verify_proof, ProofStep)
                # Migrate any legacy Cycle 60 rel_store properties into shared graph.lib as domain="relation"
                if learner.rel_store is not None:
                    from concept.tokens.relations import sync_rel_store_to_lib
                    sync_rel_store_to_lib(learner.rel_store, learner.graph)
                learner._restore_verified_original_aliases(incremental=incremental)
            return learner
        if "active" in raw and "archive" in raw:
            # Explicit legacy Cycle 30 migration path
            from concept.tokens.canonical_storage import join
            graph = RecursiveLibrary.restore(json.dumps(join(raw["active"], raw["archive"])))
            for sid, s in graph.sources.items():
                s.body = graph.intern(s.body)
                s.original = graph.intern(s.original)
            for tid, tok in graph.lib.tokens.items():
                tok.template = graph.intern(tok.template)
            learner = cls(graph, incremental=incremental)
            metadata = raw["learner"]
            learner.events = metadata["events"]
            learner.seconds = metadata["seconds"]
            learner.costs = metadata["costs"]
            learner.index_seconds = metadata["index_seconds"]
            return learner
        raise ValueError(f"unsupported_learner_format:{sorted(raw.keys())}")

    def solve(self, demos, names, domain="number", excluded=frozenset(), recent_reserve=0,
              recursive_compose=False, backward_acquired=False):
        t = time.perf_counter()
        idx = self.ensure_index() if domain == "number" else self.index
        out = Constructor(
            self.graph.lib, self.graph.domains, index=idx,
            recent_reserve=recent_reserve,
            acquisition_order=getattr(self.graph, "acquisition_order", None),
            recursive_compose=recursive_compose,
            backward_acquired=backward_acquired,
        ).solve(demos, names, domain, excluded=excluded)
        self.seconds["search"] += time.perf_counter()-t
        return out

    def resolve(self, requirement):
        """Unified requirement-driven entry point over shared `graph.lib` and `dep_ledger`."""
        from concept.tokens.relations import resolve_requirement
        return resolve_requirement(self, requirement)

    def promote(self, identity, expr, names, held, domain="number", *,
                incremental=None, eval_max_depth=64, memoize=False, auto_abstract=False):
        if incremental is None:
            incremental = self.incremental
        if len(set(names)) != len(names):
            raise ValueError("duplicate_parameters")
        t = time.perf_counter()
        def charge(op, depth):
            self.costs["validation_calls" if op == "CALL" else "validation_primitive_ops"] += 1
        if not held or identity in self.graph.sources: return None
        memo = {} if memoize else None
        if domain == "number":
            valid = all(eval_math_expr(expr,e,self.graph.lib,_max_depth=eval_max_depth,_on_op=charge,_memo=memo) == y for e,y in held)
            body = scope_math(expr)
        else:
            from concept.tokens.recursive_library import run_expression
            def logical_scope(n):
                if isinstance(n, E) and n.op == "VAR": return P(n.args[0], "bool")
                if isinstance(n, E) and n.op == "BOOL": return n.args[0]
                if isinstance(n, E): return E(n.op, tuple(logical_scope(a) for a in n.args))
                return n
            body = logical_scope(expr)
            valid = all(run_expression(body,e,self.graph.lib,domain,on_op=charge) == y for e,y in held)
        self.seconds["validation"] += time.perf_counter()-t
        if not valid: return None
        t = time.perf_counter()
        self.graph.validate_tree(body,domain,set(names))
        if incremental != self.incremental:
            self.rebuild_implementations(incremental=incremental)
            self.incremental = incremental
        if incremental:
            signature = self._canonical_dag_key(body, tuple(names), domain)
        else:
            signature = self.implementation_key(body,tuple(names),domain)
        existing = self.implementations.get(signature)
        if existing:
            ex_tok = self.graph.lib.tokens.get(existing)
            if ex_tok is not None and ex_tok.epistemic_status in ("contradicted", "refuted", "invalidated"):
                self.events.append({"kind":"blocked_untrusted","source":identity,"token":existing,"status":ex_tok.epistemic_status})
                self.seconds["promotion"] += time.perf_counter()-t
                return None
            args = tuple(P(n,"number" if domain == "number" else "bool") for n in names)
            self.graph.add_source(identity,E("CALL",(existing,*args)),domain,
                                  "verified_reuse:"+identity,held,on_op=charge,
                                  skip_expand_check=incremental,eval_max_depth=eval_max_depth,memo=memo)
            self.events.append({"kind":"reused","source":identity,"token":existing})
            self.seconds["promotion"] += time.perf_counter()-t
            return None
        if incremental:
            ident = "tok:learn:" + digest(signature)
        else:
            expanded = self.graph.expand(body)
            ident = "tok:learn:" + digest((tuple(names), expanded, domain))
        if ident in self.graph.lib.tokens:
            self.seconds["promotion"] += time.perf_counter()-t
            return None
        body = self.graph.intern(body)
        self.graph.validate_tree(body,domain,set(names))
        val_memo = {} if memoize else None
        status = validate_and_register_token(self.graph.lib,ident,body,names,held,
                                            provenance="verified_reasoning:"+identity,strict=True,on_op=charge,
                                            max_depth=eval_max_depth,memo=val_memo) if domain == "number" else None
        if domain == "logic":
            from concept.tokens.cognitive_token_lib import CognitiveToken
            from concept.tokens.recursive_library import references
            self.graph.lib.register(CognitiveToken(ident,body,tuple(names),"verified_reasoning:"+identity,
                dependencies=references(body),epistemic_status="validated",validation_count=len(held)))
            status = "promoted_validated"
        if status != "promoted_validated": return None
        self.graph.domains[ident] = domain
        self.graph.record_acquisition(ident)
        if self.dep_ledger is not None:
            from concept.tokens.recursive_library import references
            self.dep_ledger.register(ident, "valid")
            for dep in references(body):
                self.dep_ledger.record_execution_dep(ident, dep)
        self.graph.add_source(identity,body,domain,"verified_reasoning:"+identity,held,on_op=charge,
                              skip_expand_check=incremental,eval_max_depth=eval_max_depth,memo=memo)
        self.implementations[signature] = ident
        if self.lazy_index:
            self._index_dirty = True
        else:
            self.refresh()
        if auto_abstract and domain == "number":
            from concept.tokens.higher_order import discover_recursive_abstractions
            new_ho = discover_recursive_abstractions(self.graph, min_support=2)
            for item in new_ho:
                if item.get("status") == "promoted_validated":
                    self.events.append({"kind": "auto_abstracted", "token": item["token"], "template": item["template"]})
        self.events.append({"kind":"promoted","source":identity,"token":ident,"validation":encode(held)})
        self.seconds["promotion"] += time.perf_counter()-t
        return ident

    def refresh(self):
        from concept.quantitative.behavior_index import BehaviorIndex
        self.index = BehaviorIndex(self.graph.lib)
        self.index_seconds += self.index.build_seconds
        self._index_dirty = False

    def consolidate(self):
        t = time.perf_counter()
        result = self.graph.factor(max_new=1)
        if result["promoted"]:
            self.refresh()
            self.rebuild_implementations(incremental=self.incremental)
        self.seconds["consolidation"] += time.perf_counter()-t
        return result
