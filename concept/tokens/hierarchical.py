"""Hierarchical intelligence acquisition, goal-conditioned selective activation & contextual relevance.

Cycle 54 — Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.

Design principles:
  - Separates Relationships (`HierarchicalStructureStore`), Applications (activation working sets),
    and Evidence (episode-ID deduplicated `ContextualRelevanceStore`).
  - Domain-general: operates over `ExprNode` trees (arithmetic, logic, etc.) using structural
    features, variable-dependence descriptors, inverted indexes, and bounded relational expansion.
  - Honest epistemic boundaries: learned relevance is a statistical ordering prior, NEVER proof of
    validity; all selected compositions still undergo independent held-out verification.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
import json
from typing import Any, Callable, Iterable

from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.recursive_library import canonical, encode, decode, scope_math


def _expr_key(expr: E) -> str:
    return expr.pretty()


def structural_shape_key(expr: E, *, domain: str = "number") -> str:
    """Alpha-normalized structural shape key preserving repeated vars, arity, constants & noncommutativity.

    `scope_math()` converts raw `ExprNode('VAR', ('s',))` to typed `ParamVar('s', 'number')` so
    `canonical()` maps `s^3` and `a^3` to the exact same key `MUL(p0, MUL(p0, p0))` while keeping
    `MUL(s, s)` distinct from `MUL(s, a)` and `SUB(s, a)` distinct from `SUB(a, s)`.
    """
    if domain == "number":
        scoped = scope_math(expr)
    else:
        from concept.tokens.anti_unify import ParamVar as P
        def _scope_logic(n: Any) -> Any:
            if isinstance(n, E) and n.op == "VAR" and n.args:
                return P(str(n.args[0]), "bool")
            if isinstance(n, E) and n.op == "BOOL" and n.args:
                return n.args[0]
            if isinstance(n, E):
                return E(n.op, tuple(_scope_logic(a) for a in n.args))
            return n
        scoped = _scope_logic(expr)
    can = canonical(scoped)[0]
    return can.pretty() if isinstance(can, E) else repr(can)


def _expr_vars(expr: Any) -> frozenset[str]:
    if isinstance(expr, E):
        if expr.op == "VAR" and expr.args:
            return frozenset((str(expr.args[0]),))
        out: set[str] = set()
        for a in expr.args:
            out.update(_expr_vars(a))
        return frozenset(out)
    return frozenset()


def _expr_ops(expr: Any) -> frozenset[str]:
    if isinstance(expr, E):
        if expr.op in ("VAR", "CONST", "BOOL"):
            return frozenset()
        out: set[str] = {expr.op}
        for a in expr.args:
            out.update(_expr_ops(a))
        return frozenset(out)
    return frozenset()


def _expr_depth(expr: Any) -> int:
    if isinstance(expr, E) and expr.op not in ("VAR", "CONST", "BOOL") and expr.args:
        return 1 + max(_expr_depth(a) for a in expr.args)
    return 0


def _expr_nodes(expr: Any) -> int:
    if isinstance(expr, E) and expr.op not in ("VAR", "CONST", "BOOL"):
        return 1 + sum(_expr_nodes(a) for a in expr.args)
    return 1


def _proper_nonleaf_subtrees(expr: E, domain_ops: frozenset[str]) -> list[E]:
    """Yield unique proper non-leaf subexpressions in post-order (children before parents)."""
    found: list[E] = []
    seen: set[str] = set()

    def _walk(node: Any, is_root: bool) -> None:
        if not isinstance(node, E) or node.op not in domain_ops:
            return
        for a in node.args:
            _walk(a, False)
        if not is_root:
            k = _expr_key(node)
            if k not in seen:
                seen.add(k)
                found.append(node)

    _walk(expr, True)
    return found


def infer_observable_context(
    demos: list[tuple[dict[str, Any], Any]],
    var_names: tuple[str, ...],
    *,
    domain: str = "number",
) -> dict[str, Any]:
    """Infer cheap, strictly observable problem descriptors (ZERO target/oracle leakage!).

    Detects:
      - `active_vars`: variables whose value variation correlates with distinct outputs
        (exact check when pairs share all other variables; otherwise conservative 'all').
      - `degree_bucket`: `"const" | "linear" | "nonlinear" | "rational_hint" | "logic"`
      - `has_nonint`: True if any observed output is a non-integer `Fraction`
      - `has_negative`: True if any observed output is negative
    """
    if not demos:
        return {
            "domain": domain,
            "active_vars": tuple(sorted(var_names)),
            "degree_bucket": "unknown",
            "has_nonint": False,
            "has_negative": False,
        }
    ys = [y for _, y in demos]
    if domain == "logic":
        return {
            "domain": "logic",
            "active_vars": tuple(sorted(var_names)),
            "degree_bucket": "logic",
            "has_nonint": False,
            "has_negative": False,
        }
    has_nonint = any(isinstance(y, Fraction) and y.denominator != 1 for y in ys)
    has_neg = any(isinstance(y, (int, Fraction)) and y < 0 for y in ys)
    # Check exact single-variable sensitivity where observations share all other coords
    insensitive: set[str] = set()
    for vn in var_names:
        groups: dict[tuple[Any, ...], list[tuple[Any, Any]]] = defaultdict(list)
        for env, y in demos:
            other = tuple((k, env[k]) for k in sorted(var_names) if k != vn)
            groups[other].append((env[vn], y))
        saw_pair = False
        changed = False
        for g in groups.values():
            if len(g) >= 2:
                vals_x = {gx for gx, _ in g}
                if len(vals_x) >= 2:
                    saw_pair = True
                    if len({gy for _, gy in g}) >= 2:
                        changed = True
                        break
        if saw_pair and not changed:
            insensitive.add(vn)
    active = tuple(sorted(v for v in var_names if v not in insensitive)) or tuple(sorted(var_names))
    unique_y = len(set(ys))
    if unique_y <= 1:
        deg_bucket = "const"
    elif has_nonint:
        deg_bucket = "rational_hint"
    elif len(demos) >= 3 and len(active) == 1:
        vn = active[0]
        pts = sorted({(e[vn], y) for e, y in demos})
        if len(pts) >= 3:
            s0 = (pts[1][1] - pts[0][1]) / (pts[1][0] - pts[0][0])
            s1 = (pts[2][1] - pts[1][1]) / (pts[2][0] - pts[1][0])
            deg_bucket = "linear" if s0 == s1 else "nonlinear"
        else:
            deg_bucket = "linear"
    else:
        # Cheap magnitude growth heuristic (observable only!)
        max_in = max((max((abs(e[v]) for v in active), default=1) for e, _ in demos), default=1)
        max_out = max((abs(y) for y in ys if isinstance(y, (int, Fraction))), default=0)
        if max_in > 0 and max_out > (max_in ** 2) * 3:
            deg_bucket = "high_degree"
        elif max_in > 0 and max_out > max_in * 4:
            deg_bucket = "nonlinear"
        else:
            deg_bucket = "low_degree"
    return {
        "domain": domain,
        "active_vars": active,
        "degree_bucket": deg_bucket,
        "has_nonint": has_nonint,
        "has_negative": has_neg,
    }


def context_key(ctx: dict[str, Any]) -> str:
    """Coarse, transferable context signature (no task IDs, no hidden labels)."""
    av = ",".join(ctx.get("active_vars", ()))
    return f"{ctx.get('domain', 'number')}|{av}|{ctx.get('degree_bucket', 'unknown')}"


@dataclass
class StructureRecord:
    """Canonical record of an acquired intermediate or composite structure."""
    key: str
    expr: E
    domain: str
    op_root: str
    ops: frozenset[str]
    vars: frozenset[str]
    depth: int
    node_count: int
    support_count: int = 1
    children: list[str] = field(default_factory=list)
    parents: list[str] = field(default_factory=list)
    source_episodes: list[str] = field(default_factory=list)
    is_intermediate: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "expr": encode(self.expr),
            "domain": self.domain,
            "op_root": self.op_root,
            "ops": sorted(self.ops),
            "vars": sorted(self.vars),
            "depth": self.depth,
            "node_count": self.node_count,
            "support_count": self.support_count,
            "children": list(self.children),
            "parents": list(self.parents),
            "source_episodes": list(self.source_episodes),
            "is_intermediate": self.is_intermediate,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StructureRecord":
        return cls(
            key=data["key"],
            expr=decode(data["expr"]),
            domain=data["domain"],
            op_root=data["op_root"],
            ops=frozenset(data["ops"]),
            vars=frozenset(data["vars"]),
            depth=data["depth"],
            node_count=data["node_count"],
            support_count=data["support_count"],
            children=list(data.get("children", ())),
            parents=list(data.get("parents", ())),
            source_episodes=list(data.get("source_episodes", ())),
            is_intermediate=data.get("is_intermediate", True),
        )


DEFAULT_NUM_OPS = frozenset(("ADD", "SUB", "MUL", "DIV"))
DEFAULT_LOGIC_OPS = frozenset(("AND", "OR", "NOT"))


class HierarchicalStructureStore:
    """Indexed DAG of verified acquired structures and their reusable intermediate dependencies.

    Maintains inverted indexes by `(domain, var_signature)`, `(domain, op_root)`, and
    `(domain, depth_bucket)` so goal-conditioned activation scales WITHOUT scanning all `N` entries!
    """

    def __init__(self) -> None:
        self.records: dict[str, StructureRecord] = {}
        self.by_domain_vars: dict[tuple[str, frozenset[str]], list[str]] = defaultdict(list)
        self.by_domain_op: dict[tuple[str, str], list[str]] = defaultdict(list)
        self.by_domain_var_op: dict[tuple[str, frozenset[str], str], list[str]] = defaultdict(list)
        self.by_domain_sig: dict[tuple[str, frozenset[str], str, int], list[str]] = defaultdict(list)
        self.seen_episodes: set[str] = set()
        self.version: int = 0
        self.dedup_merges: int = 0

    def add_structure(
        self,
        expr: E,
        *,
        domain: str = "number",
        episode_id: str | None = None,
        is_intermediate: bool = True,
        domain_ops: frozenset[str] | None = None,
    ) -> StructureRecord:
        """Insert or reinforce a canonical structure and link its direct non-leaf child edges."""
        ops_allowed = domain_ops if domain_ops is not None else (DEFAULT_NUM_OPS if domain == "number" else DEFAULT_LOGIC_OPS)
        k = _expr_key(expr)
        existing = self.records.get(k)
        if existing is not None:
            self.dedup_merges += 1
            if episode_id is None or episode_id not in existing.source_episodes:
                existing.support_count += 1
                if episode_id is not None:
                    existing.source_episodes.append(episode_id)
            if not is_intermediate:
                existing.is_intermediate = False
            return existing

        vset = _expr_vars(expr)
        oset = _expr_ops(expr)
        depth = _expr_depth(expr)
        ncount = _expr_nodes(expr)
        op_root = expr.op
        rec = StructureRecord(
            key=k, expr=expr, domain=domain, op_root=op_root,
            ops=oset, vars=vset, depth=depth, node_count=ncount,
            support_count=1,
            source_episodes=[episode_id] if episode_id is not None else [],
            is_intermediate=is_intermediate,
        )
        # Link direct non-leaf children already present in store (or recursively add intermediates)
        for child in expr.args:
            if isinstance(child, E) and child.op in ops_allowed:
                ck = _expr_key(child)
                if ck in self.records:
                    if ck not in rec.children:
                        rec.children.append(ck)
                    if k not in self.records[ck].parents:
                        self.records[ck].parents.append(k)
        self.records[k] = rec
        self.by_domain_vars[(domain, vset)].append(k)
        self.by_domain_op[(domain, op_root)].append(k)
        self.by_domain_var_op[(domain, vset, op_root)].append(k)
        self.by_domain_sig[(domain, vset, op_root, depth)].append(k)
        self.version += 1
        return rec

    def extract_verified_intermediates(
        self,
        root_expr: E,
        *,
        domain: str = "number",
        episode_id: str | None = None,
        domain_ops: frozenset[str] | None = None,
    ) -> list[StructureRecord]:
        """Extract all unique proper non-leaf dependencies from an independently verified expression."""
        if episode_id is not None:
            ek = f"{domain}|{episode_id}|{_expr_key(root_expr)}"
            if ek in self.seen_episodes:
                return []
            self.seen_episodes.add(ek)
        ops_allowed = domain_ops if domain_ops is not None else (DEFAULT_NUM_OPS if domain == "number" else DEFAULT_LOGIC_OPS)
        subs = _proper_nonleaf_subtrees(root_expr, ops_allowed)
        added: list[StructureRecord] = []
        for sub in subs:
            added.append(self.add_structure(sub, domain=domain, episode_id=episode_id, is_intermediate=True, domain_ops=ops_allowed))
        return added

    def size(self) -> int:
        return len(self.records)

    def intermediates(self, domain: str = "number") -> list[StructureRecord]:
        return [r for r in self.records.values() if r.domain == domain and r.is_intermediate]

    def to_dict(self) -> dict[str, Any]:
        return {
            "records": [r.to_dict() for r in sorted(self.records.values(), key=lambda x: x.key)],
            "seen_episodes": sorted(self.seen_episodes),
            "version": self.version,
            "dedup_merges": self.dedup_merges,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "HierarchicalStructureStore":
        store = cls()
        for item in data.get("records", ()):
            rec = StructureRecord.from_dict(item)
            store.records[rec.key] = rec
            store.by_domain_vars[(rec.domain, rec.vars)].append(rec.key)
            store.by_domain_op[(rec.domain, rec.op_root)].append(rec.key)
            store.by_domain_var_op[(rec.domain, rec.vars, rec.op_root)].append(rec.key)
            store.by_domain_sig[(rec.domain, rec.vars, rec.op_root, rec.depth)].append(rec.key)
        store.seen_episodes = set(data.get("seen_episodes", ()))
        store.version = data.get("version", 0)
        store.dedup_merges = data.get("dedup_merges", 0)
        return store


class ContextualRelevanceStore:
    """Learns `Relevance(context_key, structure_key) -> expected usefulness` strictly from verified outcomes.

    Episode-ID deduplicated so duplicate processing cannot inflate relevance scores.
    """

    def __init__(self) -> None:
        # context_key -> structure_key -> [verified_wins, attempts, net_ops_saved]
        self.stats: dict[str, dict[str, list[int]]] = defaultdict(dict)
        # Also aggregate structure-level prior across contexts for zero-shot transfer
        self.global_stats: dict[str, list[int]] = {}
        # Cycle 55: alpha-normalized shape-level transfer (e.g. s^3 -> a^3!)
        self.shape_stats: dict[str, list[int]] = {}
        self.seen_events: set[str] = set()
        self.dedup_events: int = 0

    def record_outcome(
        self,
        ctx_key: str,
        struct_key: str,
        *,
        contributed: bool,
        ops_saved: int = 0,
        episode_id: str | None = None,
        shape_key: str | None = None,
    ) -> bool:
        """Record a verified outcome; returns False if deduplicated."""
        if episode_id is not None:
            ek = f"{episode_id}|{ctx_key}|{struct_key}"
            if ek in self.seen_events:
                self.dedup_events += 1
                return False
            self.seen_events.add(ek)
        row = self.stats[ctx_key].setdefault(struct_key, [0, 0, 0])
        row[1] += 1
        if contributed:
            row[0] += 1
        row[2] += ops_saved
        grow = self.global_stats.setdefault(struct_key, [0, 0, 0])
        grow[1] += 1
        if contributed:
            grow[0] += 1
        grow[2] += ops_saved
        if shape_key is not None:
            srow = self.shape_stats.setdefault(shape_key, [0, 0, 0])
            srow[1] += 1
            if contributed:
                srow[0] += 1
            srow[2] += ops_saved
        return True

    def score(self, ctx_key: str, struct_key: str, *, shape_key: str | None = None) -> float:
        """Laplace-smoothed relevance estimate combining contextual, global & alpha-normalized shape evidence."""
        c_row = self.stats.get(ctx_key, {}).get(struct_key)
        g_row = self.global_stats.get(struct_key)
        s_row = self.shape_stats.get(shape_key) if shape_key is not None else None
        if c_row:
            c_score = (c_row[0] + 1.0) / (c_row[1] + 2.0)
            g_score = (g_row[0] + 1.0) / (g_row[1] + 2.0) if g_row else 0.5
            return 0.7 * c_score + 0.3 * g_score
        if g_row:
            return (g_row[0] + 1.0) / (g_row[1] + 2.0)
        if s_row:
            return (s_row[0] + 1.0) / (s_row[1] + 2.0)
        return 0.5

    def to_dict(self) -> dict[str, Any]:
        return {
            "stats": {ck: dict(sv) for ck, sv in sorted(self.stats.items())},
            "global_stats": dict(self.global_stats),
            "shape_stats": dict(self.shape_stats),
            "seen_events": sorted(self.seen_events),
            "dedup_events": self.dedup_events,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ContextualRelevanceStore":
        store = cls()
        for ck, sv in data.get("stats", {}).items():
            store.stats[ck] = {sk: list(vals) for sk, vals in sv.items()}
        store.global_stats = {sk: list(vals) for sk, vals in data.get("global_stats", {}).items()}
        store.shape_stats = {sk: list(vals) for sk, vals in data.get("shape_stats", {}).items()}
        store.seen_events = set(data.get("seen_events", ()))
        store.dedup_events = data.get("dedup_events", 0)
        return store


@dataclass
class ActivationResult:
    selected: list[E]
    selected_keys: list[str]
    candidates_scanned: int
    total_library: int
    relational_added: int
    context_key: str
    mode: str


class GoalConditionedActivator:
    """Constructs a bounded goal-relevant working set from `HierarchicalStructureStore`.

    Uses inverted indexes first (sublinear in `N`), then ranks via fixed structural priors
    or acquired contextual relevance, and optionally expands 1-hop relational dependencies.
    """

    def __init__(
        self,
        store: HierarchicalStructureStore,
        relevance: ContextualRelevanceStore | None = None,
    ) -> None:
        self.store = store
        self.relevance = relevance

    def activate(
        self,
        demos: list[tuple[dict[str, Any], Any]],
        var_names: tuple[str, ...],
        *,
        domain: str = "number",
        limit: int = 8,
        mode: str = "contextual",  # "fixed" | "contextual" | "contextual_relational" | "indexed_exact"
        prefer_ops: tuple[str, ...] = (),
        prefer_depth: int | None = None,
        scan_cap: int = 256,
    ) -> ActivationResult:
        ctx = infer_observable_context(demos, var_names, domain=domain)
        ck = context_key(ctx)
        active_vars = frozenset(ctx["active_vars"])
        total_n = self.store.size()

        # Stage 1: Relevance-first + sublinear inverted-index bucket lookup
        # (Consult already-learned contextual evidence BEFORE pulling arbitrary insertion-order distractors,
        #  and NEVER enumerate the full library when `N` grows to 10k-100k!)
        candidate_keys: list[str] = []
        seen_ck: set[str] = set()

        def _pull(bucket: Iterable[str]) -> None:
            for k in bucket:
                if k not in seen_ck and k in self.store.records:
                    rec = self.store.records[k]
                    if rec.domain != domain:
                        continue
                    seen_ck.add(k)
                    candidate_keys.append(k)
                    if len(candidate_keys) >= scan_cap:
                        return

        # 1a. Consult learned contextual relevance entries directly in O(|relevant_ctx|) (zero full-library scan!)
        if mode in ("contextual", "contextual_relational") and self.relevance is not None:
            ctx_map = self.relevance.stats.get(ck)
            if ctx_map:
                ctx_ranked = sorted(
                    ctx_map.keys(),
                    key=lambda k: (-self.relevance.score(ck, k), k),
                )
                _pull(ctx_ranked)

        # 1b. Exact `(domain, vars, op, depth)` signature or var+op inverted buckets
        if len(candidate_keys) < scan_cap:
            if mode == "indexed_exact" and prefer_ops and prefer_depth is not None:
                for op in prefer_ops:
                    _pull(self.store.by_domain_sig.get((domain, active_vars, op, prefer_depth), []))
                    if len(candidate_keys) >= scan_cap:
                        break
            elif prefer_ops:
                for op in prefer_ops:
                    _pull(self.store.by_domain_var_op.get((domain, active_vars, op), []))
                    if len(candidate_keys) >= scan_cap:
                        break
        if len(candidate_keys) < scan_cap:
            _pull(self.store.by_domain_vars.get((domain, active_vars), []))
        # Also allow single-variable subset matches when multiple variables are active (e.g. s^2, a^3 for s-a^3!)
        if len(candidate_keys) < scan_cap and len(active_vars) > 1:
            for v in sorted(active_vars):
                _pull(self.store.by_domain_vars.get((domain, frozenset((v,))), []))
                if len(candidate_keys) >= scan_cap:
                    break

        scanned = len(candidate_keys)

        # Stage 2: Score surviving candidates (cheap metadata only — ZERO expression evaluation!)
        def _rank_key(k: str) -> tuple:
            rec = self.store.records[k]
            # Structural prior: reward intermediates matching active vars & concise depth
            var_match = 1 if rec.vars.issubset(active_vars) else 0
            div_bonus = 1 if (ctx["has_nonint"] and "DIV" in rec.ops) else 0
            mul_bonus = 1 if (ctx["degree_bucket"] in ("nonlinear", "high_degree") and "MUL" in rec.ops) else 0
            if mode in ("contextual", "contextual_relational") and self.relevance is not None:
                sk = structural_shape_key(rec.expr, domain=rec.domain)
                rel_s = self.relevance.score(ck, k, shape_key=sk)
                return (-var_match, -div_bonus, -mul_bonus, -round(rel_s, 4), -rec.support_count, rec.node_count, k)
            return (-var_match, -div_bonus, -mul_bonus, -rec.support_count, rec.node_count, k)

        ordered = sorted(candidate_keys, key=_rank_key)
        selected_keys: list[str] = []
        sel_set: set[str] = set()
        # Reserve up to `limit` primary seeds (leaving room for relational expansion if requested)
        primary_cap = max(1, limit - 2) if mode == "contextual_relational" and limit >= 4 else limit
        for k in ordered:
            rec = self.store.records[k]
            if not rec.is_intermediate:
                continue
            selected_keys.append(k)
            sel_set.add(k)
            if len(selected_keys) >= primary_cap:
                break

        # Stage 3: Optional bounded 1-hop relational activation (seed -> parents/children)
        relational_added = 0
        if mode == "contextual_relational" and len(selected_keys) < limit:
            frontier = list(selected_keys)
            for k in frontier:
                rec = self.store.records.get(k)
                if rec is None:
                    continue
                neighbors = rec.parents + rec.children
                for nk in neighbors:
                    if nk in sel_set:
                        continue
                    nrec = self.store.records.get(nk)
                    if nrec is None or not nrec.is_intermediate or nrec.domain != domain:
                        continue
                    if not nrec.vars.issubset(active_vars):
                        continue
                    selected_keys.append(nk)
                    sel_set.add(nk)
                    relational_added += 1
                    if len(selected_keys) >= limit:
                        break
                if len(selected_keys) >= limit:
                    break

        return ActivationResult(
            selected=[self.store.records[k].expr for k in selected_keys],
            selected_keys=selected_keys,
            candidates_scanned=scanned,
            total_library=total_n,
            relational_added=relational_added,
            context_key=ck,
            mode=mode,
        )
