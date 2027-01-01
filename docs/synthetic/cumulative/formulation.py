"""Resolve supplied semantic roles and execute through the canonical evaluator."""

from collections import defaultdict
import json
from pathlib import Path

from kernel import OutsideScope
from model import decode, load, validate_value


def catalog(model, rows=None):
    if rows is None:
        rows = json.loads(Path(__file__).with_name("roles.json").read_text())
    rules, kinds = {}, {}
    for out, name, *inputs in rows:
        spec = model.records[name]
        producer = (name, inputs)
        if len(inputs) != len(spec["inputs"]) or producer in rules.get(out, ()):
            raise ValueError("duplicate producer or mismatched arity")
        rules.setdefault(out, []).append(producer)
        for role, kind in zip([out, *inputs], [spec["output"], *spec["inputs"]]):
            if kinds.setdefault(role, kind) != kind:
                raise ValueError("incompatible role")
    return rules, kinds


def observations(request, rules, kinds):
    facts = defaultdict(list)
    identities = set()
    for fact in request["facts"]:
        key, role, kind, value = (fact[k] for k in ("id", "role", "type", "value"))
        if type(key) is not str or key in identities or key.startswith("derived:"):
            raise ValueError("duplicate or reserved identity")
        if role is not None and type(role) is not str:
            raise ValueError("invalid role")
        identities.add(key)
        if value is not None:
            validate_value(kind, decode(value))
        if role in kinds and kinds[role] != kind:
            raise ValueError("wrong role type")
        if role in rules:
            raise ValueError("derived roles cannot be supplied as facts")
        facts[role].append((key, kind, value))
    return facts


class Unresolved(Exception):
    pass


def observed(facts, role):
    entries = facts.get(role, ())
    if len(entries) > 1:
        raise Unresolved("ambiguous", role)
    if not entries or entries[0][2] is None:
        raise Unresolved("unknown", role)
    return entries[0]


def formulate(model, request, registry=None):
    rules, kinds = catalog(model) if registry is None else registry
    goal = request["objective"]
    if goal not in rules:
        return dict(status="unsupported", requirement=goal)
    facts = observations(request, rules, kinds)
    order = {}
    active = set()

    def visit(role):
        if role in active:
            raise ValueError("cyclic role dependency")
        if role in order or role not in rules:
            return
        active.add(role)
        for _, inputs in rules[role]:
            for dependency in inputs:
                visit(dependency)
        active.remove(role)
        order[role] = rules[role]

    visit(goal)
    if any(len(producers) > 1 for producers in order.values()):
        return dict(status="alternatives", goal=goal, order=order, facts=facts)

    bindings, resolved, steps = {}, {}, []

    def need(role):
        if role not in resolved:
            if role in order:
                (name, inputs), = order[role]
                key = "derived:" + role
                steps.append({"out": key, "concept": name, "in": [need(r) for r in inputs]})
            else:
                key, kind, value = observed(facts, role)
                bindings[key] = [kind, value]
            resolved[role] = key
        return resolved[role]

    try:
        target = need(goal)
    except Unresolved as error:
        status, requirement = error.args
        return dict(status=status, requirement=requirement, candidates=len(order))
    return dict(status="formulated", candidates=len(order),
                recipe=dict(facts=bindings, steps=steps, goals=[target]))


def evaluate_alternatives(model, plan):
    # Settle each relevant role once. Compare intermediate values before they
    # can be hidden by a downstream threshold or other many-to-one operation.
    settled, receipts = {}, {}
    for role, producers in plan["order"].items():
        values, issues, attempts = [], [], []
        for name, inputs in producers:
            args, blockers = [], []
            for dependency in inputs:
                try:
                    if dependency in settled:
                        status, payload = settled[dependency]
                        if status != "verified":
                            raise Unresolved(status, dependency)
                        args.append(payload)
                    else:
                        _, kind, value = observed(plan["facts"], dependency)
                        args.append([kind, value])
                except Unresolved as error:
                    blockers.append(error.args[0])
            if blockers:
                issues.extend(blockers)
                continue
            keys = [str(i) for i in range(len(args))]
            recipe = dict(facts=dict(zip(keys, args)), goals=[role],
                          steps=[{"out": role, "concept": name, "in": keys}])
            try:
                answer = model.solve(recipe)
                if answer["status"] != "evaluated":
                    issues.append("blocked")
                    attempts.append({"recipe": recipe, "answer": answer})
                    continue
                value = answer["values"][role]
                attempts.append({"recipe": recipe, "answer": answer})
                values.append(value)
            except OutsideScope as error:
                issues.append("blocked")
                attempts.append({"recipe": recipe, "blocked": str(error)})
        if ("inconsistent" in issues or any(v != values[0] for v in values)
                or (values and "blocked" in issues)):
            result = ("inconsistent", None)
        elif "ambiguous" in issues:
            result = ("ambiguous", None)
        elif values:
            result = ("verified", [model.records[producers[0][0]]["output"], values[0]])
        else:
            result = ("blocked" if "blocked" in issues else "unknown", None)
        settled[role] = result
        receipts[role] = attempts
    status, payload = settled[plan["goal"]]
    return dict(status=status, values={plan["goal"]: payload[1]} if payload else {},
                attempts=receipts)


def execute(model, result):
    if result["status"] == "alternatives":
        return evaluate_alternatives(model, result)
    if result["status"] == "formulated":
        try:
            return dict(result, answer=model.solve(result["recipe"]))
        except OutsideScope as error:
            return dict(result, status="blocked", reason=str(error))
    return result


def solve(model, request, registry=None):
    result = execute(model, formulate(model, request, registry))
    assumptions = request.get("assumptions", [])
    if not isinstance(assumptions, list) or not all(type(a) is str and a for a in assumptions):
        raise ValueError("assumptions must be named")
    if assumptions and (result["status"] == "verified"
                        or result.get("answer", {}).get("status") == "evaluated"):
        return dict(result, status="conditional", assumptions=assumptions)
    return result


if __name__ == "__main__":
    import sys
    print(json.dumps(solve(load(), json.loads(Path(sys.argv[1]).read_text())), indent=2))
