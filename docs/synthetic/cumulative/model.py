"""Canonical executable definitions and a goal-directed bound recipe evaluator."""

from collections import Counter
from fractions import Fraction
from pathlib import Path
import json, sys, copy
from kernel import HOST, Unavailable
from resource_route import validate_edges

ROOT = Path(__file__).resolve().parent
SOLUTION_DOMAINS = {
    "solution:kg": "positive",
    "solution:m3/s": "nonnegative",
    "solution:W": "nonnegative",
    "solution:s": "nonnegative",
}


def validate_value(kind, value):
    if kind == "bool":
        valid = type(value) is bool
    elif kind == "id":
        valid = type(value) is str
    elif kind == "index":
        valid = type(value) is int
    elif kind == "state_problem":
        valid = (
            isinstance(value, dict)
            and {"bounds", "initial", "actions", "goal", "deadline"} <= value.keys()
        )
    elif kind == "state_plan":
        valid = (
            isinstance(value, (list, tuple))
            and bool(value)
            and (
                (value[0] in ("unknown", "infeasible", "exhausted") and len(value) == 1)
                or (
                    value[0] in ("optimal", "feasible", "feasible_exhausted")
                    and len(value) == 4
                    and type(value[1]) is int
                    and value[1] >= 0
                    and isinstance(value[2], (list, tuple))
                    and isinstance(value[3], (list, tuple))
                )
            )
        )
    elif kind == "resource_graph":
        return validate_edges(value)
    elif kind == "resource_route":
        tags = ("infeasible", "unknown", "optimal", "feasible")
        valid = (
            isinstance(value, (list, tuple))
            and bool(value)
            and value[0] in tags
            and (
                len(value) == 1
                if value[0] in tags[:2]
                else len(value) == 4
                and all(type(v) is int and v >= 0 for v in value[1:3])
                and isinstance(value[3], (list, tuple))
                and all(type(v) is str for v in value[3])
            )
        )
    elif kind == "graph":
        valid = isinstance(value, (tuple, list)) and all(
            isinstance(r, (tuple, list))
            and len(r) == 3
            and type(r[0]) is str
            and type(r[1]) is str
            and type(r[2]) is int
            and r[2] >= 0
            for r in value
        )
    elif kind == "objects":
        valid = isinstance(value, (tuple, list)) and all(
            isinstance(r, (tuple, list)) and len(r) >= 2 and type(r[0]) is str
            for r in value
        )
        valid = valid and len({r[0] for r in value}) == len(value)
    elif kind == "route":
        valid = value is None or (
            isinstance(value, (tuple, list))
            and len(value) == 2
            and type(value[0]) is int
            and value[0] >= 0
            and isinstance(value[1], (tuple, list))
            and bool(value[1])
            and all(type(x) is str for x in value[1])
        )
    elif kind in SOLUTION_DOMAINS:
        domain = SOLUTION_DOMAINS[kind]
        valid = False
        if isinstance(value, (list, tuple)) and value:
            tag, *payload = value
            if tag == "empty":
                valid = not payload
            elif tag == "domain":
                valid = payload == [domain]
            elif tag == "singleton" and len(payload) == 1:
                number = decode(payload[0])
                valid = (
                    type(number) in (int, Fraction)
                    and number >= 0
                    and (domain == "nonnegative" or number > 0)
                )
    elif kind in ("solution", "pair"):
        valid = isinstance(value, (tuple, list))
    elif kind in {
        "scalar",
        "kg",
        "m/s2",
        "m/s",
        "m",
        "m2",
        "m3",
        "m3/s",
        "s",
        "N",
        "N*m",
        "V",
        "A",
        "ohm",
        "W",
        "J",
    }:
        valid = type(value) in (int, Fraction)
    else:
        raise ValueError(f"unknown type {kind}")
    if not valid:
        raise ValueError(f"bad {kind} value {value!r}")
    return value


