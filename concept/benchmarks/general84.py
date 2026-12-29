"""Offline research adapter. Run with python3 -m concept.benchmarks.general84."""

import json
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, product
from random import Random
from time import process_time as cpu
from pathlib import Path
from unittest.mock import patch

from concept.benchmarks.depth84_double import build, d
from concept.tokens.anti_unify import anti_unify
from concept.tokens.compositional_solver import _matches_template

E, rel = d.E, d.rel
OUT = Path("docs/general84")
END = "handoff"
apply = rel.apply_strategy_seq
derive = rel.derive_with_strategy_seq


def load():
    demos = []
    for row in json.loads((d.OUT / "latest.json").read_text()):
        if row["arm"] != "bounded" or row["n"] > 4:
            continue
        p = build(row["seed"], row["n"], False, row["mirror"])
        ops = tuple(row["train"]["ops"])
        proof, _ = derive(p, d.G, ops, max_steps=64)
        assert row["train"]["ok"] and proof and rel.verify_proof(p, d.G, proof)[0]
        trace = []
        for op in ops:
            q, _ = apply(p, (op,))
            if q != p:
                trace.append((p, d.G, op))
                p = q
        trace.append((p, d.G, END))
        demos.append((row["mirror"], ops, trace))
    return demos


def view(x, depth):
    if not isinstance(x, E):
        return x
    if not depth:
        return E(x.op, ())
    return E(x.op, tuple(view(a, depth - 1) for a in x.args))


def features(p, g, h):
    return E("PAIR", (view(p, h), view(g, h))) if h else E("PAIR", (p, g))


def fit(demos, levels):
    rules = []
    for h in levels:
        examples = defaultdict(set)
        episodes = defaultdict(set)
        for episode, (_, _, trace) in enumerate(demos):
            for p, g, a in trace:
                f = features(p, g, h)
                examples[f].add(a)
                episodes[f].add(episode)
        seen = set()
        for x, y in combinations(examples, 2):
            if len(examples[x]) != 1 or examples[x] != examples[y]:
                continue
            a = next(iter(examples[x]))
            t = anti_unify(x, y)
            if t in seen:
                continue
            seen.add(t)
            if all(
                labels == {a} or _matches_template(z, t) is None
                for z, labels in examples.items()
            ):
                support = set()
                for z, ids in episodes.items():
                    if _matches_template(z, t) is not None:
                        support.update(ids)
                        if len(support) >= 2:
                            rules.append((h, t, a))
                            break
    return rules


def testcases(start=8501):
    for seed in range(start, start + 5):
        rng = Random(seed)
        for n in (5, 9):
            for kind in ("left", "right", "inside", "absent", "direct"):
                words = []
                for prefix, k in [
                    ("-", n if kind == "right" else n // 2 if kind == "inside" else 0),
                    (
                        "+",
                        0 if kind == "right" else n - n // 2 if kind == "inside" else n,
                    ),
                ]:
                    words += rng.sample(
                        [prefix + "".join(w) + "+" for w in product("+-", repeat=6)], k
                    )
                if kind not in ("absent", "direct"):
                    # Leading two symbols order the target outside each distractor prefix group.
                    target = (
                        "--" if kind == "left" else "-+" if kind == "inside" else "++"
                    )
                    target += "".join(rng.choices("+-", k=5)) + "-"
                    words = [
                        w[0] + ("+" if w[0] == "-" else "-") + w[1:] for w in words
                    ]
                    if kind == "inside":
                        words = [
                            "--" + w[2:] if w.startswith("-") else w for w in words
                        ]
                    words.append(target)
                term = d._path(words[0])
                for w in words[1:]:
                    term = E("INTER", (term, d._path(w)))
                p = rel.canon_rel_expr(E("SUBSET", (d.R, term)))
                g = p if kind == "direct" else d.G
                yield seed, n, kind, p, g


def solve(p, g, arm, rules, macros):
    start = cpu()
    attempts = []
    actions = []

    @lru_cache(None)
    def predict(state):
        forms = {}
        labels = set()
        for h, t, a in rules:
            if h not in forms:
                forms[h] = features(state, g, h)
            if _matches_template(forms[h], t) is not None:
                labels.add(a)
        return labels

    def step(state, seq):
        if arm in ("actions", "joint", "full", "shuffled", "one") and seq[
            0
        ] not in predict(state):
            return state, []
        actions.append(seq)
        return apply(state, seq)

    def trial(root, goal, seq, *, max_steps):
        if arm in ("end", "joint", "full", "shuffled", "one"):
            state, _ = apply(root, seq)
            if END not in predict(state):
                return None, 0
        attempts.append(seq)
        # Replay unfiltered, so even rejected alternatives cannot alter proof semantics.
        with patch.object(rel, "apply_strategy_seq", apply):
            return derive(root, goal, seq, max_steps=max_steps)

    if arm in ("rewrite", "reverse"):
        ops, pf, calls = d.rewrite(p, g, arm == "reverse")
        tried = calls
    else:
        with patch.object(rel, "apply_strategy_seq", step), patch.object(
            rel, "derive_with_strategy_seq", trial
        ):
            out = rel.discover_strategy_seq(
                p,
                g,
                max_depth=20,
                max_prover_calls=40,
                max_steps=64,
                acquired_macros=macros if arm == "flat" else (),
            )
        ops, pf, calls = out["ops"], out["steps"], out["prover_calls"]
        tried = len(attempts)
    if pf:
        assert rel.verify_proof(p, g, pf)[0]
    return dict(
        cpu_ms=1000 * (cpu() - start),
        ok=bool(pf),
        pops=calls,
        attempts=tried,
        ops=ops,
        transitions=len(actions) if arm not in ("rewrite", "reverse") else None,
    )


def run():
    start = cpu()
    demos = load()
    replay = cpu() - start
    macros = tuple(dict.fromkeys(ops for _, ops, _ in demos))
    models = {}
    times = {}
    for arm, ds, h in [
        ("joint", demos, range(1, 9)),
        ("full", demos, [0]),
        ("one", [x for x in demos if not x[0]], range(1, 9)),
    ]:
        start = cpu()
        models[arm] = fit(ds, h)
        times[arm] = cpu() - start
    labels = [a for _, _, a in models["joint"]]
    Random(841).shuffle(labels)
    models["shuffled"] = [(h, t, a) for (h, t, _), a in zip(models["joint"], labels)]
    print(len(demos), times, {k: len(v) for k, v in models.items()}, flush=True)
    data = []
    for seed, n, kind, p, g in testcases():
        runs = {}
        for arm in (
            "native",
            "flat",
            "actions",
            "end",
            "joint",
            "full",
            "one",
            "shuffled",
            "rewrite",
            "reverse",
        ):
            runs[arm] = solve(p, g, arm, models.get(arm, models["joint"]), macros)
        data.append(dict(seed=seed, n=n, kind=kind, p=p.pretty(), runs=runs))
    (OUT / "results.json").write_text(
        json.dumps(
            dict(
                replay_s=replay,
                fit_s=times,
                rows=data,
                rules={
                    k: [(h, t.pretty(), a) for h, t, a in v] for k, v in models.items()
                },
            )
        )
    )


if __name__ == "__main__":
    run()
