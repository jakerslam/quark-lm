"""Interleaved, resumable bounded search, with shared failure states."""

from doors import *
from collections import deque
import heapq


def graph(seed):
    r = random.Random(seed)
    # 48 branches. Cyclic dead region, merged corridors and a rare late bridge.
    g = {0: tuple((i, r.randrange(8)) for i in range(1, 49))}
    for i in range(1, 49):
        g[i] = ((49 + i % 6, r.randrange(8)), (i, 0))
    for i in range(49, 55):
        g[i] = ((49 + (i - 48) % 6, 1), (i + 6, r.randrange(8)))
    for i in range(55, 61):
        g[i] = ()
    for i in (9, 37):
        g[i] += ((61, i % 8),)
    g[61] = ((62, 2), (63, 3))
    g[62] = g[63] = ()
    return g


def allstates(g, x):
    seen = {(0, x)}
    q = [(0, x)]
    for i, v in q:
        for j, a in g[i]:
            z = j, F[a][v]
            if z not in seen:
                q.append(z)
                seen.add(z)
    return seen


def run(seed, cap, mode):
    g = graph(seed)
    r = random.Random(seed)
    # Half familiar, then a different bridge. Plus impossible and frequent targets.
    tasks = []
    for t in range(32):
        x = t % 8
        j = 9 if t < 16 else 37
        b, a = g[0][j - 1]
        u = F[j % 8][F[a][x]]
        goal = (62, F[2][u])
        if t % 8 == 6:
            goal = (63, F[3][u])
        if t % 8 == 7:
            goal = (61, 99)
        if t % 8 == 5:
            goal = (55, None)
        tasks.append((x, goal))
    truth = [
        any(i == goal[0] and goal[1] in (v, None) for i, v in allstates(g, x))
        for x, goal in tasks
    ]
    time0 = clock()
    weights = Counter()
    last = {}
    logs = []
    for t, (x, goal) in enumerate(tasks):
        h = last.get((goal[0], x))
        arms = list(g[0])
        if mode == "random":
            r.shuffle(arms)
        if mode in ("weighted", "best"):
            arms.sort(key=lambda e: -weights[e[0]])
        if mode == "context" and h:
            arms.sort(key=lambda e: e[0] != h)
        if mode == "beam":
            arms = arms[:cap]
        # Only next root cursor retained. One pending stack per active lane.
        seen = {(0, x)}
        active = deque()
        nxt = 0
        dup = trials = peak = high = turns = 0
        hit = None
        heap = []
        while trials < 2048:
            if mode == "best":
                if not heap and nxt == 0:
                    for j, a in arms:
                        heapq.heappush(heap, (-weights[j], j, 0, x, a, ()))
                    nxt = len(arms)
                if not heap:
                    break
                _, j, i, v, a, path = heapq.heappop(heap)
            else:
                while len(active) < cap and nxt < len(arms):
                    j, a = arms[nxt]
                    nxt += 1
                    active.append([(j, 0, x, a, ())])
                if not active:
                    break
                high = max(high, len(active))
                stack = active.popleft()
                j, i, v, a, path = stack.pop()
            trials += 1
            u = F[a][v]
            if (j, u) in seen:
                dup += 1
            else:
                seen.add((j, u))
                path = path + ((j - i, a),)
                if j == goal[0] and goal[1] in (u, None):
                    hit = path
                    break
                for dest, op in reversed(g[j]):
                    if mode == "best":
                        heapq.heappush(
                            heap,
                            (len(path) - weights[path[0][0]], dest, j, u, op, path),
                        )
                    else:
                        stack.append((dest, j, u, op, path))
            if mode != "best" and stack:
                active.append(stack)
            peak = max(peak, len(heap) + sum(map(len, active)))
            turns += 1
        if hit:
            i = 0
            v = x
            for delta, a in hit:
                assert (i + delta, a) in g[i]
                i += delta
                v = F[a][v]
            assert i == goal[0] and goal[1] in (None, v)
            last[goal[0], x] = hit[0][0]
            weights[hit[0][0]] += 1
        if mode != "beam":
            assert bool(hit) == truth[t], (mode, t, trials)
        logs.append((bool(hit), truth[t], trials, dup, peak, high, len(seen), nxt, hit))
    size = len(pickle.dumps((g, last, weights)))
    return dict(
        seed=seed,
        mode=mode,
        cap=cap,
        solved=sum(l[0] for l in logs),
        possible=sum(l[1] for l in logs),
        trials=sum(l[2] for l in logs),
        duplicate=sum(l[3] for l in logs),
        pending=max(l[4] for l in logs),
        slots=max(l[5] for l in logs),
        seen=max(l[6] for l in logs),
        started=sum(l[7] for l in logs),
        size=size,
        cpu=clock() - time0,
    ), logs


if __name__ == "__main__":
    with open("paths.jsonl", "w") as f:
        for seed in range(8):
            for cap in [1, 2, 4, 8, 16, 32]:
                for mode in ["fixed", "context", "weighted", "random", "beam"] + (
                    ["best"] if cap == 1 else []
                ):
                    row, logs = run(seed, cap, mode)
                    print(json.dumps(row))
                    if not seed:
                        print(json.dumps([mode, cap, logs]), file=f)
