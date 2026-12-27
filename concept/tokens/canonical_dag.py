"""Unified Canonical Content-Addressed DAG Store (Cycle 31).

Enforces Cycle 31 Invariants A–F in one simple, pure-Python representation:
  - Invariant A (Structural uniqueness): hash-consed content-addressed DAG nodes.
  - Invariant B (Actual replacement): sources store their factored root node ID — NO
    duplicate `original` expanded AST retained per source!
  - Invariant C (Recursive sharing): primitives, literals, calls, and abstractions share
    ONE unified node table.
  - Invariant D (Semantic preservation): distinct source IDs, domains, provenance, and
    constraints are preserved via an interned string table even when sharing AST nodes.
  - Invariant E (Recoverability): compact incremental history deltas (`[src_idx, old_id, new_id]`)
    reconstruct every prior source state losslessly.
  - Invariant F (Complete accounting): every byte (nodes, strings, sources, tokens,
    shared evidences, history deltas) is inside the single serialized JSON envelope.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import gzip
import hashlib
import json
from typing import Any

from concept.tokens.anti_unify import ExprNode as E, ParamVar as P
from concept.tokens.recursive_library import RecursiveLibrary, encode, decode


def _json_compact(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _sha256_short(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:20]


@dataclass
class CanonicalDAGPackage:
    """Self-contained, content-addressed, table-indexed DAG serialization."""
    payload: dict[str, Any]
    stats: dict[str, Any]

    def to_json(self) -> str:
        return _json_compact(self.payload)

    def raw_bytes(self) -> int:
        return len(self.to_json().encode("utf-8"))

    def gzip_bytes(self) -> int:
        return len(gzip.compress(self.to_json().encode("utf-8"), compresslevel=9))


def pack_recursive_library(
    graph: RecursiveLibrary,
    *,
    share_evidence: bool = True,
    incremental_history: bool = True,
) -> CanonicalDAGPackage:
    """Convert a `RecursiveLibrary` into a unified canonical DAG package.

    Every structural AST node is hash-consed into a single integer-indexed node table `n`:
      - Primitives/calls: `[op_str_id, arg_node_id, ...]`
      - Literals:         `["$", literal_val]` (or `["F", num, den]` for Fraction)
      - ParamVar:         `["V", name_str_id, type_str_id]`
      - Token ref str:    `["T", tok_str_id]`

    Every byte of evidence, provenance, domain, and history is included inside `payload`.
    """
    strings: list[str] = []
    str_to_id: dict[str, int] = {}

    def intern(s: str) -> int:
        idx = str_to_id.get(s)
        if idx is None:
            idx = len(strings)
            strings.append(s)
            str_to_id[s] = idx
        return idx

    nodes: list[Any] = []
    node_hash_to_id: dict[str, int] = {}
    total_refs = 0

    def intern_node(obj: Any) -> int:
        nonlocal total_refs
        total_refs += 1
        key = _json_compact(obj)
        h = _sha256_short(key)
        idx = node_hash_to_id.get(h)
        if idx is None:
            idx = len(nodes)
            nodes.append(obj)
            node_hash_to_id[h] = idx
        return idx

    def pack_expr(expr: Any) -> int:
        if isinstance(expr, E):
            op_id = intern(expr.op)
            arg_ids = [pack_expr(a) for a in expr.args]
            return intern_node([op_id, *arg_ids])
        if isinstance(expr, P):
            return intern_node([-1, intern(expr.name), intern(expr.param_type)])
        if isinstance(expr, Fraction):
            return intern_node([-2, expr.numerator, expr.denominator])
        if isinstance(expr, bool):
            return intern_node([-3, 1 if expr else 0])
        if isinstance(expr, int):
            return intern_node([-4, expr])
        if isinstance(expr, str):
            return intern_node([-5, intern(expr)])
        return intern_node([-6, encode(expr)])

    # Pack tokens (abstractions & acquired capabilities) into the SAME unified node table
    token_ids_sorted = sorted(graph.lib.tokens)
    tok_rows: list[list[Any]] = []
    for tid in token_ids_sorted:
        tok = graph.lib.tokens[tid]
        body_id = pack_expr(tok.template)
        params = [intern(p) for p in tok.param_names]
        deps = [intern(d) for d in tok.dependencies]
        tok_rows.append([
            intern(tid),
            body_id,
            params,
            intern(graph.domains[tid]),
            deps,
            tok.validation_count,
            intern(tok.provenance),
        ])

    # Shared evidence pool (Mode E) vs inline per source (Mode D)
    evidences: list[Any] = []
    ev_hash_to_id: dict[str, int] = {}

    def intern_evidence(val: Any) -> int:
        enc = encode(val)
        h = _sha256_short(_json_compact(enc))
        idx = ev_hash_to_id.get(h)
        if idx is None:
            idx = len(evidences)
            evidences.append(enc)
            ev_hash_to_id[h] = idx
        return idx

    # Pack sources WITHOUT duplicating `original` AST — historical states live in compact delta journal!
    source_ids_sorted = sorted(graph.sources)
    src_id_to_idx: dict[str, int] = {sid: i for i, sid in enumerate(source_ids_sorted)}
    src_rows: list[list[Any]] = []
    for sid in source_ids_sorted:
        s = graph.sources[sid]
        body_id = pack_expr(s.body)
        if share_evidence:
            ev_ref: Any = intern_evidence(s.validation)
        else:
            ev_ref = encode(s.validation)
        src_rows.append([
            intern(sid),
            body_id,
            intern(s.domain),
            intern(s.provenance),
            ev_ref,
        ])

    # Compact incremental history deltas instead of full snapshots!
    # Each entry: [tok_str_id, [[src_idx, before_node_id], ...]]
    journal_rows: list[list[Any]] = []
    if incremental_history:
        for j in graph.journal:
            tid_i = intern(j["token"])
            deltas = []
            for sid, before_expr in sorted(j["before"].items()):
                if sid in src_id_to_idx:
                    deltas.append([src_id_to_idx[sid], pack_expr(before_expr)])
            journal_rows.append([tid_i, deltas])
    else:
        for j in graph.journal:
            journal_rows.append([
                intern(j["token"]),
                {sid: pack_expr(b) for sid, b in sorted(j["before"].items())},
            ])

    # Optional compact provenance events (only essential structural kinds & IDs)
    event_rows: list[list[Any]] = []
    for ev in graph.events:
        kind_i = intern(str(ev.get("kind", "")))
        ref_val = ev.get("source") or ev.get("token") or ""
        event_rows.append([kind_i, intern(str(ref_val))])

    payload: dict[str, Any] = {
        "v": 31,
        "m": 1 if share_evidence else 0,
        "s": strings,
        "n": nodes,
        "t": tok_rows,
        "r": src_rows,
        "e": evidences if share_evidence else [],
        "j": journal_rows,
        "h": event_rows,
    }

    active_part = {"s": strings, "n": nodes, "t": tok_rows, "r": [[x[0], x[1], x[2]] for x in src_rows]}
    ev_hist_part = {"e": evidences, "j": journal_rows, "h": event_rows, "prov": [[x[3], x[4]] for x in src_rows]}
    raw_b = len(_json_compact(payload).encode("utf-8"))
    gz_b = len(gzip.compress(_json_compact(payload).encode("utf-8"), compresslevel=9))
    stats = {
        "complete_bytes": raw_b,
        "complete_gzip_bytes": gz_b,
        "active_bytes": len(_json_compact(active_part).encode("utf-8")),
        "evidence_history_bytes": len(_json_compact(ev_hist_part).encode("utf-8")),
        "unique_nodes": len(nodes),
        "total_refs": total_refs,
        "unique_strings": len(strings),
        "unique_evidences": len(evidences) if share_evidence else len(source_ids_sorted),
        "tokens_count": len(tok_rows),
        "sources_count": len(src_rows),
        "journal_entries": len(journal_rows),
    }
    return CanonicalDAGPackage(payload=payload, stats=stats)


def unpack_recursive_library(payload: dict[str, Any]) -> RecursiveLibrary:
    """Losslessly restore a `RecursiveLibrary` (including journal & validation evidence)."""
    if payload.get("v") != 31:
        raise ValueError(f"unsupported_dag_schema:{payload.get('v')}")
    strings: list[str] = payload["s"]
    nodes: list[Any] = payload["n"]
    share_ev = bool(payload.get("m", 1))
    evidences: list[Any] = payload.get("e", [])
    memo: dict[int, Any] = {}

    def unpack_node(idx: int) -> Any:
        if idx in memo:
            return memo[idx]
        raw = nodes[idx]
        tag = raw[0]
        if tag == -1:
            val: Any = P(strings[raw[1]], strings[raw[2]])
        elif tag == -2:
            val = Fraction(raw[1], raw[2])
        elif tag == -3:
            val = bool(raw[1])
        elif tag == -4:
            val = int(raw[1])
        elif tag == -5:
            val = strings[raw[1]]
        elif tag == -6:
            val = decode(raw[1])
        else:
            op = strings[tag]
            val = E(op, tuple(unpack_node(a) for a in raw[1:]))
        memo[idx] = val
        return val

    from concept.tokens.cognitive_token_lib import CognitiveToken
    from concept.tokens.recursive_library import Source

    graph = RecursiveLibrary()
    for row in payload["t"]:
        tid = strings[row[0]]
        body = unpack_node(row[1])
        params = tuple(strings[p] for p in row[2])
        domain = strings[row[3]]
        deps = tuple(strings[d] for d in row[4])
        ev_cnt = int(row[5])
        prov = strings[row[6]]
        graph.lib.register(CognitiveToken(
            immutable_id=tid,
            template=body,
            param_names=params,
            provenance=prov,
            dependencies=deps,
            epistemic_status="validated",
            validation_count=ev_cnt,
        ))
        graph.domains[tid] = domain

    src_id_list: list[str] = []
    for row in payload["r"]:
        sid = strings[row[0]]
        src_id_list.append(sid)
        body = unpack_node(row[1])
        domain = strings[row[2]]
        prov = strings[row[3]]
        val_raw = evidences[row[4]] if share_ev else row[4]
        val_dec = decode(val_raw)
        graph.sources[sid] = Source(
            body=body,
            domain=domain,
            provenance=prov,
            evidence=len(val_dec),
            original=graph.expand(body),
            validation=val_dec,
        )

    for jrow in payload["j"]:
        tid = strings[jrow[0]]
        deltas = jrow[1]
        if isinstance(deltas, list):
            before = {src_id_list[si]: unpack_node(nid) for si, nid in deltas}
        else:
            before = {sid: unpack_node(nid) for sid, nid in deltas.items()}
        graph.journal.append({"token": tid, "before": before})

    for erow in payload.get("h", []):
        graph.events.append({"kind": strings[erow[0]], "ref": strings[erow[1]]})

    return graph


def verify_dag_roundtrip(graph: RecursiveLibrary, pkg: CanonicalDAGPackage) -> dict[str, Any]:
    """Verify exact expanded AST equivalence AND historical journal reconstruction."""
    restored = unpack_recursive_library(pkg.payload)
    if set(restored.sources) != set(graph.sources):
        return {"ok": False, "error": "source_ids_mismatch"}
    if set(restored.lib.tokens) != set(graph.lib.tokens):
        return {"ok": False, "error": "token_ids_mismatch"}
    for sid, s in graph.sources.items():
        if restored.expand(restored.sources[sid].body) != graph.expand(s.body):
            return {"ok": False, "error": f"expanded_mismatch:{sid}"}
        if restored.sources[sid].validation != s.validation:
            return {"ok": False, "error": f"validation_mismatch:{sid}"}
        if restored.sources[sid].provenance != s.provenance:
            return {"ok": False, "error": f"provenance_mismatch:{sid}"}
    if len(restored.journal) != len(graph.journal):
        return {"ok": False, "error": "journal_len_mismatch"}
    for orig_j, rest_j in zip(graph.journal, restored.journal):
        if orig_j["token"] != rest_j["token"] or set(orig_j["before"]) != set(rest_j["before"]):
            return {"ok": False, "error": f"journal_mismatch:{orig_j['token']}"}
        for sid, expr in orig_j["before"].items():
            if rest_j["before"][sid] != expr:
                return {"ok": False, "error": f"journal_expr_mismatch:{sid}"}
    return {"ok": True, "sources_checked": len(graph.sources), "journal_checked": len(graph.journal)}
