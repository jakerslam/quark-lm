"""Prior task families through the same pinned engine and imported definitions."""

from pathlib import Path
import sys, json
from mechanics import model

sys.path.append(str(Path(__file__).resolve().parents[1] / "c105"))
from domain import generate, compile_case
from domain_oracle import oracle
from planner import Search, Problem, Action
from reference import replay, solve
from collections import Counter
from time import process_time_ns as clock


def main():
    lib = model()
    summary = Counter()
    times = Counter()
    with open("compatibility.jsonl", "w") as log:
        for seed in range(11800, 11840):
            for family in ("equations", "branch", "windows"):
                case = generate(family, seed)
                start = clock()
                p = compile_case(case, lib)
                q = Search(p, protect=False)
                answer = q.run(10000)
                if answer[0] == "solved":
                    assert replay(p, answer[2]) == answer[1]
                measured = clock() - start
                tick = clock()
                truth = oracle(case)
                assert truth == answer[:2]
                times[family, "explicit oracle"] += clock() - tick
                times[family, "ground/search/replay"] += measured
                summary[family, answer[0]] += 1
                print(
                    json.dumps([seed, family, answer, measured, q.expansions]), file=log
                )
    # New relational record over an existing slot. No interpreter modification.
    a = Action("open", ((0, 0),), ((0, 1),))
    p = Problem((0,), ((0, 1),), 2, ())
    assert Search(p).run(100)[0] == "impossible"
    from dataclasses import replace

    assert Search(replace(p, actions=(a,))).run(100) == ("solved", 1, ["open"])
    assert solve(replace(p, actions=(a,))) == ("solved", 1)
    print(summary)
    print("total CPU nanoseconds", times)


if __name__ == "__main__":
    main()
