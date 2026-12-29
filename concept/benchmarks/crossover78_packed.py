"""Exploratory exact primitive control for a frozen library and recurrent graph corpus."""

import json
import subprocess
import sys
from itertools import combinations
from time import perf_counter as clock

from concept.benchmarks.crossover78 import OUT, c, rel, tasks, ConsolidatingLearner


def trial(stream, snapshot):
    start = clock()
    lr = ConsolidatingLearner.restore(snapshot) if snapshot else c._make_rich_learner(9)
    lib = lr.graph.lib
    preds = list(
        dict.fromkeys(
            rel.canon_rel_expr(lib.tokens[k].template)
            for k in sorted(lib.tokens)
            if lib.authorized(k)
            and lr.graph.domains[k] == "relation"
            and not lr.dep_ledger.scopes.get(k)
            and lib.tokens[k].param_names == ("R",)
        )
    )
    columns = [0] * len(preds)
    seen = {}

    def bits(graphs):
        result = 0
        for nodes, edges in graphs:
            key = frozenset(nodes), frozenset(edges)
            if key not in seen:
                bit = 1 << len(seen)
                seen[key] = bit
                memo = {}
                for j, p in enumerate(preds):
                    if rel._eval_rel(p, {"R": edges}, nodes, memo, None):
                        columns[j] |= bit
            result |= seen[key]
        return result

    answers = []
    for name, pos, neg in stream:
        a, b = bits(pos), bits(neg)
        viable = [i for i, m in enumerate(columns) if a & m == a]
        found = None
        for k in range(1, 4):
            for group in combinations(viable, k):
                unmatched = b
                for i in group:
                    unmatched &= columns[i]
                if not unmatched:
                    found = [preds[i].pretty() for i in group]
                    break
            if found:
                break
        answers.append(found)
    text = lr.serialize()
    return dict(
        total=(clock() - start) * 1000, snapshot=text, answers=answers, graphs=len(seen)
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        i = int(sys.argv[1])
        print(json.dumps(trial(tasks(0, 2000)[i : i + 64], sys.stdin.read())))
    else:
        expected = [
            r[1]
            for s in json.loads((OUT / "high.json").read_text())[0]["segments"]
            for r in s["records"]
        ]
        results = []
        for _ in range(3):
            state = ""
            for i in (0, 64):
                t = clock()
                row = json.loads(
                    subprocess.check_output(
                        [sys.executable, "-m", __spec__.name, str(i)],
                        text=True,
                        input=state,
                    )
                )
                row["wall"] = (clock() - t) * 1000
                state = row.pop("snapshot")
                assert row.pop("answers") == expected[i : i + 64]
                results.append(row)
        (OUT / "packed.json").write_text(json.dumps(results))
