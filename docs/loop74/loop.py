"""Run from the repository root with PYTHONPATH=. python docs/loop74/loop.py"""
import itertools as it
import json
import random
from functools import cache
from time import process_time

from concept.tokens import relations as r
from concept.tokens.cognitive_token_lib import CognitiveToken
from concept.tokens.constructive_reasoner import ConsolidatingLearner as Learner

E = r.E
ABC = "abcde"
X = E("REL", ("X",))


def sub(a, b):
    return E("SUBSET", (a, b))


@cache
def path(w):
    if not w:
        return X
    return E("COMP", (E("REL", (w[0],)), path(w[1:])))


def pair(u, v):
    return r.canon_rel_expr(sub(X, E("INTER", (path(u), path(v)))))


def register(l, p, i):
    tid = f"tok:rel:loop{i}"
    params = tuple("X" + ABC)
    l.graph.validate_tree(p, "relation", set(params))
    l.graph.lib.register(CognitiveToken(immutable_id=tid, template=p, param_names=params,
                         provenance="induction", dependencies=(), epistemic_status="validated",
                         validation_count=256))
    l.graph.domains[tid] = "relation"
    l.graph.record_acquisition(tid)
    l.dep_ledger.register(tid, "valid")
    return tid


def lift(p, i, j):
    """Benchmark proof search. Replace the terminal X of clause i using clause j."""
    steps = []

    def add(rule, a, b, *refs):
        steps.append(r.ProofStep(rule, sub(a, b), refs))
        return len(steps) - 1

    h = p.args[1]
    premise = add("PREMISE", X, h)
    parts = h.args
    refs = [add("TRANS", X, part, premise, add(rule, h, part))
            for part, rule in zip(parts, ("INTER_LE_L", "INTER_LE_R"))]

    def walk(t):
        if t == X:
            return refs[j]
        a, b = t.args
        return add("COMP_MONO", t, r.subst_rel(t, "X", parts[j]),
                   add("REFL", a, a), walk(b))

    k = walk(parts[i])
    add("TRANS", X, steps[k].conclusion.args[1], refs[i], k)
    return steps


def graphs(seed, n, count):
    rng = random.Random(seed)
    nodes = set(map(str, range(n)))
    edges = list(it.product(sorted(nodes), repeat=2))
    for _ in range(count):
        env = {"X": set(rng.sample(edges, rng.randint(1, 3)))}
        for a in ABC:
            density = rng.uniform(.08, .65)
            env[a] = {e for e in edges if rng.random() < density}
        yield env, nodes


def oracle(w, env):
    # Independent forward reachability for every required edge.
    for x, y in env["X"]:
        reach = {x}
        for a in w + "X":
            reach = {v for u, v in env[a] if u in reach}
        if y not in reach:
            return False
    return True


def mask(bits):
    return sum(int(b) << i for i, b in enumerate(bits))


def examples():
    train = list(graphs(742, 4, 512))
    test = list(graphs(743, 6, 256))
    assert len({tuple(frozenset(env[k]) for k in ABC+"X") for env, _ in train+test}) == 768
    return train, test


words = [''.join(x) for k in range(1, 5) for x in it.product(ABC, repeat=k)]
atoms = {sub(X, path(w)): w for w in words}
seed_pool = list(it.combinations(ABC, 2))
pool = list(it.product(words[5:], ABC))


def acquire(target, candidates, train, test, masks):
    # Teacher supplies only labels to exhaustive version-space search.
    labels = mask(all(oracle(w, env) for w in target) for env, _ in train)
    fits = [(u, v) for u, v in candidates if masks[u] & masks[v] == labels]
    assert len(fits) == 1, (target, fits[:5])
    assert fits[0] == target or fits[0] == target[::-1]
    p = pair(*fits[0])
    assert all(r.eval_rel_expr(p, env, ns) == all(oracle(w, env) for w in target)
               for env, ns in test)
    return p, fits[0], labels


def rank(match, priority):
    # Exact first successful examination under a stable partition.
    return 1 + sorted(pool, key=lambda t: t[0] not in priority).index(match)


def discover(l, tid):
    p = l.graph.lib.tokens[tid].template
    native, structural = set(), set()
    for i, j in it.product(range(2), repeat=2):
        parts = p.args[1].args
        g = sub(X, r.subst_rel(parts[i], "X", parts[j]))
        if g not in atoms:
            continue
        structural.add(atoms[g])
        proof = r.derive_implication_proof(p, g)
        if proof:
            native.add(atoms[g])
        else:
            proof = lift(p, i, j)
        assert l.dep_ledger.record_proof_cert(tid, g, proof, r.verify_proof)
        assert not r.verify_proof(p, g, proof[:-1])[0]
    return native, structural


def priorities(l, tid, remove=()):
    ledger = l.dep_ledger
    before = ledger.proof_certs
    try:
        ledger.proof_certs = [c for c in before if c["premise_id"] != tid or
                              atoms[r.decode(c["goal"])] not in remove]
        p = l.graph.lib.tokens[tid].template
        assert l.graph.lib.authorized(tid)
        return {atoms[g] for g in r._extract_verified_implications(l, "")[p]}
    finally:
        ledger.proof_certs = before


