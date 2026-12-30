"""All evaluated nodes use the production Boolean interpreter at 10ba197."""

import itertools
import json
import random
import time
import tracemalloc
from collections import Counter

from concept.tokens.recursive_library import E, encode, run_expression
from concept.tokens.cognitive_token_lib import CognitiveToken, CognitiveTokenLibrary


def var(x):
    return E("VAR", (x,))


def call(name, *args):
    return E("CALL", (name, *args))


def neg(x):
    return E("NOT", (x,))


def both(x, y):
    return E("AND", (x, y))


def register(lib, name, params, body):
    if name not in lib.tokens:
        lib.register(
            CognitiveToken(name, body, tuple(params), provenance="c94-circuit")
        )


def basic():
    lib = CognitiveTokenLibrary()
    a, b, c = map(var, "abc")
    for name, params, body in [
        ("not", "a", neg(a)),
        ("and", "ab", both(a, b)),
        ("or", "ab", neg(both(neg(a), neg(b)))),
        ("nand", "ab", neg(both(a, b))),
        ("nor", "ab", neg(call("or", a, b))),
        ("xor", "ab", both(call("or", a, b), call("nand", a, b))),
        ("eq", "ab", neg(call("xor", a, b))),
        ("mux", "abc", call("or", both(a, b), both(neg(a), c))),
        ("hs", "ab", call("xor", a, b)),
        ("hc", "ab", both(a, b)),
        ("fs", "abc", call("hs", call("hs", a, b), c)),
        ("fc", "abc", call("or", call("hc", a, b), call("hc", call("hs", a, b), c))),
    ]:
        register(lib, name, params, body)
    return lib


def word(prefix, width):
    return [var(prefix + str(i)) for i in range(width)]


def add(a, b, carry=False):
    bits = []
    for x, y in zip(a, b, strict=True):
        bits.append(call("fs", x, y, carry))
        carry = call("fc", x, y, carry)
    return bits, carry


def equal(a, b):
    z = True
    for x, y in zip(a, b, strict=True):
        z = both(z, call("eq", x, y))
    return z


def product(lib, width):
    a, b = word("a", width), word("b", width)
    acc = word("p", 2 * width)
    names = [v.args[0] for v in a + b + acc]
    outputs = []
    for bit in range(2 * width):
        for row in reversed(range(width)):
            partial = (
                [False] * row + [both(x, b[row]) for x in a] + [False] * (width - row)
            )
            nxt, _ = add(acc, partial)
            body = (
                nxt[bit]
                if row == width - 1
                else call(f"p{width}_{row + 1}_{bit}", *a, *b, *nxt)
            )
            register(lib, f"p{width}_{row}_{bit}", names, body)
        outputs.append(call(f"p{width}_0_{bit}", *a, *b, *([False] * len(acc))))
    return outputs


def programs(lib, w):
    a, b = word("a", w), word("b", w)
    plus, _ = add(a, b)
    diff, ge = add(a, list(map(neg, b)), True)
    eq = equal(a, b)
    gt = both(ge, neg(eq))
    inc, _ = add(a, [False] * w, True)
    # Three-way selection: gt -> subtract, equal -> increment, else add.
    branch = [
        call("mux", gt, x, call("mux", eq, y, z)) for x, y, z in zip(diff, inc, plus)
    ]
    return dict(
        add=plus,
        sub=diff,
        inc=inc,
        eq=[eq],
        gt=[gt],
        bitxor=[call("xor", x, y) for x, y in zip(a, b)],
        branch=branch,
        mul=product(lib, w),
    )


def refs(a, b, w):
    mask = (1 << w) - 1
    return dict(
        add=(a + b) & mask,
        sub=(a - b) & mask,
        inc=(a + 1) & mask,
        eq=int(a == b),
        gt=int(a > b),
        bitxor=a ^ b,
        branch=((a - b) if a > b else a + 1 if a == b else a + b) & mask,
        mul=a * b,
    )


def envword(a, b, w):
    return {
        prefix + str(i): bool((x >> i) & 1)
        for prefix, x in (("a", a), ("b", b))
        for i in range(w)
    }


