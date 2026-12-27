"""Portable separation of active graph data and audit history without losing bytes."""
import json
import hashlib


def serialize(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def hash_text(value):
    return hashlib.sha256(value.encode()).hexdigest()


def split(graph):
    payload = graph.payload()
    active_nodes = {}
    def visit(n):
        if isinstance(n, dict):
            if set(n) == {"ref"}:
                ref = n["ref"]
                if ref not in active_nodes:
                    active_nodes[ref] = payload["nodes"][ref]
                    visit(active_nodes[ref])
            else:
                for v in n.values(): visit(v)
        elif isinstance(n, list):
            for v in n: visit(v)
    active_sources = {}
    archive_sources = {}
    for sid, s in payload["sources"].items():
        active_sources[sid] = {"body": s["body"], "domain": s["domain"]}
        archive_sources[sid] = {k:v for k,v in s.items() if k not in ("body", "domain")}
        visit(s["body"])
    for t in payload["tokens"].values(): visit(t["body"])
    active = {"schema": 1, "nodes": active_nodes, "sources": active_sources,
              "tokens": {k: {f:v for f,v in t.items() if f not in ("provenance","evidence")}
                         for k,t in payload["tokens"].items()}}
    archive = {"schema": 1, "nodes": {k:v for k,v in payload["nodes"].items() if k not in active_nodes},
               "sources": archive_sources,
               "tokens": {k: {f:v for f,v in t.items() if f in ("provenance","evidence")}
                          for k,t in payload["tokens"].items()},
               "journal": payload["journal"], "events": payload["events"],
               "active_sha256": hash_text(serialize(active))}
    return active, archive


def join(active, archive):
    if archive["active_sha256"] != hash_text(serialize(active)):
        raise ValueError("active_archive_mismatch")
    if set(active["nodes"]) & set(archive["nodes"]):
        raise ValueError("duplicate_nodes")
    if set(active["sources"]) != set(archive["sources"]) or set(active["tokens"]) != set(archive["tokens"]):
        raise ValueError("identity_mismatch")
    return {"schema": 1, "nodes": active["nodes"] | archive["nodes"],
            "sources": {k: v | archive["sources"][k] for k,v in active["sources"].items()},
            "tokens": {k: v | archive["tokens"][k] for k,v in active["tokens"].items()},
            "journal": archive["journal"], "events": archive["events"]}


def sizes(graph):
    a,b = split(graph)
    envelope = {"active": a, "archive": b}
    return {"active_bytes": len(serialize(a).encode()), "archive_bytes": len(serialize(b).encode()),
            "complete_bytes": len(serialize(envelope).encode()),
            "original_bytes": len(graph.serialized().encode()),
            "unshared_bytes": len(graph.serialized(False).encode()),
            "round_trip": join(a,b) == graph.payload()}