def run(order, flips, train, test, masks):
    a, b, *rest = order
    l = Learner(incremental=True)
    l.resolve({})
    p, (u, v), labels = acquire((a, b), seed_pool, train, test, masks)
    past = [labels]
    rows = []
    for step, extra in enumerate(rest, 1):
        tid = register(l, p, step-1)
        start = process_time()
        native, structural = discover(l, tid)
        full = priorities(l, tid)
        seconds = process_time() - start
        assert full == structural
        # The teacher is consulted after proposals are frozen.
        w = v+u if flips[step-1] else u+v
        new, match, new_labels = acquire((w, extra), pool, train, test, masks)
        assert all(old & ~new_labels and new_labels & ~old for old in past)
        past.append(new_labels)
        assert labels & ~masks[w] == 0
        witnesses = [masks[t] & ~masks[w] for t in (u, v)]
        assert all(witnesses) and masks[w] & ~labels
        assert masks[w] & ~masks[extra] and masks[extra] & ~masks[w]
        decoy = min(full - {w})
        arms = dict(verified=full, native=native, syntax=structural,
                    delete_all=priorities(l, tid, full),
                    delete_key=priorities(l, tid, [w]),
                    delete_decoy=priorities(l, tid, [decoy]))
        assert arms["delete_all"] == set() and arms["delete_key"] == full-{w}
        assert arms["delete_decoy"] == full-{decoy}
        # Negative transfer. Reverse the path after T1.
        off = w[::-1] if step > 1 else extra + w[0]
        assert off not in full and labels & ~masks[off]
        _, other, _ = acquire((off, extra), pool, train, test, masks)
        rows.append(dict(step=step, premise=[u, v], learned=match, goals=sorted(full),
                         native_goals=sorted(native), discovery_cpu_s=round(seconds, 6),
                         counterexample_indices=[x.bit_length()-1 for x in witnesses],
                         ranks={k: rank(match, s) for k, s in arms.items()},
                         off_ranks={k: rank(other, s) for k, s in arms.items()}))
        p, (u, v), labels = new, match, new_labels
    register(l, p, 3)
    try:
        Learner.restore(l.serialize())
    except ValueError as exc:
        return dict(order=order, flips=flips, rows=rows, restore=str(exc))
    raise AssertionError("restore changed")


def curriculum(order, flips):
    u, v = sorted(order[:2])
    yield u, v
    for flip, extra in zip(flips, order[2:]):
        u, v = (v+u if flip else u+v), extra
        yield u, v


def replay(arm, observations, train, test, cap):
    """Fresh state, online decisions, no access to teacher words or offline masks."""
    start = process_time()
    l = Learner(incremental=True)
    l.resolve({})
    goals = set()
    exams = []
    learned = []

    @cache
    def holds(w, i):
        env, ns = train[i]
        return r.eval_rel_expr(sub(X, path(w)), env, ns)

    for i, (ys, audit) in enumerate(observations):
        candidates = sorted(pool, key=lambda t: t[0] not in goals) if i else seed_pool
        for count, (u, v) in enumerate(candidates[:cap], 1):
            if all((holds(u, j) and holds(v, j)) == y for j, y in enumerate(ys)):
                break
        else:
            exams.append(min(cap, len(candidates)))
            break
        exams.append(count)
        p = pair(u, v)
        assert all(r.eval_rel_expr(p, env, ns) == y for (env, ns), y in zip(test, audit))
        learned.append((u, v))
        tid = register(l, p, i)
        if i == 3:
            break
        parts = l.graph.lib.tokens[tid].template.args[1].args
        if arm == "verified":
            discover(l, tid)
            goals = priorities(l, tid)
        elif arm in ("syntax", "cross"):
            goals = {atoms[g] for a, b in it.product(parts, repeat=2)
                     if arm == "syntax" or a != b
                     if (g := sub(X, r.subst_rel(a, "X", b))) in atoms}
        elif arm == "native":
            for a, b in it.product(parts, repeat=2):
                g = sub(X, r.subst_rel(a, "X", b))
                if g in atoms and (proof := r.derive_implication_proof(p, g)):
                    assert l.dep_ledger.record_proof_cert(tid, g, proof, r.verify_proof)
            goals = priorities(l, tid)
        else:
            assert arm == "plain"
    return dict(learned=learned, exams=exams, cpu_s=round(process_time()-start, 6))


def gate_control():
    nodes = set("012")
    edges = list(it.product(sorted(nodes), repeat=2))
    counts = []
    for bits in range(512):
        es = {edge for i, edge in enumerate(edges) if bits >> i & 1}
        sym = all((b, a) in es for a, b in es)
        left = all((c, b) in es for a, b in es for c in nodes)
        right = all((a, c) in es for a, b in es for c in nodes)
        assert (sym and right) == (sym and left) == (left and right) == (len(es) in (0, 9))
        counts.append(left and right)
    assert sum(counts) == 2


def online(order, flips, train, test):
    targets = list(curriculum(order, flips))
    observations = [[tuple(all(oracle(w, env) for w in target) for env, _ in graphs_)
                     for graphs_ in (train, test)] for target in targets]
    results = {}
    for arm in ["verified", "native", "syntax", "cross", "plain"]:
        for cap in [20, len(pool)]:
            out = replay(arm, observations, train, test, cap)
            assert out["learned"] == targets[:len(out["learned"])]
            if cap == len(pool):
                assert len(out["learned"]) == 4
            results[f"{arm}_{cap}"] = out
    return results


if __name__ == "__main__":
    gate_control()
    train, test = examples()
    masks = {w: mask(r.eval_rel_expr(g, env, ns) for env, ns in train)
             for g, w in atoms.items()}
    rng = random.Random(74)
    runs = [run(''.join(order), flips, train, test, masks)
            for order, flips in zip(rng.sample(list(it.permutations(ABC)), 8),
                                    it.product([False, True], repeat=3))]
    for case in runs:
        case["online"] = online(case["order"], case["flips"], train, test)
    print(json.dumps(runs, indent=2))
