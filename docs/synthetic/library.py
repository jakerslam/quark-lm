"""Research interchange for finite scoped definitions. No arbitrary Python imports."""
from __future__ import annotations
import copy
import json
import operator
from pathlib import Path

ROOT = Path(__file__).parent
KERNEL = {
    "add": operator.add,
    "sub": operator.sub,
    "mul": operator.mul,
    "le": operator.le,
    "eq": operator.eq,
}

def read(path):
    return json.loads(Path(path).read_text())

class Library:
    def __init__(self):
        self.records = {}

    def import_records(self, incoming):
        staged = copy.deepcopy(self.records)
        for item in incoming:
            record = copy.deepcopy(item)
            key = record["id"]
            if key in staged and staged[key] != record:
                raise ValueError(f"incompatible definition for {key}")
            staged[key] = record
        other = Library()
        other.records = staged
        for key, item in staged.items():
            if item.get("status") != "supplied_checked" or item.get("version") != 1:
                raise ValueError(f"unsupported evidence or version for {key}")
            if not item["evidence"]:
                raise ValueError(f"missing finite checks for {key}")
            other.check_shape(key, ())
            for args, expected in item["evidence"]:
                actual = other.call(key, *args)
                if actual != expected or type(actual) is not type(expected):
                    raise ValueError(f"failed finite check for {key}")
        self.records = staged

    def check_shape(self, key, path):
        if key in path:
            raise ValueError(f"cyclic definition for {key}")
        r = self.records[key]
        used = set()

        def check(expr):
            kind, *args = expr
            if kind == "arg":
                (i,) = args
                if type(i) is not int or not 0 <= i < len(r["inputs"]):
                    raise ValueError(f"invalid argument {i} in {key}")
            elif kind == "literal":
                (v,) = args
                if type(v) not in (int, bool):
                    raise ValueError(f"unsafe literal in {key}")
            elif kind == "if":
                test, yes, no = args
                for child in (test, yes, no):
                    check(child)
            elif kind in ("kernel", "call"):
                target, *children = args
                if kind == "kernel":
                    if target not in KERNEL or len(children) != 2:
                        raise ValueError(f"invalid kernel call in {key}")
                else:
                    if target not in self.records or len(children) != len(self.records[target]["inputs"]):
                        raise ValueError(f"missing dependency or arity mismatch in {key}")
                    used.add(target)
                for child in children:
                    check(child)
            else:
                raise ValueError(f"invalid expression in {key}")
        check(r["body"])
        if used != set(r["dependencies"]):
            raise ValueError(f"inconsistent dependency manifest for {key}")
        for dependency in used:
            self.check_shape(dependency, (*path,key))

    def call(self, key, *values):
        record = self.records[key]
        if len(values) != len(record["inputs"]):
            raise ValueError(f"arity mismatch for {key}")
        for value, bounds in zip(values, record["inputs"]):
            if type(value) is not int or not bounds[0] <= value <= bounds[1]:
                raise ValueError(f"outside checked input scope for {key}")

        def evaluate(expr):
            kind, *args = expr
            if kind == "arg":
                return values[args[0]]
            if kind == "literal":
                return args[0]
            if kind == "if":
                test, yes, no = args
                condition = evaluate(test)
                if type(condition) is not bool:
                    raise ValueError("conditional requires Boolean evidence")
                return evaluate(yes if condition else no)
            target, *children = args
            operands = [evaluate(child) for child in children]
            if kind == "kernel":
                return KERNEL[target](*operands)
            return self.call(target,*operands)
        return evaluate(record["body"])

    def export(self, ids):
        result = {}
        pending = list(ids)
        while pending:
            key = pending.pop()
            if key in result:
                continue
            r = self.records[key]
            result[key] = r
            pending.extend(r["dependencies"])
        return copy.deepcopy([result[key] for key in sorted(result)])

def load_model(name):
    manifest = read(ROOT / "manifests" / f"{name}.json")
    source = Library()
    # This is a portable subset view of the experimental canonical definitions.
    for pack in manifest["packs"]:
        source.import_records(read(ROOT / "knowledge" / f"{pack}.json"))
    model = Library()
    model.import_records(source.export(manifest["concepts"]))
    return model
