"""One bounded direction-word enumerator, with or without learned operand access."""

import json
from collections import Counter
from itertools import product
from random import Random
from time import perf_counter_ns as now
import tracemalloc
from .tasks import make, SEEDS
from ..astra62.pressure import Learner, E, r, task
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.recursive_library import digest


def acquire(s):
    rng = Random(s)
    queue = [1, 2, "sym", "origin", "destination", 4]
    rng.shuffle(queue)
    problems = [(str(rng.getrandbits(44)), task(s + 1000, k)) for k in queue]
    start = now()
    lr = Learner(incremental=True)
    results = []
    while problems:
        failed = []
        for name, (tr, val, test) in problems:
            pos, neg = ([(n, e) for n, e, b in tr if b == v] for v in (True, False))
            res = lr.resolve(
                dict(
                    input_rel_name=name,
                    pos_graphs=pos,
                    neg_graphs=neg,
                    validation_graphs=val,
                    max_depth=2,
                )
            )
            tid = res.get("statement_id") or res.get("token_id")
            if tid:
                tok = lr.graph.lib.tokens[tid]
                audited = all(
                    r.eval_rel_expr(tok.template, {tok.param_names[0]: e}, n, False)
                    == b
                    for n, e, b in test
                )
            else:
                audited = None
                failed.append((name, (tr, val, test)))
            results.append(
                dict(status=res["status"], tid=tid, audit=audited, exams=res["exams"])
            )
        if len(failed) == len(problems):
            break
        problems = failed
    snap = lr.serialize()
    fork = Learner.restore(snap)
    fork.dep_ledger.revise_on_contradiction(next(iter(fork.graph.lib.tokens)))
    return lr, snap, dict(ns=now() - start, bytes=len(snap.encode()), attempts=results)


def word(expr):
    if expr.op == "REL":
        return (1,)
    if expr.op == "CONV":
        return tuple(-i for i in reversed(word(expr.args[0])))
    if expr.op == "COMP":
        return word(expr.args[0]) + word(expr.args[1])
    raise ValueError(expr.op)


def retrieve(lr, mode, mask):
    if lr is None:
        return []
    props = [
        t
        for t in r.rel_tokens_in_lib(lr.graph)
        if t.template.op == "SUBSET"
        and t.immutable_id not in mask
        and len(t.param_names) == 1
        and not lr.dep_ledger.scopes.get(t.immutable_id)
    ]
    if mode == "shallow":
        props = sorted(
            props,
            key=lambda t: (
                t.template.args[0].op != "COMP",
                t.template.args[1].op != "REL",
                -t.validation_count,
                t.immutable_id,
            ),
        )[:2]
    out = []
    for t in props:
        rhs = t.template.args[1]
        if rhs.op == "REL":
            continue
        if mode == "exact" and len(r._checked_steps(lr, t.immutable_id, "")) < 2:
            continue
        out.append((word(rhs), t.immutable_id))
    return out


def term(seq, names):
    if len(seq) == 1:
        x = E("REL", (names[abs(seq[0]) - 1],))
        return x if seq[0] > 0 else E("CONV", (x,))
    i = len(seq) // 2
    return E("COMP", (term(seq[:i], names), term(seq[i:], names)))


def search(train, parents, mode, s, metrics, ops):
    names = sorted(train[0][1])
    # Parent and primitive atoms have the same one-slot cost. No target-specific ordering.
    vocab = {}
    for j in range(1, len(names) + 1):
        for w, tid in [((1,), None), *parents]:
            seq = tuple(j * b for b in w)
            for v in [seq, tuple(-x for x in reversed(seq))]:
                vocab.setdefault(v, tid)
    atoms = sorted(vocab)
    if mode == "shuffle":
        Random(s).shuffle(atoms)
    caches = [{} for _ in train]
    seen = set()
    signature = []
    bound = None
    if mode == "requirements":
        n, env, _ = next(row for row in train if not row[2])
        bound = []
        for j in range(1, len(names) + 1):
            e = env[names[j - 1]]
            bound.append(({a for a, b in e}, {b for a, b in e}))
    for depth in range(1, 9):
        for tokens in product(atoms, repeat=depth):
            seq = sum(tokens, ())
            # Optional post-freeze subtraction. Transitivity and symmetry
            # are both invariant to conversing the complete relation.
            if mode == "converse" and tuple(-x for x in reversed(seq)) in seen:
                continue
            if seq in seen:
                continue
            seen.add(seq)
            if bound:

                def ends(j):
                    return bound[abs(j) - 1][:: 1 if j > 0 else -1]

                if any(ends(a)[1].isdisjoint(ends(b)[0]) for a, b in zip(seq, seq[1:])):
                    metrics["precluded"] += 2
                    if len(seen) >= 64:
                        return None
                    continue
            path = term(seq, names)
            for op in ("COMP", "CONV"):
                left = E(op, (path, path) if op == "COMP" else (path,))
                expr = E("SUBSET", (left, path))
                signature.append((op, seq))
                metrics["constructed"] += 1
                t = now()
                fit = all(
                    r._eval_rel(expr, env, n, cache, ops) == b
                    for (n, env, b), cache in zip(train, caches)
                )
                metrics["execute"] += now() - t
                if fit:
                    metrics["stream"] = digest(signature)
                    return expr, sorted({vocab[a] for a in tokens if vocab[a]}), tokens
            if len(seen) >= 64:
                metrics["stream"] = digest(signature)
                return None


