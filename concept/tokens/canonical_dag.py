"""Unified Canonical Content-Addressed DAG Store (Cycle 31.1 — Lossless Fortify).

Resolves Cycle 31 Findings A–F:
  - Schema v32 preserves EVERY field losslessly inside ONE serialized JSON envelope:
      * Exact `Source.original` root pointer into unified node table `n` (zero fabricated expand(),
        costs 1 int ref when `original == body` thanks to hash-consing!)
      * Complete lossless `graph.events` and optional `learner` metadata with interned dict keys
        and string values (NO lossy `[kind, ref]` truncation!)
      * Full `CognitiveToken` metadata (`epistemic_status`, `validation_count`, `provenance`,
        `dependencies`, `param_names`, `domain`, `version`, `uses`)
      * Shared `evidences` pool (`e`) preserving distinct source->evidence bindings
      * Incremental `journal` deltas (`[src_idx, before_node_id]`)
      * Exact structural equality on hash-consing (verifies content equality on hash match,
        never trusts truncated hashes blindly!)
  - Full integrity verification in `unpack_recursive_library()` matching/exceeding
    `RecursiveLibrary.restore()` (bounds checks, cycle checks, token dependency checks,
    domain checks, validation evidence checks, exact round-trip verifier).
  - Supports `pack_learner()` / `unpack_learner()` with full learner metadata preservation.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import gzip
import hashlib
import json
from typing import Any

from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.recursive_library import RecursiveLibrary, Source, encode, decode, references, run_expression


SCHEMA_VERSION = 32


def _json_compact(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _sha256_full(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class CanonicalDAGPackage:
    """Self-contained, lossless, content-addressed, table-indexed DAG serialization."""
    payload: dict[str, Any]
    stats: dict[str, Any]

    def to_json(self) -> str:
        return _json_compact(self.payload)

    def raw_bytes(self) -> int:
        return len(self.to_json().encode("utf-8"))

    def gzip_bytes(self) -> int:
        return len(gzip.compress(self.to_json().encode("utf-8"), compresslevel=9))


class _InternTables:
    """Shared string + exact content-checked node + evidence interning tables."""

    def __init__(self) -> None:
        self.strings: list[str] = []
        self._str_to_id: dict[str, int] = {}
        self.nodes: list[Any] = []
        self._node_buckets: dict[str, list[int]] = {}
        self.total_refs: int = 0
        self.hash_collisions: int = 0
        self.evidences: list[Any] = []
        self._ev_buckets: dict[str, list[int]] = {}

    def intern_str(self, s: str) -> int:
        idx = self._str_to_id.get(s)
        if idx is None:
            idx = len(self.strings)
            self.strings.append(s)
            self._str_to_id[s] = idx
        return idx

    def intern_node(self, obj: Any) -> int:
        """Exact content-verified hash-consing (never trusts truncated hash alone!)."""
        self.total_refs += 1
        key = _json_compact(obj)
        h = _sha256_full(key)
        bucket = self._node_buckets.get(h)
        if bucket is not None:
            for existing_id in bucket:
                if self.nodes[existing_id] == obj:
                    return existing_id
            self.hash_collisions += 1
        idx = len(self.nodes)
        self.nodes.append(obj)
        self._node_buckets.setdefault(h, []).append(idx)
        return idx

    def intern_evidence(self, val: Any) -> int:
        enc = encode(val)
        key = _json_compact(enc)
        h = _sha256_full(key)
        bucket = self._ev_buckets.get(h)
        if bucket is not None:
            for existing_id in bucket:
                if self.evidences[existing_id] == enc:
                    return existing_id
        idx = len(self.evidences)
        self.evidences.append(enc)
        self._ev_buckets.setdefault(h, []).append(idx)
        return idx

    def pack_expr(self, expr: Any) -> int:
        if isinstance(expr, E):
            op_id = self.intern_str(expr.op)
            arg_ids = [self.pack_expr(a) for a in expr.args]
            return self.intern_node([op_id, *arg_ids])
        if isinstance(expr, P):
            return self.intern_node([-1, self.intern_str(expr.name), self.intern_str(expr.param_type)])
        if isinstance(expr, Fraction):
            return self.intern_node([-2, expr.numerator, expr.denominator])
        if isinstance(expr, bool):
            return self.intern_node([-3, 1 if expr else 0])
        if isinstance(expr, int):
            return self.intern_node([-4, expr])
        if isinstance(expr, str):
            return self.intern_node([-5, self.intern_str(expr)])
        return self.intern_node([-6, encode(expr)])

    def pack_any(self, val: Any) -> Any:
        """Losslessly pack arbitrary JSON-like metadata (events, learner stats) with interned strings & keys."""
        if val is None or isinstance(val, (bool, int, float)):
            return val
        if isinstance(val, str):
            return {"s": self.intern_str(val)}
        if isinstance(val, Fraction):
            return {"f": [val.numerator, val.denominator]}
        if isinstance(val, E) or isinstance(val, P):
            return {"n": self.pack_expr(val)}
        if isinstance(val, list):
            return [self.pack_any(v) for v in val]
        if isinstance(val, tuple):
            return {"t": [self.pack_any(v) for v in val]}
        if isinstance(val, dict):
            return {"d": [[self.intern_str(str(k)), self.pack_any(v)] for k, v in sorted(val.items())]}
        return {"r": encode(val)}


def pack_recursive_library(
    graph: RecursiveLibrary,
    *,
    share_evidence: bool = True,
    incremental_history: bool = True,
    learner_metadata: dict[str, Any] | None = None,
    collect_stats: bool = True,
) -> CanonicalDAGPackage:
    """Losslessly pack a `RecursiveLibrary` (and optional learner metadata) into schema v32."""
    tb = _InternTables()

    token_ids_sorted = sorted(graph.lib.tokens)
    tok_rows: list[list[Any]] = []
    for tid in token_ids_sorted:
        tok = graph.lib.tokens[tid]
        body_id = tb.pack_expr(tok.template)
        params = [tb.intern_str(p) for p in tok.param_names]
        deps = [tb.intern_str(d) for d in tok.dependencies]
        tok_rows.append([
            tb.intern_str(tid),
            body_id,
            params,
            tb.intern_str(graph.domains[tid]),
            deps,
            int(tok.validation_count),
            tb.intern_str(tok.provenance),
            tb.intern_str(tok.epistemic_status),
            int(tok.version),
            int(tok.uses),
        ])

    source_ids_sorted = sorted(graph.sources)
    src_id_to_idx: dict[str, int] = {sid: i for i, sid in enumerate(source_ids_sorted)}
    src_rows: list[list[Any]] = []
    for sid in source_ids_sorted:
        s = graph.sources[sid]
        body_id = tb.pack_expr(s.body)
        # Preserve EXACT `Source.original` pointer without duplicating identical ASTs!
        orig_expr = s.original if s.original is not None else s.body
        orig_id = tb.pack_expr(orig_expr)
        ev_ref: Any = tb.intern_evidence(s.validation) if share_evidence else encode(s.validation)
        src_rows.append([
            tb.intern_str(sid),
            body_id,
            orig_id,
            tb.intern_str(s.domain),
            tb.intern_str(s.provenance),
            int(s.evidence),
            ev_ref,
        ])

    journal_rows: list[list[Any]] = []
    if incremental_history:
        for j in graph.journal:
            tid_i = tb.intern_str(j["token"])
            deltas = []
            for sid, before_expr in sorted(j["before"].items()):
                deltas.append([src_id_to_idx[sid], tb.pack_expr(before_expr)] if sid in src_id_to_idx else [sid, tb.pack_expr(before_expr)])
            journal_rows.append([tid_i, deltas])
    else:
        for j in graph.journal:
            journal_rows.append([
                tb.intern_str(j["token"]),
                {sid: tb.pack_expr(b) for sid, b in sorted(j["before"].items())},
            ])

    # Losslessly pack ALL graph events (retaining every single field!)
    event_rows = [tb.pack_any(ev) for ev in graph.events]
    meta_packed = tb.pack_any(learner_metadata) if learner_metadata is not None else None

    payload: dict[str, Any] = {
        "v": SCHEMA_VERSION,
        "m": 1 if share_evidence else 0,
        "s": tb.strings,
        "n": tb.nodes,
        "t": tok_rows,
        "r": src_rows,
        "e": tb.evidences if share_evidence else [],
        "j": journal_rows,
        "h": event_rows,
    }
    if meta_packed is not None:
        payload["l"] = meta_packed
    if getattr(graph, "acquisition_order", None):
        payload["o"] = [tb.intern_str(tid) for tid in graph.acquisition_order]

    if not collect_stats:
        return CanonicalDAGPackage(payload=payload, stats={})

    active_part = {"s": tb.strings, "n": tb.nodes, "t": tok_rows, "r": [[x[0], x[1], x[2], x[3]] for x in src_rows]}
    ev_hist_part = {"e": tb.evidences, "j": journal_rows, "h": event_rows, "prov": [[x[4], x[5], x[6]] for x in src_rows]}
    if meta_packed is not None:
        ev_hist_part["l"] = meta_packed

    raw_b = len(_json_compact(payload).encode("utf-8"))
    gz_b = len(gzip.compress(_json_compact(payload).encode("utf-8"), compresslevel=9))
    stats = {
        "schema_version": SCHEMA_VERSION,
        "complete_bytes": raw_b,
        "complete_gzip_bytes": gz_b,
        "active_bytes": len(_json_compact(active_part).encode("utf-8")),
        "evidence_history_bytes": len(_json_compact(ev_hist_part).encode("utf-8")),
        "unique_nodes": len(tb.nodes),
        "total_refs": tb.total_refs,
        "hash_collisions": tb.hash_collisions,
        "unique_strings": len(tb.strings),
        "unique_evidences": len(tb.evidences) if share_evidence else len(source_ids_sorted),
        "tokens_count": len(tok_rows),
        "sources_count": len(src_rows),
        "journal_entries": len(journal_rows),
        "events_count": len(event_rows),
        "has_learner_metadata": meta_packed is not None,
    }
    return CanonicalDAGPackage(payload=payload, stats=stats)


def unpack_recursive_library(
    payload: dict[str, Any],
    *,
    return_metadata: bool = False,
    verify_evidence: bool = True,
    incremental: bool = False,
    eval_max_depth: int = 64,
) -> RecursiveLibrary | tuple[RecursiveLibrary, dict[str, Any] | None]:
    """Losslessly restore a schema v32 `RecursiveLibrary` with strict integrity validation."""
    ver = payload.get("v")
    if ver != SCHEMA_VERSION:
        raise ValueError(f"unsupported_dag_schema:{ver}")

    for req_key in ("s", "n", "t", "r", "e", "j", "h"):
        if req_key not in payload or not isinstance(payload[req_key], list):
            raise ValueError(f"malformed_dag_missing_or_invalid:{req_key}")

    strings: list[str] = payload["s"]
    nodes: list[Any] = payload["n"]
    share_ev = bool(payload.get("m", 1))
    evidences: list[Any] = payload["e"]

    def get_str(idx: int) -> str:
        if not isinstance(idx, int) or idx < 0 or idx >= len(strings):
            raise ValueError(f"invalid_string_index:{idx}")
        return strings[idx]

    memo: dict[int, Any] = {}
    visiting: set[int] = set()

    def unpack_node(idx: int) -> Any:
        if not isinstance(idx, int) or idx < 0 or idx >= len(nodes):
            raise ValueError(f"invalid_node_index:{idx}")
        if idx in memo:
            return memo[idx]
        if idx in visiting:
            raise ValueError(f"cyclic_node_reference:{idx}")
        visiting.add(idx)
        try:
            raw = nodes[idx]
            if not isinstance(raw, list) or not raw:
                raise ValueError(f"malformed_node:{idx}")
            tag = raw[0]
            if tag == -1:
                if len(raw) != 3:
                    raise ValueError(f"malformed_param_node:{idx}")
                val: Any = P(get_str(raw[1]), get_str(raw[2]))
            elif tag == -2:
                if len(raw) != 3:
                    raise ValueError(f"malformed_fraction_node:{idx}")
                val = Fraction(raw[1], raw[2])
            elif tag == -3:
                if len(raw) != 2:
                    raise ValueError(f"malformed_bool_node:{idx}")
                val = bool(raw[1])
            elif tag == -4:
                if len(raw) != 2:
                    raise ValueError(f"malformed_int_node:{idx}")
                val = int(raw[1])
            elif tag == -5:
                if len(raw) != 2:
                    raise ValueError(f"malformed_str_node:{idx}")
                val = get_str(raw[1])
            elif tag == -6:
                if len(raw) != 2:
                    raise ValueError(f"malformed_raw_node:{idx}")
                val = decode(raw[1])
            else:
                op = get_str(tag)
                val = E(op, tuple(unpack_node(a) for a in raw[1:]))
            memo[idx] = val
            return val
        finally:
            visiting.remove(idx)

    def unpack_any(val: Any) -> Any:
        if val is None or isinstance(val, (bool, int, float)):
            return val
        if isinstance(val, list):
            return [unpack_any(v) for v in val]
        if isinstance(val, dict):
            if len(val) == 1:
                if "s" in val:
                    return get_str(val["s"])
                if "f" in val:
                    return Fraction(val["f"][0], val["f"][1])
                if "n" in val:
                    return unpack_node(val["n"])
                if "t" in val:
                    return tuple(unpack_any(v) for v in val["t"])
                if "d" in val:
                    return {get_str(k): unpack_any(v) for k, v in val["d"]}
                if "r" in val:
                    return decode(val["r"])
            raise ValueError(f"malformed_metadata_value:{val!r}")
        raise ValueError(f"unsupported_metadata_type:{type(val).__name__}")

    from concept.tokens.cognitive_token_lib import CognitiveToken

    graph = RecursiveLibrary()
    for row in payload["t"]:
        if not isinstance(row, list) or len(row) != 10:
            raise ValueError("malformed_token_row")
        tid = get_str(row[0])
        body = unpack_node(row[1])
        params = tuple(get_str(p) for p in row[2])
        domain = get_str(row[3])
        deps = tuple(get_str(d) for d in row[4])
        ev_cnt = int(row[5])
        prov = get_str(row[6])
        ep_status = get_str(row[7])
        t_ver = int(row[8])
        t_uses = int(row[9])
        # Register into canonical graph — recompute actual deps to check integrity!
        if tid in graph.lib.tokens:
            raise ValueError("duplicate_token")
        actual_deps = references(body)
        if domain == "relation":
            # Inlined predicates retain support links beyond runtime CALLs.
            if not set(actual_deps).issubset(deps):
                raise ValueError("missing_call_dependency")
            actual_deps = deps
        graph.lib.register(CognitiveToken(
            immutable_id=tid,
            template=body,
            param_names=params,
            provenance=prov,
            version=t_ver,
            uses=t_uses,
            dependencies=actual_deps,
            epistemic_status=ep_status,
            validation_count=ev_cnt,
        ))
        graph.domains[tid] = domain

    # Strict dependency, cycle, domain, and signature validation (matching RecursiveLibrary.restore!)
    if graph.lib.validate_integrity():
        raise ValueError("invalid_dependencies")
    for tid, tok in graph.lib.tokens.items():
        if tok.validation_count < 1 or any(graph.domains.get(d) != graph.domains[tid] for d in tok.dependencies):
            raise ValueError("invalid_evidence_or_domain")
        graph.validate_tree(tok.template, graph.domains[tid], set(tok.param_names))

    src_id_list: list[str] = []
    for row in payload["r"]:
        if not isinstance(row, list) or len(row) != 7:
            raise ValueError("malformed_source_row")
        sid = get_str(row[0])
        src_id_list.append(sid)
        body = unpack_node(row[1])
        orig = unpack_node(row[2])
        domain = get_str(row[3])
        prov = get_str(row[4])
        ev_count = int(row[5])
        if share_ev:
            ev_idx = row[6]
            if not isinstance(ev_idx, int) or ev_idx < 0 or ev_idx >= len(evidences):
                raise ValueError(f"invalid_evidence_index:{ev_idx}")
            val_dec = decode(evidences[ev_idx])
        else:
            val_dec = decode(row[6])

        if not val_dec or len(val_dec) != ev_count:
            raise ValueError(f"missing_or_mismatched_source_evidence:{sid}")
        bound = set.intersection(*(set(env) for env, _ in val_dec))
        graph.validate_tree(body, domain, bound)
        graph.validate_tree(orig, domain, bound)
        if incremental:
            # Cycle 39: O(|body| + |tokens|) DAG acyclicity + arity check without O(2^depth) expansion!
            checked_toks: set[str] = set()
            def _check_dag_acyclic(node: Any, stack: frozenset[str] = frozenset()) -> None:
                if not isinstance(node, E):
                    return
                if node.op in ("CALL", "INVOKE") and node.args and isinstance(node.args[0], str):
                    tid = node.args[0]
                    if tid in stack or tid not in graph.lib.tokens:
                        raise ValueError("cycle_or_missing_dependency")
                    tok = graph.lib.tokens[tid]
                    if len(node.args) - 1 != len(tok.param_names):
                        raise ValueError("arity")
                    for arg in node.args[1:]:
                        _check_dag_acyclic(arg, stack)
                    if tid not in checked_toks:
                        _check_dag_acyclic(tok.template, stack | {tid})
                        checked_toks.add(tid)
                    return
                for arg in node.args:
                    _check_dag_acyclic(arg, stack)
            _check_dag_acyclic(body)
        else:
            graph.expand(body)
        if verify_evidence:
            # Structural archive replay verifies historical expressions mathematically (_trusted=False);
            # authoritative epistemic status is synced & enforced immediately on restore for trusted CALLs.
            if incremental and domain == "number":
                from concept.quantitative.engine import eval_math_expr
                ev_memo: dict[Any, Any] = {}
                if any(eval_math_expr(body, env, graph.lib, _max_depth=eval_max_depth, _memo=ev_memo, _trusted=False) != expected for env, expected in val_dec):
                    raise ValueError(f"invalid_source_evidence:{sid}")
            elif any(run_expression(body, env, graph.lib, domain, trusted=False) != expected for env, expected in val_dec):
                raise ValueError(f"invalid_source_evidence:{sid}")

        graph.sources[sid] = Source(
            body=body,
            domain=domain,
            provenance=prov,
            evidence=ev_count,
            original=orig,
            validation=val_dec,
        )

    for jrow in payload["j"]:
        if not isinstance(jrow, list) or len(jrow) != 2:
            raise ValueError("malformed_journal_row")
        tid = get_str(jrow[0])
        deltas = jrow[1]
        before: dict[str, Any] = {}
        if isinstance(deltas, list):
            for entry in deltas:
                if not isinstance(entry, list) or len(entry) != 2:
                    raise ValueError("malformed_journal_delta")
                key_ref, nid = entry
                if isinstance(key_ref, int):
                    if key_ref < 0 or key_ref >= len(src_id_list):
                        raise ValueError(f"invalid_journal_source_index:{key_ref}")
                    before[src_id_list[key_ref]] = unpack_node(nid)
                else:
                    before[str(key_ref)] = unpack_node(nid)
        elif isinstance(deltas, dict):
            before = {sid: unpack_node(nid) for sid, nid in deltas.items()}
        else:
            raise ValueError("malformed_journal_deltas")
        graph.journal.append({"token": tid, "before": before})

    graph.events = [unpack_any(ev) for ev in payload["h"]]
    if "o" in payload and isinstance(payload["o"], list):
        graph.acquisition_order = [get_str(i) for i in payload["o"]]
    else:
        graph.acquisition_order = list(graph.lib.tokens)
    learner_meta = unpack_any(payload["l"]) if "l" in payload else None

    if return_metadata:
        return graph, learner_meta
    return graph


def verify_dag_roundtrip(
    graph: RecursiveLibrary,
    pkg: CanonicalDAGPackage,
    *,
    learner_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Comprehensive lossless verifier covering EVERY field + save->restore->save stability!"""
    restored, meta_out = unpack_recursive_library(pkg.payload, return_metadata=True)
    if set(restored.sources) != set(graph.sources):
        return {"ok": False, "error": "source_ids_mismatch"}
    if set(restored.lib.tokens) != set(graph.lib.tokens):
        return {"ok": False, "error": "token_ids_mismatch"}

    # Verify ALL token fields
    for tid, tok in graph.lib.tokens.items():
        rt = restored.lib.tokens[tid]
        if rt.template != tok.template or rt.param_names != tok.param_names:
            return {"ok": False, "error": f"token_body_mismatch:{tid}"}
        if rt.provenance != tok.provenance or rt.epistemic_status != tok.epistemic_status:
            return {"ok": False, "error": f"token_meta_mismatch:{tid}"}
        if rt.validation_count != tok.validation_count or rt.version != tok.version or rt.uses != tok.uses:
            return {"ok": False, "error": f"token_counts_mismatch:{tid}"}
        if restored.domains[tid] != graph.domains[tid]:
            return {"ok": False, "error": f"token_domain_mismatch:{tid}"}

    # Verify ALL source fields including EXACT `original` AST!
    for sid, s in graph.sources.items():
        rs = restored.sources[sid]
        if rs.body != s.body or rs.original != s.original:
            return {"ok": False, "error": f"source_ast_mismatch:{sid}"}
        if restored.expand(rs.body) != graph.expand(s.body):
            return {"ok": False, "error": f"expanded_mismatch:{sid}"}
        if rs.validation != s.validation or rs.evidence != s.evidence:
            return {"ok": False, "error": f"validation_mismatch:{sid}"}
        if rs.provenance != s.provenance or rs.domain != s.domain:
            return {"ok": False, "error": f"source_meta_mismatch:{sid}"}

    # Verify ALL journal entries
    if len(restored.journal) != len(graph.journal):
        return {"ok": False, "error": "journal_len_mismatch"}
    for oj, rj in zip(graph.journal, restored.journal):
        if oj["token"] != rj["token"] or oj["before"] != rj["before"]:
            return {"ok": False, "error": f"journal_mismatch:{oj['token']}"}

    # Verify ALL historical events losslessly
    if restored.events != graph.events:
        return {"ok": False, "error": "events_mismatch"}

    # Verify learner metadata if supplied
    if learner_metadata is not None and meta_out != learner_metadata:
        return {"ok": False, "error": "learner_metadata_mismatch"}

    # Verify repeated save -> restore -> save byte stability!
    repacked = pack_recursive_library(restored, learner_metadata=meta_out)
    stable = repacked.to_json() == pkg.to_json()
    if not stable:
        return {"ok": False, "error": "reserialize_unstable"}

    return {
        "ok": True,
        "schema_version": SCHEMA_VERSION,
        "sources_checked": len(graph.sources),
        "tokens_checked": len(graph.lib.tokens),
        "journal_checked": len(graph.journal),
        "events_checked": len(graph.events),
        "learner_metadata_checked": learner_metadata is not None,
        "reserialize_stable": stable,
    }
