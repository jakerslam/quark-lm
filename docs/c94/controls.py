import json
from itertools import product
from circuits import both, neg, var, evaluate, basic, call, E
from tape import execute, compile_tm


# Exhaust the closure of binary truth vectors under each gate subset.
def closure(ops):
    seen = {0, 15, 3, 5}
    while True:
        old = seen.copy()
        for a, b in product(old, repeat=2):
            if "AND" in ops:
                seen.add(a & b)
            if "NOT" in ops:
                seen.add(15 ^ a)
            if "OR" in ops:
                seen.add(a | b)
        if seen == old:
            return sorted(seen)


data = {s: closure(s) for s in ("AND NOT", "AND OR", "NOT", "AND", "OR NOT")}
assert list(map(len, data.values())) == [16, 6, 6, 5, 16]
a, b = var("a"), var("b")
inline = neg(both(neg(both(a, neg(b))), neg(both(neg(a), b))))
lib = basic()
for x, y in product((True, False), repeat=2):
    env = dict(a=x, b=y)
    assert (
        evaluate(inline, env, None) == evaluate(call("xor", a, b), env, lib) == (x != y)
    )
try:
    evaluate(call("mux", True, True, E("BAD", ())), {}, lib)
except ValueError as e:
    data["eager"] = str(e)
else:
    raise AssertionError
try:
    compile_tm({}, ["q"])
except ValueError as e:
    data["partial"] = str(e)
else:
    raise AssertionError
roots = compile_tm({("q", 0): ("H", 1, 1), ("q", 1): ("q", 0, 1)}, ["q"])
for fuel in [0, 1, 2, 3]:
    tr = execute(roots, dict(q=True, H=False), 0, {0, 1}, fuel)
    data["fuel" + str(fuel)] = tr
    assert (tr[-1][0] == ("H",)) == (fuel == 3)
print(json.dumps(data, indent=2))