def run_one(lr, snap, parts, mode, s, mask=(), profile=False, on_validated=None):
    train, val, audit = parts
    info = Counter(constructed=0, execute=0)
    ops = Counter() if profile else None
    start = now()
    if mode == "primitive":
        lr = None
    if mode == "restored":
        lr = Learner.restore(snap)
    parents = retrieve(lr, mode, mask)
    exposed = [i for w, i in parents]
    if mode == "expanded":
        parents = [(w, None) for w, _ in parents]
    if mode == "flatten":
        parents = []
    a = now()
    hit = search(train, parents, mode, s, info, ops)
    b = now()
    correct = accepted = False
    ids = []
    tokens = []
    verify = storage = maintenance = 0
    if hit:
        expr, ids, tokens = hit

        def check(x, grp):
            return all(r.eval_rel_expr(x, env, n, True, ops) == v for n, env, v in grp)

        accepted = check(expr, val)
        c = now()
        verify = c - b
        if accepted:
            if on_validated is not None:
                on_validated()
            # All successes use the same isolated restored output object. Never feed the audit back.
            names = tuple(sorted(train[0][1]))
            out = Learner(incremental=True)
            out.resolve({})
            tid = "trial:" + digest(expr)
            out.graph.validate_tree(expr, "relation", set(names))
            out.graph.lib.register(
                CognitiveToken(
                    tid,
                    expr,
                    names,
                    provenance="training+validation",
                    epistemic_status="validated",
                    validation_count=len(val),
                )
            )
            out.graph.domains[tid] = "relation"
            out.graph.record_acquisition(tid)
            out.dep_ledger.register(tid)
            for helper in ids:
                out.dep_ledger.record_discovery(helper, tid)
            d = now()
            raw = out.serialize()
            fork = Learner.restore(raw)
            e = now()
            restored = fork.graph.lib.tokens[tid]
            assert fork.graph.lib.authorized(tid) and restored.template == expr
            correct = check(restored.template, audit)
            f = now()
            fork.dep_ledger.revise_on_contradiction(tid)
            assert not fork.graph.lib.authorized(tid)
            storage = e - d
            verify += f - e
            maintenance = d - c + now() - f
    return dict(
        mode=mode,
        parents=ids,
        exposed=exposed,
        tokens=tokens,
        accepted=accepted,
        correct=correct,
        rejected=info["constructed"] - int(bool(hit)),
        selection=a - start,
        generate=b - a - info["execute"],
        verification=verify,
        persistence=storage,
        maintenance=maintenance,
        total=now() - start,
        ops=ops,
        **info,
    )


def run(seed):
    tasks = make(seed)
    lr, snap, setup = acquire(seed)
    rows = []
    for i, (k, data) in enumerate(tasks):
        modes = [
            "primitive",
            "all",
            "shallow",
            "requirements",
            "exact",
            "expanded",
            "flatten",
            "shuffle",
            "restored",
        ]
        Random(seed + i).shuffle(modes)
        results = {m: run_one(lr, snap, data, m, seed + i) for m in modes}
        ref = results["all"]
        assert all(
            results[m]["correct"] == ref["correct"]
            and results[m].get("stream") == ref.get("stream")
            for m in ("expanded", "restored")
        )
        ids = ref["parents"]
        if ids:
            for j, tid in enumerate(ids):
                results[f"without{j}"] = run_one(
                    lr, snap, data, "mask", seed + i, [tid]
                )
            results["without_all"] = run_one(lr, snap, data, "mask", seed + i, ids)
            results["only"] = run_one(
                lr, snap, data, "oracle", seed + i, set(ref["exposed"]) - set(ids)
            )
        rows.append(dict(task=k, results=results))
    repeat = []
    for trial in range(4):
        modes = ["primitive", "all", "expanded"]
        Random(seed + trial).shuffle(modes)
        for mode in modes:
            times = []
            for i, (_, data) in enumerate(tasks):
                t = now()
                row = run_one(lr, snap, data, mode, seed + i)
                times.append(now() - t)
                assert row["correct"] == rows[i]["results"][mode]["correct"]
            repeat.append(dict(mode=mode, trial=trial, ns=times))
    for mode in ("all", "primitive"):
        for i, (_, data) in enumerate(tasks):
            tracemalloc.start()
            measured = run_one(lr, snap, data, mode, seed + i, profile=True)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            rows[i]["results"][mode].update(ops=measured["ops"], peak=peak)
    return dict(seed=seed, setup=setup, rows=rows, repeat=repeat)


if __name__ == "__main__":
    print(json.dumps([run(s) for s in SEEDS]))
