from doors import *
import statistics as st
from periods import axes, period

# Algorithmic units measured without diagnostic instrumentation in timed trials.
for mode in ("grid", "post", "memo", "shuffle"):
    tracemalloc.start()
    row, logs = run(42, 10000, mode)
    print("peak", mode, tracemalloc.get_traced_memory()[1])
    tracemalloc.stop()
for m in (F,):
    ids = next(axes(m))
    loc = {v: i for i, v in enumerate(ids)}
    print("frame", ids, "periods", [period(ids, loc, g, "offset") for g in m])
for n in (100, 1000, 10000, 100000, 1000000):
    hist = Counter(map(evaluate, programs(0, n)))
    print(n, len(hist), max(hist.values()))
# Same 100k point visits. No eligibility filter.
for n in (10000,):
    bank = programs(104, n)
    r = random.Random(104)
    heads = [r.randrange(n) for _ in range(n)]
    for kind in ("navigate", "inspect", "defer", "execute"):
        rows = []
        for _ in range(5):
            t = clock()
            x = 0
            v = 0
            for j in range(100000):
                x = heads[x]
                if kind == "inspect":
                    v += bank[x][0]
                elif kind == "execute" or kind == "defer" and j % 100 == 0:
                    v += evaluate(bank[x])[0]
            rows.append((clock() - t) / 1e6)
        print(kind, st.median(rows), x, v)