class Model:
    def __init__(self, records):
        self.records = {}
        for row in records:
            key = row["id"]
            if key in self.records or row["version"] != 1 or not row["evidence"]:
                raise ValueError(f"invalid record {key}")
            self.records[key] = copy.deepcopy(row)
        for key, row in self.records.items():
            used = set()

            def validate(expr):
                op, *xs = expr
                if op == "arg":
                    if (
                        len(xs) != 1
                        or type(xs[0]) is not int
                        or not 0 <= xs[0] < len(row["inputs"])
                    ):
                        raise ValueError("bad argument")
                elif op == "literal":
                    if len(xs) != 1 or type(xs[0]) not in (int, bool):
                        raise ValueError("bad literal")
                else:
                    target, *args = xs
                    if op == "host":
                        arity = HOST[target][0]
                    elif op == "call":
                        arity = len(self.records[target]["inputs"])
                        used.add(target)
                    else:
                        raise ValueError(f"bad operation {op}")
                    if len(args) != arity:
                        raise ValueError("arity mismatch")
                    for a in args:
                        validate(a)

            validate(row["body"])
            if used != set(row["dependencies"]):
                raise ValueError(f"incomplete dependencies {key}")
        done = set()
        visiting = set()

        def visit(k):
            if k in visiting:
                raise ValueError("dependency cycle")
            if k in done:
                return
            visiting.add(k)
            for child in self.records[k]["dependencies"]:
                visit(child)
            visiting.remove(k)
            done.add(k)

        for k in self.records:
            visit(k)
        for k, row in self.records.items():
            for args, want in row["evidence"]:
                if json.dumps(
                    encode(self.call(k, *args)), sort_keys=True
                ) != json.dumps(want, sort_keys=True):
                    raise ValueError(f"evidence failed: {k}")

    def call(self, key, *args, counter=None):
        r = self.records[key]
        if len(args) != len(r["inputs"]):
            raise ValueError(f"bad bindings {key}")
        for unit, value in zip(r["inputs"], args):
            validate_value(unit, value)
        if counter is not None:
            counter[key] += 1

        def compute(e):
            op, *xs = e
            if op == "arg":
                return args[xs[0]]
            if op == "literal":
                return xs[0]
            target, *children = xs
            values = [compute(child) for child in children]
            return (
                HOST[target][1](*values)
                if op == "host"
                else self.call(target, *values, counter=counter)
            )

        return validate_value(r["output"], compute(r["body"]))

    def export(self, roots=None):
        pending = list(self.records if roots is None else roots)
        expanded = set()
        while pending:
            k = pending.pop()
            if k in expanded:
                continue
            expanded.add(k)
            pending.extend(self.records[k]["dependencies"])
        return copy.deepcopy([self.records[k] for k in sorted(expanded)])

    def solve(self, problem, *, memo=True, trace=True):
        rows = problem["steps"]
        definitions = {r["out"]: r for r in rows}
        # Multiple producers require an explicit alternative representation.
        if (
            len(definitions) != len(rows)
            or definitions.keys() & problem["facts"].keys()
        ):
            raise ValueError("single producer per binding required")
        facts = {
            k: (entry[0], validate_value(entry[0], decode(entry[1])))
            for k, entry in problem["facts"].items()
        }
        memory = dict(facts)
        visiting = set()
        calls = Counter()
        events = []

        def need(key):
            if key in memory:
                return memory[key]
            if key in visiting:
                raise ValueError("cyclic investigation")
            if key not in definitions:
                raise Missing(key)
            visiting.add(key)
            step = definitions[key]
            signature = self.records[step["concept"]]
            args = [need(x) for x in step["in"]]
            if [t for t, v in args] != signature["inputs"]:
                raise ValueError(f"unit/type mismatch at {key}")
            result = (
                signature["output"],
                self.call(step["concept"], *[v for t, v in args], counter=calls),
            )
            visiting.remove(key)
            if memo:
                memory[key] = result
            if trace:
                events.append((key, step["concept"], encode(result[1])))
            return result

        values = {}
        try:
            for k in problem["goals"]:
                values[k] = encode(need(k)[1])
            return dict(
                status="evaluated", values=values, trace=events, calls=dict(calls)
            )
        except Missing as e:
            return dict(
                status="unknown",
                missing=e.args[0],
                values=values,
                trace=events,
                calls=dict(calls),
            )
        except Unavailable as e:
            return dict(
                status="blocked",
                reason=e.args[0],
                values=values,
                trace=events,
                calls=dict(calls),
            )


class Missing(Exception):
    pass


def decode(x):
    if isinstance(x, dict) and set(x) == {"fraction"}:
        a, b = x["fraction"]
        if type(a) is not int or type(b) is not int or b == 0:
            raise ValueError("invalid exact rational")
        return Fraction(a, b)
    return x


def encode(x):
    if isinstance(x, Fraction):
        return (
            x.numerator
            if x.denominator == 1
            else {"fraction": [x.numerator, x.denominator]}
        )
    if isinstance(x, (tuple, list)):
        return [encode(y) for y in x]
    return x


def load(domain=None):
    manifest = json.loads((ROOT / "manifest.json").read_text())
    records = [r for p in manifest["packs"] for r in json.loads((ROOT / p).read_text())]
    result = Model(records)
    if domain is None:
        return result
    roots = [r["id"] for r in records if r["id"].split(".")[0] == domain]
    if not roots:
        raise ValueError(f"unknown domain {domain}")
    return selection(result, roots)


def selection(model, roots):
    return Model(model.export(roots))


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    lib = load(args[0] if command == "inspect" and args else None)
    if command == "inspect":
        result = lib.export()
    elif command == "export":
        result = lib.export(args or None)
    elif command == "solve":
        if len(args) not in (1, 2) or len(args) == 2 and args[1] != "--compact":
            raise SystemExit("usage: model.py solve FILE [--compact]")
        result = lib.solve(json.loads(Path(args[0]).read_text()), trace=len(args) == 1)
    else:
        raise SystemExit(
            "usage: model.py inspect [domain] | export [IDs] | solve FILE [--compact]"
        )
    print(json.dumps(result, indent=2))
