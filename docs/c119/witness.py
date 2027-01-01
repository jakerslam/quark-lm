"""Compare unit and interval witnesses at equal mathematical guarantees."""

import json, statistics, time, tracemalloc
from bench import apply, satisfied, scaling, load, execute
from intervals import specialize
from search import replay, unroll
from oracle import replay as replay_ticks


def main():
    lib = load()
    p = scaling(16384, "sparse")
    s, _, _ = execute(p, "conventional", lib, specialize(lib))
    expanded = (*s[:2], unroll(s[2]), s[3])
    replay_ticks(p, expanded)
    for name, expect, check in [
        ("compressed", s, lambda r: replay(p, r, apply, satisfied)),
        ("ticks", expanded, lambda r: replay_ticks(p, r)),
    ]:
        q = []
        for _ in range(5):
            t = time.process_time_ns()
            check(expect)
            q.append(time.process_time_ns() - t)
        tracemalloc.start()
        check(expect)
        used, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(name, len(json.dumps(expect[2])), statistics.median(q) / 1e6, peak)


if __name__ == "__main__":
    main()
