"""Persistent requirement resolution, coordinate-safe behavioral postings, and passive organizational strategies.

Pure Python, zero Rust, zero PyTorch, zero Quark Core changes.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Callable

from concept.quantitative.engine import MathError, eval_math_expr
from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.constructive_reasoner import Term, Work, inverse
from concept.tokens.recursive_library import encode, decode


@dataclass
class Requirement:
    """Minimal inspectable cognitive object representing an unresolved reasoning requirement."""
    req_id: str
    wanted_values: tuple[Any, ...]
    domain: str
    arity: int
    input_coords: tuple[Any, ...]
    var_name: str
    excluded: frozenset[str] = frozenset()
    source_op: str | None = None
    anchor_expr: Any = None
    side: int = 0
    branch_context: str = "root"
    status: str = "derived"  # derived|pending|waiting|ready|satisfied|contradictory|exhausted
    failure_reason: str | None = None
    candidate_domain: list[str] = field(default_factory=list)
    intersection_trace: list[tuple[str, int]] = field(default_factory=list)
    attempted_bindings: set[str] = field(default_factory=set)
    revision: int = 0
    epistemic_basis: str = "finite_observation_match"

    def to_summary(self) -> dict[str, Any]:
        return {
            "req_id": self.req_id,
            "domain": self.domain,
            "arity": self.arity,
            "source_op": self.source_op,
            "anchor": self.anchor_expr.pretty() if isinstance(self.anchor_expr, E) else None,
            "side": self.side,
            "branch": self.branch_context,
            "status": self.status,
            "failure_reason": self.failure_reason,
            "intersection_trace": list(self.intersection_trace),
            "candidates": list(self.candidate_domain),
            "attempted": sorted(self.attempted_bindings),
            "epistemic_basis": self.epistemic_basis,
        }


class BehavioralPostingIndex:
    """Coordinate-aware, incrementally maintainable behavioral prefix index.

    Never confuses postings across mismatched demonstration input coordinates.
    Supports incremental `add_token()` without rebuilding the full library.
    """

    def __init__(self, coords: tuple[Any, ...] = (Fraction(-3), Fraction(-1), Fraction(1)), prefix_len: int = 3) -> None:
        self.coords = tuple(Fraction(c) if not isinstance(c, bool) else c for c in coords[:prefix_len])
        self.prefix_len = len(self.coords)
        self.postings: dict[tuple[str, int, tuple[Any, ...], tuple[Any, ...]], list[str]] = defaultdict(list)
        self.by_domain_arity: dict[tuple[str, int], list[str]] = defaultdict(list)
        self.indexed_tokens: set[str] = set()
        self.token_keys: dict[str, tuple[Any, ...]] = {}
        self.version: int = 0
        self.build_ops: int = 0
        self.build_calls: int = 0
        self.incremental_adds: int = 0
        self.invalidations: int = 0
        self.coord_mismatches: int = 0

    def applicability(self, input_coords: tuple[Any, ...], domain: str = "number", arity: int = 1) -> dict[str, Any]:
        """Explicitly report index applicability without conflating mismatch with a negative match."""
        if domain != "number" or arity != 1:
            return {"status": "unsupported_domain_or_arity", "compatible": False, "indexed_count": 0}
        norm_coords = tuple(
            Fraction(c) if isinstance(c, (int, Fraction)) and not isinstance(c, bool) else c
            for c in input_coords[:self.prefix_len]
        )
        cnt = len(self.by_domain_arity.get((domain, arity), ()))
        if norm_coords != self.coords:
            return {
                "status": "coordinate_mismatch",
                "compatible": False,
                "indexed_coords": [str(c) for c in self.coords],
                "query_coords": [str(c) for c in norm_coords],
                "indexed_count": cnt,
            }
        return {"status": "compatible", "compatible": True, "indexed_count": cnt}

    def _on_op(self, op: str, depth: int = 0) -> None:
        if op == "CALL":
            self.build_calls += 1
        else:
            self.build_ops += 1

    def invalidate_token(self, tid: str) -> bool:
        """Remove stale posting entries for a rewritten/deleted token (O(1) bucket update)."""
        key = self.token_keys.pop(tid, None)
        if key is None:
            return False
        bucket = self.postings.get(key)
        if bucket and tid in bucket:
            bucket.remove(tid)
            if not bucket:
                del self.postings[key]
        domain, arity = key[0], key[1]
        da = self.by_domain_arity.get((domain, arity))
        if da and tid in da:
            da.remove(tid)
        self.indexed_tokens.discard(tid)
        self.invalidations += 1
        self.version += 1
        return True

    def replace_token(self, tid: str, tok: Any, lib: Any, domain: str) -> bool:
        """Invalidate any stale posting for `tid` and re-index its current representation."""
        self.invalidate_token(tid)
        return self.add_token(tid, tok, lib, domain)

    def add_token(self, tid: str, tok: Any, lib: Any, domain: str) -> bool:
        """Incrementally index a single validated unary token (no full-library rebuild)."""
        if tid in self.indexed_tokens:
            return False
        arity = len(tok.param_names)
        if domain != "number" or arity != 1 or tok.epistemic_status != "validated":
            return False
        if any(t != "number" for _, t in tok.template.variables_typed()):
            return False
        sig_vals = []
        for c in self.coords:
            r = eval_math_expr(E("CALL", (tid, c)), {}, lib, _max_depth=64, _on_op=self._on_op)
            if isinstance(r, MathError):
                return False
            sig_vals.append(r)
        key = (domain, arity, self.coords, tuple(sig_vals))
        bucket = self.postings[key]
        if tid not in bucket:
            bucket.append(tid)
        self.by_domain_arity[(domain, arity)].append(tid)
        self.indexed_tokens.add(tid)
        self.token_keys[tid] = key
        self.incremental_adds += 1
        self.version += 1
        return True

    def build(self, lib: Any, domains: dict[str, str]) -> None:
        for tid in sorted(lib.tokens):
            self.add_token(tid, lib.tokens[tid], lib, domains.get(tid, "number"))

    def lookup(
        self,
        wanted_values: tuple[Any, ...],
        input_coords: tuple[Any, ...],
        domain: str = "number",
        arity: int = 1,
    ) -> tuple[list[str], bool]:
        """Return (matching_ids, coords_matched). Honest about coordinate mismatch!"""
        norm_coords = tuple(Fraction(c) if isinstance(c, (int, Fraction)) and not isinstance(c, bool) else c for c in input_coords[:self.prefix_len])
        if norm_coords != self.coords or len(wanted_values) < self.prefix_len:
            self.coord_mismatches += 1
            return [], False
        key = (domain, arity, self.coords, tuple(wanted_values[:self.prefix_len]))
        return list(self.postings.get(key, ())), True


class RequirementStore:
    """Shared per-query requirement cache & constraint-intersection engine."""

    def __init__(self, revision: int = 0) -> None:
        self.revision = revision
        self.cache: dict[tuple[Any, ...], list[Term] | None] = {}
        self.requirements: dict[str, Requirement] = {}
        self.requests_issued: int = 0
        self.requests_deduped: int = 0
        self.hits: int = 0
        self.misses: int = 0
        self.reconsidered: int = 0
        self.coord_fallbacks: int = 0
        self.intersection_events: int = 0
        self.inverse_deduped: int = 0
        self.reconsidered_obligations: int = 0
        self.waiting: dict[str, tuple[Requirement, list[dict[str, Any]]]] = {}
        self._seen_inverse_keys: set[tuple[Any, ...]] = set()
        self._seq: int = 0

    def register_waiting(self, req: Requirement, waiters: list[dict[str, Any]]) -> None:
        """Attach waiting reasoning branch descriptors to an unresolved requirement."""
        req.status = "waiting"
        self.waiting[req.req_id] = (req, list(waiters))

    def wake_for_tokens(
        self,
        new_tids: list[str],
        lib: Any,
        domains: dict[str, str],
    ) -> list[dict[str, Any]]:
        """Reconsider waiting requirements when new intelligence arrives; wake compatible branches."""
        woken: list[dict[str, Any]] = []
        for req_id in list(self.waiting):
            req, waiters = self.waiting[req_id]
            compatible = [
                tid for tid in new_tids
                if tid in lib.tokens
                and domains.get(tid) == req.domain
                and len(lib.tokens[tid].param_names) == req.arity
                and tid not in req.excluded
            ]
            if compatible:
                self.reconsidered_obligations += 1
                req.status = "ready"
                for tid in compatible:
                    if tid not in req.candidate_domain:
                        req.candidate_domain.append(tid)
                woken.append({"req_id": req_id, "new_candidates": compatible, "waiters": waiters})
                del self.waiting[req_id]
                # Invalidate matching cached misses so reconsidered lookups execute fresh
                for ck in [k for k, v in self.cache.items() if v is None and k[4] == req.wanted_values]:
                    del self.cache[ck]
        return woken

    def record_inverse_query(
        self, op: str, g_vals: tuple[Any, ...], vals: tuple[Any, ...], side: int, bank_version: int = 0,
    ) -> bool:
        """Return True if novel under the current `bank_version`, False if duplicate (never hides bank growth!)."""
        key = (op, g_vals, vals, side, bank_version)
        if key in self._seen_inverse_keys:
            self.inverse_deduped += 1
            return False
        self._seen_inverse_keys.add(key)
        return True

    def _cache_key(
        self,
        wanted: tuple[Any, ...],
        domain: str,
        arity: int,
        coords: tuple[Any, ...],
        excluded: frozenset[str],
        branch: str,
        allow_coord_fallback: bool = False,
    ) -> tuple[Any, ...]:
        return (self.revision, domain, arity, coords, wanted, tuple(sorted(excluded)), branch, allow_coord_fallback)

    def resolve(
        self,
        wanted: tuple[Any, ...],
        *,
        domain: str,
        arity: int,
        envs: list[dict[str, Any]],
        var_name: str,
        lib: Any,
        domains: dict[str, str],
        posting_index: BehavioralPostingIndex | None,
        work: Work,
        eval_fn: Callable[[E, list[dict[str, Any]], str, Work], tuple[Any, ...] | None],
        cost_fn: Callable[[E], int],
        excluded: frozenset[str] = frozenset(),
        hard_blocked_fn: Callable[[str], bool] | None = None,
        source_op: str | None = None,
        anchor_expr: Any = None,
        side: int = 0,
        branch_context: str = "root",
        allow_coord_fallback: bool = False,
        max_fallback_inspect: int = 64,
    ) -> tuple[list[Term] | None, Requirement]:
        """Resolve an unresolved requirement via progressive constraint intersection + posting lookup."""
        coords = tuple(e[var_name] for e in envs)
        ckey = self._cache_key(wanted, domain, arity, coords, excluded, branch_context, allow_coord_fallback)
        if ckey in self.cache:
            self.requests_deduped += 1
            cached = self.cache[ckey]
            req = Requirement(
                req_id=f"req:{self._seq}", wanted_values=wanted, domain=domain, arity=arity,
                input_coords=coords, var_name=var_name, excluded=excluded,
                source_op=source_op, anchor_expr=anchor_expr, side=side,
                branch_context=branch_context,
                status="satisfied" if cached else "waiting",
                failure_reason=None if cached else "cached_miss",
                revision=self.revision,
            )
            return cached, req

        self._seq += 1
        self.requests_issued += 1
        req = Requirement(
            req_id=f"req:{self._seq}", wanted_values=wanted, domain=domain, arity=arity,
            input_coords=coords, var_name=var_name, excluded=excluded,
            source_op=source_op, anchor_expr=anchor_expr, side=side,
            branch_context=branch_context, status="pending", revision=self.revision,
        )

        def _is_hard_blocked(tid: str) -> bool:
            if hard_blocked_fn is not None:
                return hard_blocked_fn(tid)
            return tid in excluded

        # Stage 1: Coordinate-safe behavioral posting lookup
        candidates: list[str] = []
        coords_matched = False
        if posting_index is not None:
            raw_total = len(posting_index.by_domain_arity.get((domain, arity), ()))
            req.intersection_trace.append(("indexed_domain_arity", raw_total))
            candidates, coords_matched = posting_index.lookup(wanted, coords, domain=domain, arity=arity)
            if coords_matched:
                req.intersection_trace.append(("behavior_prefix", len(candidates)))
            elif allow_coord_fallback:
                self.coord_fallbacks += 1
                candidates = list(posting_index.by_domain_arity.get((domain, arity), ()))[:max_fallback_inspect]
                req.intersection_trace.append(("coord_fallback_pool", len(candidates)))
        elif lib is not None:
            req.intersection_trace.append(("unindexed_skipped", 0))

        # Stage 2: Progressive constraint intersection (domain -> arity -> validated -> not_hard_excluded)
        if candidates:
            self.intersection_events += 1
            after_domain = [t for t in candidates if t in lib.tokens and domains.get(t) == domain]
            req.intersection_trace.append(("domain", len(after_domain)))
            after_arity = [t for t in after_domain if len(lib.tokens[t].param_names) == arity]
            req.intersection_trace.append(("arity", len(after_arity)))
            after_valid = [t for t in after_arity if lib.tokens[t].epistemic_status == "validated"]
            req.intersection_trace.append(("validated", len(after_valid)))
            after_excl = [t for t in after_valid if not _is_hard_blocked(t)]
            req.intersection_trace.append(("not_hard_excluded", len(after_excl)))
            candidates = after_excl
        req.candidate_domain = list(candidates)

        if not candidates:
            req.status = "waiting"
            req.failure_reason = "incompatible_coords" if (posting_index is not None and not coords_matched and not allow_coord_fallback) else "no_matching_posting"
            self.misses += 1
            self.cache[ckey] = None
            self.requirements[req.req_id] = req
            return None, req

        # Stage 3: Full demonstration verification (finite prefix hit != universal proof!)
        verified: list[Term] = []
        for tid in candidates:
            if work.evaluated >= work.limit or work.spent() >= work.primitive_limit:
                req.status = "exhausted"
                req.failure_reason = "budget_exhausted"
                break
            req.attempted_bindings.add(tid)
            work.retrieved += 1
            call = E("CALL", (tid, E("VAR", (var_name,))))
            work.constructed += 1
            work.evaluated += 1
            vals = eval_fn(call, envs, domain, work)
            if vals == wanted:
                verified.append(Term(call, vals, cost_fn(call), 1))
                break  # Keep first verified match; remaining candidates preserved in candidate_domain!

        if verified:
            req.status = "satisfied"
            req.failure_reason = None
            self.hits += 1
            self.cache[ckey] = verified
        else:
            if req.status != "exhausted":
                req.status = "waiting"
                req.failure_reason = "no_full_demo_match"
            self.misses += 1
            self.cache[ckey] = None
        self.requirements[req.req_id] = req
        return verified if verified else None, req

    def summary(self) -> dict[str, Any]:
        return {
            "requests_issued": self.requests_issued,
            "requests_deduped": self.requests_deduped,
            "hits": self.hits,
            "misses": self.misses,
            "coord_fallbacks": self.coord_fallbacks,
            "intersection_events": self.intersection_events,
            "inverse_deduped": self.inverse_deduped,
            "reconsidered_obligations": self.reconsidered_obligations,
            "waiting_count": len(self.waiting),
            "sample_traces": [r.to_summary() for r in list(self.requirements.values())[:6]],
        }


def _contains_token_call(node: Any) -> bool:
    """True if `node` references any specific token ID (must reject from identity-independent strategies!)."""
    if isinstance(node, E):
        if node.op == "CALL":
            return True
        return any(_contains_token_call(a) for a in node.args)
    return False


@dataclass
class OrgStrategy:
    """Identity-independent reusable requirement-derivation pathway learned from ordinary reasoning."""
    strategy_id: str
    domain: str
    arity: int
    context_tag: str
    anchor_expr: E
    op: str
    side: int
    support_count: int = 1
    failure_count: int = 0
    total_ops_spent: int = 0
    total_ops_saved_est: int = 0
    epistemic_status: str = "hypothesis"  # hypothesis|supported|counterfactual_verified|retired

    def key(self) -> tuple[Any, ...]:
        return (self.domain, self.arity, self.context_tag, self.anchor_expr.pretty(), self.op, self.side)

    def should_attempt(self) -> bool:
        if self.epistemic_status == "retired":
            return False
        # Conservative negative evidence: suppress only if failures dominate successes
        if self.failure_count >= 3 and self.failure_count > self.support_count:
            return False
        return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategy_id": self.strategy_id,
            "domain": self.domain,
            "arity": self.arity,
            "context_tag": self.context_tag,
            "anchor": encode(self.anchor_expr),
            "op": self.op,
            "side": self.side,
            "support_count": self.support_count,
            "failure_count": self.failure_count,
            "total_ops_spent": self.total_ops_spent,
            "total_ops_saved_est": self.total_ops_saved_est,
            "epistemic_status": self.epistemic_status,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OrgStrategy":
        return cls(
            strategy_id=data["strategy_id"],
            domain=data["domain"],
            arity=data["arity"],
            context_tag=data["context_tag"],
            anchor_expr=decode(data["anchor"]),
            op=data["op"],
            side=data["side"],
            support_count=data["support_count"],
            failure_count=data["failure_count"],
            total_ops_spent=data.get("total_ops_spent", 0),
            total_ops_saved_est=data.get("total_ops_saved_est", 0),
            epistemic_status=data["epistemic_status"],
        )


class OrgStrategyStore:
    """Passively acquires, tracks, persists, and replays identity-independent organizational strategies.

    Learns from ordinary verified reasoning traces WITHOUT requiring exhaustive 5x counterfactual
    calibration after every episode.
    """

    def __init__(self) -> None:
        self.strategies: dict[tuple[Any, ...], OrgStrategy] = {}
        self.seen_episode_ids: set[str] = set()
        self.deduplicated_observations: int = 0
        self.extraction_events: int = 0
        self.rejected_id_bound: int = 0
        self.replay_attempts: int = 0
        self.replay_hits: int = 0
        self.replay_misses: int = 0

    def observe_verified_request(
        self,
        *,
        domain: str,
        arity: int,
        context_tag: str,
        anchor_expr: Any,
        op: str,
        side: int,
        ops_spent: int = 0,
        episode_id: str | None = None,
    ) -> OrgStrategy | None:
        """Passively extract/reinforce an organizational strategy from a verified winning join.

        When `episode_id` is supplied, duplicate commits of the same `(key, episode_id)` are
        ignored so repeated processing or imported copies CANNOT inflate support counts.
        """
        if not isinstance(anchor_expr, E) or op is None:
            return None
        if _contains_token_call(anchor_expr):
            self.rejected_id_bound += 1
            return None
        key = (domain, arity, context_tag, anchor_expr.pretty(), op, side)
        if episode_id is not None:
            dedup_key = f"{episode_id}|{domain}|{arity}|{context_tag}|{anchor_expr.pretty()}|{op}|{side}"
            if dedup_key in self.seen_episode_ids:
                self.deduplicated_observations += 1
                return self.strategies.get(key)
            self.seen_episode_ids.add(dedup_key)
        self.extraction_events += 1
        existing = self.strategies.get(key)
        if existing is not None:
            existing.support_count += 1
            existing.total_ops_spent += ops_spent
            if existing.support_count >= 2 and existing.epistemic_status == "hypothesis":
                existing.epistemic_status = "supported"
            return existing
        sid = f"org:{len(self.strategies) + 1}"
        strat = OrgStrategy(
            strategy_id=sid, domain=domain, arity=arity, context_tag=context_tag,
            anchor_expr=anchor_expr, op=op, side=side, support_count=1,
            total_ops_spent=ops_spent, epistemic_status="hypothesis",
        )
        self.strategies[key] = strat
        return strat

    def commit_observation(
        self,
        observation: dict[str, Any] | None,
        *,
        verified: bool,
        ops_spent: int = 0,
        episode_id: str | None = None,
    ) -> OrgStrategy | None:
        """Cycle 53 strict verification boundary: NEVER reinforces support before held-out verification!"""
        if not observation:
            return None
        ep_id = episode_id if episode_id is not None else observation.get("episode_id")
        kind = observation.get("kind")
        if kind == "residual_join_req":
            if not verified:
                return None
            return self.observe_verified_request(
                domain=observation["domain"],
                arity=observation["arity"],
                context_tag=observation["context_tag"],
                anchor_expr=decode(observation["anchor"]) if isinstance(observation["anchor"], dict) else observation["anchor"],
                op=observation["op"],
                side=observation["side"],
                ops_spent=ops_spent,
                episode_id=ep_id,
            )
        if kind == "org_strategy_replay":
            sid = observation.get("strategy_id")
            for strat in self.strategies.values():
                if strat.strategy_id == sid:
                    if ep_id is not None:
                        dedup_key = f"replay|{ep_id}|{sid}"
                        if dedup_key in self.seen_episode_ids:
                            self.deduplicated_observations += 1
                            return strat
                        self.seen_episode_ids.add(dedup_key)
                    if verified:
                        strat.support_count += 1
                        strat.total_ops_spent += ops_spent
                        if strat.support_count >= 2 and strat.epistemic_status == "hypothesis":
                            strat.epistemic_status = "supported"
                    else:
                        strat.failure_count += 1
                    return strat
        return None

    def candidates_for(self, domain: str, arity: int, context_tag: str) -> list[OrgStrategy]:
        out = [
            s for s in self.strategies.values()
            if s.domain == domain and s.arity == arity and s.context_tag == context_tag and s.should_attempt()
        ]
        out.sort(key=lambda s: (-(s.support_count - s.failure_count), s.strategy_id))
        return out

    def try_replay(
        self,
        *,
        domain: str,
        arity: int,
        context_tag: str,
        demos: list[tuple[dict[str, Any], Any]],
        var_name: str,
        lib: Any,
        domains: dict[str, str],
        posting_index: BehavioralPostingIndex,
        req_store: RequirementStore,
        work: Work,
        eval_fn: Callable[[E, list[dict[str, Any]], str, Work], tuple[Any, ...] | None],
        cost_fn: Callable[[E], int],
        excluded: frozenset[str] = frozenset(),
        hard_blocked_fn: Callable[[str], bool] | None = None,
        allow_coord_fallback: bool = False,
    ) -> tuple[E | None, OrgStrategy | None]:
        """Attempt promising learned strategies under the SAME shared `Work` budget."""
        envs = [e for e, _ in demos]
        target = tuple(y for _, y in demos)
        for strat in self.candidates_for(domain, arity, context_tag):
            if work.evaluated >= work.limit or work.spent() >= work.primitive_limit:
                break
            self.replay_attempts += 1
            before_ops = work.spent()
            work.constructed += 1
            work.evaluated += 1
            a_vals = eval_fn(strat.anchor_expr, envs, domain, work)
            if a_vals is None:
                strat.failure_count += 1
                self.replay_misses += 1
                continue
            work.inverse(len(demos))
            wanted_list = inverse(strat.op, target, a_vals, strat.side, domain)
            if not wanted_list:
                strat.failure_count += 1
                self.replay_misses += 1
                continue
            matched = False
            for want in wanted_list:
                found, _ = req_store.resolve(
                    want, domain=domain, arity=arity, envs=envs, var_name=var_name,
                    lib=lib, domains=domains, posting_index=posting_index,
                    work=work, eval_fn=eval_fn, cost_fn=cost_fn,
                    excluded=excluded, hard_blocked_fn=hard_blocked_fn,
                    source_op=strat.op, anchor_expr=strat.anchor_expr, side=strat.side,
                    branch_context="org_replay", allow_coord_fallback=allow_coord_fallback,
                )
                if not found:
                    continue
                pair = (found[0].expr, strat.anchor_expr) if strat.side else (strat.anchor_expr, found[0].expr)
                cand = E(strat.op, pair)
                work.constructed += 1
                work.evaluated += 1
                if eval_fn(cand, envs, domain, work) == target:
                    # Cycle 53: NO premature support mutation inside replay!
                    # Verified reinforcement happens ONLY in `commit_observation(..., verified=True)`.
                    self.replay_hits += 1
                    matched = True
                    return cand, strat
            if not matched:
                strat.failure_count += 1
                strat.total_ops_spent += work.spent() - before_ops
                self.replay_misses += 1
        return None, None

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategies": [s.to_dict() for s in sorted(self.strategies.values(), key=lambda x: x.strategy_id)],
            "seen_episode_ids": sorted(self.seen_episode_ids),
            "deduplicated_observations": self.deduplicated_observations,
            "extraction_events": self.extraction_events,
            "rejected_id_bound": self.rejected_id_bound,
            "replay_attempts": self.replay_attempts,
            "replay_hits": self.replay_hits,
            "replay_misses": self.replay_misses,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OrgStrategyStore":
        store = cls()
        for item in data.get("strategies", ()):
            s = OrgStrategy.from_dict(item)
            store.strategies[s.key()] = s
        store.seen_episode_ids = set(data.get("seen_episode_ids", ()))
        store.deduplicated_observations = data.get("deduplicated_observations", 0)
        store.extraction_events = data.get("extraction_events", 0)
        store.rejected_id_bound = data.get("rejected_id_bound", 0)
        store.replay_attempts = data.get("replay_attempts", 0)
        store.replay_hits = data.get("replay_hits", 0)
        store.replay_misses = data.get("replay_misses", 0)
        return store
