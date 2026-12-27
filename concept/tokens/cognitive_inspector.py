"""Read-only views of recorded execution, provenance and explicitly labeled replays."""

from collections import Counter
import time

from concept.quantitative.engine import eval_math_expr
from concept.tokens.recursive_library import encode, references


class CognitiveInspector:
    def __init__(self, graph):
        self.graph = graph

    def execute(self, expression, env, detail="summary"):
        if detail not in ("none", "summary", "full"):
            raise ValueError("invalid_detail")
        start = time.perf_counter()
        counts = Counter()
        roots, stack = [], []

        def operation(op, depth):
            counts[op] += 1
            if detail == "full" and op != "CALL":
                (stack[-1]["children"] if stack else roots).append({"kind": "primitive", "operation": op})

        def event(kind, tid, value):
            if kind == "enter":
                node = {"kind": "call", "token": tid, "bindings": dict(value), "children": []}
                (stack[-1]["children"] if stack else roots).append(node)
                stack.append(node)
            else:
                node = stack.pop()
                node["result"] = value

        if detail == "none":
            result = eval_math_expr(expression, env, self.graph.lib, _max_depth=64)
        else:
            result = eval_math_expr(expression, env, self.graph.lib, _max_depth=64,
                                    _on_op=operation, _on_event=event)
        return {"kind": "recorded_execution", "expression": encode(expression), "inputs": dict(env),
                "result": result, "counts": dict(counts), "tree": roots,
                "seconds": time.perf_counter() - start, "detail": detail}

    def provenance(self, identity):
        if identity in self.graph.sources:
            s = self.graph.sources[identity]
            return {"identity": identity, "domain": s.domain, "provenance": s.provenance,
                    "validation_count": s.evidence, "body": encode(s.body),
                    "evidence": encode(s.validation), "dependencies": references(s.body)}
        t = self.graph.lib.tokens[identity]
        return {"identity": identity, "domain": self.graph.domains[identity],
                "provenance": t.provenance, "validation_count": t.validation_count,
                "body": encode(t.template), "dependencies": references(t.template)}

    def decomposition(self, identity, depth=1):
        def visit(tid, remaining, seen):
            if tid in seen:
                return {"identity": tid, "error": "cycle"}
            node = self.provenance(tid)
            if remaining > 0:
                node["children"] = [visit(d, remaining - 1, seen | {tid}) for d in node["dependencies"]]
            return node
        return visit(identity, depth, set())

    def history(self, identity=None):
        return [e for e in self.graph.events if identity is None or e.get("source") == identity
                or e.get("token") == identity or identity in e.get("sources", ())]

    def counterfactual(self, expression, changed_inputs):
        result = self.execute(expression, changed_inputs, "full")
        result["kind"] = "counterfactual_replay"
        return result

    @staticmethod
    def profile(record):
        return {"kind": record["kind"], "operations": record["counts"], "seconds": record["seconds"]}


def separating_query(expressions, inputs, library):
    """Propose an informative external observation without treating predictions as evidence."""
    for env in inputs:
        predictions = [eval_math_expr(e, env, library, _max_depth=64) for e in expressions]
        if len({repr(p) for p in predictions}) > 1:
            return {"status": "needs_external_evidence", "input": env, "predictions": predictions}
    return {"status": "no_separating_input", "input": None, "predictions": []}


def verify_query(proposal, oracle):
    if proposal["status"] != "needs_external_evidence":
        raise ValueError("no_query")
    actual = oracle(proposal["input"])
    return {"kind": "external_verification", "input": proposal["input"], "observed": actual,
            "compatible_candidates": [i for i, p in enumerate(proposal["predictions"]) if p == actual]}


def main():
    import argparse
    import json
    from pathlib import Path
    from concept.quantitative.engine import MathError
    from concept.tokens.anti_unify import ExprNode
    from concept.tokens.recursive_library import RecursiveLibrary, decode

    parser = argparse.ArgumentParser(description="Inspect a saved Concept graph or learner state")
    parser.add_argument("state")
    parser.add_argument("mode", choices=("provenance", "decomposition", "history", "execute", "counterfactual", "profile"))
    parser.add_argument("--identity")
    parser.add_argument("--inputs", default="{}")
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--detail", choices=("none", "summary", "full"), default="full")
    args = parser.parse_args()
    raw = json.loads(Path(args.state).read_text())
    learner_events = raw.get("learner", {}).get("events", [])
    if "active" in raw and "archive" in raw:
        from concept.tokens.canonical_storage import join
        raw = join(raw["active"], raw["archive"])
    graph = RecursiveLibrary.restore(json.dumps(raw.get("graph", raw)))
    inspector = CognitiveInspector(graph)
    if args.mode == "history":
        result = inspector.history(args.identity) + [
            e for e in learner_events if args.identity is None or
            e.get("source") == args.identity or e.get("token") == args.identity
        ]
    elif args.mode == "provenance":
        result = inspector.provenance(args.identity)
    elif args.mode == "decomposition":
        result = inspector.decomposition(args.identity, args.depth)
    else:
        env = decode(json.loads(args.inputs))
        if args.identity in graph.sources:
            source = graph.sources[args.identity]
            if source.domain != "number":
                parser.error("Execution inspection currently supports numeric sources")
            expression = source.body
        elif args.identity in graph.lib.tokens and graph.domains[args.identity] == "number":
            token = graph.lib.tokens[args.identity]
            expression = ExprNode("CALL", (args.identity, *(env[p] for p in token.param_names)))
        else:
            parser.error("A numeric source or definition identity is required")
        result = (inspector.counterfactual(expression, env) if args.mode == "counterfactual"
                  else inspector.execute(expression, env, args.detail))
        if args.mode == "profile":
            result = inspector.profile(result)
    def safe(value):
        if isinstance(value, MathError):
            return {"error": value.reason}
        if isinstance(value, dict):
            return {k: safe(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [safe(v) for v in value]
        return encode(value)
    print(json.dumps(safe(result), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
