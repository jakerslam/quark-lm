"""Reuse route search on sequential jobs with alternative time/energy modes."""

import json, random, time
from itertools import product
from collections import Counter
from routing import load, recipe, replay


def main():
    lib = load()
    result = Counter()
    with open("scheduling.jsonl", "w") as log:
        for seed in range(11600, 11664):
            r = random.Random(seed)
            jobs = [
                [(r.randint(1, 8), r.randint(1, 8)) for _ in range(r.randint(2, 4))]
                for _ in range(r.randint(3, 6))
            ]
            cap = r.randint(6, 30)
            deadline = r.randint(6, 30)
            edges = [
                [f"{j}:{k}", str(j), str(j + 1), t, e, 0]
                for j, modes in enumerate(jobs)
                for k, (t, e) in enumerate(modes)
            ]
            p = recipe(edges, "0", str(len(jobs)), cap, deadline, 0)
            # This second formulation has no object; a supplied zero-clearance fact
            # allows the same computational operator to apply unchanged.
            del p["facts"]["id"], p["facts"]["objects"]
            p["facts"]["width"] = ["m", 0]
            p["steps"] = [s for s in p["steps"] if s["out"] != "width"]
            tick = time.process_time_ns()
            ans = lib.solve(p, trace=False)["values"]["route"]
            cpu = time.process_time_ns() - tick
            totals = [
                (sum(t for t, e in modes), sum(e for t, e in modes))
                for modes in product(*jobs)
            ]
            feasible = [(t, e) for t, e in totals if t <= deadline and e <= cap]
            if feasible:
                assert ans[0] == "optimal" and tuple(ans[1:3]) == min(feasible)
            else:
                assert ans == ["infeasible"]
            replay(ans, edges, "0", str(len(jobs)), cap, deadline, 0)
            result[ans[0]] += 1
            print(json.dumps([seed, p, ans, cpu]), file=log)
    print(result)


if __name__ == "__main__":
    main()
