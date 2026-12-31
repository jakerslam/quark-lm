"""Aggregate paired histories, retaining raw timing and counter data."""

import csv, gzip, json, statistics as st
from collections import defaultdict, Counter


def rows(name):
    with gzip.open(name, "rt") if name.endswith(".gz") else open(name) as stream:
        return list(map(json.loads, stream))


def warm():
    data = defaultdict(list)
    for seed, mode, i, event, ans, setup, search, verify, counts, retained, exp in rows(
        "warm.gz"
    ):
        data[seed, mode].append(
            (setup + search + verify, setup, search + verify, counts, retained)
        )
    assert len(data) == 60 and all(len(r) == 192 for r in data.values())
    grouped = defaultdict(list)
    curves = {}
    with open("amortization.csv", "w") as out:
        wr = csv.writer(out, lineterminator="\n")
        wr.writerow(["seed", "arm", "query", "cumulative_cpu_ns"])
        for (seed, mode), r in sorted(data.items()):
            grouped[mode].extend(r)
            curve = []
            total = 0
            for index, (cost, *_) in enumerate(r, 1):
                total += cost
                curve.append(total)
                wr.writerow([seed, mode, index, total])
            curves[seed, mode] = curve
    for mode, r in sorted(grouped.items()):
        latency = sorted(t[0] / 1e6 for t in r)
        print(
            "warm",
            mode,
            "mean, median, p95 query ms / mean 192-query CPU ms",
            *[
                round(v, 4)
                for v in (
                    st.mean(latency),
                    st.median(latency),
                    latency[int(0.95 * len(latency))],
                    sum(latency) / 10,
                )
            ],
            "total materialized",
            sum(x[3].get("constructed", 0) for x in r),
            "max retained keys",
            max(x[4] for x in r),
        )
    for name in ("lifted", "cached", "demand", "accumulated"):
        cross = []
        savings = []
        for seed in range(106200, 106210):
            ref = curves[seed, "eager"]
            arm = curves[seed, name]
            final = 100 * (1 - arm[-1] / ref[-1])
            savings.append(round(final, 1))
            last_other = max(
                [0] + [i for i, (a, b) in enumerate(zip(ref, arm), 1) if a >= b]
            )
            cross.append(last_other + 1 if last_other < len(ref) else None)
        print(
            "eager permanently overtakes",
            name,
            cross,
            "paired percent saved by arm",
            savings,
        )


def acquisition():
    data = rows("acquire.jsonl")
    totals = defaultdict(lambda: [0, 0, 0])
    with open("utility.csv", "w") as out:
        wr = csv.writer(out, lineterminator="\n")
        wr.writerow(["seed", "arm", "generation", "net_vs_memo_cpu_ns"])
        accumulated = defaultdict(int)
        memo = {
            (s, g): d + a + sum(t) for s, m, g, w, n, d, a, t, o in data if m == "memo"
        }
        for s, m, g, w, n, d, a, t, o in data:
            totals[m, g][0] += n
            totals[m, g][1] += d + a
            totals[m, g][2] += sum(t)
            accumulated[s, m] += memo[s, g] - d - a - sum(t)
            wr.writerow([s, m, g, accumulated[s, m]])
    for key, values in sorted(totals.items()):
        print("acquire", *key, values)
    for m in ("primitive", "macro", "composition"):
        scores = [v / 1e6 for (s, k), v in accumulated.items() if k == m]
        print(
            "net vs memo ms",
            m,
            st.median(scores),
            sum(x > 0 for x in scores),
            len(scores),
        )


def others():
    for name in ("revision", "alloc"):
        data = rows(name + ".jsonl")
        groups = defaultdict(list)
        if name == "revision":
            for (
                seed,
                event,
                retain,
                prior,
                kept,
                attempts,
                prep,
                search,
                check,
                r,
            ) in data:
                groups[event, retain].append(
                    [kept, attempts, (prep + search + check) / 1e6]
                )
        else:
            for seed, mode, *v in data:
                groups[mode].append([v[0] / 1e6, *v[1:]])
        for key, results in sorted(groups.items()):
            print(name, key, [round(st.mean(c), 3) for c in zip(*results)])
    for n, depth, mode, setup, lookup, calls, peak, t in rows("scale.jsonl"):
        print("scale", n, depth, mode, setup, lookup, calls, peak)


if __name__ == "__main__":
    warm()
    acquisition()
    others()