def evaluate(expr, env, lib, hook=None):
    return run_expression(expr, env, lib, "logic", on_op=hook)


def evalword(bits, env, lib, hook=None):
    return sum(int(evaluate(root, env, lib, hook)) << i for i, root in enumerate(bits))


def state(lib):
    # FSM: serial input increments modulo four on a pulse, otherwise retains value.
    bits = word("a", 2)
    inc = add(bits, [False] * 2, True)[0]
    nxt = [call("mux", var("pulse"), y, x) for x, y in zip(bits, inc)]
    store = call("mux", var("write"), var("data"), var("old"))
    traces = []
    for s in itertools.product([False, True], repeat=5):
        v = 0
        trace = [v]
        for pulse in s:
            env = envword(v, 0, 2) | {"pulse": pulse}
            v = evalword(nxt, env, lib)
            trace.append(v)
        assert trace == [sum(s[:i]) % 4 for i in range(6)]
        traces.append([s, trace])
    latch = []
    for old, data, write in itertools.product([False, True], repeat=3):
        val = evaluate(store, dict(old=old, data=data, write=write), lib)
        assert val == (data if write else old)
        latch.append([old, data, write, val])
    return dict(bit_updates=latch, counter_traces=traces, edges=160)


def main():
    rng = random.Random(9424)
    lib = basic()
    tables = {}
    expected = {
        "not": "10",
        "and": "0001",
        "or": "0111",
        "xor": "0110",
        "eq": "1001",
        "nand": "1110",
        "nor": "1000",
        "mux": "01010011",
        "hs": "0110",
        "hc": "0001",
        "fs": "01101001",
        "fc": "00010111",
    }
    for name, tok in lib.tokens.items():
        rows = list(itertools.product([False, True], repeat=len(tok.param_names)))
        out = "".join(
            str(int(evaluate(tok.template, dict(zip(tok.param_names, v)), lib)))
            for v in rows
        )
        assert out == expected[name], (name, out)
        tables[name] = dict(
            inputs=tok.param_names, code=encode(tok.template), outputs=out
        )
    data = dict(gates=tables, state=state(lib), arithmetic=[])
    for w, count in ((1, None), (2, None), (3, None), (6, 10)):
        lib = basic()
        start = time.process_time_ns()
        ops = programs(lib, w)
        build = time.process_time_ns() - start
        pairs = (
            list(itertools.product(range(1 << w), repeat=2))
            if count is None
            else [(rng.randrange(1 << w), rng.randrange(1 << w)) for _ in range(count)]
        )
        pairs += [] if count is None else [(63, 63), (0, 63), (63, 0)]
        start = time.process_time_ns()
        refs_by_pair = [refs(a, b, w) for a, b in pairs]
        ref_cpu = time.process_time_ns() - start
        start = time.process_time_ns()
        for (a, b), ref in zip(pairs, refs_by_pair):
            env = envword(a, b, w)
            actual = {k: evalword(v, env, lib) for k, v in ops.items()}
            assert actual == ref, (w, a, b, actual, ref)
        cpu = time.process_time_ns() - start
        env = envword(1, 1, w)
        profile = {}
        for k, v in ops.items():
            counts = Counter()

            def on_op(op, depth):
                counts[op] += 1

            evalword(v, env, lib, on_op)
            profile[k] = counts
        tracemalloc.start()
        evalword(ops["mul"], env, lib)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        bodies = {k: (t.param_names, encode(t.template)) for k, t in lib.tokens.items()}
        serialized = json.dumps(
            [bodies, {k: [encode(r) for r in roots] for k, roots in ops.items()}],
            separators=(",", ":"),
        )
        data["arithmetic"].append(
            dict(
                width=w,
                inputs=pairs,
                checks=len(pairs) * len(ops),
                cpu_ns=cpu,
                build_ns=build,
                ref_ns=ref_cpu,
                encoded_bytes=len(serialized),
                mul_peak_runtime_bytes=peak,
                nodes_evaluated=profile,
            )
        )
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
